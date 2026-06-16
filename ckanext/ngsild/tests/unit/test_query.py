import requests
from types import SimpleNamespace

from ckanext.ngsild import query


class DummyResponse:
    def __init__(self, status_code=200, payload=None, text="", headers=None):
        self.status_code = status_code
        self._payload = payload
        self.text = text
        self.headers = headers or {"Content-Type": "application/json"}

    def json(self):
        if self._payload is None:
            raise ValueError("not json")
        return self._payload


def test_build_query_reads_resource_extras_and_builds_headers():
    resource = {
        "download_url": "https://broker.example.com/ngsi-ld/v1/entities",
        "extras": [
            {"key": "entity_type", "value": "AirQualityObserved"},
            {"key": "attrs", "value": "name,temperature"},
            {"key": "jsonld_context", "value": "https://context.example.com/ngsi.jsonld"},
            {"key": "tenant", "value": "tenant-a"},
            {"key": "limit", "value": "50"},
        ],
    }

    built = query.build_query(resource)

    assert built["params"] == {"type": "AirQualityObserved", "attrs": "name,temperature", "limit": "50"}
    assert built["headers"]["NGSILD-Tenant"] == "tenant-a"
    assert "https://context.example.com/ngsi.jsonld" in built["headers"]["Link"]
    assert built["query_url"] == (
        "https://broker.example.com/ngsi-ld/v1/entities?type=AirQualityObserved&attrs=name%2Ctemperature&limit=50"
    )


def test_build_query_includes_oidc_access_token_when_available(monkeypatch):
    class FakeOidc4vcModule:
        @staticmethod
        def get_current_token_info():
            return SimpleNamespace(access_token="token-123", token_type="Bearer")

    monkeypatch.setattr(query.importlib, "import_module", lambda name: FakeOidc4vcModule())

    built = query.build_query({"download_url": "https://broker.example.com/ngsi-ld/v1/entities"})

    assert built["headers"]["Authorization"] == "Bearer token-123"


def test_build_query_skips_oidc_token_when_plugin_not_available(monkeypatch):
    def fake_import_module(name):
        raise ImportError(name)

    monkeypatch.setattr(query.importlib, "import_module", fake_import_module)

    built = query.build_query({"download_url": "https://broker.example.com/ngsi-ld/v1/entities"})

    assert "Authorization" not in built["headers"]


def test_build_query_prefers_top_level_resource_fields():
    resource = {
        "download_url": "https://broker.example.com/ngsi-ld/v1/entities",
        "entity_type": "Vehicle",
        "extras": [{"key": "entity_type", "value": "AirQualityObserved"}],
    }

    built = query.build_query(resource)

    assert built["params"]["type"] == "Vehicle"


def test_build_query_supports_tmforum_prefixed_resource_extras():
    resource = {
        "download_url": "https://broker.example.com/ngsi-ld/v1/entities",
        "extras": [
            {"key": "tmf_char_entity_type", "value": "AirQualityObserved"},
            {"key": "tmf_char_attrs", "value": "name,temperature"},
            {"key": "tmf_char_jsonld_context", "value": "https://context.example.com/ngsi.jsonld"},
            {"key": "tmf_tenant", "value": "tenant-a"},
        ],
    }

    built = query.build_query(resource)

    assert built["params"] == {"type": "AirQualityObserved", "attrs": "name,temperature"}
    assert built["headers"]["NGSILD-Tenant"] == "tenant-a"
    assert "https://context.example.com/ngsi.jsonld" in built["headers"]["Link"]


def test_execute_query_returns_pretty_json(monkeypatch):
    captured = {}

    def fake_get(url, params=None, headers=None, timeout=None):
        captured["url"] = url
        captured["params"] = params
        captured["headers"] = headers
        captured["timeout"] = timeout
        return DummyResponse(payload={"id": "urn:ngsi-ld:AirQualityObserved:1", "type": "AirQualityObserved"})

    monkeypatch.setattr(query.requests, "get", fake_get)
    monkeypatch.setattr(query, "_get_oidc_authorization_header", lambda: "Bearer token-123")

    result = query.execute_query(
        {
            "download_url": "https://broker.example.com/ngsi-ld/v1/entities",
            "entity_type": "AirQualityObserved",
        }
    )

    assert result["ok"] is True
    assert result["status_code"] == 200
    assert '"type": "AirQualityObserved"' in result["response_pretty"]
    assert captured["url"] == "https://broker.example.com/ngsi-ld/v1/entities"
    assert captured["params"] == {"type": "AirQualityObserved"}
    assert captured["headers"]["Authorization"] == "Bearer token-123"
    assert captured["timeout"] == query.DEFAULT_TIMEOUT


def test_execute_query_returns_error_on_http_failure(monkeypatch):
    monkeypatch.setattr(
        query.requests,
        "get",
        lambda *args, **kwargs: DummyResponse(status_code=404, payload={"title": "Not Found"}),
    )

    result = query.execute_query({"download_url": "https://broker.example.com/ngsi-ld/v1/entities"})

    assert result["ok"] is False
    assert result["status_code"] == 404
    assert result["error"] == "Broker request failed with status 404."
    assert '"title": "Not Found"' in result["response_pretty"]


def test_execute_query_handles_request_exception(monkeypatch):
    def fake_get(*args, **kwargs):
        raise requests.RequestException("connection failed")

    monkeypatch.setattr(query.requests, "get", fake_get)

    result = query.execute_query({"download_url": "https://broker.example.com/ngsi-ld/v1/entities"})

    assert result["ok"] is False
    assert result["status_code"] is None
    assert result["error"] == "connection failed"
