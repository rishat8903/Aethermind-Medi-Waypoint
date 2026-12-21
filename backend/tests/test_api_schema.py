"""The OpenAPI schema behind /api/docs/ must cover every API URL and stay warning-free."""
import re

import pytest
import yaml
from django.core.management import call_command
from django.urls import URLPattern, URLResolver, get_resolver

# URLs that are the docs themselves, not API endpoints.
DOC_URLS = {"/api/schema", "/api/docs", "/api/redoc", "/api/v1/schema/", "/api/v1/schema/swagger-ui/"}

# Operations that have no success response by design.
NO_SUCCESS_RESPONSE = {
    ("/api/v1/reputation/reviews/{public_id}", "delete"),  # always 403: patient reviews cannot be deleted
}

HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def _normalise(path):
    """Compare paths with every parameter replaced by {} and the optional-slash regex removed."""
    path = re.sub(r"<(?:\w+:)?\w+>", "{}", path)
    path = re.sub(r"\{\w+\}", "{}", path)
    return path.replace("^", "").replace("/?$", "").replace("$", "")


def _api_url_patterns():
    found = []

    def walk(patterns, prefix):
        for p in patterns:
            if isinstance(p, URLResolver):
                walk(p.url_patterns, prefix + str(p.pattern))
            elif isinstance(p, URLPattern):
                found.append("/" + prefix + str(p.pattern))

    walk(get_resolver().url_patterns, "")
    return sorted({_normalise(u) for u in found if u.startswith("/api/")} - {_normalise(u) for u in DOC_URLS})


@pytest.fixture(scope="module")
def generated(tmp_path_factory):
    out = tmp_path_factory.mktemp("schema") / "schema.yml"
    # --fail-on-warn raises on any spectacular warning or error; --validate checks it against the OpenAPI spec.
    call_command("spectacular", "--file", str(out), "--validate", "--fail-on-warn")
    return yaml.safe_load(out.read_text())


def test_schema_generates_without_warnings_or_errors(generated):
    assert generated["info"]["title"] == "Medi Waypoint API"


def test_every_api_url_is_in_the_schema(generated):
    documented = {_normalise(p) for p in generated["paths"]}
    missing = [u for u in _api_url_patterns() if u not in documented]
    assert not missing, f"API URLs missing from the OpenAPI schema: {missing}"


def test_every_operation_documents_a_success_response(generated):
    bad = []
    for path, item in generated["paths"].items():
        for method, op in item.items():
            if method not in HTTP_METHODS or (path, method) in NO_SUCCESS_RESPONSE:
                continue
            ok = False
            for code, resp in op.get("responses", {}).items():
                if not str(code).startswith("2"):
                    continue
                # 204 No Content has no body by definition; any other 2xx needs a schema.
                if str(code) == "204" or any("schema" in media for media in resp.get("content", {}).values()):
                    ok = True
            if not ok:
                bad.append(f"{method.upper()} {path}")
    assert not bad, f"Operations without a documented 2xx response schema: {bad}"


def test_login_is_in_the_authentication_tag(generated):
    login = generated["paths"]["/api/v1/auth/login"]["post"]
    assert login["tags"] == ["Authentication"]
    assert generated["tags"][0]["name"] == "Authentication"
