import ckan.plugins.toolkit as tk
import ckanext.ngsild.logic.schema as schema


@tk.side_effect_free
def ngsild_get_sum(context, data_dict):
    tk.check_access(
        "ngsild_get_sum", context, data_dict)
    data, errors = tk.navl_validate(
        data_dict, schema.ngsild_get_sum(), context)

    if errors:
        raise tk.ValidationError(errors)

    return {
        "left": data["left"],
        "right": data["right"],
        "sum": data["left"] + data["right"]
    }


def get_actions():
    return {
        'ngsild_get_sum': ngsild_get_sum,
    }
