from pathlib import Path

import django
from django.conf import settings


def pytest_configure() -> None:
    if not settings.configured:
        settings.configure(
            SECRET_KEY="test-secret-key",
            DEBUG=True,
            BASE_DIR=Path("/tmp/djvite-test-project"),
            STATIC_URL="/static/",
            INSTALLED_APPS=[
                "django.contrib.staticfiles",
                "djvite",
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
