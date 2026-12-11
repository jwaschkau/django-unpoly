"""A minimal standalone Django project for the package's tests."""

import django
from django.conf import settings


def pytest_configure():
    if not settings.configured:
        settings.configure(
            ALLOWED_HOSTS=["testserver"],
            DATABASES={
                "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}
            },
            DEFAULT_AUTO_FIELD="django.db.models.AutoField",
            INSTALLED_APPS=["django_unpoly"],
            SECRET_KEY="django-unpoly-test",
        )
    django.setup()
