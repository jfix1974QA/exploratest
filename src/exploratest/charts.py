"""
Static SVG charts for the reports, drawn without dependencies so they render the same on GitHub and in the web app.

Each chart is drawn twice, for light and dark colour schemes (GitHub's <picture> and the app pick one by
prefers-color-scheme). Charts are images: every one has a title and description for screen readers, and the
reports print the same numbers in a table beside it. Colours come from a palette validated for colour-vision
deficiency; text always uses the text inks, never a series colour; status colours always come with a label.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from typing import Literal

Theme = Literal["light", "dark"]

INK = {
    "light": {"surface": "#ffffff", "text": "#191919", "muted": "#666666", "grid": "#e7e7e7", "axis": "#c2c2c2", "track": "#e7e7e7"},
    "dark": {"surface": "#191919", "text": "#efefef", "muted": "#9c9c9c", "grid": "#303030", "axis": "#474747", "track": "#303030"},
}
SERIES = {
    "light": ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"],
    "dark": ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"],
}
STATUS = {"good": "#0aac23", "warning": "#fbb315", "serious": "#f18a59", "critical": "#dc3c3d", "neutral": "#9c9c9c"}
FONT = 'font-family="system-ui, -apple-system, Segoe UI, sans-serif"'
W = 720


@dataclass
class Series:
    name: str
    values: list[float]
    color: str | None = None
    """A status colour key (good, warning, serious, critical, neutral); None takes the next categorical slot."""


def _color(theme: Theme, s: Series, i: int) -> str:
    return STATUS[s.color] if s.color in STATUS else SERIES[theme][i % len(SERIES[theme])]


def _fmt(v: float) -> str:
    return f"{v:,.0f}" if abs(v - round(v)) < 1e-9 else f"{v:,.1f}"


def _nice_max(v: float) -> float:
    if v <= 0:
        return 1
    for step in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000):
        if v <= step * 4:
            return step * 4 if step * 4 >= v else step * 5
    return v


def _ticks(top: float, count: int = 4) -> list[float]:
    return [top * i / count for i in range(count + 1)]


def _svg(theme: Theme, title: str, desc: str, height: int, body: list[str]) -> str:
    ink = INK[theme]
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-labelledby="t d" {FONT}>',
            f'<title id="t">{escape(title)}</title>',
            f'<desc id="d">{escape(desc)}</desc>',
            f'<rect width="{W}" height="{height}" rx="8" fill="{ink["surface"]}"/>',
            f'<text x="20" y="30" font-size="16" font-weight="600" fill="{ink["text"]}">{escape(title)}</text>',
            *body,
            "</svg>",
        ]
    )


def _legend(theme: Theme, series: list[Series], y: int) -> list[str]:
    ink, out, x = INK[theme], [], 20
    for i, s in enumerate(series):
        out.append(f'<rect x="{x}" y="{y - 9}" width="10" height="10" rx="2" fill="{_color(theme, s, i)}"/>')
        out.append(f'<text x="{x + 15}" y="{y}" font-size="12" fill="{ink["muted"]}">{escape(s.name)}</text>')
        x += 15 + 7 * len(s.name) + 22
    return out


def _bar_path(x: float, y: float, w: float, h: float, r: float = 4) -> str:
    """A column with a rounded top (data end) and a square base."""
    r = min(r, w / 2, h)
    return f"M{x:.1f},{y + h:.1f} V{y + r:.1f} Q{x:.1f},{y:.1f} {x + r:.1f},{y:.1f} H{x + w - r:.1f} Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f} V{y + h:.1f} Z"


def _hbar_path(x: float, y: float, w: float, h: float, r: float = 4) -> str:
    """A bar with a rounded right end (data end) and a square base on the left."""
    r = min(r, h / 2, w)
    return f"M{x:.1f},{y:.1f} H{x + w - r:.1f} Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f} V{y + h - r:.1f} Q{x + w:.1f},{y + h:.1f} {x + w - r:.1f},{y + h:.1f} H{x:.1f} Z"


def columns(theme: Theme, title: str, desc: str, categories: list[str], series: list[Series], stacked: bool = False, unit: str = "") -> str:
    """Column chart over categories (e.g. runs): grouped or stacked; a legend when there are two or more series."""
    ink = INK[theme]
    height, left, right, top, bottom = 320, 56, 20, 70 if len(series) > 1 else 50, 60
    plot_w, plot_h = W - left - right, height - top - bottom
    totals = [sum(s.values[i] for s in series) for i in range(len(categories))]
    peak = max((totals if stacked else [v for s in series for v in s.values]) or [0])
    ymax = _nice_max(peak)
    body = _legend(theme, series, 54) if len(series) > 1 else []
    for t in _ticks(ymax):
        y = top + plot_h - plot_h * t / ymax
        body.append(
            f'<line x1="{left}" x2="{W - right}" y1="{y:.1f}" y2="{y:.1f}" stroke="{ink["grid"] if t else ink["axis"]}" stroke-width="1"/>'
        )
        body.append(f'<text x="{left - 8}" y="{y + 4:.1f}" font-size="11" text-anchor="end" fill="{ink["muted"]}">{_fmt(t)}{unit}</text>')
    n = max(1, len(categories))
    band = plot_w / n
    groups = 1 if stacked else len(series)
    bar_w = min(24, (band * 0.7) / groups)
    label_every = max(1, n // 12)
    for i, cat in enumerate(categories):
        cx = left + band * i + band / 2
        if stacked:
            base: float = top + plot_h
            for si, s in enumerate(series):
                v = s.values[i]
                if v <= 0:
                    continue
                h = plot_h * v / ymax
                top_seg = si == max(j for j, ss in enumerate(series) if ss.values[i] > 0)
                y = base - h
                seg_h = h - (0 if top_seg else 2)  # 2px surface gap between segments
                path = (
                    _bar_path(cx - bar_w / 2, y, bar_w, seg_h)
                    if top_seg
                    else f"M{cx - bar_w / 2:.1f},{y:.1f} h{bar_w:.1f} v{seg_h:.1f} h{-bar_w:.1f} Z"
                )
                body.append(f'<path d="{path}" fill="{_color(theme, s, si)}"/>')
                base = y
            if totals[i] and n <= 16:
                body.append(
                    f'<text x="{cx:.1f}" y="{base - 6:.1f}" font-size="11" text-anchor="middle" fill="{ink["text"]}">{_fmt(totals[i])}{unit}</text>'
                )
        else:
            x0 = cx - (bar_w * groups + 2 * (groups - 1)) / 2
            for si, s in enumerate(series):
                v = s.values[i]
                x = x0 + si * (bar_w + 2)
                if v > 0:
                    h = plot_h * v / ymax
                    body.append(f'<path d="{_bar_path(x, top + plot_h - h, bar_w, h)}" fill="{_color(theme, s, si)}"/>')
                if n <= 16:
                    body.append(
                        f'<text x="{x + bar_w / 2:.1f}" y="{top + plot_h - plot_h * v / ymax - 6:.1f}" font-size="11" text-anchor="middle" fill="{ink["text"]}">{_fmt(v)}</text>'
                    )
        if i % label_every == 0:
            body.append(
                f'<text x="{cx:.1f}" y="{top + plot_h + 18}" font-size="11" text-anchor="middle" fill="{ink["muted"]}">{escape(cat)}</text>'
            )
    if not categories:
        body.append(
            f'<text x="{W / 2}" y="{top + plot_h / 2}" font-size="13" text-anchor="middle" fill="{ink["muted"]}">No data yet</text>'
        )
    return _svg(theme, title, desc, height, body)


def line(
    theme: Theme, title: str, desc: str, categories: list[str], series: list[Series], ymax: float | None = None, unit: str = ""
) -> str:
    """Line chart over categories; each line is named at its end."""
    ink = INK[theme]
    height, left, right, top, bottom = 310, 56, 150, 66, 50
    plot_w, plot_h = W - left - right, height - top - bottom
    top_v = ymax or _nice_max(max([v for s in series for v in s.values] or [0]))
    body = []
    for t in _ticks(top_v):
        y = top + plot_h - plot_h * t / top_v
        body.append(
            f'<line x1="{left}" x2="{left + plot_w}" y1="{y:.1f}" y2="{y:.1f}" stroke="{ink["grid"] if t else ink["axis"]}" stroke-width="1"/>'
        )
        body.append(f'<text x="{left - 8}" y="{y + 4:.1f}" font-size="11" text-anchor="end" fill="{ink["muted"]}">{_fmt(t)}{unit}</text>')
    n = len(categories)
    xs = [left + (plot_w * i / (n - 1) if n > 1 else plot_w / 2) for i in range(n)]
    label_every = max(1, n // 10)
    for i, cat in enumerate(categories):
        if i % label_every == 0 or i == n - 1:
            body.append(
                f'<text x="{xs[i]:.1f}" y="{top + plot_h + 18}" font-size="11" text-anchor="middle" fill="{ink["muted"]}">{escape(cat)}</text>'
            )
    ends = sorted(top + plot_h - plot_h * s.values[-1] / top_v for s in series if s.values)
    # Lines that end close together would have overlapping end labels: name them in a legend instead.
    end_labels = all(later - earlier >= 16 for earlier, later in zip(ends, ends[1:], strict=False))
    if not end_labels:
        body += _legend(theme, series, 50)
    for si, s in enumerate(series):
        c = _color(theme, s, si)
        pts = [(xs[i], top + plot_h - plot_h * v / top_v) for i, v in enumerate(s.values)]
        if len(pts) > 1:
            body.append(
                f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
            )
        if pts:
            x, y = pts[-1]
            body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{c}" stroke="{ink["surface"]}" stroke-width="2"/>')
            if end_labels:
                body.append(
                    f'<text x="{x + 10:.1f}" y="{y + 4:.1f}" font-size="12" fill="{ink["text"]}">{escape(s.name)}: {_fmt(s.values[-1])}{unit}</text>'
                )
    if not categories:
        body.append(
            f'<text x="{left + plot_w / 2}" y="{top + plot_h / 2}" font-size="13" text-anchor="middle" fill="{ink["muted"]}">No data yet</text>'
        )
    return _svg(theme, title, desc, height, body)


def hbars(theme: Theme, title: str, desc: str, rows: list[tuple[str, float]], unit: str = "", color: str | None = None) -> str:
    """Horizontal bars, one per row, in the given order, one hue; the value printed at each bar's end."""
    ink = INK[theme]
    label_w, row_h, top = 250, 30, 50
    height = top + row_h * max(1, len(rows)) + 16
    plot_w = W - label_w - 70
    vmax = max([v for _, v in rows] or [0]) or 1
    fill = STATUS[color] if color in STATUS else SERIES[theme][0]
    body = []
    for i, (name, v) in enumerate(rows):
        y = top + i * row_h
        short = name if len(name) <= 36 else name[:35] + "…"
        body.append(f'<text x="{label_w - 10}" y="{y + 16}" font-size="12" text-anchor="end" fill="{ink["text"]}">{escape(short)}</text>')
        body.append(f'<line x1="{label_w}" x2="{label_w}" y1="{y + 2}" y2="{y + 22}" stroke="{ink["axis"]}" stroke-width="1"/>')
        w = plot_w * v / vmax
        if v > 0:
            body.append(f'<path d="{_hbar_path(label_w, y + 3, max(w, 2), 18)}" fill="{fill}"/>')
        body.append(f'<text x="{label_w + w + 8:.1f}" y="{y + 16}" font-size="12" fill="{ink["text"]}">{_fmt(v)}{unit}</text>')
    if not rows:
        body.append(f'<text x="{W / 2}" y="{top + 16}" font-size="13" text-anchor="middle" fill="{ink["muted"]}">No data yet</text>')
    return _svg(theme, title, desc, height, body)


