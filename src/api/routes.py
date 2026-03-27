from dataclasses import asdict

from klein import Klein
from twisted.internet import defer

from src.api.errors import handle_errors
from src.api.params import parse_template_vars, parse_version
from src.api.responses import json_response
from src.usecases.config_service import create_config, fetch_config, fetch_history

app = Klein()


@app.route("/config/<service>", methods=["POST"])
@handle_errors
@defer.inlineCallbacks
def post_config(request, service):
    raw_body = request.content.read()
    result = yield create_config(service, raw_body)
    defer.returnValue(json_response(request, asdict(result), 201))


@app.route("/config/<service>", methods=["GET"])
@handle_errors
@defer.inlineCallbacks
def get_config(request, service):
    version = parse_version(request)
    template_vars = parse_template_vars(request)
    entry = yield fetch_config(service, version, template_vars)
    defer.returnValue(json_response(request, entry.payload))


@app.route("/config/<service>/history", methods=["GET"])
@handle_errors
@defer.inlineCallbacks
def get_history(request, service):
    items = yield fetch_history(service)
    defer.returnValue(json_response(request, [
        {"version": item.version, "created_at": item.created_at.isoformat()}
        for item in items
    ]))
