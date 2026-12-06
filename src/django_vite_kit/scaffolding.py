"""Project scaffolding for ``python manage.py vite init`` (JavaScript or TypeScript)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from django_vite_kit.registry import render_types_dts


@dataclass(frozen=True)
class ScaffoldResult:
    """Summary of files created or skipped during scaffolding."""

    created: list[Path]
    skipped: list[Path]


def _render_package_json(project_name: str, *, typescript: bool) -> str:
    scripts: dict[str, str] = {
        "dev": "vite",
        "build": "vite build",
        "preview": "vite preview",
    }
    dev_dependencies: dict[str, str] = {
        "vite": "^7.0.0",
    }
    if typescript:
        scripts["typecheck"] = "tsc --noEmit"
        dev_dependencies["typescript"] = "^5.8.0"

    payload = {
        "name": project_name,
        "private": True,
        "version": "0.1.0",
        "type": "module",
        "scripts": scripts,
        "dependencies": {
            "@tailwindcss/vite": "^4.1.0",
            "tailwindcss": "^4.1.0",
        },
        "devDependencies": dev_dependencies,
    }
    return json.dumps(payload, indent=2) + "\n"


def _render_tsconfig_json() -> str:
    payload = {
        "compilerOptions": {
            "target": "ES2022",
            "useDefineForClassFields": True,
            "module": "ESNext",
            "lib": ["ES2022", "DOM", "DOM.Iterable"],
            "moduleResolution": "bundler",
            "allowImportingTsExtensions": True,
            "resolveJsonModule": True,
            "isolatedModules": True,
            "noEmit": True,
            "strict": True,
            "skipLibCheck": True,
        },
        "include": ["src"],
    }
    return json.dumps(payload, indent=2) + "\n"


def _render_vite_config_js(static_url: str, static_prefix: str, out_dir: str, *, typescript: bool) -> str:
    stripped_static = static_url.strip()
    if stripped_static.startswith(("http://", "https://", "//")):
        clean_static = stripped_static.rstrip("/")
    else:
        clean_static = "/" + stripped_static.strip("/")
    clean_prefix = static_prefix.strip("/")
    base_path = f"{clean_static}/{clean_prefix}/" if clean_prefix else f"{clean_static}/"
    posix_out_dir = Path(out_dir).as_posix()
    ext = "ts" if typescript else "js"
    return f"""import {{ defineConfig }} from 'vite'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig(({{ command }}) => ({{
  base: command === 'build' ? '{base_path}' : '/',
  server: {{
    cors: true,
  }},
  build: {{
    outDir: '{posix_out_dir}',
    emptyOutDir: true,
    manifest: true,
    cssMinify: true,
    cssCodeSplit: true,
    rollupOptions: {{
      input: {{
        main: 'index.html',
        // Add page-specific entrypoints here to use with {{% vite_entry 'src/dashboard.{ext}' %}}:
        // dashboard: 'src/dashboard.{ext}',
      }},
    }},
  }},
  plugins: [
    tailwindcss(),
  ],
}}))
"""


def _render_index_html(*, typescript: bool) -> str:
    entry = "/src/index.ts" if typescript else "/src/index.js"
    return f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <link rel="stylesheet" href="/src/style.css" />
    <title>Vite + Tailwind + Django</title>
  </head>
  <body>
    <script type="module" src="{entry}"></script>
  </body>
</html>
"""


def _render_style_css() -> str:
    return """@import "tailwindcss";

/* Scan Django templates and Python files for Tailwind classes */
@source "../../**/*.html";
@source "../../**/*.py";
"""


