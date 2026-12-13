from pathlib import Path
import html

ICON_DIR = Path(__file__).resolve().parent.parent / "assets" / "icons"


def icon_html(name: str, color: str = "#f4ba4d", size: int = 20) -> str:
    """Return a locally stored Lucide SVG icon."""
    path = ICON_DIR / f"{name}.svg"
    if not path.exists():
        return ""
    svg = path.read_text(encoding="utf-8")
    svg = svg.replace('width="24"', f'width="{size}"')
    svg = svg.replace('height="24"', f'height="{size}"')
    svg = svg.replace('stroke="currentColor"', f'stroke="{html.escape(color)}"')
    return svg
