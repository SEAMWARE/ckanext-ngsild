import pytest

from ckan.plugins import plugin_loaded

import ckanext.ngsild.plugin as plugin


@pytest.mark.ckan_config("ckan.plugins", "ngsild")
@pytest.mark.usefixtures("with_plugins")
def test_plugin():
    assert plugin_loaded("ngsild")


def test_plugin_info_exposes_ngsild_resource_view():
    info = plugin.NgsildPlugin().info()

    assert info["name"] == "ngsild"
    assert info["default_title"] == "NGSI-LD"


def test_plugin_can_view_requires_ngsild_format_and_broker_url():
    plugin_instance = plugin.NgsildPlugin()

    assert plugin_instance.can_view(
        {"resource": {"format": "NGSI-LD", "download_url": "https://broker.example.com/ngsi-ld/v1/entities"}}
    )
    assert not plugin_instance.can_view({"resource": {"format": "CSV", "download_url": "https://example.com/data.csv"}})
    assert not plugin_instance.can_view({"resource": {"format": "NGSI-LD"}})
