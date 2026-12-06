"""Django system checks for djvite configuration and production readiness."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from django.conf import settings
from django.core.checks import CheckMessage, Error, Tags, Warning, register

from djvite.conf import get_config
from djvite.manifest import ViteManifestError, get_manifest


@register(Tags.staticfiles)
def check_djvite_settings(
    app_configs: Iterable[Any] | None = None,
    **kwargs: Any,
) -> list[CheckMessage]:
    """Validate general djvite settings."""
    messages: list[CheckMessage] = []

    static_url = getattr(settings, "STATIC_URL", None)
    if not static_url:
        messages.append(
            Warning(
                "STATIC_URL is not configured; djvite production static asset URLs may not resolve.",
                hint="Set STATIC_URL (e.g. '/static/') in your Django settings.",
                id="djvite.W003",
            )
        )

    return messages


@register(Tags.security, deploy=True)
def check_djvite_deploy(
    app_configs: Iterable[Any] | None = None,
    **kwargs: Any,
) -> list[CheckMessage]:
    """Validate djvite production deployment readiness (`manage.py check --deploy`)."""
    messages: list[CheckMessage] = []

    if get_config("DJVITE_DEV_MODE"):
        messages.append(
            Warning(
                "DJVITE_DEV_MODE is enabled in a deployment check.",
                hint=(
                    "Set DJVITE_DEV_MODE = False (or DEBUG = False) in production so Django "
                    "serves built Vite assets from manifest.json instead of the Vite dev server."
                ),
                id="djvite.W001",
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
                    "DJVITE_MANIFEST_PATH points to the built manifest.json."
                ),
                id="djvite.E001",
            )
        )

    return messages
