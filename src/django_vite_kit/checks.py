"""Django system checks for django-vite-kit configuration and production readiness."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from django.conf import settings
from django.core.checks import CheckMessage, Error, Tags, Warning, register

from django_vite_kit.conf import get_config
from django_vite_kit.manifest import ViteManifestError, get_manifest


@register(Tags.staticfiles)
def check_django_vite_kit_settings(
    app_configs: Iterable[Any] | None = None,
    **kwargs: Any,
) -> list[CheckMessage]:
    """Validate general django-vite-kit settings."""
    messages: list[CheckMessage] = []

    static_url = getattr(settings, "STATIC_URL", None)
    if not static_url:
        messages.append(
            Warning(
                "STATIC_URL is not configured; django-vite-kit production static asset URLs may not resolve.",
                hint="Set STATIC_URL (e.g. '/static/') in your Django settings.",
                id="django_vite_kit.W003",
            )
        )

    return messages


@register(Tags.security, deploy=True)
def check_django_vite_kit_deploy(
    app_configs: Iterable[Any] | None = None,
    **kwargs: Any,
) -> list[CheckMessage]:
    """Validate django-vite-kit production deployment readiness (`manage.py check --deploy`)."""
    messages: list[CheckMessage] = []

    if get_config("DJANGO_VITE_KIT_DEV_MODE"):
        messages.append(
            Warning(
                "DJANGO_VITE_KIT_DEV_MODE is enabled in a deployment check.",
                hint=(
                    "Set DJANGO_VITE_KIT_DEV_MODE = False (or DEBUG = False) in production so Django "
                    "serves built Vite assets from manifest.json instead of the Vite dev server."
                ),
                id="django_vite_kit.W001",
            )
        )
        return messages

    try:
        get_manifest(use_cache=False)
    except ViteManifestError as exc:
        messages.append(
            Error(
                f"Vite production manifest is unavailable: {exc}",
                hint=(
                    "Run `python manage.py vite build` before deploying, or verify "
                    "DJANGO_VITE_KIT_MANIFEST_PATH points to the built manifest.json."
                ),
                id="django_vite_kit.E001",
            )
        )

    return messages
