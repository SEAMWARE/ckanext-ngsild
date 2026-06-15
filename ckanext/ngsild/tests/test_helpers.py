"""Tests for helpers.py."""

import ckanext.ngsild.helpers as helpers


def test_supported_resource_keys_include_ngsild_query_fields():
    keys = helpers.ngsild_supported_resource_keys()

    assert "download_url" in keys
    assert "entity_type" in keys
    assert "jsonld_context" in keys
