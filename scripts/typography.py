"""Shared type scale and SVG text rendering for the entire profile."""
from html import escape

CSS = '''text {
  font-family: "Helvetica Neue", Arial, "Liberation Sans", sans-serif;
  font-variant-numeric: tabular-nums;
}'''
NAME_SIZE, METRIC, HEADING, BODY, CAPTION = 42, 26, 23, 18, 16
REGULAR, BOLD = 400, 700


def label(x, y, value, size, color, weight=REGULAR, anchor="start", limit=None):
    value = str(value)
    # Tighten display text only. Keep chart and table numbers untracked.
    tracking = -1.6 if size == NAME_SIZE else (-.55 if size >= HEADING else 0)
    fit = ""
    if limit and len(value) * size * .55 > limit:
        fit = f' textLength="{limit}" lengthAdjust="spacingAndGlyphs"'
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" '
            f'letter-spacing="{tracking}" text-anchor="{anchor}"{fit}>{escape(value)}</text>')
