# django-unpoly


<p align="center">
<a href="https://pypi.python.org/pypi/django-unpoly">
    <img src="https://img.shields.io/pypi/v/django-unpoly.svg"
        alt = "Release Status">
</a>

<a href="https://github.com/jwaschkau/django-unpoly/actions">
    <img src="https://github.com/jwaschkau/django-unpoly/actions/workflows/main.yml/badge.svg?branch=release" alt="CI Status">
</a>

<a href="https://django-unpoly.readthedocs.io/en/latest/?badge=latest">
    <img src="https://readthedocs.org/projects/django-unpoly/badge/?version=latest" alt="Documentation Status">
</a>

<a href="https://pyup.io/repos/github/jwaschkau/django-unpoly/">
<img src="https://pyup.io/repos/github/jwaschkau/django-unpoly/shield.svg" alt="Updates">
</a>

</p>


Unpoly 2 integration and utilities for Django


* Free software: MIT
* Documentation: <https://jwaschkau.github.io/django-unpoly/>


## Features

* Implements the Unpoly 2 Server protocol (https://unpoly.com/up.protocol)
* Provides utilities for using Unpoly 2 with Django 3.
* django-debug-toolbar support (https://github.com/jazzband/django-debug-toolbar).
* django-concurrency support (https://github.com/saxix/django-concurrency).

## Compatibility tests

CI runs the same test suite against Django 5.2 LTS on Python 3.11, 3.12, 3.13,
and 3.14 on Linux, macOS, and Windows. Each job installs the latest available
Django 5.2 patch release. Explicitly selecting Django in each job prevents pip
from silently testing a different Django series on a different Python version.

The matrix follows the intersection of [maintained Python versions](https://devguide.python.org/versions/),
[maintained Django LTS releases](https://www.djangoproject.com/download/#supported-versions),
and [Django's supported Python versions](https://docs.djangoproject.com/en/5.2/faq/install/#what-python-version-can-i-use-with-django).
Python 3.15 is maintained but is not supported by Django 5.2. This matrix does not
change which versions the package can be installed on.

To run a single combination locally with tox 4 and its Python interpreter installed:

```sh
python -m tox -e py312-django52
```

## Credits

This package was created with [Cookiecutter](https://github.com/audreyr/cookiecutter) and the [zillionare/cookiecutter-pypackage](https://github.com/zillionare/cookiecutter-pypackage) project template.