def meters(theme: Theme, title: str, desc: str, rows: list[tuple[str, float, float]]) -> str:
    """Meter list: per row, a part of a whole (e.g. bugs with a regression test, of all bugs), with the share printed."""
    ink = INK[theme]
    label_w, row_h, top = 250, 30, 50
    height = top + row_h * max(1, len(rows)) + 16
    plot_w = W - label_w - 140
    body = []
    for i, (name, part, whole) in enumerate(rows):
        y = top + i * row_h
        share = part / whole if whole else 0
        body.append(f'<text x="{label_w - 10}" y="{y + 16}" font-size="12" text-anchor="end" fill="{ink["text"]}">{escape(name)}</text>')
        body.append(f'<rect x="{label_w}" y="{y + 7}" width="{plot_w}" height="10" rx="5" fill="{ink["track"]}"/>')
        if share > 0:
            body.append(
                f'<rect x="{label_w}" y="{y + 7}" width="{max(plot_w * share, 10):.1f}" height="10" rx="5" fill="{SERIES[theme][0]}"/>'
            )
        body.append(
            f'<text x="{label_w + plot_w + 10}" y="{y + 16}" font-size="12" fill="{ink["text"]}">{_fmt(part)} of {_fmt(whole)} ({share:.0%})</text>'
        )
    if not rows:
        body.append(f'<text x="{W / 2}" y="{top + 16}" font-size="13" text-anchor="middle" fill="{ink["muted"]}">No data yet</text>')
    return _svg(theme, title, desc, height, body)


