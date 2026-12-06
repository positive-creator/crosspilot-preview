import json
import re
from typing import Protocol
import httpx
from pydantic import ValidationError
from .config import Settings
from .errors import PipelineError
from .models import EvidenceRecord, HypothesisResult, ModelOutput, Stance
from .decision import review_decision


class StructuredModel(Protocol):
    async def analyze(self, payload: dict) -> ModelOutput: ...


from .prompts import SYSTEM_PROMPT


def quote_reference_payload(payload):
    """All source text remains available; references resolve only within its review."""
    lookup, reviews = {}, []
    for index, review in enumerate(payload.get('reviews', [])):
        body, choices, start = review['text'], [], 0
        while start < len(body):
            end = min(len(body), start + 320)
            if end < len(body):
                boundary = body.rfind(' ', start + 160, end)
                if boundary > start:
                    end = boundary
            excerpt = body[start:end].strip()
            if excerpt:
                key = f'q{index}_{len(choices)}'
                lookup[key] = (review['evidence_id'], excerpt)
                choices.append({'id': key, 'text': excerpt})
            if end == len(body):
                break
            start = max(start + 1, end - 80)
        reviews.append({**review, 'quote_choices': choices})
    return {**payload, 'reviews': reviews}, lookup


class ConfigurableModel:
    """OpenAI-compatible Chat Completions, with no provider-specific SDK."""
    def __init__(self, settings: Settings, transport=None):
        self.settings, self.transport = settings, transport

    async def analyze(self, payload):
        self.settings.require_model()
        from urllib.parse import urlparse
        endpoint = urlparse(self.settings.model_base_url)
        if endpoint.scheme not in ("https", "http") or not endpoint.hostname or endpoint.username or endpoint.password or endpoint.query or endpoint.fragment:
            raise PipelineError("MODEL_CONFIG_INVALID", "模型地址配置无效，请使用不含密钥的接口根地址。", 503)
        use_references = self.settings.model_name == 'qwen4-max' and endpoint.hostname.endswith('.aliyuncs.com') and bool(payload.get('reviews'))
        wire_payload, quote_lookup = quote_reference_payload(payload) if use_references else (payload, {})
        body = {
            "model": self.settings.model_name,
            self.settings.model_token_limit_field: self.settings.model_max_tokens,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": json.dumps({"schema": ModelOutput.model_json_schema(), "data": wire_payload}, ensure_ascii=False)},
            ],
            "response_format": {"type": "json_object"},
            "stream": False,
        }
        # Qwen4 supports constrained JSON Schema generation. JSON Object mode
        # only guarantees valid JSON, not our required field names and lengths.
        if self.settings.model_name == "qwen4-max" and endpoint.hostname and endpoint.hostname.endswith(".aliyuncs.com"):
            schema = ModelOutput.model_json_schema()
            hypotheses = payload.get("hypotheses", [])
            reviews = payload.get("reviews", [])
            schema["properties"]["hypotheses"].update(minItems=len(hypotheses), maxItems=len(hypotheses))
            if hypotheses:
                schema["$defs"]["ModelHypothesis"]["properties"]["hypothesis_id"]["enum"] = [h["id"] for h in hypotheses]
            schema["$defs"]["ModelHypothesis"]["properties"]["judgments"].update(minItems=len(reviews), maxItems=len(reviews))
            if reviews:
                schema["$defs"]["Judgment"]["properties"]["evidence_id"]["enum"] = [r["evidence_id"] for r in reviews]
            if use_references:
                schema['$defs']['Judgment']['properties']['quote']['enum'] = ['', *quote_lookup]
            body["response_format"] = {"type": "json_schema", "json_schema": {"name": "crosspilot_evidence", "strict": True, "schema": schema}}
        # Top-level HTTP fields: extra_body is an SDK-only wrapper.
        if self.settings.model_enable_thinking is not None:
            body["enable_thinking"] = self.settings.model_enable_thinking
        if self.settings.model_temperature is not None:
            body["temperature"] = self.settings.model_temperature
        try:
            async with httpx.AsyncClient(timeout=self.settings.model_timeout_seconds, transport=self.transport, follow_redirects=False) as client:
                response = await client.post(self.settings.model_base_url.rstrip("/") + "/chat/completions", headers={"Authorization": f"Bearer {self.settings.model_api_key.get_secret_value()}"}, json=body)
                if response.status_code >= 400:
                    hints = {401: "请核对 API Key 和调用地域是否一致。", 403: "请核对业务空间的模型权限与服务开通状态。", 404: "请核对模型 ID 和兼容接口地址。", 429: "额度或频率受限，请核对供应商控制台后再试。"}
                    # Never echo provider messages: they may contain credentials or user input.
                    # Only expose documented, allowlisted codes with our own recovery text.
                    reasons = {
                        "AccessDenied.Unpurchased": "百炼未开通或当前账号尚无该模型使用资格，请在百炼控制台检查服务开通及模型授权。",
                        "Arrearage": "阿里云账号状态异常或欠费，请检查账户余额及百炼服务状态。",
                        "AccessDenied": "当前密钥或业务空间无权访问该模型，请检查模型访问范围及模型开通状态。",
                        "access_denied": "当前密钥或业务空间无权访问该模型，请检查模型访问范围及模型开通状态。",
                        "InvalidApiKey": "密钥无效，请检查密钥与接口地域是否匹配。",
                        "invalid_api_key": "密钥无效，请检查密钥与接口地域是否匹配。",
                        "ModelNotFound": "当前地域未找到所配置的模型，请核对模型名称和接口地址。",
                        "model_not_found": "当前地域未找到所配置的模型，请核对模型名称和接口地址。",
                        "Throttling.RateQuota": "模型调用频率已达限制，请稍后再试。",
                        "Throttling.AllocationQuota": "模型额度已用尽，请检查供应商控制台额度。",
                        "AllocationQuota.FreeTierOnly": "该模型免费额度已耗尽，且开启了免费额度用完即停。请在百炼控制台核对当前模型的免费额度及付费设置。",
                    }
                    provider_code = None
                    provider_hint = ""
                    try:
                        error_body = response.json()
                        error_detail = error_body.get("error", error_body) if isinstance(error_body, dict) else {}
                        if isinstance(error_detail, dict):
                            code = error_detail.get("code") or error_detail.get("type")
                            if isinstance(code, str) and code in reasons:
                                provider_code = code
                            message = error_detail.get("message", "")
                            if isinstance(message, str):
                                lower = message.lower()
                                if any(term in lower for term in ("arrearage", "good standing", "overdue")):
                                    provider_hint = reasons["Arrearage"]
                                elif "free quota" in lower or "allocation quota" in lower:
                                    provider_hint = "该模型免费额度已耗尽或调用额度受限，请核对百炼额度及付费调用开关。"
                                elif "access to model denied" in lower:
                                    provider_hint = reasons["AccessDenied.Unpurchased"]
                    except ValueError:
                        pass
                    reason = provider_hint or (reasons[provider_code] if provider_code else hints.get(response.status_code, ''))
                    detail = f"，{provider_code}" if provider_code else ""
                    response_kind = "JSON" if "json" in response.headers.get("content-type", "").lower() else "非 JSON"
                    raise PipelineError("MODEL_HTTP_ERROR", f"模型接口调用失败（HTTP {response.status_code}{detail}，{response_kind} 响应；接口 {endpoint.scheme}://{endpoint.hostname}）；{reason}未自动重试，未生成替代结论。")
                if len(response.content) > 3_000_000:
                    raise PipelineError("MODEL_OUTPUT_INVALID", "模型输出过大，已拒绝该结果。")
                data = response.json()
                choice = data["choices"][0]
                if choice.get("finish_reason") == "length":
                    raise PipelineError("MODEL_OUTPUT_TRUNCATED", "模型输出达到 token 上限，已拒绝不完整结果。请减少评论或卖点数量后重试；原评论已保留，未自动重复调用。")
                if choice.get("finish_reason") in ("content_filter", "tool_calls"):
                    raise PipelineError("MODEL_OUTPUT_INVALID", "模型未返回完整分析 JSON；未展示替代结果，未自动重试。")
                content = choice["message"]["content"]
                output = ModelOutput.model_validate_json(content)
                if use_references:
                    for finding in output.hypotheses:
                        for judgment in finding.judgments:
                            if not judgment.quote:
                                continue
                            source = quote_lookup.get(judgment.quote)
                            if source is None or source[0] != judgment.evidence_id:
                                raise PipelineError('MODEL_QUOTE_INVALID', '模型引用的原文片段与评论不匹配，结果已拒绝。')
                            judgment.quote = source[1]
                return output
        except httpx.TimeoutException:
            raise PipelineError("MODEL_TIMEOUT", "模型响应超时，评论数据已保留；未自动重复调用。") from None
        except httpx.HTTPError:
            raise PipelineError("MODEL_NETWORK_ERROR", "模型网络连接失败，评论数据已保留。") from None
        except ValidationError as error:
            # Only our schema's field names and error kinds; never values or raw output.
            allowed = {"hypotheses", "hypothesis_id", "judgments", "evidence_id", "stance", "reason", "quote", "translation_zh", "summary", "gaps", "questions", "copy_a", "copy_b", "actions"}
            paths = [".".join(str(v) if isinstance(v, int) or v in allowed else "field" for v in item["loc"]) or "JSON" for item in error.errors(include_input=False, include_context=False)[:3]]
            raise PipelineError("MODEL_OUTPUT_INVALID", "模型输出未通过结构校验（" + "、".join(paths) + "）；未展示不可靠分析。") from None
        except (ValueError, KeyError, IndexError, TypeError):
            raise PipelineError("MODEL_OUTPUT_INVALID", "模型输出未通过结构校验；未展示不可靠分析。") from None


