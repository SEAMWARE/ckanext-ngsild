NGSILD_FORMATS = {
    "ngsi-ld",
    "ngsild",
    "application/ld+json",
    "application/json+ld",
    "json-ld",
    "jsonld",
}

NGSILD_MIMETYPES = {
    "application/ld+json",
    "application/json",
}


def ngsild_supported_resource_keys():
    return [
        "download_url",
        "entity_type",
        "entity_id",
        "id_pattern",
        "attrs",
        "q",
        "csf",
        "geometry",
        "georel",
        "coordinates",
        "geoproperty",
        "scope_q",
        "lang",
        "options",
        "limit",
        "offset",
        "jsonld_context",
        "tenant",
        "ngsild_timeout",
    ]


def get_helpers():
    return {"ngsild_supported_resource_keys": ngsild_supported_resource_keys}
