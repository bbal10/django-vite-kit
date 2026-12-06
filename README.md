# django-vite-kit

A Django package that makes it effortless to install, configure, and use **JavaScript libraries** and **Tailwind CSS v4** in Django templates — powered by **Vite**.

## Why django-vite-kit?

Using npm JavaScript libraries in Django usually means fighting bundlers, wiring CSRF tokens, exposing globals, or writing unsafe inline `<script>` tags. `django-vite-kit` handles the bridge cleanly:

- **One-command JS library setup**: `manage.py vite add chart.js --expose Chart` or built-in presets (`manage.py vite preset alpine htmx`)
- **Zero-config Vite + Tailwind CSS v4 scaffolding**: `manage.py vite init`
- **Page-specific JS entrypoints**: `{% vite_entry 'src/dashboard.js' %}` so heavy libraries only load where needed
- **CSP-safe Django-to-JS data bridge**: `{% vite_data context_dict "chart-data" %}` + `getDjangoData("chart-data")`
- **Seamless Dev HMR & Production Manifests**: automatic hashed JS + transitive CSS resolution

## Installation

```bash
pip install django-vite-kit
# or with uv
uv add django-vite-kit
```

Add `django_vite_kit` to `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    # ...
    "django_vite_kit",
]
```

## Quick Start

```bash
# 1. Scaffold Vite + Tailwind CSS v4 + django-vite-kit helpers (add --ts for TypeScript)
python manage.py vite init
# or for TypeScript:
python manage.py vite init --ts

# 2. Install base npm dependencies
python manage.py vite install

# 3. (Optional) Add popular JS libraries with one command
python manage.py vite preset alpine htmx
python manage.py vite add flatpickr --expose flatpickr --css flatpickr/dist/flatpickr.min.css

# 4. Run Vite dev server
python manage.py vite dev
```

Include assets in your `base.html`:

```django
{% load django_vite_kit %}
<!DOCTYPE html>
<html>
<head>
    {% vite_assets %}
</head>
<body>
    {% block content %}{% endblock %}
    {% block extra_js %}{% endblock %}
</body>
</html>
```

## Using JavaScript Libraries Easily

### 1. Built-in Presets (`vite preset`)

List available presets:

```bash
python manage.py vite preset --list
```

Enable one or more presets (`alpine`, `htmx`, `sortable`, `chartjs`, `lucide`):

```bash
python manage.py vite preset alpine htmx lucide
```

Each preset installs the required npm packages and generates ready-to-use wiring in `src/django-vite-kit.plugins.js` (e.g., automatic `X-CSRFToken` header for HTMX, `Alpine.start()` + plugins for Alpine.js, auto-render on HTMX swaps for Lucide).

### 2. Add or Remove Any npm Library (`vite add` / `vite remove`)

```bash
# Install and expose on window.Chart
python manage.py vite add chart.js --expose Chart --import-path chart.js/auto

# Install with accompanying CSS
python manage.py vite add flatpickr --expose flatpickr --css flatpickr/dist/flatpickr.min.css

# Install for direct ES module import only
python manage.py vite add dayjs

# Remove package (and unregister from django-vite-kit.plugins.js)
python manage.py vite remove flatpickr
```

### 3. Page-Specific Entrypoints (`{% vite_entry %}`)

Keep your global bundle small by loading heavy libraries only on the pages that need them:

1. Add the entry in `vite.config.js`:
   ```js
   rollupOptions: {
     input: {
       main: 'index.html',
       dashboard: 'src/dashboard.js',
     },
   }
   ```
2. Load it in a specific Django template:
   ```django
   {% extends "base.html" %}
   {% load django_vite_kit %}

   {% block extra_js %}
       {% vite_entry 'src/dashboard.js' %}
   {% endblock %}
   ```

### 4. Pass Django Data Safely to JavaScript (`{% vite_data %}`)

No inline `<script>` tags needed (100% Content-Security-Policy friendly):

```django
{% load django_vite_kit %}
{% vite_data chart_series "sales-chart-data" %}
<canvas id="sales-chart"></canvas>
```

Read it in your Vite JS module:

```js
import { getDjangoData, getCsrfToken } from './django-vite-kit.js'

const series = getDjangoData('sales-chart-data', [])
```

### 5. First-Class TypeScript Support

Initialize with `--ts` (or `--typescript`):

```bash
python manage.py vite init --ts
python manage.py vite install
python manage.py vite typecheck
```

When `tsconfig.json` or `src/index.ts` is present:
- `DJANGO_VITE_KIT_JS_ENTRYPOINT` automatically defaults to `src/index.ts`.
- `vite add` and `vite preset` write to `src/django-vite-kit.plugins.ts` and auto-generate `src/django-vite-kit.d.ts` with typed `Window` globals (`window.Alpine`, `window.htmx`, `window.Chart`, `window.djangoViteKit`, etc.).
- `getDjangoData<MyType>("element-id")` in `src/django-vite-kit.ts` supports full TypeScript generics.