class EvidenceExtractor:
    def payload(self, product, hypotheses, reviews, target_market):
        # Small sample: submit every review, avoiding a keyword-only retrieval blind spot.
        # All metadata and original text are kept server-side; the model cannot author evidence.
        if sum(len(r.text) for r in reviews) > 100_000:
            raise PipelineError("MODEL_INPUT_TOO_LARGE", "评论正文超出单次小样本分析预算，请减少评论上限。", 422)
        return {"product": {"title": product.title, "marketplace": product.marketplace}, "target_market": target_market, "hypotheses": [{"id": h.id, "text": h.text} for h in hypotheses], "reviews": [{"evidence_id": r.evidence_id, "text": r.text} for r in reviews]}


class ValidationGenerator:
    def from_validated_output(self, finding):
        return {"questions": finding.questions, "copy_a": finding.copy_a, "copy_b": finding.copy_b, "actions": finding.actions}


class EvidenceAnalyzer:
    def analyze(self, hypotheses, reviews, output: ModelOutput, *, marketplace=None, target_market=""):
        lookup = {r.evidence_id: r for r in reviews}
        if len(output.hypotheses) != len(hypotheses) or {h.hypothesis_id for h in output.hypotheses} != {h.id for h in hypotheses}:
            raise PipelineError("MODEL_EVIDENCE_INVALID", "模型返回的卖点标识不匹配，结果已拒绝。")
        results = []
        for finding in output.hypotheses:
            ids = [j.evidence_id for j in finding.judgments]
            if len(ids) != len(lookup) or set(ids) != set(lookup):
                raise PipelineError("MODEL_EVIDENCE_INVALID", "模型漏判、重复或引用了不存在的评论，结果已拒绝。")
            counts = {s.value: 0 for s in Stance}
            evidence = []
            for judgment in finding.judgments:
                review = lookup[judgment.evidence_id]
                if (judgment.quote and judgment.quote not in review.text) or (judgment.stance != Stance.IRRELEVANT and not judgment.quote.strip()):
                    raise PipelineError("MODEL_QUOTE_INVALID", "模型引文无法在原评论中定位，结果已拒绝。")
                if judgment.stance == Stance.IRRELEVANT and (judgment.quote or judgment.translation_zh):
                    raise PipelineError("MODEL_EVIDENCE_INVALID", "不相关评论不能作为引用证据，结果已拒绝。")
                if judgment.stance != Stance.IRRELEVANT and not (judgment.translation_zh or "").strip():
                    raise PipelineError("MODEL_TRANSLATION_MISSING", "模型未提供相关证据的中文翻译，结果已拒绝。")
                counts[judgment.stance.value] += 1
                evidence.append(EvidenceRecord(review=review, judgment=judgment))
            support, oppose = counts["SUPPORT"], counts["OPPOSE"]
            decision = review_decision(evidence)
            market_text = target_market.lower().strip()
            mismatch = (
                marketplace == "US" and (any(term in market_text for term in ("德国", "germany", "german", "deutschland")) or market_text == "de")
            ) or (
                marketplace == "DE" and (any(term in market_text for term in ("美国", "united states", "american")) or market_text == "us")
            )
            if mismatch:
                decision.state, decision.gate_status = "insufficient", "market_mismatch"
                decision.power_note = "采集站点与目标市场不一致：保留本批样本供探索，不用于目标市场偏好结论。"
            sister_scope = any(review.review_domain for review in reviews)
            if sister_scope:
                decision.state, decision.gate_status = "insufficient", "review_storefront_mismatch"
                decision.power_note = "本批包含其他站点的评论，仅作探索线索，不用于目标站点偏好结论。"
            status = {"supported": "LIMITED_SUPPORT", "refuted": "REFUTED", "conflicting": "CONFLICT", "insufficient": "INSUFFICIENT"}[decision.state]
            summary = (
                f"本批次 {len(evidence)} 条有效评论经 AI 判断：支持 {support} 条、反对 {oppose} 条、"
                f"中立 {counts['NEUTRAL']} 条、不相关 {counts['IRRELEVANT']} 条。"
            )
            if status == "CONFLICT":
                summary += "去重后样本过门禁，支持与反对比例区间重叠。"
            elif status == "LIMITED_SUPPORT":
                summary += "去重后样本过门禁，支持比例区间下界超过 50%，仅对本批样本提供有限支持。"
            elif status == "REFUTED":
                summary += "去重后样本过门禁，反对比例区间下界超过 50%，本批样本反对占优。"
            elif oppose:
                summary += "当前只有反对意见，尚无支持证据。"
            else:
                summary += "当前支持证据不足。"
            gaps = list(finding.gaps)
            if mismatch or sister_scope:
                gaps.insert(0, decision.power_note)
            elif decision.gate_status != "pass":
                gaps.insert(0, f"去重后有明确支持/反对立场的样本为 {decision.n_polarized} 条，未达到 30 条门禁；保留原文供探索，不形成支持或反对结论。")
            if oppose and not support:
                gaps.insert(0, "当前仅发现反对证据，没有支持证据；不能支持该卖点，也未形成双向证据对照。")
            gaps.append("单商品非随机样本仅用于提出验证线索。站点和评论语言无法确认评论者所在地或国籍。")
            gaps.append(decision.limitation)
            results.append(HypothesisResult(hypothesis_id=finding.hypothesis_id, status=status, decision=decision, counts=counts, evidence=evidence, ai_summary=summary, gaps=gaps, **ValidationGenerator().from_validated_output(finding)))
        return results
