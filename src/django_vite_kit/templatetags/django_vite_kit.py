"""Template tags for loading Vite + Tailwind CSS + JS assets in Django templates."""

from __future__ import annotations

from typing import Any

from django import template
from django.utils.html import format_html, json_script
from django.utils.safestring import SafeString

from django_vite_kit.conf import get_config
from django_vite_kit.manifest import resolve_entry

register = template.Library()

_CSS_EXTENSIONS = (".css", ".scss", ".sass", ".less", ".styl", ".pcss")


def _resolve_csp_nonce(context: template.Context | dict[str, Any] | None, nonce: str | None) -> str:
    if nonce is not None:
        return str(nonce)
    if context is None:
        return ""
    request = context.get("request")
    if request is not None:
        request_nonce = getattr(request, "csp_nonce", "")
        if request_nonce:
            return str(request_nonce)
    context_nonce = context.get("csp_nonce", "")
    return str(context_nonce) if context_nonce else ""


def _build_vite_context(
    entry: str = "index.html",
    *,
    csp_nonce: str = "",
) -> dict[str, Any]:
    if get_config("DJANGO_VITE_KIT_DEV_MODE"):
        dev_server_url = get_config("DJANGO_VITE_KIT_DEV_SERVER_URL")
        return {
            "vite_js_entry": get_config("DJANGO_VITE_KIT_JS_ENTRYPOINT"),
            "vite_css_entry": get_config("DJANGO_VITE_KIT_CSS_ENTRYPOINT"),
            "vite_hmr": f"{dev_server_url}/@vite/client",
            "js_files": [],
            "css_files": [],
            "preload_files": [],
            "csp_nonce": csp_nonce,
            "django_dev": True,
        }

    resolved = resolve_entry(entry=entry)
    return {
        "vite_js_entry": None,
        "vite_css_entry": None,
        "vite_hmr": None,
        "js_files": resolved.js_files,
        "css_files": resolved.css_files,
        "preload_files": resolved.preload_files,
        "csp_nonce": csp_nonce,
        "django_dev": False,
    }


@register.inclusion_tag("django_vite_kit/tags/vite_assets.html", takes_context=True)
def vite_assets(
    context: template.Context,
    entry: str = "index.html",
    *,
    nonce: str | None = None,
) -> dict[str, Any]:
    """Render Vite HMR/entrypoint tags in dev mode, or manifest static tags in production."""
    return _build_vite_context(entry=entry, csp_nonce=_resolve_csp_nonce(context, nonce))


@register.inclusion_tag("django_vite_kit/tags/vite_assets.html", takes_context=True)
def enable_vite(
    context: template.Context,
    entry: str = "index.html",
    *,
    nonce: str | None = None,
) -> dict[str, Any]:
    """Backward-compatible alias for ``{% vite_assets %}``."""
    return _build_vite_context(entry=entry, csp_nonce=_resolve_csp_nonce(context, nonce))


@register.inclusion_tag("django_vite_kit/tags/vite_entry.html", takes_context=True)
def vite_entry(
    context: template.Context,
    entry: str,
    *,
    include_hmr: bool = False,
    nonce: str | None = None,
) -> dict[str, Any]:
    """Render a page-specific Vite JS or CSS entrypoint (e.g. ``src/dashboard.js``).

    In development, loads directly from the Vite dev server.
    In production, resolves the hashed JS/CSS/preload chunks from ``manifest.json``.
    """
    clean_entry = entry.lstrip("/")
    csp_nonce = _resolve_csp_nonce(context, nonce)

    if get_config("DJANGO_VITE_KIT_DEV_MODE"):
        dev_server_url = get_config("DJANGO_VITE_KIT_DEV_SERVER_URL")
        return {
            "django_dev": True,
            "include_hmr": include_hmr,
            "vite_hmr": f"{dev_server_url}/@vite/client",
            "dev_entry_url": f"{dev_server_url}/{clean_entry}",
            "is_css": clean_entry.lower().endswith(_CSS_EXTENSIONS),
            "js_files": [],
            "css_files": [],
            "preload_files": [],
            "csp_nonce": csp_nonce,
        }

    resolved = resolve_entry(entry=clean_entry)
    return {
        "django_dev": False,
        "include_hmr": False,
        "vite_hmr": None,
        "dev_entry_url": None,
        "is_css": False,
        "js_files": resolved.js_files,
        "css_files": resolved.css_files,
        "preload_files": resolved.preload_files,
        "csp_nonce": csp_nonce,
    }


@register.simple_tag(takes_context=True)
def vite_hmr_client(context: template.Context, *, nonce: str | None = None) -> str:
    """Render only the Vite HMR client script tag when ``DJANGO_VITE_KIT_DEV_MODE`` is enabled."""
    if not get_config("DJANGO_VITE_KIT_DEV_MODE"):
        return ""
    dev_server_url = get_config("DJANGO_VITE_KIT_DEV_SERVER_URL")
    csp_nonce = _resolve_csp_nonce(context, nonce)
    if csp_nonce:
        return format_html(
            '<script type="module" src="{}/@vite/client" nonce="{}"></script>',
            dev_server_url,
            csp_nonce,
        )
    return format_html(
        '<script type="module" src="{}/@vite/client"></script>',
        dev_server_url,
    )


@register.simple_tag
def vite_data(value: Any, element_id: str) -> SafeString:
    """Safely serialize Django context data into a CSP-friendly JSON ``<script>`` tag.

    Read it in JavaScript with ``getDjangoData(elementId)`` from ``./django-vite-kit.js``.
    """
    return json_script(value, element_id)