## Configuration

All settings are optional. Every `DJANGO_VITE_KIT_*` setting falls back to its legacy `DJVITE_*` and `VITE_*` / `NPM_BIN_PATH` counterparts if not set.

| Setting | Fallback | Default | Description |
| --- | --- | --- | --- |
| `DJANGO_VITE_KIT_DEV_MODE` | `DJVITE_DEV_MODE`, `VITE_DEV_MODE` | `settings.DEBUG` | Use Vite dev server when `True`, or `manifest.json` when `False`. |
| `DJANGO_VITE_KIT_DEV_SERVER_URL` | `DJVITE_DEV_SERVER_URL`, `VITE_DEV_SERVER_URL` | `"http://localhost:5173"` | Base URL of the running Vite dev server. |
| `DJANGO_VITE_KIT_FRONTEND_DIR` | `DJVITE_FRONTEND_DIR`, `VITE_FRONTEND_DIR` | `BASE_DIR / "frontend"` | Directory containing `package.json` and `vite.config.js`. |
| `DJANGO_VITE_KIT_STATIC_URL_PREFIX` | `DJVITE_STATIC_URL_PREFIX`, `VITE_STATIC_URL_PREFIX` | `"dist"` | Prefix under Django staticfiles for Vite build output. |
| `DJANGO_VITE_KIT_MANIFEST_PATH` | `DJVITE_MANIFEST_PATH`, `VITE_MANIFEST_PATH` | `BASE_DIR / "static" / "dist" / ".vite" / "manifest.json"` | Path to the Vite production `manifest.json`. |
| `DJANGO_VITE_KIT_JS_ENTRYPOINT` | `DJVITE_JS_ENTRYPOINT`, `VITE_JS_ENTRYPOINT` | `"{dev_server_url}/src/index.js"` | JS module URL used in dev mode. |
| `DJANGO_VITE_KIT_CSS_ENTRYPOINT` | `DJVITE_CSS_ENTRYPOINT`, `VITE_CSS_ENTRYPOINT` | `"{dev_server_url}/src/style.css"` | CSS URL used in dev mode. |
| `DJANGO_VITE_KIT_NPM_BIN_PATH` | `DJVITE_NPM_BIN_PATH`, `NPM_BIN_PATH` | `"npm"` | Path to the `npm` executable. |

## Management Commands

- `python manage.py vite init [--ts] [--force]` — Scaffold Vite + Tailwind CSS v4 + `django-vite-kit.{js,ts}` helpers.
- `python manage.py vite install` — Run `npm install`.
- `python manage.py vite build` — Run `npm run build`.
- `python manage.py vite dev [--use-honcho]` — Start Vite dev server (or Honcho).
- `python manage.py vite typecheck` — Run `npm run typecheck` (`tsc --noEmit`).
- `python manage.py vite add <pkgs...> [--dev] [--expose NAME] [--css PATH] [--namespace] [--import-path PATH]` — Install & optionally auto-register npm libraries.
- `python manage.py vite remove <pkgs...>` — Uninstall npm libraries & clean up registry.
- `python manage.py vite preset [names...] [--list]` — List or enable built-in JS presets.
- `python manage.py vite npm <args...>` — Run any raw `npm` command.

## Production Deployment

1. **Build frontend assets and collect static files** in your CI/Docker pipeline:

   ```bash
   python manage.py vite install
   python manage.py vite build
   python manage.py collectstatic --noinput
   ```

2. **Disable dev mode in production** (`DJANGO_VITE_KIT_DEV_MODE` defaults to `settings.DEBUG`):

   ```python
   DEBUG = False
   DJANGO_VITE_KIT_DEV_MODE = False
   ```

   In production, `django-vite-kit` caches `manifest.json` in memory (thread-safe), emits `<link rel="stylesheet">` for CSS (including transitive imports), `<link rel="modulepreload">` for shared JS chunks, and `<script type="module">` for your entrypoint.

3. **Run Django's deployment checks** before releasing:

   ```bash
   python manage.py check --deploy
   ```

   `django-vite-kit` registers built-in checks:
   - `django_vite_kit.W001` — warns if `DJANGO_VITE_KIT_DEV_MODE` is still `True` during `--deploy`.
   - `django_vite_kit.E001` — errors if `manifest.json` is missing or invalid when `DJANGO_VITE_KIT_DEV_MODE=False`.
   - `django_vite_kit.W003` — warns if `STATIC_URL` is not configured.

4. **Content Security Policy (CSP) Nonce Support**:

   If you use `django-csp` (or any middleware that sets `request.csp_nonce`), `django-vite-kit` automatically attaches `nonce="..."` to all rendered `<script>` and `<link>` tags. You can also pass it explicitly:

   ```django
   {% vite_assets nonce=request.csp_nonce %}
   {% vite_entry 'src/dashboard.js' nonce=request.csp_nonce %}
   ```

## License

MIT
