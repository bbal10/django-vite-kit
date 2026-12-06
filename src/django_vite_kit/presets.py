"""Built-in presets for popular JavaScript/TypeScript libraries used with Django."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class PresetDefinition:
    """Declarative definition for a django-vite-kit JavaScript library preset."""

    name: str
    description: str
    packages: tuple[str, ...]
    code: str
    window_types: tuple[str, ...] = field(default_factory=tuple)


PRESETS: dict[str, PresetDefinition] = {
    "alpine": PresetDefinition(
        name="alpine",
        description="Alpine.js with @alpinejs/focus and @alpinejs/collapse plugins",
        packages=("alpinejs", "@alpinejs/focus", "@alpinejs/collapse"),
        code=(
            "import Alpine from 'alpinejs'\n"
            "import focus from '@alpinejs/focus'\n"
            "import collapse from '@alpinejs/collapse'\n"
            "Alpine.plugin(focus)\n"
            "Alpine.plugin(collapse)\n"
            "window.Alpine = Alpine\n"
            "let __djangoViteKitAlpineStarted = false\n"
            "queueMicrotask(() => {\n"
            "  if (!__djangoViteKitAlpineStarted) {\n"
            "    __djangoViteKitAlpineStarted = true\n"
            "    Alpine.start()\n"
            "  }\n"
            "})\n"
        ),
        window_types=("Alpine: typeof import('alpinejs').default",),
    ),
    "htmx": PresetDefinition(
        name="htmx",
        description="HTMX with automatic Django CSRF token header injection",
        packages=("htmx.org",),
        code=(
            "import htmx from 'htmx.org'\n"
            "window.htmx = htmx\n"
            "document.addEventListener('htmx:configRequest', (event) => {\n"
            "  const detail = (event as CustomEvent)?.detail\n"
            "  const match = document.cookie.match(/(?:^|;\\s*)csrftoken=([^;]+)/)\n"
            "  if (detail && match) {\n"
            "    detail.headers['X-CSRFToken'] = decodeURIComponent(match[1])\n"
            "  }\n"
            "})\n"
        ),
        window_types=("htmx: typeof import('htmx.org').default",),
    ),
    "sortable": PresetDefinition(
        name="sortable",
        description="SortableJS exposed globally as window.Sortable",
        packages=("sortablejs",),
        code=(
            "import Sortable from 'sortablejs'\n"
            "window.Sortable = Sortable\n"
        ),
        window_types=("Sortable: typeof import('sortablejs').default",),
    ),
    "chartjs": PresetDefinition(
        name="chartjs",
        description="Chart.js (auto-registered controllers) exposed globally as window.Chart",
        packages=("chart.js",),
        code=(
            "import Chart from 'chart.js/auto'\n"
            "window.Chart = Chart\n"
        ),
        window_types=("Chart: typeof import('chart.js/auto').default",),
    ),
    "lucide": PresetDefinition(
        name="lucide",
        description="Lucide icons with automatic rendering on DOMContentLoaded and HTMX swaps",
        packages=("lucide",),
        code=(
            "import { createIcons, icons } from 'lucide'\n"
            "window.lucide = { createIcons, icons }\n"
            "const __djangoViteKitRenderLucide = () => createIcons({ icons })\n"
            "if (document.readyState === 'loading') {\n"
            "  document.addEventListener('DOMContentLoaded', __djangoViteKitRenderLucide)\n"
            "} else {\n"
            "  __djangoViteKitRenderLucide()\n"
            "}\n"
            "document.addEventListener('htmx:afterSwap', __djangoViteKitRenderLucide)\n"
        ),
        window_types=(
            "lucide: { createIcons: typeof import('lucide').createIcons; icons: typeof import('lucide').icons }",
        ),
    ),
}


def get_preset(name: str) -> PresetDefinition:
    """Return a preset definition by name, or raise KeyError if unknown."""
    key = name.strip().lower()
    if key not in PRESETS:
        available = ", ".join(sorted(PRESETS.keys()))
        raise KeyError(f"Unknown preset '{name}'. Available presets: {available}")
    return PRESETS[key]


def list_presets() -> list[PresetDefinition]:
    """Return all built-in presets sorted by name."""
    return [PRESETS[key] for key in sorted(PRESETS.keys())]