def segmented(theme: Theme, title: str, desc: str, parts: list[Series]) -> str:
    """Tall segmented bar: one whole split into parts (<= 6), each share printed where it fits, with a legend."""
    ink = INK[theme]
    height, x0, bar_w, y = 130, 20, W - 40, 48
    total = sum(p.values[0] for p in parts)
    body = []
    x: float = x0
    shown = [(i, p) for i, p in enumerate(parts) if p.values[0] > 0]
    for k, (i, p) in enumerate(shown):
        w = bar_w * p.values[0] / total if total else 0
        gap = 2 if k < len(shown) - 1 else 0
        c = _color(theme, p, i)
        body.append(f'<rect x="{x:.1f}" y="{y}" width="{max(w - gap, 1):.1f}" height="28" rx="4" fill="{c}"/>')
        label = f"{p.values[0] / total:.0%}"
        if w > 8 * len(label) + 12:
            on = "#0b0b0b" if p.color in ("warning",) or c in ("#f2a600", "#d28e05") else "#ffffff"
            body.append(f'<text x="{x + 8:.1f}" y="{y + 18}" font-size="12" font-weight="600" fill="{on}">{label}</text>')
        x += w
    if not total:
        body.append(f'<rect x="{x0}" y="{y}" width="{bar_w}" height="28" rx="4" fill="{ink["track"]}"/>')
        body.append(f'<text x="{W / 2}" y="{y + 18}" font-size="12" text-anchor="middle" fill="{ink["muted"]}">No data yet</text>')
    legend = [Series(f"{p.name}: {_fmt(p.values[0])}", p.values, p.color) for p in parts]
    body += _legend(theme, legend, y + 56)
    return _svg(theme, title, desc, height, body)


