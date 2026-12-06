"""Browser import tests use synthetic comments and model output, never accounts."""
from copy import deepcopy
from fastapi.testclient import TestClient
from pydantic import SecretStr
import pytest
from backend.app.main import create_app
from .conftest import SyntheticModel, TEXTS, ASIN


class ForbiddenProvider:
    async def fetch(self, *args):
        raise AssertionError('Import must not trigger paid data collection')


def payload(request_data):
    return {**request_data, 'product_title': 'SYNTHETIC imported product', 'reviews': [
        {'asin': ASIN, 'review_id': f'RSYNTHETIC{i}', 'text': body,
         'source_url': f'https://www.amazon.com/portal/customer-reviews/srp/-/RSYNTHETIC{i}'}
        for i, body in enumerate(TEXTS[:2])
    ]}


def test_import_runs_model_without_provider_and_discloses_provenance(settings, request_data):
    settings.brightdata_api_key = None
    settings.allow_data_collection = False
    settings.live_access_token = SecretStr('SYNTHETIC-ACCESS')
    with TestClient(create_app(settings, ForbiddenProvider(), SyntheticModel())) as client:
        body = payload(request_data)
        assert client.post('/api/analysis/import', json=body).status_code == 401
        response = client.post('/api/analysis/import', json=body, headers={'authorization': 'Bearer SYNTHETIC-ACCESS'})
        assert response.status_code == 202
        task = client.get('/api/analysis/' + response.json()['id'], headers={'authorization': 'Bearer SYNTHETIC-ACCESS'}).json()
        assert task['status'] == 'complete'
        result = task['result']
        assert result['collection']['usable'] == 2
        assert '非 Bright Data' in result['source']
        assert result['product']['source'] == 'amazon_browser_import'
        assert all(r['source'] == 'amazon_browser_import' and r['source_url'] for r in result['raw_reviews'])
        assert result['raw_reviews'][0]['text'] == TEXTS[0]
        assert result['collection']['warnings']
        assert all(r['status'] == 'INSUFFICIENT' for r in result['results'])
        assert result['results'][0]['counts']['SUPPORT'] == 1
        assert 'reviews' not in task['request']


@pytest.mark.parametrize('change', ['wrong_asin', 'wrong_site', 'login_url', 'url_token', 'blank_text', 'over_limit'])
def test_invalid_import_rejected_before_model(settings, request_data, change):
    data = deepcopy(payload(request_data))
    if change == 'wrong_asin': data['reviews'][0]['asin'] = 'B000000000'
    if change == 'wrong_site': data['reviews'][0]['source_url'] = 'https://www.amazon.de/gp/customer-reviews/RSYNTHETIC0'
    if change == 'login_url': data['reviews'][0]['source_url'] = 'https://www.amazon.com/ap/signin'
    if change == 'url_token': data['reviews'][0]['source_url'] += '?secret=DO_NOT_SEND'
    if change == 'blank_text': data['reviews'][0]['text'] = '   '
    if change == 'over_limit': data['max_reviews'] = 1
    with TestClient(create_app(settings, ForbiddenProvider(), SyntheticModel())) as client:
        assert client.post('/api/analysis/import', json=data).status_code == 422


@pytest.mark.parametrize('count', [1, 2])
def test_import_supports_one_or_two_questions(settings, request_data, count):
    body = payload(request_data)
    body['hypotheses'] = body['hypotheses'][:count]
    with TestClient(create_app(settings, ForbiddenProvider(), SyntheticModel())) as client:
        response = client.post('/api/analysis/import', json=body)
        assert response.status_code == 202
        task = client.get('/api/analysis/' + response.json()['id']).json()
        assert task['status'] == 'complete'
        assert len(task['result']['results']) == count
