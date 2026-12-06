from __future__ import annotations

from typing import Any

from django.apps import AppConfig
from django.core.signals import setting_changed


def _clear_manifest_cache_on_setting_change(
    sender: Any,
    setting: str,
    **kwargs: Any,
) -> None:
    if setting == "DEBUG" or setting.startswith(("DJANGO_VITE_KIT_", "DJVITE_", "VITE_")):
        from django_vite_kit.manifest import clear_manifest_cache

        clear_manifest_cache()


class DjangoViteKitConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "django_vite_kit"
    verbose_name = "Django Vite Kit"

    def ready(self) -> None:
        import django_vite_kit.checks  # noqa: F401

        setting_changed.connect(
            _clear_manifest_cache_on_setting_change,
            dispatch_uid="django_vite_kit.clear_manifest_cache_on_setting_change",
        )