def donut(theme: Theme, title: str, desc: str, parts: list[Series], centre: str, centre_label: str) -> str:
    """One whole split into parts (<= 6) as a ring, with a headline figure in the middle and a legend of counts."""
    import math

    ink = INK[theme]
    height, cx, cy, r, thick = 230, 130, 130, 78, 26
    total = sum(p.values[0] for p in parts)
    body = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{ink["track"]}" stroke-width="{thick}"/>']
    angle = -math.pi / 2
    shown = [(i, p) for i, p in enumerate(parts) if p.values[0] > 0]
    for i, p in shown:
        sweep = 2 * math.pi * p.values[0] / total
        if len(shown) == 1:
            body.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{_color(theme, p, i)}" stroke-width="{thick}"/>')
            break
        end = angle + sweep
        x1, y1 = cx + r * math.cos(angle), cy + r * math.sin(angle)
        x2, y2 = cx + r * math.cos(end), cy + r * math.sin(end)
        large = 1 if sweep > math.pi else 0
        body.append(
            f'<path d="M{x1:.2f},{y1:.2f} A{r},{r} 0 {large} 1 {x2:.2f},{y2:.2f}" fill="none" '
            f'stroke="{_color(theme, p, i)}" stroke-width="{thick}"/>'
        )
        # a 2px surface gap between segments
        body.append(
            f'<line x1="{cx + (r - thick / 2 - 1) * math.cos(end):.2f}" y1="{cy + (r - thick / 2 - 1) * math.sin(end):.2f}" '
            f'x2="{cx + (r + thick / 2 + 1) * math.cos(end):.2f}" y2="{cy + (r + thick / 2 + 1) * math.sin(end):.2f}" '
            f'stroke="{ink["surface"]}" stroke-width="2"/>'
        )
        angle = end
    body.append(
        f'<text x="{cx}" y="{cy + 6}" font-size="26" font-weight="700" text-anchor="middle" fill="{ink["text"]}">{escape(centre)}</text>'
    )
    body.append(f'<text x="{cx}" y="{cy + 26}" font-size="12" text-anchor="middle" fill="{ink["muted"]}">{escape(centre_label)}</text>')
    y = 78
    for i, p in enumerate(parts):
        share = f" ({p.values[0] / total:.0%})" if total else ""
        body.append(f'<rect x="270" y="{y - 10}" width="12" height="12" rx="2" fill="{_color(theme, p, i)}"/>')
        body.append(f'<text x="290" y="{y}" font-size="13" fill="{ink["text"]}">{escape(p.name)}</text>')
        body.append(
            f'<text x="520" y="{y}" font-size="13" font-weight="600" text-anchor="end" fill="{ink["text"]}">{_fmt(p.values[0])}'
            f'<tspan font-weight="400" fill="{ink["muted"]}">{share}</tspan></text>'
        )
        y += 28
    return _svg(theme, title, desc, height, body)
