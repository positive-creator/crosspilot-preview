from pathlib import Path
from typing import Literal
from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from .errors import PipelineError


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="backend/.env", extra="ignore", populate_by_name=True)
    brightdata_api_key: SecretStr | None = Field(default=None, validation_alias=AliasChoices("BRIGHTDATA_API_KEY", "BRIGHTDATA_API_TOKEN"))
    allow_data_collection: bool = False
    allow_model_calls: bool = False
    live_access_token: SecretStr | None = None
    demo_model_daily_limit: int = Field(default=3, ge=0, le=100)
    demo_collection_daily_limit: int = Field(default=3, ge=0, le=20)
    zhihu_access_secret: SecretStr | None = None
    allow_zhihu_search: bool = False
    zhihu_daily_search_limit: int = Field(default=3, ge=0, le=100)
    browser_analysis_snapshot: SecretStr | None = None
    preview_snapshot_enabled: bool = False
    model_api_key: SecretStr | None = Field(default=None, validation_alias=AliasChoices("MODEL_API_KEY", "LLM_API_KEY", "DASHSCOPE_API_KEY"))
    model_base_url: str = Field(default="https://api.openai.com/v1", validation_alias=AliasChoices("MODEL_BASE_URL", "LLM_API_BASE", "LLM_API_URL"))
    model_name: str = Field(default="", validation_alias=AliasChoices("MODEL_NAME", "LLM_MODEL"))
    model_max_tokens: int = Field(default=12000, ge=512, le=16000)
    model_token_limit_field: Literal["max_tokens", "max_completion_tokens"] = "max_tokens"
    model_enable_thinking: bool | None = None
    model_temperature: float | None = Field(default=None, ge=0, le=2)
    database_path: Path = Path("backend/data/crosspilot.sqlite")
    max_reviews: int = Field(default=2, ge=1, le=50)
    search_limit: int = Field(default=2, ge=1, le=50)
    cache_ttl_seconds: int = Field(default=86400, ge=0, le=2592000)
    monthly_credit_budget: int = Field(default=5, ge=0, le=50)
    provider_poll_seconds: float = 3
    provider_timeout_seconds: float = 240
    # Review jobs that only resolve to a sign-in wall can take ~9 minutes upstream
    # while still returning zero records. Waiting the full timeout makes the user
    # stare at 'waiting for reviews' and then fail, so review attempts get their own
    # shorter deadline and the sister-storefront fallback starts sooner. Product
    # collection keeps the longer timeout.
    review_timeout_seconds: float = Field(default=150, gt=0, le=240)
    model_timeout_seconds: float = 90
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    def require_provider(self):
        if not self.brightdata_api_key or not self.brightdata_api_key.get_secret_value().strip():
            raise PipelineError("PROVIDER_NOT_CONFIGURED", "Amazon 数据源未配置：请在后端环境设置 Bright Data API Key。", 503)
        if not self.allow_data_collection:
            raise PipelineError("COLLECTION_NOT_AUTHORIZED", "数据采集未授权：确认账户额度、成本及使用权限后，由服务端启用采集。", 403)

    def require_model(self):
        if not self.model_name or not self.model_api_key or not self.model_api_key.get_secret_value().strip():
            raise PipelineError("MODEL_NOT_CONFIGURED", "模型未配置：请在后端设置模型地址、名称与 API Key。", 503)
        if not self.allow_model_calls:
            raise PipelineError("MODEL_NOT_AUTHORIZED", "模型调用未授权：确认模型费用后，由服务端启用调用。", 403)

    def preflight(self):
        # Check both BEFORE any potentially billed data collection.
        self.require_provider()
        self.require_model()
