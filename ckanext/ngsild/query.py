from __future__ import annotations

import importlib
import json
import logging
from typing import Any

import requests


log = logging.getLogger(__name__)

NGSI_LD_CONTEXT_REL = "http://www.w3.org/ns/json-ld#context"
DEFAULT_TIMEOUT = 10

QUERY_PARAM_ALIASES = {
    "type": ("entity_type", "ngsild_entity_type", "ngsi_ld_entity_type", "ngsild_type", "ngsi_ld_type"),
    "id": ("entity_id", "ngsild_entity_id", "ngsi_ld_entity_id"),
    "idPattern": ("id_pattern", "idpattern", "ngsild_id_pattern", "ngsi_ld_id_pattern"),
    "attrs": ("attrs", "ngsild_attrs", "ngsi_ld_attrs"),
    "q": ("q", "ngsild_q", "ngsi_ld_q"),
    "csf": ("csf", "ngsild_csf", "ngsi_ld_csf"),
    "geometry": ("geometry", "ngsild_geometry", "ngsi_ld_geometry"),
    "georel": ("georel", "ngsild_georel", "ngsi_ld_georel"),
    "coordinates": ("coordinates", "ngsild_coordinates", "ngsi_ld_coordinates"),
    "geoproperty": ("geoproperty", "geo_property", "ngsild_geoproperty", "ngsi_ld_geoproperty"),
    "lang": ("lang", "ngsild_lang", "ngsi_ld_lang"),
    "scopeQ": ("scope_q", "scopeq", "ngsild_scope_q", "ngsi_ld_scope_q"),
    "options": ("options", "ngsild_options", "ngsi_ld_options"),
    "limit": ("limit", "ngsild_limit", "ngsi_ld_limit"),
    "offset": ("offset", "ngsild_offset", "ngsi_ld_offset"),
}

HEADER_ALIASES = {
    "context": ("jsonld_context", "ngsild_context", "ngsi_ld_context"),
    "tenant": ("tenant", "ngsild_tenant", "ngsi_ld_tenant"),
}

TIMEOUT_ALIASES = ("ngsild_timeout", "ngsi_ld_timeout")

TMF_PREFIXES = ("tmf_", "tmf_char_")


def _expand_tmf_aliases(*aliases: str) -> tuple[str, ...]:
    expanded = list(aliases)
    for alias in aliases:
        for prefix in TMF_PREFIXES:
            expanded.append(f"{prefix}{alias}")
    return tuple(expanded)


QUERY_PARAM_ALIASES = {
    name: _expand_tmf_aliases(*aliases) for name, aliases in QUERY_PARAM_ALIASES.items()
}
HEADER_ALIASES = {
    name: _expand_tmf_aliases(*aliases) for name, aliases in HEADER_ALIASES.items()
}
TIMEOUT_ALIASES = _expand_tmf_aliases(*TIMEOUT_ALIASES)


def _extras_to_dict(extras: Any) -> dict[str, Any]:
    if isinstance(extras, dict):
        return extras

    if hasattr(extras, "items"):
        return dict(extras.items())

    if not extras:
        return {}

    result = {}
    for item in extras:
        if isinstance(item, dict):
            key = item.get("key")
            value = item.get("value")
        else:
            key = getattr(item, "key", None)
            value = getattr(item, "value", None)

        if key:
            result[key] = value

    return result


def _resource_metadata(resource: dict[str, Any]) -> dict[str, Any]:
    metadata = {}
    metadata.update(_extras_to_dict(resource.get("extras")))

    raw_extra_dict = resource.get("__extras")
    if isinstance(raw_extra_dict, dict):
        metadata.update(raw_extra_dict)

    metadata.update(resource)
    return metadata


def _first_value(metadata: dict[str, Any], aliases: tuple[str, ...]) -> Any:
    for alias in aliases:
        value = metadata.get(alias)
        if value is None:
            continue
        if isinstance(value, str) and not value.strip():
            continue
        return value
    return None


def _positive_int(value: Any, default: int) -> int:
    if value in (None, ""):
        return default

    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default

    return parsed if parsed > 0 else default


def _get_oidc_authorization_header() -> str | None:
    try:
        oidc4vc = importlib.import_module("ckanext.oidc4vc")
    except ImportError:
        return None

    get_current_token_info = getattr(oidc4vc, "get_current_token_info", None)
    if not callable(get_current_token_info):
        return None

    try:
        token_info = get_current_token_info()
    except Exception:
        log.exception("Failed to obtain current OIDC4VC access token for NGSI-LD query")
        return None

    if token_info is None:
        return None

    access_token = getattr(token_info, "access_token", None)
    if not access_token and isinstance(token_info, dict):
        access_token = token_info.get("access_token")

    if not access_token:
        return None

    token_type = getattr(token_info, "token_type", None)
    if token_type is None and isinstance(token_info, dict):
        token_type = token_info.get("token_type")

    return f"{token_type or 'Bearer'} {access_token}"


def build_query(resource: dict[str, Any]) -> dict[str, Any]:
    metadata = _resource_metadata(resource)
    endpoint = metadata.get("download_url") or metadata.get("url")

    params = {}
    for param, aliases in QUERY_PARAM_ALIASES.items():
        value = _first_value(metadata, aliases)
        if value is not None:
            params[param] = value

    headers = {"Accept": "application/ld+json, application/json"}

    context_url = _first_value(metadata, HEADER_ALIASES["context"])
    if context_url:
        headers["Link"] = f'<{context_url}>; rel="{NGSI_LD_CONTEXT_REL}"; type="application/ld+json"'

    tenant = _first_value(metadata, HEADER_ALIASES["tenant"])
    if tenant:
        headers["NGSILD-Tenant"] = str(tenant)

    authorization = _get_oidc_authorization_header()
    if authorization:
        headers["Authorization"] = authorization

    timeout = _positive_int(_first_value(metadata, TIMEOUT_ALIASES), DEFAULT_TIMEOUT)

    query_url = endpoint
    if endpoint:
        prepared = requests.Request("GET", endpoint, params=params).prepare()
        query_url = prepared.url

    return {
        "endpoint": endpoint,
        "params": params,
        "headers": headers,
        "timeout": timeout,
        "query_url": query_url,
    }


def _format_json(payload: Any) -> str:
    return json.dumps(payload, indent=2, ensure_ascii=False)


def execute_query(resource: dict[str, Any]) -> dict[str, Any]:
    query = build_query(resource)

    if not query["endpoint"]:
        query.update(
            {
                "ok": False,
                "status_code": None,
                "error": "This resource does not define a broker URL in download_url.",
                "response_json": None,
                "response_pretty": "",
                "response_content_type": None,
            }
        )
        return query

    try:
        response = requests.get(
            query["endpoint"],
            params=query["params"],
            headers=query["headers"],
            timeout=query["timeout"],
        )
    except requests.RequestException as exc:
        query.update(
            {
                "ok": False,
                "status_code": None,
                "error": str(exc),
                "response_json": None,
                "response_pretty": "",
                "response_content_type": None,
            }
        )
        return query

    payload = None
    pretty = response.text or ""

    try:
        payload = response.json()
        pretty = _format_json(payload)
    except ValueError:
        payload = None

    ok = 200 <= response.status_code < 400
    error = None
    if not ok:
        error = f"Broker request failed with status {response.status_code}."

    query.update(
        {
            "ok": ok,
            "status_code": response.status_code,
            "error": error,
            "response_json": payload,
            "response_pretty": pretty,
            "response_content_type": response.headers.get("Content-Type"),
        }
    )
    return query
