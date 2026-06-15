import ckan.plugins as plugins
import ckan.plugins.toolkit as toolkit

from . import helpers
from .query import execute_query


class NgsildPlugin(plugins.SingletonPlugin):
    plugins.implements(plugins.IConfigurer)
    plugins.implements(plugins.IResourceView)
    plugins.implements(plugins.ITemplateHelpers)

    # plugins.implements(plugins.IAuthFunctions)
    # plugins.implements(plugins.IActions)
    # plugins.implements(plugins.IBlueprint)
    # plugins.implements(plugins.IClick)
    # plugins.implements(plugins.IValidators)

    # IConfigurer

    def update_config(self, config_):
        toolkit.add_template_directory(config_, "templates")
        toolkit.add_public_directory(config_, "public")
        toolkit.add_resource("assets", "ngsild")

    # IResourceView

    def info(self):
        return {
            "name": "ngsild",
            "title": toolkit._("NGSI-LD"),
            "icon": "code",
            "iframed": False,
            "always_available": False,
            "default_title": toolkit._("NGSI-LD"),
        }

    def can_view(self, data_dict):
        resource = data_dict.get("resource", {})
        format_ = (resource.get("format") or "").strip().lower()
        mimetype = (resource.get("mimetype") or "").strip().lower()
        has_url = bool(resource.get("download_url") or resource.get("url"))

        if not has_url:
            return False

        return format_ in helpers.NGSILD_FORMATS or mimetype in helpers.NGSILD_MIMETYPES

    def setup_template_variables(self, context, data_dict):
        resource = data_dict.get("resource", {})
        return {"ngsild_query": execute_query(resource)}

    def view_template(self, context, data_dict):
        return "views/ngsild_view.html"

    def form_template(self, context, data_dict):
        return "views/ngsild_form.html"

    # ITemplateHelpers

    def get_helpers(self):
        return helpers.get_helpers()

    # IAuthFunctions

    # def get_auth_functions(self):
    #     return auth.get_auth_functions()

    # IActions

    # def get_actions(self):
    #     return action.get_actions()

    # IBlueprint

    # def get_blueprint(self):
    #     return views.get_blueprints()

    # IClick

    # def get_commands(self):
    #     return cli.get_commands()

    # IValidators

    # def get_validators(self):
    #     return validators.get_validators()
