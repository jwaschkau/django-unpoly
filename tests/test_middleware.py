"""Regression tests for the Unpoly redirect and request protocol."""
from urllib.parse import parse_qs, urlsplit

import pytest
from django.conf import settings
from django.http import HttpResponse, HttpResponseNotModified, HttpResponseRedirect
from django.test import RequestFactory

from django_unpoly.middleware import UpMiddleware


@pytest.fixture
def factory():
    if not settings.configured:
        settings.configure(DEFAULT_CHARSET="utf-8", SECRET_KEY="django-unpoly-test")
    return RequestFactory()


@pytest.mark.parametrize("query", ["", "?keep=a%2Bb"])
@pytest.mark.parametrize("fragment", ["", "#details?tab=2"])
def test_redirect_keeps_fragment_after_protocol_parameters(factory, query, fragment):
    """Transport the response header without losing ordinary query data."""
    original = "/items/" + query + fragment

    def redirect(request):
        response = HttpResponseRedirect(original)
        response["X-Up-Target"] = "#result + .item"
        response["X-Up-Insert-Sibling-After"] = "#existing-row"
        response["X-Up-Insert-Sibling-Source"] = "#new-row"
        return response

    response = UpMiddleware(redirect)(factory.get("/start/"))
    location = urlsplit(response.url)

    assert response["X-Up-Location"] == original
    assert location.path == "/items/"
    assert location.fragment == fragment[1:]
    expected = {
        "X-Up-Target": ["#result + .item"],
        "X-Up-Location": [original],
        "X-Up-Insert-Sibling-After": ["#existing-row"],
        "X-Up-Insert-Sibling-Source": ["#new-row"],
    }
    if query:
        expected["keep"] = ["a+b"]
    assert parse_qs(location.query) == expected

    def finish(request):
        assert set(request.GET) == ({"keep"} if query else set())
        assert request.is_unpoly
        if query:
            assert request.GET["keep"] == "a+b"
        return HttpResponse()

    final = UpMiddleware(finish)(factory.get(response.url, HTTP_X_UP_VERSION="3"))
    assert final["X-Up-Target"] == "#result + .item"
    assert final["X-Up-Insert-Sibling-After"] == "#existing-row"
    assert final["X-Up-Insert-Sibling-Source"] == "#new-row"


def test_not_modified_needs_no_location(factory):
    """A 304 is not a redirect and need not expose .url."""
    response = UpMiddleware(lambda request: HttpResponseNotModified())(factory.get("/"))
    assert response.status_code == 304
    assert not response.has_header("Location")
