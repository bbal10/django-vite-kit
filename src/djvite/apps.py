from __future__ import annotations

from typing import Any

from django.apps import AppConfig
from django.core.signals import setting_changed


def _clear_manifest_cache_on_setting_change(
    sender: Any,
    setting: str,
    **kwargs: Any,
) -> None:
    if setting == "DEBUG" or setting.startswith(("DJVITE_", "VITE_")):
        from djvite.manifest import clear_manifest_cache

        clear_manifest_cache()


class DjviteConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "djvite"
    verbose_name = "Django Vite & Tailwind Connector"

    def ready(self) -> None:
        import djvite.checks  # noqa: F401

        setting_changed.connect(
            _clear_manifest_cache_on_setting_change,
            dispatch_uid="djvite.clear_manifest_cache_on_setting_change",
        )
