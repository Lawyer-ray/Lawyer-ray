"""Tiny SVG text-to-path toolkit.

Converts strings into SVG outlines with fontTools so the generated assets render
identically everywhere (GitHub camo, browsers, resvg) without depending on fonts
being installed on the viewer's machine.
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"


class Face:
    """A font face that can lay out text as SVG paths."""

    def __init__(self, path: Path | str) -> None:
        self.font = TTFont(str(path))
        self.upem: int = self.font["head"].unitsPerEm
        self.cmap: dict[int, str] = self.font.getBestCmap()
        self.glyphs = self.font.getGlyphSet()
        self.hmtx = self.font["hmtx"]
        self._paths: dict[str, str] = {}

    def has(self, ch: str) -> bool:
        return ord(ch) in self.cmap

    def _glyph(self, ch: str) -> tuple[str, str, int]:
        name = self.cmap.get(ord(ch))
        if name is None:
            raise KeyError(f"glyph missing for {ch!r} (U+{ord(ch):04X})")
        if name not in self._paths:
            pen = SVGPathPen(self.glyphs)
            self.glyphs[name].draw(pen)
            self._paths[name] = pen.getCommands()
        adv = self.hmtx[name][0] or self.upem
        return name, self._paths[name], adv

    def width(self, text: str, size: float, tracking: float = 0.0) -> float:
        """Width in px of `text` at `size` px, including `tracking` px between glyphs."""
        if not text:
            return 0.0
        units = sum(self._glyph(ch)[2] for ch in text)
        return units * size / self.upem + tracking * max(len(text) - 1, 0)

    def text(
        self,
        text: str,
        x: float,
        baseline: float,
        size: float,
        fill: str,
        *,
        anchor: str = "start",
        tracking: float = 0.0,
        opacity: float | None = None,
        extra: str = "",
    ) -> str:
        """Render `text` as outlined SVG paths in a single <g>."""
        if not text:
            return ""
        k = size / self.upem
        width = self.width(text, size, tracking)
        if anchor == "middle":
            x -= width / 2
        elif anchor == "end":
            x -= width
        attrs = f' fill="{fill}"'
        if opacity is not None:
            attrs += f' opacity="{opacity:g}"'
        if extra:
            attrs += f" {extra}"
        parts = [f'<g transform="translate({x:.3f} {baseline:.3f}) scale({k:.6f} {-k:.6f})"{attrs}>']
        cursor = 0.0
        step = tracking / k
        for ch in text:
            _, d, adv = self._glyph(ch)
            if d:
                parts.append(f'<path transform="translate({cursor:.2f} 0)" d="{d}"/>')
            cursor += adv + step
        parts.append("</g>")
        return "".join(parts)


def doc(width: int, height: int, body: str, *, defs: str = "", style: str = "", title: str = "") -> str:
    """Assemble a standalone SVG document."""
    bits = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" fill="none">',
    ]
    if title:
        bits.append(f"<title>{escape(title)}</title>")
    if defs:
        bits.append(f"<defs>{defs}</defs>")
    if style:
        bits.append(f"<style>{style}</style>")
    bits.append(body)
    bits.append("</svg>")
    return "".join(bits)


def fmt(n: int) -> str:
    """12345 -> '12,345'."""
    return f"{n:,}"
