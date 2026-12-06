from pathlib import Path

import django
from django.conf import settings


def pytest_configure() -> None:
    if not settings.configured:
        settings.configure(
            SECRET_KEY="test-secret-key",
            DEBUG=True,
            BASE_DIR=Path("/tmp/django-vite-kit-test-project"),
            STATIC_URL="/static/",
            INSTALLED_APPS=[
                "django.contrib.staticfiles",
                "django_vite_kit",
            ],
            TEMPLATES=[
                {
                    "BACKEND": "django.template.backends.django.DjangoTemplates",
                    "DIRS": [],
                    "APP_DIRS": True,
                    "OPTIONS": {},
                }
            ],
        )
        django.setup()
