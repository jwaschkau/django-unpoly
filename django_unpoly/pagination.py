"""Opt-in inclusion of specific rows in a paginated fragment response."""

import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from django.core.paginator import Paginator
from django.db import connections, models

_UP_ID_PK = re.compile(
    r"""\[\s*up-id\s*=\s*(?P<quote>['"])[^'"]*?_(?P<pk>[0-9]{1,19})(?P=quote)\s*\]"""
)
_MAX_FORCED_PKS = 50
_MAX_QUERY_LENGTH = 4096


def sibling_pks(*selectors):
    """Extract unique integer PKs from selectors using the Model_123 convention."""
    return list(
        dict.fromkeys(
            int(match.group("pk"))
            for selector in selectors
            if selector
            for match in _UP_ID_PK.finditer(selector)
        )
    )


def with_force_pks(url, pks):
    """Replace the force_pks parameter, preserving other parameters and the fragment."""
    values = list(dict.fromkeys(pk for pk in pks if type(pk) is int and pk >= 0))
    if not values:
        return url
    parts = urlsplit(url)
    pairs = [
        (key, val)
        for key, val in parse_qsl(parts.query, keep_blank_values=True)
        if key != "force_pks"
    ]
    pairs.append(("force_pks", ",".join(str(pk) for pk in values[:_MAX_FORCED_PKS])))
    return urlunsplit(parts._replace(query=urlencode(pairs)))


def apply_force_pks(request, page, base_queryset):
    """Include requested in-scope integer-PK rows without changing page metadata.

    Pass the same unsliced, access-filtered and preferably ordered QuerySet used
    to construct the page. A client-supplied ID cannot escape that QuerySet.
    """
    raw = request.GET.get("force_pks", "")
    if not raw or len(raw) > _MAX_QUERY_LENGTH:
        return page
    field = base_queryset.model._meta.pk
    if not isinstance(field, models.IntegerField):
        return page
    _, maximum = connections[base_queryset.db].ops.integer_field_range(
        field.get_internal_type()
    )
    maximum = maximum if maximum is not None else (2**63 - 1)
    pks = []
    for value in raw.split(","):
        if 0 < len(value) <= 19 and value.isascii() and value.isdecimal():
            pk = int(value)
            if pk <= maximum and pk not in pks:
                pks.append(pk)
                if len(pks) == _MAX_FORCED_PKS:
                    break
    if pks:
        current = [obj.pk for obj in page.object_list]
        page.object_list = base_queryset.filter(pk__in=[*current, *pks])
    return page


class ForcePksPaginator(Paginator):
    """Paginator for opt-in list views that provide their HttpRequest."""

    def __init__(self, object_list, per_page, *, request, **kwargs):
        super().__init__(object_list, per_page, **kwargs)
        self.request = request

    def page(self, number):
        return apply_force_pks(self.request, super().page(number), self.object_list)