def _render_helpers_js() -> str:
    return """/**
 * django-vite-kit browser helpers for reading Django context data and CSRF tokens.
 */

/**
 * Safely parse JSON rendered by {% vite_data value "element-id" %}.
 *
 * @template T
 * @param {string} id - The element ID passed to {% vite_data %}.
 * @param {T} [fallback=null] - Fallback value if the element is missing or invalid.
 * @returns {T}
 */
export function getDjangoData(id, fallback = null) {
  const el = document.getElementById(id)
  if (!el) return fallback
  try {
    return JSON.parse(el.textContent)
  } catch {
    return fallback
  }
}

/**
 * Read Django's CSRF token from document.cookie.
 *
 * @param {string} [cookieName='csrftoken']
 * @returns {string | null}
 */
export function getCsrfToken(cookieName = 'csrftoken') {
  const escaped = cookieName.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&')
  const match = document.cookie.match(new RegExp(`(?:^|;\\\\s*)${escaped}=([^;]+)`))
  return match ? decodeURIComponent(match[1]) : null
}
"""


def _render_helpers_ts() -> str:
    return """/**
 * django-vite-kit browser helpers for reading Django context data and CSRF tokens.
 */

export function getDjangoData<T = unknown>(id: string, fallback: T | null = null): T | null {
  const el = document.getElementById(id)
  if (!el || !el.textContent) return fallback
  try {
    return JSON.parse(el.textContent) as T
  } catch {
    return fallback
  }
}

export function getCsrfToken(cookieName = 'csrftoken'): string | null {
  const escaped = cookieName.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&')
  const match = document.cookie.match(new RegExp(`(?:^|;\\\\s*)${escaped}=([^;]+)`))
  return match ? decodeURIComponent(match[1]) : null
}
"""


def _render_plugins_header() -> str:
    return """// Auto-generated by django-vite-kit. Do not edit manually.
// Manage with: python manage.py vite add | remove | preset
"""


def _render_index_js() -> str:
    return """import './django-vite-kit.plugins.js'
import { getDjangoData, getCsrfToken } from './django-vite-kit.js'

// Expose django-vite-kit helpers if needed from other scripts
window.djangoViteKit = { getDjangoData, getCsrfToken }
"""


def _render_index_ts() -> str:
    return """import './django-vite-kit.plugins'
import { getDjangoData, getCsrfToken } from './django-vite-kit'

// Expose django-vite-kit helpers if needed from other scripts
window.djangoViteKit = { getDjangoData, getCsrfToken }
"""


def _render_gitignore() -> str:
    return """node_modules/
.vite/
*.local
"""


def scaffold_frontend(
    target_dir: Path,
    *,
    static_url: str = "/static/",
    static_prefix: str = "dist",
    out_dir: str = "../static/dist",
    project_name: str = "django-frontend",
    typescript: bool = False,
    force: bool = False,
) -> ScaffoldResult:
    """Create a starter Vite + Tailwind CSS v4 + JS/TS setup in ``target_dir``."""
    target_dir = Path(target_dir)
    files: dict[Path, str] = {
        target_dir / "package.json": _render_package_json(project_name, typescript=typescript),
        target_dir / "vite.config.js": _render_vite_config_js(
            static_url, static_prefix, out_dir, typescript=typescript
        ),
        target_dir / "index.html": _render_index_html(typescript=typescript),
        target_dir / ".gitignore": _render_gitignore(),
        target_dir / "src" / "style.css": _render_style_css(),
    }

    if typescript:
        files[target_dir / "tsconfig.json"] = _render_tsconfig_json()
        files[target_dir / "src" / "django-vite-kit.ts"] = _render_helpers_ts()
        files[target_dir / "src" / "django-vite-kit.plugins.ts"] = _render_plugins_header()
        files[target_dir / "src" / "django-vite-kit.d.ts"] = render_types_dts({"plugins": {}})
        files[target_dir / "src" / "index.ts"] = _render_index_ts()
    else:
        files[target_dir / "src" / "django-vite-kit.js"] = _render_helpers_js()
        files[target_dir / "src" / "django-vite-kit.plugins.js"] = _render_plugins_header()
        files[target_dir / "src" / "index.js"] = _render_index_js()

    created: list[Path] = []
    skipped: list[Path] = []

    for path, content in files.items():
        if path.exists() and not force:
            skipped.append(path)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        created.append(path)

    return ScaffoldResult(created=created, skipped=skipped)
