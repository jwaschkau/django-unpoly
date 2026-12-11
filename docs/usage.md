# Usage

To use django-unpoly in a project

```python
MIDDLEWARE = [
...
'django_unpoly.middleware.UpMiddleware',
...
]
```

## Unpoly Modal forms

The target is determined automatically if the model uses the `UpModelIdMixin` and updated
if the successful form submission returns html containing `up-id`. Form errors will update
the current open modal dialog.

### Python

```python
from django_unpoly.up import UpViewMixin
from django.views.generic import UpdateView

class MyUnpolyModelView(UpModelViewMixin, UpdateView):
    autosubmit = True
    form_class = MyFormClass
    template_name = 'django_unpoly/form.up.html'
    model = MyModel
```

The X-Up-Target-Header can be set manually to change the HTML defined target.
```python
class MyUnpolyModelView(UpModelViewMixin, UpdateView):
    def form_valid(self, form):
        if xyz:
            self.up_target = '#main'
```


### HTML

```html
<div up-id="{{object.up_id}}">
    <a up-layer="new" href="{% url 'myformurl' object.id %}">
        MyModal
    </a>
</div>
```

A redirect may be used to update the target on successful form submissions.

```html
<div up-id="{{object.up_id}}">
    <a up-layer="new" href="{% url 'myformurl' object.id %}?redirect="currentpage">
        MyModal
    </a>
</div>
```

## django-debug-toolbar

In your main layout include the following js-file.
```html
<script src="{% static 'django_unpoly/up_djdt.js' %}"></script>
```

# django-concurrency

The current version of the model has to be added to the unpoly form url. Before the form is rendered the
version will be checked for changes. The `version` field should also be added to the form to prevent
concurrent changes to the model.

```html
<a up-modal="new" href="{% url 'myurl' model.id %}?version={{ model.version }}">
    MyModal
</a>
```

```python
from django_unpoly.up import UpModelViewMixin, UpDjangoConcurrencyMixin
from django.views.generic import UpdateView

class MyUnpolyModelView(UpDjangoConcurrencyMixin, UpModelViewMixin, UpdateView):
    autosubmit = True
    form_class = MyFormClass
    template_name = 'django_unpoly/form.unpoly.html'
    model = MyModel
```

## Insert a sibling fragment (optional)

Use sibling insertion when a single action creates a new row that should appear
immediately after an existing row, without replacing the whole list. For
example, splitting an item can update the original row and place the new row
next to it while leaving the other rows in place. If replacing the list is
acceptable, a normal Unpoly fragment update is enough.

After loading Unpoly, include the extension in your layout. The template must
load Django's `static` tag library.

```html
<script src="{% static 'django_unpoly/unpoly-sibling-insert.js' %}"></script>
```

Set both response headers from your view:

```python
response["X-Up-Insert-Sibling-After"] = "#existing-row"
response["X-Up-Insert-Sibling-Source"] = "#new-row"
```

The first selector identifies an element already in the page; the second
identifies an element in the response HTML. The extension inserts the new
element immediately after the anchor and initializes it with Unpoly. Include
the source in the final response when redirecting. Use trusted server-rendered
HTML, as you would for normal Unpoly updates. The extension is not loaded by
default and does not change application-specific pagination.

Views that use `UpMixin` (including `UpFormMixin`) can set the same headers
declaratively. Selectors can be strings or callables. Both must resolve to
nonempty values before either header is sent.

```python
from django.views.generic import UpdateView
from django_unpoly.up import UpFormMixin

class EditRow(UpFormMixin, UpdateView):
    up_sibling_insert_after = "*[up-id='Example_1']"
    up_sibling_insert_source = "*[up-id='Example_6']"
    up_expire_cache = "/rows/*"
```

Leave `up_expire_cache` unset to keep the existing cache behavior. If you want
to send **only** the expiry header, also set `up_clear_cache = None`.

### Include rows outside the current page

Sibling insertion can only use markup included in the response. Suppose you
split a row on page 1, but the list's ordering puts the new row on page 2. A
normal redirect back to page 1 won't render the new row, so the script has
nothing to insert. The opt-in paginator adds that row to the page 1 response
without changing the paginator's page count or boundaries. It still applies
the list view's existing filters and permissions.

Use the normal Django paginator if both rows are already in the response, or
if you reload the whole list and want rows to appear in their usual pages.

This is optional on both sides. Set `up_force_sibling_pks = True` on the form
view. For redirects, it derives integer IDs from selectors like
`[up-id='Example_6']` and passes them in `force_pks`. Override
`get_up_sibling_pks(after, source)` to return IDs for a different selector
convention. The receiving view can opt in with `ForcePksPaginator`:

```python
from django.views.generic import ListView
from django_unpoly.pagination import ForcePksPaginator

class RowList(ListView):
    paginator_class = ForcePksPaginator
    paginate_by = 20

    def get_paginator(self, queryset, per_page, *args, **kwargs):
        kwargs["request"] = self.request
        return super().get_paginator(queryset, per_page, *args, **kwargs)
```

Use the view's **already authorized and filtered**, unsliced, ordered QuerySet.
This helper adds matching integer-PK rows from that QuerySet, not from an
unfiltered model manager. It does not change the page count or page boundaries;
a response may contain more rows than the requested page size. Invalid IDs
are ignored and at most 50 distinct IDs are considered. For a manually
paginated view, call `apply_force_pks(request, page, queryset)` instead.

### Customize the form

Use these options to share one template across forms that need different
labels, hints, or Unpoly behavior, rather than copying the form markup for
each view. Leave them unset to keep the default form.

`UpFormMixin` accepts `title`, `subtitle`, `hint`, `submit_text`, `scroll`,
`form_fail_target`, `form_fallback`, `form_disable`, and `cancel_url`.
The existing `layer` setting can take a priority list without changing the
library default. The cancel link is shown outside Unpoly requests when a URL is
provided. The template exposes `form_fields`, `card_extra_body`, and `actions`
blocks, so an application can supply its own renderer or extra controls without
adding dependencies to the library.

The legacy `up_fail_mode` option no longer affects the response.
[`X-Up-Fail-Mode`](https://unpoly.com/api/X-Up-Fail-Mode) is sent by Unpoly in
the request, not by the view in the response. To choose which layer displays
form errors, use `up-fail-layer` in your form template. To intentionally accept
and close an overlay, use `up_accept_layer`.

For installations that decode encoded path separators once during routing,
`up_preserve_encoded_slashes = True` lets the form view preserve an encoded
slash in a same-host success redirect path. The option does not rewrite the
query string or fragment. An invalid or disallowed redirect falls back to the
view's normal success URL when that option is enabled.
