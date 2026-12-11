"""Exercise the reusable Django integrations with synthetic data."""

from urllib.parse import parse_qs, urlsplit

import pytest
from django.db import connection, models
from django.http import HttpResponse, HttpResponseRedirect
from django.template import Context, Engine
from django.test import RequestFactory
from django.views import View

from django_unpoly.middleware import UpMiddleware
from django_unpoly.pagination import ForcePksPaginator, sibling_pks
from django_unpoly.up import UpFormMixin


class TargetView(View):
    def get(self, request):
        return HttpResponseRedirect("/rows/?keep=1#rows")

    def get_success_url(self):
        return "/fallback/"

    def get_context_data(self, **kwargs):
        return kwargs


class FormView(UpFormMixin, TargetView):
    up_sibling_insert_after = "*[up-id='Example_1']"
    up_sibling_insert_source = lambda self: '*[up-id="Example_6"]'
    up_expire_cache = lambda self: "/rows/*"


def test_header_options_preserve_default_redirect():
    request = RequestFactory().get("/")
    response = FormView.as_view()(request)
    assert response["X-Up-Insert-Sibling-After"] == "*[up-id='Example_1']"
    assert response["X-Up-Insert-Sibling-Source"] == '*[up-id="Example_6"]'
    assert response["X-Up-Expire-Cache"] == "/rows/*"
    assert response.url == "/rows/?keep=1#rows"


@pytest.mark.parametrize("accept_layer", [None, '"saved"'])
def test_legacy_fail_mode_does_not_send_or_override_accept_layer(accept_layer):
    request = RequestFactory().get("/", HTTP_X_UP_FAIL_MODE="drawer")
    response = FormView.as_view(
        up_fail_mode='"drawer"', up_accept_layer=accept_layer
    )(request)

    assert "X-Up-Fail-Mode" not in response
    assert response.get("X-Up-Accept-Layer") == accept_layer


def test_partial_or_empty_selectors_do_not_add_headers():
    request = RequestFactory().get("/")
    response = FormView.as_view(up_sibling_insert_source=lambda: None)(request)
    assert "X-Up-Insert-Sibling-After" not in response
    assert "X-Up-Insert-Sibling-Source" not in response


def test_sibling_redirect_carries_opt_in_pks():
    request = RequestFactory().get("/")
    response = FormView.as_view(up_force_sibling_pks=True)(request)
    location = urlsplit(response.url)
    assert location.path == "/rows/"
    assert location.fragment == "rows"
    assert parse_qs(location.query) == {"keep": ["1"], "force_pks": ["1,6"]}
    assert sibling_pks("[up-id='Example_1']", '[up-id = "Other_1"]', "#other") == [1]


@pytest.mark.parametrize(
    ("redirect", "expected"),
    [
        ("/rows/a%2fb/?q=%2F#test", "/rows/a%252Fb/?q=%2F#test"),
        ("/rows/?q=%2F", "/rows/?q=%2F"),
        ("https://example.test/rows/a%2Fb", "/fallback/"),
    ],
)
def test_preserve_encoded_slash_only_in_local_path(redirect, expected):
    view = FormView(up_preserve_encoded_slashes=True)
    view.setup(RequestFactory().get("/", {"redirect": redirect}))
    assert view.get_success_url() == expected


def test_legacy_redirect_unchanged_when_opt_in_is_disabled():
    view = FormView()
    view.setup(RequestFactory().get("/", {"redirect": "/rows/a%2Fb/"}))
    assert view.get_success_url() == "/rows/a%2Fb/"


class Entry(models.Model):
    visible = models.BooleanField()

    class Meta:
        app_label = "django_unpoly"
        ordering = ["pk"]


@pytest.fixture
def rows():
    with connection.schema_editor() as editor:
        editor.create_model(Entry)
    try:
        Entry.objects.bulk_create([Entry(pk=i, visible=i != 4) for i in range(1, 7)])
        yield Entry.objects.filter(visible=True)
    finally:
        with connection.schema_editor() as editor:
            editor.delete_model(Entry)


def test_sibling_redirect_to_paginated_view(rows):
    factory = RequestFactory()
    form_view = UpMiddleware(FormView.as_view(up_force_sibling_pks=True))
    redirect = form_view(factory.get("/edit/", HTTP_X_UP_VERSION="3"))

    def list_view(request):
        page = ForcePksPaginator(rows, 2, request=request).page(1)
        return HttpResponse(",".join(str(row.pk) for row in page.object_list))

    response = UpMiddleware(list_view)(factory.get(redirect.url))
    assert response.content == b"1,2,6"
    assert response["X-Up-Insert-Sibling-After"] == "*[up-id='Example_1']"
    assert response["X-Up-Insert-Sibling-Source"] == '*[up-id="Example_6"]'


def test_paginator_preserves_scope_order_and_original_page_metadata(rows):
    request = RequestFactory().get(
        "/", {"force_pks": "6,4,6,3,bad,9223372036854775808"}
    )
    page = ForcePksPaginator(rows, 2, request=request).page(1)
    assert [row.pk for row in page.object_list] == [1, 2, 3, 6]
    assert page.paginator.count == 5
    assert page.start_index() == 1
    assert page.end_index() == 2


def test_paginator_without_usable_ids_keeps_standard_page(rows):
    for ids in ("", "no,９,-3", "9" * 4097):
        request = RequestFactory().get("/", {"force_pks": ids})
        page = ForcePksPaginator(rows, 2, request=request).get_page("bad")
        assert [row.pk for row in page.object_list] == [1, 2]


def test_generic_template_options_and_defaults():
    engine = Engine(
        app_dirs=True,
        loaders=None,
        libraries={"i18n": "django.templatetags.i18n"},
    )
    from django.template.loaders.locmem import Loader
    from django.template.loaders.app_directories import Loader as AppLoader

    engine.template_loaders = [
        Loader(
            engine,
            {
                "layout.html": (
                    "{% block card_title %}Default title{% endblock %}"
                    "{% block card_nav %}{% endblock %}"
                    "{% block card_body %}{% endblock %}"
                    "{% block card_footer %}{% endblock %}"
                )
            },
        ),
        AppLoader(engine),
    ]
    template = engine.get_template("up/form.up.html")
    default = template.render(Context({}))
    assert "Default title" in default
    assert "Send" in default
    assert "up-scroll" not in default

    view = FormView(
        title=lambda: "Edit & review",
        subtitle="Options",
        hint="Check input",
        submit_text="Save now",
        scroll="auto",
        form_disable=True,
        form_fail_target=".errors",
        form_fallback="#main",
        cancel_url="/rows/",
    )
    html = template.render(Context(view.get_context_data()))
    for marker in (
        "Edit &amp; review",
        "Options",
        "Check input",
        "Save now",
        'up-scroll="auto"',
        "up-disable",
        'up-fail-target=".errors"',
        'up-fallback="#main"',
        'href="/rows/"',
    ):
        assert marker in html
