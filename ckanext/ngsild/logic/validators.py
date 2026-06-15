import ckan.plugins.toolkit as tk


def ngsild_required(value):
    if not value or value is tk.missing:
        raise tk.Invalid(tk._("Required"))
    return value


def get_validators():
    return {
        "ngsild_required": ngsild_required,
    }
