# Changelog

All notable changes to this project will be documented in this file.

## [0.2.0] - 2026-12-06

### Added
- Django system checks (`django_vite_kit.W001`, `django_vite_kit.E001`, `django_vite_kit.W003`) including `--deploy` validation for `DJANGO_VITE_KIT_DEV_MODE` and `manifest.json`.
- Automatic `<link rel="modulepreload">` tags for transitive Vite JS chunks in production builds.
- Content-Security-Policy (CSP) `nonce` support across `{% vite_assets %}`, `{% enable_vite %}`, `{% vite_entry %}`, and `{% vite_hmr_client %}` (auto-detects `request.csp_nonce` or accepts `nonce=...`).
- PEP 561 `py.typed` marker for downstream type checking.
- GitHub Actions CI and PyPI Trusted Publishing release workflows.
- First-class TypeScript support (`manage.py vite init --ts`, `manage.py vite typecheck`, `src/django-vite-kit.d.ts`).
- Built-in JS presets (`alpine`, `htmx`, `sortable`, `chartjs`, `lucide`) and `vite add`/`remove` plugin registry.

### Fixed
- CSS-only entrypoints in Vite `manifest.json` now render as `<link rel="stylesheet">` instead of `<script>` in production.
- Thread-safe manifest caching with automatic invalidation on Django `setting_changed` signals and top-level JSON object validation.
- Safe `format_html` rendering in `vite_hmr_client` and strict validation for JS/CSS module specifiers in `registry.py`.
- Full CDN `STATIC_URL` support (`https://...`) and regex-escaped cookie names in scaffolded `getCsrfToken`.
- Scaffolded `vite.config.js` now uses conditional `base` (`/` in dev, `STATIC_URL + prefix` in build) and `server.cors: true` so Vite dev server serves entrypoints cleanly to Django.
