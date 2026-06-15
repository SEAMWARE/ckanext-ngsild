from flask import Blueprint


ngsild = Blueprint(
    "ngsild", __name__)


def page():
    return "Hello, ngsild!"


ngsild.add_url_rule(
    "/ngsild/page", view_func=page)


def get_blueprints():
    return [ngsild]
