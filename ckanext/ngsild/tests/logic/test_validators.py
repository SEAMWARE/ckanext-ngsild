"""Tests for validators.py."""

import pytest

import ckan.plugins.toolkit as tk

from ckanext.ngsild.logic import validators


def test_ngsild_reauired_with_valid_value():
    assert validators.ngsild_required("value") == "value"


def test_ngsild_reauired_with_invalid_value():
    with pytest.raises(tk.Invalid):
        validators.ngsild_required(None)
