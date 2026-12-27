"""Render Edition 2 pencil-hatched @2x PNG monograph plates from docs/benchmarks.json.

Produces:
  docs/fig1-general-light.png     (1920 x 1160)
  docs/fig1-general-dark.png      (1920 x 1160)
  docs/fig2-fixed-base-light.png  (1920 x 1080)
  docs/fig2-fixed-base-dark.png   (1920 x 1080)

Dependencies: Python 3.10+ stdlib, Pillow, and Microsoft Edge or Google Chrome.
Usage: python scripts/render_charts.py
"""

from __future__ import annotations

import hashlib
import html
import json
import math
import random
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageStat

REPO_ROOT = Path(__file__).resolve().parent.parent
BENCH_JSON = REPO_ROOT / "docs" / "benchmarks.json"
DOCS_DIR = REPO_ROOT / "docs"

FONT_MONO = "'Cascadia Mono', 'Consolas', monospace"
FONT_SERIF = "'Noto Serif', 'Georgia', 'Cambria', serif"
FONT_SANS = "'Noto Sans', 'Segoe UI', sans-serif"
FONT_COND = "'Bahnschrift Condensed', 'Noto Sans', 'Segoe UI', sans-serif"

THEMES: dict[str, dict[str, str]] = {
    "light": {
        "bg": "#FAF7F0",
        "bg_zone": "#F2EDE2",
        "bg_card": "#F5F0E6",
        "frame": "#CFC7B8",
        "grid": "#DDD6C9",
        "ink_1": "#1F2328",
        "ink_2": "#4A463F",
        "ink_3": "#635E55",
        "c_repo": "#2B4C73",
        "c_base": "#2E2A25",
        "c_go": "#1B6B4F",
        "c_py": "#9A5B13",
        "c_special": "#5E4B7A",
        "c_ghost": "#B53026",
        "c_exp": "#1D5F7A",
        "c_pre": "#9C4428",
        "win_fill": "#1B6B4F",
        "win_opacity": "0.045",
        "paper_opacity": "0.55",
        "is_dark": "0",
    },
    "dark": {
        "bg": "#161A20",
        "bg_zone": "#1C2129",
        "bg_card": "#1B2028",
        "frame": "#343B46",
        "grid": "#2A303A",
        "ink_1": "#EDE8DC",
        "ink_2": "#C5BEB0",
        "ink_3": "#999387",
        "c_repo": "#7FAEE0",
        "c_base": "#D6CFC0",
        "c_go": "#62C79E",
        "c_py": "#E5A955",
        "c_special": "#B49AD8",
        "c_ghost": "#EC7468",
        "c_exp": "#69BED9",
        "c_pre": "#E08B6D",
        "win_fill": "#62C79E",
        "win_opacity": "0.06",
        "paper_opacity": "0.42",
        "is_dark": "1",
    },
}

# Hatch recipes matching Section 4.3 of design-guide.md
HATCH_RECIPES: dict[str, dict[str, Any]] = {
    "repo": {
        "wash_light": 0.09, "wash_dark": 0.13,
        "angle": 45.0, "cross_angle": None,
        "pitch": 5.4, "cross_pitch": None,
        "w_min": 0.90, "w_max": 1.38,
        "o_min": 0.48, "o_max": 0.78,
        "dashed": False,
    },
    "base": {
        "wash_light": 0.11, "wash_dark": 0.14,
        "angle": 45.0, "cross_angle": -45.0,
        "pitch": 5.6, "cross_pitch": 6.8,
        "w_min": 0.95, "w_max": 1.42,
        "o_min": 0.45, "o_max": 0.76,
        "dashed": False,
    },
    "go": {
        "wash_light": 0.12, "wash_dark": 0.16,
        "angle": 32.0, "cross_angle": None,
        "pitch": 3.8, "cross_pitch": None,
        "w_min": 1.00, "w_max": 1.45,
        "o_min": 0.58, "o_max": 0.85,
        "dashed": False,
    },
    "py": {
        "wash_light": 0.10, "wash_dark": 0.14,
        "angle": -45.0, "cross_angle": 0.0,
        "pitch": 5.4, "cross_pitch": 11.0,
        "w_min": 0.90, "w_max": 1.35,
        "o_min": 0.48, "o_max": 0.76,
        "dashed": False,
    },
    "special": {
        "wash_light": 0.08, "wash_dark": 0.12,
        "angle": 45.0, "cross_angle": None,
        "pitch": 7.0, "cross_pitch": None,
        "w_min": 0.90, "w_max": 1.35,
        "o_min": 0.45, "o_max": 0.72,
        "dashed": False,
    },
    "ghost": {
        "wash_light": 0.035, "wash_dark": 0.055,
        "angle": -45.0, "cross_angle": None,
        "pitch": 10.5, "cross_pitch": None,
        "w_min": 0.85, "w_max": 1.15,
        "o_min": 0.25, "o_max": 0.39,
        "dashed": True,
    },
    "exp": {
        "wash_light": 0.11, "wash_dark": 0.15,
        "angle": 45.0, "cross_angle": None,
        "pitch": 4.8, "cross_pitch": None,
        "w_min": 0.90, "w_max": 1.35,
        "o_min": 0.52, "o_max": 0.80,
        "dashed": False,
    },
    "pre": {
        "wash_light": 0.10, "wash_dark": 0.14,
        "angle": -45.0, "cross_angle": 45.0,
        "pitch": 5.0, "cross_pitch": 9.2,
        "w_min": 0.90, "w_max": 1.35,
        "o_min": 0.48, "o_max": 0.76,
        "dashed": False,
    },
}


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def make_rng(key: str) -> random.Random:
    digest = hashlib.blake2b(key.encode("utf-8"), digest_size=8).digest()
    return random.Random(int.from_bytes(digest, "big"))


def fmt_pts(pts: list[tuple[float, float]]) -> str:
    """Smooth polyline through points using quadratic midpoint Beziers."""
    if len(pts) < 2:
        return ""
    if len(pts) == 2:
        return f"M {pts[0][0]:.2f},{pts[0][1]:.2f} L {pts[1][0]:.2f},{pts[1][1]:.2f}"
    parts = [f"M {pts[0][0]:.2f},{pts[0][1]:.2f}"]
    for i in range(1, len(pts) - 1):
        cx, cy = pts[i]
        nx, ny = pts[i + 1]
        mx = (cx + nx) * 0.5
        my = (cy + ny) * 0.5
        parts.append(f"Q {cx:.2f},{cy:.2f} {mx:.2f},{my:.2f}")
    parts.append(f"L {pts[-1][0]:.2f},{pts[-1][1]:.2f}")
    return " ".join(parts)


def wobble_points(
    x1: float, y1: float, x2: float, y2: float,
    rng: random.Random, amp: float = 0.60, seg_len: float = 22.0
) -> list[tuple[float, float]]:
    dx = x2 - x1
    dy = y2 - y1
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return [(x1, y1), (x2, y2)]
    nx = -dy / length
    ny = dx / length
    n = max(2, int(round(length / seg_len)))
    phase = rng.uniform(0.0, 2.0 * math.pi)
    pts: list[tuple[float, float]] = [(x1, y1)]
    for k in range(1, n):
        t = k / n
        env = math.sin(math.pi * t)
        offset = (rng.uniform(-amp, amp) + 0.35 * amp * math.sin(phase + t * 2.0 * math.pi)) * env
        pts.append((x1 + dx * t + nx * offset, y1 + dy * t + ny * offset))
    pts.append((x2, y2))
    return pts


def wobble_line(
    x1: float, y1: float, x2: float, y2: float,
    rng: random.Random, amp: float = 0.55, seg_len: float = 22.0
) -> str:
    return fmt_pts(wobble_points(x1, y1, x2, y2, rng, amp=amp, seg_len=seg_len))


def wobble_curve(
    pts: list[tuple[float, float]], rng: random.Random, amp: float = 0.45
) -> str:
    if len(pts) < 2:
        return ""
    out: list[tuple[float, float]] = [pts[0]]
    for i in range(1, len(pts) - 1):
        px, py = pts[i - 1]
        cx, cy = pts[i]
        nx, ny = pts[i + 1]
        dx = nx - px
        dy = ny - py
        ln = math.hypot(dx, dy)
        if ln > 1e-6:
            ox = (-dy / ln) * rng.uniform(-amp, amp)
            oy = (dx / ln) * rng.uniform(-amp, amp)
        else:
            ox = oy = 0.0
        out.append((cx + ox, cy + oy))
    out.append(pts[-1])
    return fmt_pts(out)


def wobble_rect_path(
    x: float, y: float, w: float, h: float,
    rng: random.Random, amp: float = 0.50
) -> str:
    """Closed slightly wobbled rectangular path (ruler-assisted pencil)."""
    e_top = wobble_points(x, y, x + w, y, rng, amp=amp, seg_len=20.0)
    e_right = wobble_points(x + w, y, x + w, y + h, rng, amp=amp, seg_len=22.0)
    e_bot = wobble_points(x + w, y + h, x, y + h, rng, amp=amp * 0.6, seg_len=20.0)
    e_left = wobble_points(x, y + h, x, y, rng, amp=amp, seg_len=22.0)

    def chain(pts: list[tuple[float, float]]) -> list[str]:
        segs: list[str] = []
        for i in range(1, len(pts) - 1):
            cx, cy = pts[i]
            nx, ny = pts[i + 1]
            segs.append(f"Q {cx:.2f},{cy:.2f} {(cx + nx) * 0.5:.2f},{(cy + ny) * 0.5:.2f}")
        segs.append(f"L {pts[-1][0]:.2f},{pts[-1][1]:.2f}")
        return segs

    parts = [f"M {x:.2f},{y:.2f}"]
    parts.extend(chain(e_top))
    parts.extend(chain(e_right))
    parts.extend(chain(e_bot))
    parts.extend(chain(e_left))
    parts.append("Z")
    return " ".join(parts)


def _hatch_pass_paths(
    x: float, y: float, w: float, h: float,
    angle_deg: float, pitch: float,
    w_min: float, w_max: float, o_min: float, o_max: float,
    color: str, rng: random.Random,
    bow_amp: float = 0.72, pad: float = 5.0
) -> list[str]:
    cx = x + w * 0.5
    cy = y + h * 0.5
    half_diag = math.hypot(w + 2 * pad, h + 2 * pad) * 0.5 + pitch
    theta_base = math.radians(angle_deg)
    # Use base normal to sweep uniformly across the box
    nbx = -math.sin(theta_base)
    nby = math.cos(theta_base)
    # Compute extent along base normal
    corners = [
        (x - pad - cx, y - pad - cy),
        (x + w + pad - cx, y - pad - cy),
        (x - pad - cx, y + h + pad - cy),
        (x + w + pad - cx, y + h + pad - cy),
    ]
    projs = [dx * nbx + dy * nby for dx, dy in corners]
    d_min = min(projs) - pitch * 0.6
    d_max = max(projs) + pitch * 0.6

    elems: list[str] = []
    d = d_min
    idx = 0
    while d <= d_max:
        d_j = d + rng.uniform(-0.15 * pitch, 0.15 * pitch)
        ang = math.radians(angle_deg + rng.uniform(-1.3, 1.3))
        tx = math.cos(ang)
        ty = math.sin(ang)
        nx = -ty
        ny = tx
        # Anchor point on line
        ax = cx + nx * d_j
        ay = cy + ny * d_j
        p1x = ax - tx * half_diag
        p1y = ay - ty * half_diag
        p2x = ax + tx * half_diag
        p2y = ay + ty * half_diag
        # Midpoint subtle bow
        t_mid = rng.uniform(0.38, 0.62)
        bow = rng.uniform(-bow_amp, bow_amp)
        mx = p1x + (p2x - p1x) * t_mid + nx * bow
        my = p1y + (p2y - p1y) * t_mid + ny * bow

        sw = rng.uniform(w_min, w_max)
        op = rng.uniform(o_min, o_max)
        if idx % 5 == 4:
            op *= 0.78
        elems.append(
            f'<path d="M {p1x:.1f},{p1y:.1f} Q {mx:.1f},{my:.1f} {p2x:.1f},{p2y:.1f}" '
            f'stroke="{color}" stroke-width="{sw:.2f}" stroke-opacity="{op:.2f}" '
            f'stroke-linecap="round" fill="none"/>'
        )
        d += pitch
        idx += 1
    return elems


def draw_hatched_rect(
    clip_id: str,
    x: float, y: float, w: float, h: float,
    color: str, recipe_name: str, theme: dict[str, str],
    seed_key: str,
    draw_bottom: bool = True,
    amp: float = 0.55,
    pad: float = 5.0,
    stroke_scale: float = 1.0,
    contour_width: float = 1.65,
) -> tuple[str, str]:
    """Return (defs_svg, body_svg) for one procedural pencil-hatched column/swatch."""
    if h <= 0.5 or w <= 0.5:
        return "", ""
    rng = make_rng(seed_key)
    r = HATCH_RECIPES[recipe_name]
    is_dark = theme["is_dark"] == "1"
    wash_op = r["wash_dark"] if is_dark else r["wash_light"]

    # Slightly smaller interior clip so strokes stay cleanly inside contour
    clip_path_d = wobble_rect_path(x + 0.5, y + 0.5, max(0.5, w - 1.0), max(0.5, h - 1.0), rng, amp=amp * 0.65)
    defs_svg = f'<clipPath id="{clip_id}"><path d="{clip_path_d}"/></clipPath>'

    contour_a_d = wobble_rect_path(x, y, w, h, rng, amp=amp)
    contour_b_d = wobble_rect_path(x + 0.5, y + 0.4, w, h, rng, amp=amp * 0.85)

    parts: list[str] = []
    # Layer 2: Soft paper-wash undercoat
    parts.append(f'<path d="{contour_a_d}" fill="{color}" fill-opacity="{wash_op:.3f}" stroke="none"/>')

    # Layer 3: Clipped explicit pencil hatch strokes
    hatches = _hatch_pass_paths(
        x, y, w, h,
        r["angle"], r["pitch"],
        r["w_min"] * stroke_scale, r["w_max"] * stroke_scale,
        r["o_min"], r["o_max"],
        color, rng, bow_amp=0.70 if h > 16 else 0.35, pad=pad,
    )
    if r["cross_angle"] is not None and r["cross_pitch"] is not None:
        hatches.extend(_hatch_pass_paths(
            x, y, w, h,
            r["cross_angle"], r["cross_pitch"],
            r["w_min"] * stroke_scale * 0.90, r["w_max"] * stroke_scale * 0.90,
            r["o_min"] * 0.72, r["o_max"] * 0.72,
            color, rng, bow_amp=0.65 if h > 16 else 0.32, pad=pad,
        ))
    parts.append(f'<g clip-path="url(#{clip_id})">{"".join(hatches)}</g>')

    # Layer 4: Double-pass wobbled graphite contour
    if r["dashed"]:
        parts.append(
            f'<path d="{contour_a_d}" fill="none" stroke="{color}" '
            f'stroke-width="{max(1.4, contour_width):.2f}" stroke-opacity="0.88" '
            f'stroke-dasharray="5 3.5" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    else:
        parts.append(
            f'<path d="{contour_b_d}" fill="none" stroke="{color}" '
            f'stroke-width="{0.75 * stroke_scale:.2f}" stroke-opacity="0.28" '
            f'stroke-linecap="round" stroke-linejoin="round"/>'
        )
        parts.append(
            f'<path d="{contour_a_d}" fill="none" stroke="{color}" '
            f'stroke-width="{contour_width:.2f}" stroke-opacity="0.90" '
            f'stroke-linecap="round" stroke-linejoin="round"/>'
        )
    return defs_svg, "\n".join(parts)


def draw_broken_column(
    clip_prefix: str,
    x: float, y_cap_top: float, y_zero: float, y_break_low: float, cap_h: float,
    w: float, color: str, recipe_name: str, theme: dict[str, str], seed_key: str,
    gap_h: float = 11.0,
) -> tuple[str, str]:
    """Draw a column interrupted by a drafted double zig-zag rift."""
    rng = make_rng(seed_key + "_break")
    # Lower body from y_break_low down to y_zero
    defs1, body1 = draw_hatched_rect(
        f"{clip_prefix}_lo", x, y_break_low, w, y_zero - y_break_low,
        color, recipe_name, theme, seed_key + "_lo", amp=0.55
    )
    # Upper cap from y_cap_top down to y_cap_top + cap_h
    defs2, body2 = draw_hatched_rect(
        f"{clip_prefix}_hi", x, y_cap_top, w, cap_h,
        color, recipe_name, theme, seed_key + "_hi", amp=0.50
    )

    # Erase horizontal edges at the rift with background-colored diagonal zig-zag mask & double rift ink
    bg = theme["bg"]
    y_hi_bot = y_cap_top + cap_h
    # Diagonal zig-zag wave helper
    def zig_pts(y_base: float) -> list[tuple[float, float]]:
        return [
            (x - 4.0, y_base + 2.8),
            (x + w * 0.24, y_base - 1.5),
            (x + w * 0.52, y_base + 2.6),
            (x + w * 0.78, y_base - 1.6),
            (x + w + 4.0, y_base + 1.8),
        ]

    top_z = zig_pts(y_hi_bot)
    bot_z = zig_pts(y_break_low)
    poly_pts = top_z + list(reversed(bot_z))
    poly_str = " ".join(f"{px:.2f},{py:.2f}" for px, py in poly_pts)
    rift_svg = (
        f'<polygon points="{poly_str}" fill="{bg}" stroke="none"/>'
        f'<path d="{wobble_curve(top_z, rng, amp=0.25)}" fill="none" stroke="{color}" stroke-width="1.35" stroke-opacity="0.88" stroke-linecap="round"/>'
        f'<path d="{wobble_curve(bot_z, rng, amp=0.25)}" fill="none" stroke="{color}" stroke-width="1.35" stroke-opacity="0.88" stroke-linecap="round"/>'
    )
    return defs1 + defs2, body1 + "\n" + body2 + "\n" + rift_svg


def draw_legend_swatch(
    clip_id: str, x: float, y: float, color: str, recipe_name: str, theme: dict[str, str]
) -> tuple[str, str]:
    return draw_hatched_rect(
        clip_id, x, y, 16.0, 11.0, color, recipe_name, theme, f"swatch_{clip_id}",
        amp=0.20, pad=3.0, stroke_scale=0.80, contour_width=1.15
    )


def paper_filter_defs(theme: dict[str, str]) -> str:
    # Subtle fine archival grain; restrained slope keeps text razor-sharp and PNGs compact
    slope = "0.020" if theme["is_dark"] == "1" else "0.022"
    return f"""
    <filter id="paper-tooth" x="0%" y="0%" width="100%" height="100%">
      <feTurbulence type="fractalNoise" baseFrequency="0.58" numOctaves="2" seed="17" result="noise"/>
      <feColorMatrix type="saturate" values="0" in="noise" result="gray"/>
      <feComponentTransfer in="gray" result="faint">
        <feFuncA type="linear" slope="{slope}"/>
      </feComponentTransfer>
    </filter>
    """


def plate_chrome(
    w: int, h: int, theme: dict[str, str],
    title: str, subtitle: str, folio: str, footer_left: str, footer_right: str
) -> str:
    fr = theme["frame"]
    ink1 = theme["ink_1"]
    ink2 = theme["ink_2"]
    ink3 = theme["ink_3"]
    bg = theme["bg"]
    # Corner registration ticks (6px outside inner border)
    ticks = [
        (12, 16, 6, 16), (16, 12, 16, 6),
        (w - 12, 16, w - 6, 16), (w - 16, 12, w - 16, 6),
        (12, h - 16, 6, h - 16), (16, h - 12, 16, h - 6),
        (w - 12, h - 16, w - 6, h - 16), (w - 16, h - 12, w - 16, h - 6),
    ]
    tick_svg = "".join(
        f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}" stroke="{fr}" stroke-width="0.9"/>'
        for a, b, c, d in ticks
    )
    footer_y_line = h - 38
    footer_y_text = h - 22
    return f"""
    <rect x="0" y="0" width="{w}" height="{h}" fill="{bg}"/>
    <rect x="0" y="0" width="{w}" height="{h}" filter="url(#paper-tooth)" opacity="{theme['paper_opacity']}"/>
    <rect x="12" y="12" width="{w - 24}" height="{h - 24}" fill="none" stroke="{fr}" stroke-width="1.1"/>
    <rect x="16" y="16" width="{w - 32}" height="{h - 32}" fill="none" stroke="{fr}" stroke-width="0.65"/>
    {tick_svg}

    <text x="34" y="45" font-family="{FONT_SERIF}" font-size="19.5" font-weight="700" fill="{ink1}" letter-spacing="-0.01em">{esc(title)}</text>
    <text x="34" y="65" font-family="{FONT_SANS}" font-size="11.5" font-weight="400" fill="{ink2}">{esc(subtitle)}</text>

    <g transform="translate({w - 34}, 43)">
      <text x="0" y="0" text-anchor="end" font-family="{FONT_MONO}" font-size="10" font-weight="600" fill="{ink3}" letter-spacing="0.08em">{esc(folio)}</text>
      <line x1="{max(-190, -int(len(folio) * 8.4))}" y1="6" x2="0" y2="6" stroke="{fr}" stroke-width="1.0"/>
    </g>

    <line x1="32" y1="{footer_y_line}" x2="{w - 32}" y2="{footer_y_line}" stroke="{fr}" stroke-width="0.75"/>
    <text x="34" y="{footer_y_text}" font-family="{FONT_SANS}" font-size="9.6" fill="{ink3}">{esc(footer_left)}</text>
    <text x="{w - 34}" y="{footer_y_text}" text-anchor="end" font-family="{FONT_SANS}" font-size="9.6" font-style="italic" fill="{ink3}">{esc(footer_right)}</text>
    """


def ceil_nice_step(val: float, step: float) -> float:
    return math.ceil(val / step - 1e-9) * step


def short_cpu_label(cpu_raw: str) -> str:
    s = " ".join(cpu_raw.split())
    return s.replace(" Processor", "")


def build_plate1_svg(data: dict[str, Any], theme_name: str) -> str:
    W, H = 960, 580
    theme = THEMES[theme_name]
    meta = data["meta"]
    gen = data["general_25calls_sec"]

    external = list(gen["external"])
    baseline = gen["baseline"]
    ghost = gen["historical_2013_ghost"]
    repo_items = sorted(list(gen["repo_edition2"]), key=lambda d: d["seconds"])

    t_ntl = float(baseline["seconds"])
    go_item = next((x for x in external if x["category"] == "go"), None)
    t_go = float(go_item["seconds"]) if go_item else 0.0

    # Dynamic scale-skew rule
    all_normal = [x["seconds"] for x in external + repo_items + [baseline, ghost] if x["seconds"] <= 2.4 * t_ntl]
    t_non_outlier_max = max(all_normal) if all_normal else t_ntl * 2.0
    y_cap = ceil_nice_step(max(1.40, t_non_outlier_max * 1.12), 0.20)
    y_ticks = [round(i * 0.20, 2) for i in range(int(round(y_cap / 0.20)) + 1)]

    # Plot coordinates
    plot_left = 64.0
    plot_right = 926.0
    y_top = 152.0
    y_zero = 468.0
    plot_h = y_zero - y_top

    def y_of(sec: float) -> float:
        return y_zero - (sec / y_cap) * plot_h

    # Check if any repo item is broken (> y_cap * 1.02)
    broken_ids = {x["id"] for x in repo_items if x["seconds"] > y_cap * 1.02}

    # Horizontal column layout: 2 ext + 1 base + 1 ghost + N repo
    # Carefully tuned for 13 columns with crisp non-overlapping 2-line labels
    n_repo = len(repo_items)
    has_broken = len(broken_ids) > 0

    za_col_w = 45.0
    za_gap = 12.0
    za_pad = 10.0
    za_w = za_pad * 2 + za_col_w * 2 + za_gap  # 122

    zb_col_w = 48.0
    zb_pad = 9.0
    zb_w = zb_pad * 2 + zb_col_w  # 66

    ghost_w = 44.0
    ghost_spacer = 14.0
    repo_col_w = 42.0 if n_repo >= 10 else 43.0
    repo_gap = 11.5 if n_repo <= 9 else 10.5
    extra_broken_gap = 14.0 if has_broken else 0.0
    zc_pad = 9.0
    zc_w = zc_pad * 2 + ghost_w + ghost_spacer + n_repo * repo_col_w + (n_repo - 1) * repo_gap + extra_broken_gap

    inter_ab = 11.0
    inter_bc = 11.0
    total_w = za_w + inter_ab + zb_w + inter_bc + zc_w
    start_x = plot_left + (plot_right - plot_left - total_w) * 0.5

    # Zone X spans
    za_x0 = start_x
    za_x1 = za_x0 + za_w
    zb_x0 = za_x1 + inter_ab
    zb_x1 = zb_x0 + zb_w
    zc_x0 = zb_x1 + inter_bc
    zc_x1 = zc_x0 + zc_w

    # Build column descriptors
    cols: list[dict[str, Any]] = []
    cx = za_x0 + za_pad
    for item in external:
        cols.append({**item, "x": cx, "w": za_col_w, "zone": "A"})
        cx += za_col_w + za_gap

    cols.append({**baseline, "category": "base", "x": zb_x0 + zb_pad, "w": zb_col_w, "zone": "B"})

    cx = zc_x0 + zc_pad
    cols.append({**ghost, "category": "ghost", "x": cx, "w": ghost_w, "zone": "C_ghost"})
    cx += ghost_w + ghost_spacer
    for idx, item in enumerate(repo_items):
        if item["id"] in broken_ids and idx > 0:
            cx += extra_broken_gap
        cols.append({**item, "x": cx, "w": repo_col_w, "zone": "C"})
        cx += repo_col_w + repo_gap

    defs: list[str] = [paper_filter_defs(theme)]
    body: list[str] = []

    # Zone backdrop tints (A and subtle divider B/C)
    body.append(
        f'<rect x="{za_x0:.1f}" y="122" width="{za_w:.1f}" height="{y_zero - 122:.1f}" '
        f'fill="{theme["bg_zone"]}" rx="2"/>'
    )
    body.append(
        f'<rect x="{zb_x0:.1f}" y="122" width="{zb_w:.1f}" height="{y_zero - 122:.1f}" '
        f'fill="{theme["bg_zone"]}" fill-opacity="0.55" rx="2"/>'
    )

    # Vertical dashed zone separators
    for sx in (za_x1 + inter_ab * 0.5, zb_x1 + inter_bc * 0.5):
        body.append(
            f'<line x1="{sx:.1f}" y1="124" x2="{sx:.1f}" y2="{y_zero + 40:.1f}" '
            f'stroke="{theme["frame"]}" stroke-width="1.0" stroke-dasharray="3.5 3.5"/>'
        )
    # Thin subtle spacer right after ghost column
    ghost_sep_x = zc_x0 + zc_pad + ghost_w + ghost_spacer * 0.5
    body.append(
        f'<line x1="{ghost_sep_x:.1f}" y1="148" x2="{ghost_sep_x:.1f}" y2="{y_zero:.1f}" '
        f'stroke="{theme["c_ghost"]}" stroke-width="0.7" stroke-opacity="0.32" stroke-dasharray="2.5 3"/>'
    )

    # Zone bracket headers
    def zone_header(x0: float, x1: float, label: str, color: str) -> str:
        mx = (x0 + x1) * 0.5
        return (
            f'<text x="{mx:.1f}" y="135" text-anchor="middle" font-family="{FONT_SANS}" '
            f'font-size="9.5" font-weight="700" fill="{color}" letter-spacing="0.06em">{esc(label)}</text>'
            f'<path d="M {x0 + 4:.1f},143 L {x0 + 4:.1f},139.5 L {x1 - 4:.1f},139.5 L {x1 - 4:.1f},143" '
            f'fill="none" stroke="{color}" stroke-width="0.75" stroke-opacity="0.55"/>'
        )

    body.append(zone_header(za_x0, za_x1, "ВНЕ РЕПО (STDLIB)", theme["ink_3"]))
    body.append(zone_header(zb_x0, zb_x1, "ЭТАЛОН", theme["c_base"]))
    body.append(zone_header(zc_x0, zc_x1, "РЕПОЗИТОРИЙ (EDITION 2 • ОСНОВНЫЕ 25/25 ✓)", theme["c_repo"]))

    # Faint horizontal measurement gridlines & Y ticks
    for tv in y_ticks:
        yy = y_of(tv)
        if tv > 0:
            body.append(
                f'<line x1="{plot_left:.1f}" y1="{yy:.2f}" x2="{plot_right:.1f}" y2="{yy:.2f}" '
                f'stroke="{theme["grid"]}" stroke-width="0.8"/>'
            )
        lbl = f"{tv:.1f}" if tv > 0 else "0.0"
        body.append(
            f'<text x="{plot_left - 8:.1f}" y="{yy + 3.5:.2f}" text-anchor="end" '
            f'font-family="{FONT_MONO}" font-size="10" fill="{theme["ink_3"]}">{lbl}</text>'
        )

    # Y-axis unit label
    body.append(
        f'<text x="{plot_left - 8:.1f}" y="{y_top - 10:.1f}" text-anchor="end" '
        f'font-family="{FONT_MONO}" font-size="10" font-weight="600" fill="{theme["ink_2"]}">сек</text>'
    )

    # Y axis wobbled line
    axis_rng = make_rng(f"p1_axes_{theme_name}")
    body.append(
        f'<path d="{wobble_line(plot_left, y_top - 4, plot_left, y_zero, axis_rng, amp=0.35)}" '
        f'stroke="{theme["ink_2"]}" stroke-width="1.2" fill="none"/>'
    )

    # Full-width horizontal NTL datum line (behind bars? slightly behind text, over grid)
    y_ntl = y_of(t_ntl)
    body.append(
        f'<line x1="{plot_left:.1f}" y1="{y_ntl:.2f}" x2="{plot_right:.1f}" y2="{y_ntl:.2f}" '
        f'stroke="{theme["c_base"]}" stroke-width="1.25" stroke-opacity="0.58" stroke-dasharray="6 4"/>'
    )

    # Columns
    color_map = {
        "repo": theme["c_repo"],
        "base": theme["c_base"],
        "go": theme["c_go"],
        "py": theme["c_py"],
        "special": theme["c_special"],
        "ghost": theme["c_ghost"],
        "fixed_cold": theme["c_exp"],
    }

    col_lookup: dict[str, dict[str, Any]] = {}
    for c in cols:
        cid = c["id"]
        col_lookup[cid] = c
        cat = c["category"]
        color = color_map[cat]
        sec = float(c["seconds"])
        x = c["x"]
        w = c["w"]
        mx = x + w * 0.5
        is_broken = cid in broken_ids

        if is_broken:
            y_cap_top = y_top + 10.0
            cap_h = 26.0
            y_break_low = y_cap_top + cap_h + 11.0
            d_svg, b_svg = draw_broken_column(
                f"p1_{cid}_{theme_name}", x, y_cap_top, y_zero, y_break_low, cap_h,
                w, color, cat, theme, f"p1_{cid}"
            )
            defs.append(d_svg)
            body.append(b_svg)
            crown_y = y_cap_top - 16.0
        else:
            if cat == "fixed_cold" and "exp_sec" in c and "precalc_sec" in c:
                exp_h = max(2.0, (float(c["exp_sec"]) / y_cap) * plot_h)
                pre_h = max(2.0, (float(c["precalc_sec"]) / y_cap) * plot_h)
                y_exp = y_zero - exp_h
                y_bar = y_exp - pre_h
                d_e, b_e = draw_hatched_rect(
                    f"p1_{cid}_exp_{theme_name}", x, y_exp, w, exp_h,
                    theme["c_exp"], "exp", theme, f"p1_{cid}_exp", amp=0.45
                )
                d_p, b_p = draw_hatched_rect(
                    f"p1_{cid}_pre_{theme_name}", x, y_bar, w, pre_h,
                    theme["c_pre"], "pre", theme, f"p1_{cid}_pre", amp=0.50
                )
                defs.extend([d_e, d_p])
                body.extend([b_e, b_p])
                crown_y = y_bar - 16.0
            else:
                bar_h = max(3.0, (sec / y_cap) * plot_h)
                y_bar = y_zero - bar_h
                d_svg, b_svg = draw_hatched_rect(
                    f"p1_{cid}_{theme_name}", x, y_bar, w, bar_h,
                    color, cat, theme, f"p1_{cid}", amp=0.55
                )
                defs.append(d_svg)
                body.append(b_svg)
                crown_y = y_bar - 16.0

        # Crown value + speedup ratio
        if cat == "go":
            sub_txt = f"{t_ntl / sec:.1f}× быстр."
        elif cid == "ntl_power":
            sub_txt = "эталон"
        elif cat == "ghost":
            sub_txt = "0/25 ✗"
        else:
            sub_txt = f"{sec / t_ntl:.2f}×"

        val_txt = f"{sec:.3f}" if sec < 10.0 else f"{sec:.2f}"
        val_color = theme["c_ghost"] if cat == "ghost" else (theme["c_special"] if is_broken else theme["ink_1"])
        sub_col = theme["c_base"] if cid == "ntl_power" else (
            theme["c_ghost"] if cat == "ghost" else (theme["c_go"] if cat == "go" else theme["ink_3"])
        )
        halo_fill = theme["bg_zone"] if c["zone"] == "A" else theme["bg"]
        halo_w = 46.0 if cat == "go" else 36.0
        if cat == "fixed_cold":
            # Subtle inner split divider emphasis already drawn by stacked rect contours
            pass
        body.append(
            f'<rect x="{mx - halo_w * 0.5:.1f}" y="{crown_y - 9.0:.1f}" width="{halo_w:.1f}" height="22.0" '
            f'rx="2" fill="{halo_fill}" fill-opacity="0.92"/>'
        )
        body.append(
            f'<text x="{mx:.1f}" y="{crown_y:.1f}" text-anchor="middle" '
            f'font-family="{FONT_MONO}" font-size="9.6" font-weight="700" fill="{val_color}">{val_txt}</text>'
        )
        body.append(
            f'<text x="{mx:.1f}" y="{crown_y + 11.0:.1f}" text-anchor="middle" '
            f'font-family="{FONT_MONO}" font-size="9.0" font-weight="500" fill="{sub_col}">{esc(sub_txt)}</text>'
        )

        # Horizontal 2-line X-axis label (NO rotation!)
        body.append(
            f'<text x="{mx:.1f}" y="{y_zero + 16:.1f}" text-anchor="middle" '
            f'font-family="{FONT_SANS}" font-size="8.8" fill="{theme["ink_3"]}">{esc(c["label_top"])}</text>'
        )
        lbl2_col = theme["c_ghost"] if cat == "ghost" else (theme["c_exp"] if cat == "fixed_cold" else theme["ink_2"])
        body.append(
            f'<text x="{mx:.1f}" y="{y_zero + 29:.1f}" text-anchor="middle" '
            f'font-family="{FONT_COND}" font-size="10.0" font-weight="600" fill="{lbl2_col}">{esc(c["label_bottom"])}</text>'
        )

    # Double-ruled baseline axis at y_zero
    body.append(
        f'<path d="{wobble_line(plot_left - 2, y_zero, plot_right + 2, y_zero, axis_rng, amp=0.35)}" '
        f'stroke="{theme["ink_1"]}" stroke-width="1.4" fill="none"/>'
    )
    body.append(
        f'<path d="{wobble_line(plot_left - 2, y_zero + 2.0, plot_right + 2, y_zero + 2.0, axis_rng, amp=0.25)}" '
        f'stroke="{theme["ink_3"]}" stroke-width="0.6" stroke-opacity="0.55" fill="none"/>'
    )

    # Right-side NTL datum tag (with crisp bordered pill backing over hatch)
    ntl_tag = f"1.00× NTL ({t_ntl:.3f} с)"
    tag_w = 118.0
    body.append(
        f'<rect x="{plot_right - tag_w - 2:.1f}" y="{y_ntl - 18:.1f}" width="{tag_w:.1f}" height="15" '
        f'fill="{theme["bg"]}" fill-opacity="0.96" stroke="{theme["c_base"]}" stroke-width="0.65" stroke-opacity="0.40" rx="2"/>'
    )
    body.append(
        f'<text x="{plot_right - 6:.1f}" y="{y_ntl - 7.3:.1f}" text-anchor="end" '
        f'font-family="{FONT_MONO}" font-size="9.2" font-weight="600" fill="{theme["c_base"]}">{esc(ntl_tag)}</text>'
    )

    # Crisp monograph margin annotations with leader lines
    # 1. Go annotation
    if go_item and "go_big_exp" in col_lookup:
        gc = col_lookup["go_big_exp"]
        gx = gc["x"] + gc["w"] * 0.5
        gy_top = y_of(t_go) - 27
        tx, ty = gx + 14, y_top + 66
        body.append(
            f'<path d="M {gx:.1f},{gy_top:.1f} L {gx:.1f},{ty + 18:.1f} L {tx - 4:.1f},{ty + 10:.1f}" '
            f'fill="none" stroke="{theme["c_go"]}" stroke-width="0.95" stroke-opacity="0.78"/>'
            f'<circle cx="{gx:.1f}" cy="{gy_top:.1f}" r="1.8" fill="{theme["c_go"]}"/>'
            f'<text x="{tx:.1f}" y="{ty:.1f}" font-family="{FONT_SERIF}" font-size="9.6" font-style="italic" fill="{theme["c_go"]}">REDC + asm</text>'
            f'<text x="{tx:.1f}" y="{ty + 11.5:.1f}" font-family="{FONT_SANS}" font-size="9.0" fill="{theme["ink_2"]}">{t_ntl / t_go:.1f}× быстрее NTL</text>'
        )

    # 2. Ghost 2013 limali callout
    if "limali_2013_bug" in col_lookup:
        hc = col_lookup["limali_2013_bug"]
        hx = hc["x"] + hc["w"] * 0.5
        hy = y_of(float(hc["seconds"])) - 28
        fc = col_lookup.get("limali_ed2_cold")
        if fc:
            fx = fc["x"] + fc["w"] * 0.5
            fy = y_of(float(fc["seconds"])) - 27
            f_sec = float(fc["seconds"])
            box_w = 212.0
            box_x = hx - 14.0
            box_y = y_top + 11.0
            box_right = box_x + box_w
            box_mid_y = box_y + 15.5
            body.append(
                f'<path d="M {hx:.1f},{hy:.1f} L {hx:.1f},{y_top + 42:.1f}" '
                f'fill="none" stroke="{theme["c_ghost"]}" stroke-width="0.95" stroke-dasharray="2.5 2"/>'
                f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="1.9" fill="{theme["c_ghost"]}"/>'
                f'<path d="M {fx:.1f},{fy:.1f} L {fx:.1f},{box_mid_y:.1f} L {box_right:.1f},{box_mid_y:.1f}" '
                f'fill="none" stroke="{theme["c_exp"]}" stroke-width="0.90" stroke-opacity="0.72"/>'
                f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="1.9" fill="{theme["c_exp"]}"/>'
                f'<rect x="{box_x:.1f}" y="{box_y:.1f}" width="{box_w:.1f}" height="31" rx="2" '
                f'fill="{theme["bg"]}" fill-opacity="0.95" stroke="{theme["c_ghost"]}" stroke-width="0.7" stroke-opacity="0.45"/>'
                f'<text x="{hx - 7:.1f}" y="{y_top + 23.5:.1f}" font-family="{FONT_SERIF}" font-size="9.4" font-style="italic" fill="{theme["c_ghost"]}">Баг 2013: считал mod 2¹⁰²⁴</text>'
                f'<text x="{hx - 7:.1f}" y="{y_top + 35.5:.1f}" font-family="{FONT_SANS}" font-size="9.0" fill="{theme["ink_2"]}">Ed. 2: limali† {f_sec:.3f} с (25/25) → Табл. II</text>'
            )
        else:
            body.append(
                f'<path d="M {hx:.1f},{hy:.1f} L {hx:.1f},{y_top + 43:.1f}" '
                f'fill="none" stroke="{theme["c_ghost"]}" stroke-width="0.95" stroke-dasharray="2.5 2"/>'
                f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="1.9" fill="{theme["c_ghost"]}"/>'
                f'<rect x="{hx - 14:.1f}" y="{y_top + 11:.1f}" width="174" height="31" rx="2" '
                f'fill="{theme["bg"]}" fill-opacity="0.94" stroke="{theme["c_ghost"]}" stroke-width="0.7" stroke-opacity="0.45"/>'
                f'<text x="{hx - 7:.1f}" y="{y_top + 23.5:.1f}" font-family="{FONT_SERIF}" font-size="9.4" font-style="italic" fill="{theme["c_ghost"]}">Баг 2013: считал mod 2¹⁰²⁴</text>'
                f'<text x="{hx - 7:.1f}" y="{y_top + 35.5:.1f}" font-family="{FONT_SANS}" font-size="9.0" fill="{theme["ink_2"]}">в Ed. 2 исправлен → Табл. II</text>'
            )

    # 3. Ilona::Montgomeri ladder note (placed cleanly in open space above 0.643..0.651 cluster)
    if "ilona_montgomeri" in col_lookup:
        mc = col_lookup["ilona_montgomeri"]
        mx_c = mc["x"] + mc["w"] * 0.5
        my_bar = y_of(float(mc["seconds"]))
        box_x = mc["x"] - 178
        box_y = y_top + 60
        body.append(
            f'<path d="M {mx_c - 6:.1f},{my_bar - 27:.1f} L {mx_c - 6:.1f},{box_y + 15:.1f} L {box_x + 158:.1f},{box_y + 15:.1f}" '
            f'fill="none" stroke="{theme["c_special"]}" stroke-width="0.9" stroke-opacity="0.75"/>'
            f'<circle cx="{mx_c - 6:.1f}" cy="{my_bar - 27:.1f}" r="1.8" fill="{theme["c_special"]}"/>'
            f'<rect x="{box_x:.1f}" y="{box_y:.1f}" width="158" height="30" rx="2" '
            f'fill="{theme["bg"]}" fill-opacity="0.94" stroke="{theme["c_special"]}" stroke-width="0.65" stroke-opacity="0.42"/>'
            f'<text x="{box_x + 7:.1f}" y="{box_y + 12.5:.1f}" font-family="{FONT_SERIF}" font-size="9.2" font-style="italic" fill="{theme["c_special"]}">лестница Монтгомери</text>'
            f'<text x="{box_x + 7:.1f}" y="{box_y + 24.0:.1f}" font-family="{FONT_SANS}" font-size="9.0" fill="{theme["ink_2"]}">1 mul + 1 sqr/бит (НЕ REDC)</text>'
        )

    # 4. YGazaryan note (if unbroken, cleanly tucked below zone header bracket with L-leader)
    ygaz_hist = data.get("historical_2013_ygazaryan")
    if "ygazaryan_rtl" in col_lookup:
        yc = col_lookup["ygazaryan_rtl"]
        yx = yc["x"] + yc["w"] * 0.5
        if "ygazaryan_rtl" in broken_ids:
            ny = y_top + 48
            body.append(
                f'<text x="{yx - 18:.1f}" y="{ny:.1f}" text-anchor="end" font-family="{FONT_SERIF}" font-size="9.2" '
                f'font-style="italic" fill="{theme["c_special"]}">разрыв оси</text>'
                f'<text x="{yx - 18:.1f}" y="{ny + 11:.1f}" text-anchor="end" font-family="{FONT_SANS}" font-size="9.0" '
                f'fill="{theme["ink_2"]}">инверсия в цикле</text>'
            )
        elif ygaz_hist:
            h_sec = float(ygaz_hist["seconds"])
            cur_sec = float(yc["seconds"])
            yy_bar = y_of(cur_sec)
            box_w = 128.0
            box_x = yc["x"] - box_w - 14.0
            box_y = y_top + 11.0
            body.append(
                f'<path d="M {yc["x"]:.1f},{yy_bar + 12:.1f} L {box_x + box_w + 7:.1f},{yy_bar + 12:.1f} L {box_x + box_w + 7:.1f},{box_y + 15.5:.1f} L {box_x + box_w:.1f},{box_y + 15.5:.1f}" '
                f'fill="none" stroke="{theme["c_special"]}" stroke-width="0.9" stroke-opacity="0.72"/>'
                f'<circle cx="{yc["x"]:.1f}" cy="{yy_bar + 12:.1f}" r="1.8" fill="{theme["c_special"]}"/>'
                f'<rect x="{box_x:.1f}" y="{box_y:.1f}" width="{box_w:.1f}" height="31" rx="2" '
                f'fill="{theme["bg"]}" fill-opacity="0.94" stroke="{theme["c_special"]}" stroke-width="0.65" stroke-opacity="0.42"/>'
                f'<text x="{box_x + box_w * 0.5:.1f}" y="{box_y + 12.5:.1f}" text-anchor="middle" font-family="{FONT_SERIF}" font-size="9.1" font-style="italic" fill="{theme["c_special"]}">Ed. 2: inv() за циклом</text>'
                f'<text x="{box_x + box_w * 0.5:.1f}" y="{box_y + 24.5:.1f}" text-anchor="middle" font-family="{FONT_SANS}" font-size="9.0" fill="{theme["ink_2"]}">до: {h_sec:.2f} с ({h_sec / cur_sec:.1f}×)</text>'
            )

    # Legend bar (y = 89) with actual mini-hatched SVG swatches!
    legend_items = [
        ("go", theme["c_go"], "Go (REDC + asm)"),
        ("py", theme["c_py"], "Python (без REDC)"),
        ("base", theme["c_base"], "NTL c_lip"),
        ("repo", theme["c_repo"], "Репо Ed. 2"),
        ("special", theme["c_special"], "Лестница / NAF"),
        ("ghost", theme["c_ghost"], "limali 2013 (0/25)"),
        ("split_cold", theme["c_exp"], "limali†: precalc + exp"),
    ]
    lx = 34.0
    ly = 89.0
    for idx, (rec, col, lbl) in enumerate(legend_items):
        if rec == "split_cold":
            d_s1, b_s1 = draw_hatched_rect(
                f"p1_leg_{idx}_p_{theme_name}", lx, ly, 16.0, 5.5,
                theme["c_pre"], "pre", theme, f"swatch_p1_pre_{idx}",
                amp=0.15, pad=2.0, stroke_scale=0.72, contour_width=1.0
            )
            d_s2, b_s2 = draw_hatched_rect(
                f"p1_leg_{idx}_e_{theme_name}", lx, ly + 5.5, 16.0, 5.5,
                theme["c_exp"], "exp", theme, f"swatch_p1_exp_{idx}",
                amp=0.15, pad=2.0, stroke_scale=0.72, contour_width=1.0
            )
            defs.extend([d_s1, d_s2])
            body.extend([b_s1, b_s2])
        else:
            d_s, b_s = draw_legend_swatch(f"p1_leg_{idx}_{theme_name}", lx, ly, col, rec, theme)
            defs.append(d_s)
            body.append(b_s)
        body.append(
            f'<text x="{lx + 21:.1f}" y="{ly + 9.1:.1f}" font-family="{FONT_SANS}" font-size="9.5" fill="{theme["ink_2"]}">{esc(lbl)}</text>'
        )
        lx += 21.0 + len(lbl) * 5.65 + 13.0

    # Minor note for Shamir* and limali†
    cpu_short = short_cpu_label(meta["cpu"])
    footer_left = (
        f"{cpu_short} • MSVC {meta.get('msvc_short', '/O2 x64')} • seed={meta['seed']} • "
        f"*Shamir — 4-част. radix-split • †limali Ed. 2 cold (precalc + exp, 25/25 ✓)"
    )
    footer_right = "См. Табл. II для методов с фиксированным основанием"

    chrome = plate_chrome(
        W, H, theme,
        title="Общие методы: одиночный вызов xⁿ mod p (2048 бит, 25 вызовов)",
        subtitle="Время 25 вызовов (5 оснований × 5 экспонент) • меньше = быстрее • все основные методы Edition 2: 25/25 ✓",
        folio="ТАБЛ. I • 2048-BIT • ED. 2",
        footer_left=footer_left,
        footer_right=footer_right,
    )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
        f'<defs>{"".join(defs)}</defs>\n'
        f'{chrome}\n'
        f'{"".join(body)}\n'
        f'</svg>'
    )


def build_plate2_svg(data: dict[str, Any], theme_name: str) -> str:
    W, H = 960, 540
    theme = THEMES[theme_name]
    meta = data["meta"]
    gen = data["general_25calls_sec"]
    fb_list = data["fixed_base_ms_per_call"]

    t_ntl_ms = float(gen["baseline"]["ms_per_call"])
    go_item = next((x for x in gen["external"] if x["category"] == "go"), None)
    t_go_ms = float(go_item["ms_per_call"]) if go_item else 0.0

    # Shared Y scale (ms per single call)
    max_n5 = max(float(x["precalc_ms"]) / 5.0 + float(x["exp_only_ms"]) for x in fb_list)
    y_cap_ms = ceil_nice_step(max(35.0, t_ntl_ms * 1.72, max_n5 * 1.24), 5.0)
    y_ticks = [i * 5.0 for i in range(int(round(y_cap_ms / 5.0)) + 1)]

    # Geometry: Shared-Y diptych
    pa_left, pa_right = 66.0, 546.0
    pb_left, pb_right = 582.0, 926.0
    y_top, y_zero = 144.0, 434.0
    plot_h = y_zero - y_top

    def y_of(ms: float) -> float:
        return y_zero - (ms / y_cap_ms) * plot_h

    def x_log_of(n_val: float) -> float:
        return pb_left + (math.log10(n_val) / 2.0) * (pb_right - pb_left)

    defs: list[str] = [
        paper_filter_defs(theme),
        f'<clipPath id="pb_clip_{theme_name}"><rect x="{pb_left:.1f}" y="{y_top:.1f}" width="{pb_right - pb_left:.1f}" height="{plot_h:.1f}"/></clipPath>',
    ]
    body: list[str] = []

    # Subtle bg tint for Panel B winning zone (below NTL datum line)
    y_ntl = y_of(t_ntl_ms)
    y_go = y_of(t_go_ms)
    body.append(
        f'<rect x="{pb_left:.1f}" y="{y_ntl:.2f}" width="{pb_right - pb_left:.1f}" height="{y_zero - y_ntl:.2f}" '
        f'fill="{theme["win_fill"]}" fill-opacity="{theme["win_opacity"]}"/>'
    )
    body.append(
        f'<text x="{pb_left + 8:.1f}" y="{y_zero - 7:.1f}" font-family="{FONT_SERIF}" '
        f'font-size="9.5" font-style="italic" fill="{theme["c_go"]}" fill-opacity="0.88">быстрее NTL::power</text>'
    )

    # Panel titles
    body.append(
        f'<text x="{pa_left:.1f}" y="129" font-family="{FONT_SANS}" font-size="10.8" font-weight="700" fill="{theme["ink_1"]}">'
        f'А. Структура стоимости вызова (N = 1, 5, ∞)</text>'
    )
    body.append(
        f'<text x="{pb_left:.1f}" y="129" font-family="{FONT_SANS}" font-size="10.8" font-weight="700" fill="{theme["ink_1"]}">'
        f'Б. Кривые окупаемости по числу вызовов N</text>'
    )

    # Shared Y-axis horizontal gridlines spanning both panels
    for tv in y_ticks:
        yy = y_of(tv)
        if tv > 0:
            body.append(
                f'<line x1="{pa_left:.1f}" y1="{yy:.2f}" x2="{pa_right:.1f}" y2="{yy:.2f}" '
                f'stroke="{theme["grid"]}" stroke-width="0.8"/>'
                f'<line x1="{pb_left:.1f}" y1="{yy:.2f}" x2="{pb_right:.1f}" y2="{yy:.2f}" '
                f'stroke="{theme["grid"]}" stroke-width="0.8"/>'
            )
        body.append(
            f'<text x="{pa_left - 8:.1f}" y="{yy + 3.5:.2f}" text-anchor="end" '
            f'font-family="{FONT_MONO}" font-size="10" fill="{theme["ink_3"]}">{int(tv)}</text>'
        )

    body.append(
        f'<text x="{pa_left - 8:.1f}" y="{y_top - 10:.1f}" text-anchor="end" '
        f'font-family="{FONT_MONO}" font-size="10" font-weight="600" fill="{theme["ink_2"]}">мс</text>'
    )

    # Panel B X-axis vertical hairline ticks
    for n_tick in (1, 2, 5, 10, 25, 100):
        xt = x_log_of(float(n_tick))
        body.append(
            f'<line x1="{xt:.2f}" y1="{y_top:.1f}" x2="{xt:.2f}" y2="{y_zero:.1f}" '
            f'stroke="{theme["grid"]}" stroke-width="0.7" stroke-dasharray="2.5 3"/>'
        )
        body.append(
            f'<text x="{xt:.2f}" y="{y_zero + 15:.1f}" text-anchor="middle" '
            f'font-family="{FONT_MONO}" font-size="9.8" fill="{theme["ink_3"]}">{n_tick}</text>'
        )
    body.append(
        f'<text x="{(pb_left + pb_right) * 0.5:.1f}" y="{y_zero + 32:.1f}" text-anchor="middle" '
        f'font-family="{FONT_SANS}" font-size="10.0" fill="{theme["ink_2"]}">число вызовов N (лог. шкала)</text>'
    )

    # Wobbled vertical divider between Panel A and Panel B + axes
    ax_rng = make_rng(f"p2_axes_{theme_name}")
    body.append(
        f'<path d="{wobble_line(pa_left, y_top - 4, pa_left, y_zero, ax_rng, amp=0.35)}" '
        f'stroke="{theme["ink_2"]}" stroke-width="1.2" fill="none"/>'
    )
    body.append(
        f'<path d="{wobble_line(pb_left, y_top - 4, pb_left, y_zero, ax_rng, amp=0.35)}" '
        f'stroke="{theme["ink_2"]}" stroke-width="1.0" stroke-opacity="0.75" fill="none"/>'
    )

    # Faint continuous datum bridge across BOTH panels (NTL & Go)
    body.append(
        f'<line x1="{pa_left:.1f}" y1="{y_ntl:.2f}" x2="{pb_right:.1f}" y2="{y_ntl:.2f}" '
        f'stroke="{theme["c_base"]}" stroke-width="1.3" stroke-opacity="0.62" stroke-dasharray="6 4"/>'
    )
    if t_go_ms > 0:
        body.append(
            f'<line x1="{pa_left:.1f}" y1="{y_go:.2f}" x2="{pb_right:.1f}" y2="{y_go:.2f}" '
            f'stroke="{theme["c_go"]}" stroke-width="1.35" stroke-opacity="0.78" stroke-dasharray="2.5 3.5"/>'
        )

    # Panel A: 3 groups x 3 stacked bars (N=1, N=5, N→∞)
    grp_w = 132.0
    grp_gap = 28.0
    total_pa_w = grp_w * len(fb_list) + grp_gap * (len(fb_list) - 1)
    gx0 = pa_left + (pa_right - pa_left - total_pa_w) * 0.5
    bar_w = 34.0
    bar_gap = 15.0  # 3*34 + 2*15 = 132

    for gi, alg in enumerate(fb_list):
        aid = alg["id"]
        pre_ms = float(alg["precalc_ms"])
        exp_ms = float(alg["exp_only_ms"])
        group_left = gx0 + gi * (grp_w + grp_gap)

        ns = [("N=1", 1.0), ("N=5", 5.0), ("N→∞", math.inf)]
        for bi, (n_lbl, n_val) in enumerate(ns):
            bx = group_left + bi * (bar_w + bar_gap)
            bmx = bx + bar_w * 0.5
            pre_part = 0.0 if math.isinf(n_val) else pre_ms / n_val
            tot_ms = exp_ms + pre_part

            exp_h = max(2.0, (exp_ms / y_cap_ms) * plot_h)
            y_exp_top = y_zero - exp_h

            # Draw bottom exp() teal block
            d_e, b_e = draw_hatched_rect(
                f"p2_{aid}_{bi}_exp_{theme_name}", bx, y_exp_top, bar_w, exp_h,
                theme["c_exp"], "exp", theme, f"p2_{aid}_{bi}_exp", amp=0.45
            )
            defs.append(d_e)
            body.append(b_e)

            # Draw top precalc/N terracotta block (broken if total exceeds y_cap_ms * 1.02)
            if pre_part > 0.05:
                if tot_ms > y_cap_ms * 1.02:
                    # Broken terracotta cap starting above y_exp_top
                    y_cap_top = y_top + 10.0
                    cap_h = 22.0
                    y_break_low = y_cap_top + cap_h + 11.0
                    if y_exp_top <= y_break_low + 8.0:
                        # Fallback if exp itself is near ceiling
                        y_bar_top = y_top + 10.0
                        d_p, b_p = draw_hatched_rect(
                            f"p2_{aid}_{bi}_pre_{theme_name}", bx, y_bar_top, bar_w, max(6.0, y_exp_top - y_bar_top),
                            theme["c_pre"], "pre", theme, f"p2_{aid}_{bi}_pre", amp=0.45
                        )
                        defs.append(d_p)
                        body.append(b_p)
                        crown_y = y_bar_top - 7.0
                    else:
                        d_p, b_p = draw_broken_column(
                            f"p2_{aid}_{bi}_pre_{theme_name}", bx, y_cap_top, y_exp_top, y_break_low, cap_h,
                            bar_w, theme["c_pre"], "pre", theme, f"p2_{aid}_{bi}_pre"
                        )
                        defs.append(d_p)
                        body.append(b_p)
                        crown_y = y_cap_top - 7.0
                else:
                    pre_h = (pre_part / y_cap_ms) * plot_h
                    y_pre_top = y_exp_top - pre_h
                    d_p, b_p = draw_hatched_rect(
                        f"p2_{aid}_{bi}_pre_{theme_name}", bx, y_pre_top, bar_w, pre_h,
                        theme["c_pre"], "pre", theme, f"p2_{aid}_{bi}_pre", amp=0.45
                    )
                    defs.append(d_p)
                    body.append(b_p)
                    crown_y = y_pre_top - 6.0
            else:
                crown_y = y_exp_top - 15.0

            # Crown value label (always exact measured ms!)
            val_s = f"{tot_ms:.0f}" if tot_ms >= 100 else (f"{tot_ms:.1f}" if tot_ms < 20 else f"{tot_ms:.1f}")
            # Put subtle speedup tag on N→∞ column
            if math.isinf(n_val):
                spd = t_ntl_ms / exp_ms if exp_ms > 0 else 0.0
                body.append(
                    f'<rect x="{bmx - 19:.1f}" y="{crown_y - 10:.1f}" width="38" height="22" fill="{theme["bg"]}" fill-opacity="0.82" rx="1"/>'
                    f'<text x="{bmx:.1f}" y="{crown_y:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="{theme["ink_1"]}">{val_s}</text>'
                    f'<text x="{bmx:.1f}" y="{crown_y + 10.5:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.0" fill="{theme["c_exp"] if spd >= 1.0 else theme["ink_3"]}">{spd:.1f}×</text>'
                )
            else:
                body.append(
                    f'<rect x="{bmx - 19:.1f}" y="{crown_y - 10:.1f}" width="38" height="12" fill="{theme["bg"]}" fill-opacity="0.85" rx="1"/>'
                    f'<text x="{bmx:.1f}" y="{crown_y:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="{theme["ink_1"]}">{val_s}</text>'
                )

            # Sub-bar N label
            body.append(
                f'<text x="{bmx:.1f}" y="{y_zero + 14.5:.1f}" text-anchor="middle" '
                f'font-family="{FONT_MONO}" font-size="9.0" fill="{theme["ink_3"]}">{esc(n_lbl)}</text>'
            )

        # Group square bracket + title + params
        g_mid = group_left + grp_w * 0.5
        body.append(
            f'<path d="M {group_left + 2:.1f},{y_zero + 20:.1f} L {group_left + 2:.1f},{y_zero + 24.5:.1f} '
            f'L {group_left + grp_w - 2:.1f},{y_zero + 24.5:.1f} L {group_left + grp_w - 2:.1f},{y_zero + 20:.1f}" '
            f'fill="none" stroke="{theme["ink_3"]}" stroke-width="0.9"/>'
            f'<text x="{g_mid:.1f}" y="{y_zero + 39:.1f}" text-anchor="middle" font-family="{FONT_SANS}" '
            f'font-size="10.2" font-weight="700" fill="{theme["ink_1"]}">{esc(alg["name"])}</text>'
            f'<text x="{g_mid:.1f}" y="{y_zero + 51.5:.1f}" text-anchor="middle" font-family="{FONT_MONO}" '
            f'font-size="9.0" fill="{theme["ink_3"]}">{esc(alg["params"])}</text>'
        )

    # Panel B: continuous amortization curves
    style_cfg = {
        "solid": (theme["c_exp"], ""),
        "dashed": (theme["c_repo"], "7 3.5"),
        "dotted": (theme["c_special"], "2.5 3.2"),
    }

    curve_group: list[str] = []
    markers: list[dict[str, Any]] = []
    entry_notes: list[dict[str, Any]] = []
    right_notes: list[dict[str, Any]] = []

    for alg in fb_list:
        aid = alg["id"]
        pre_ms = float(alg["precalc_ms"])
        exp_ms = float(alg["exp_only_ms"])
        col, dash = style_cfg.get(alg.get("style", "solid"), (theme["c_exp"], ""))
        c_rng = make_rng(f"p2_curve_{aid}_{theme_name}")

        pts: list[tuple[float, float]] = []
        for k in range(60):
            n_val = 10.0 ** (2.0 * k / 59.0)
            ms = pre_ms / n_val + exp_ms
            pts.append((x_log_of(n_val), y_of(ms)))

        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        curve_group.append(
            f'<path d="{wobble_curve(pts, c_rng, amp=0.22)}" fill="none" stroke="{col}" '
            f'stroke-width="2.15"{dash_attr} stroke-linecap="round"/>'
        )

        # Check top entry clip
        cold_ms = pre_ms + exp_ms
        if cold_ms > y_cap_ms:
            # Find N where curve enters y_cap_ms
            n_enter = pre_ms / (y_cap_ms - exp_ms) if y_cap_ms > exp_ms else 1.0
            if 1.0 <= n_enter <= 100.0:
                entry_notes.append({
                    "id": aid, "short": alg.get("short_name", alg["name"].split()[0]),
                    "x": x_log_of(n_enter), "cold_ms": cold_ms, "color": col
                })

        # Break-even crossing vs NTL
        if exp_ms < t_ntl_ms:
            n_star = pre_ms / (t_ntl_ms - exp_ms)
            if n_star <= 1.0:
                markers.append({"id": aid, "n": 1.0, "y": y_of(cold_ms), "label": f"{alg.get('short_name', aid)}: с N=1", "color": col})
            elif n_star <= 100.0:
                n_ceil = int(math.ceil(n_star))
                markers.append({"id": aid, "n": n_star, "y": y_ntl, "label": f"{alg.get('short_name', aid)} N*={n_ceil}", "color": col})
            else:
                right_notes.append({"text": f"{alg.get('short_name', aid)} ({exp_ms:.1f} ms, N*={math.ceil(n_star)})", "y": y_of(pre_ms / 100.0 + exp_ms), "color": col})
        else:
            right_notes.append({"text": f"{alg.get('short_name', aid)} (≥ NTL)", "y": y_of(pre_ms / 100.0 + exp_ms), "color": col})

    body.append(f'<g clip-path="url(#pb_clip_{theme_name})">{"".join(curve_group)}</g>')

    # Entry arrows for clipped curves (de-overlapped horizontally)
    entry_notes.sort(key=lambda d: d["x"])
    last_ex = -999.0
    for idx, en in enumerate(entry_notes):
        ex = en["x"]
        lx = max(ex, last_ex + 76.0)
        lx = min(lx, pb_right - 40.0)
        ly = y_top + 11.0 + (idx % 2) * 12.0
        body.append(
            f'<path d="M {ex:.1f},{y_top + 1:.1f} L {ex:.1f},{y_top + 7:.1f}" stroke="{en["color"]}" stroke-width="1.1"/>'
            f'<polygon points="{ex - 3:.1f},{y_top + 1:.1f} {ex + 3:.1f},{y_top + 1:.1f} {ex:.1f},{y_top + 7:.1f}" fill="{en["color"]}"/>'
            f'<text x="{lx + 6:.1f}" y="{ly:.1f}" font-family="{FONT_MONO}" font-size="9.0" fill="{en["color"]}">↓{en["short"]} {en["cold_ms"]:.0f}ms</text>'
        )
        last_ex = lx

    # Break-even markers (explicit fanned slots so closely spaced crossings NEVER overlap curves or each other!)
    markers.sort(key=lambda d: d["n"])
    # Slots chosen in open whitespace relative to NTL line: (label_x, label_y, anchor)
    fan_slots = [
        (pb_left + 44.0, y_ntl - 74.0, "start"),   # earliest crossing (Yao) -> high above
        (pb_left + 68.0, y_ntl + 36.0, "start"),   # middle crossing (Lim-Lee) -> below-right
        (pb_left + 86.0, y_ntl - 46.0, "start"),   # latest crossing (Euclid) -> mid above-right
    ]
    for idx, mk in enumerate(markers):
        mx_p = x_log_of(mk["n"])
        my_p = mk["y"]
        if idx < len(fan_slots):
            lx, ly, anchor = fan_slots[idx]
        else:
            above = (idx % 2 == 0)
            lx = mx_p + 14.0
            ly = my_p + (-26.0 - (idx // 2) * 16.0 if above else 26.0 + (idx // 2) * 16.0)
            anchor = "start"
        lbl_text = f"{mk['label']} ({mk['n']:.2f})" if mk["n"] > 1.0 and mk["n"] < 5.0 else mk["label"]
        pill_w = max(78.0, len(lbl_text) * 5.55 + 10.0)
        pill_x = lx - 4.0 if anchor == "start" else lx - pill_w + 4.0
        # Angled drafting leader from circle center to pill edge
        target_x = pill_x if anchor == "start" else pill_x + pill_w
        mid_y = ly - 3.5
        body.append(
            f'<path d="M {mx_p:.1f},{my_p:.1f} L {mx_p:.1f},{mid_y:.1f} L {target_x:.1f},{mid_y:.1f}" '
            f'fill="none" stroke="{mk["color"]}" stroke-width="0.95" stroke-opacity="0.78"/>'
            f'<circle cx="{mx_p:.1f}" cy="{my_p:.1f}" r="4.0" fill="{theme["bg"]}" stroke="{mk["color"]}" stroke-width="2.0"/>'
            f'<rect x="{pill_x:.1f}" y="{ly - 10.0:.1f}" width="{pill_w:.1f}" height="13.5" rx="2" '
            f'fill="{theme["bg"]}" fill-opacity="0.94" stroke="{mk["color"]}" stroke-width="0.55" stroke-opacity="0.35"/>'
            f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" font-family="{FONT_MONO}" '
            f'font-size="9.0" font-weight="700" fill="{mk["color"]}">{esc(lbl_text)}</text>'
        )

    # Right-edge labels inside Panel B for NTL & Go datum lines (Russian units: мс)
    body.append(
        f'<rect x="{pb_right - 92:.1f}" y="{y_ntl - 16.5:.1f}" width="90" height="13.5" fill="{theme["bg"]}" fill-opacity="0.93" rx="1.5"/>'
        f'<text x="{pb_right - 4:.1f}" y="{y_ntl - 6.5:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="9.0" font-weight="600" fill="{theme["c_base"]}">NTL {t_ntl_ms:.1f} мс</text>'
    )
    if t_go_ms > 0:
        # Put Go label neatly BELOW its dotted line (clear open strip above y_zero) so it never collides with Yao curve!
        body.append(
            f'<rect x="{pb_right - 88:.1f}" y="{y_go + 2.5:.1f}" width="86" height="12.5" fill="{theme["bg"]}" fill-opacity="0.90" rx="1.5"/>'
            f'<text x="{pb_right - 4:.1f}" y="{y_go + 11.8:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="9.0" font-weight="600" fill="{theme["c_go"]}">Go {t_go_ms:.2f} мс</text>'
        )

    # Subtle N=100 asymptote tags for curves (cleanly above Euclid/Lim-Lee, cleanly below Yao)
    asym_items = sorted(
        [(float(a["exp_only_ms"]), a.get("short_name", a["id"]), style_cfg.get(a.get("style", "solid"), (theme["c_exp"], ""))[0], float(a["precalc_ms"]) / 100.0 + float(a["exp_only_ms"]))
         for a in fb_list],
        key=lambda t: t[3],
        reverse=True,
    )
    for idx, (exp_ms_v, sname, scol, val100) in enumerate(asym_items):
        ay = y_of(val100)
        if idx == 0:  # highest (Euclid)
            label_y = ay - 6.0
        elif idx == 1:  # middle (Lim-Lee)
            label_y = ay - 7.0
        else:  # lowest (Yao) -> sit neatly between Yao curve and Go dotted line
            label_y = ay + 11.5
        body.append(
            f'<text x="{pb_right - 4:.1f}" y="{label_y:.1f}" text-anchor="end" font-family="{FONT_MONO}" '
            f'font-size="9.0" font-weight="600" fill="{scol}" fill-opacity="0.94">{esc(sname)} ≈{exp_ms_v:.1f}</text>'
        )

    # Double-ruled baseline axes across both panels
    body.append(
        f'<path d="{wobble_line(pa_left - 2, y_zero, pa_right + 2, y_zero, ax_rng, amp=0.35)}" stroke="{theme["ink_1"]}" stroke-width="1.35" fill="none"/>'
        f'<path d="{wobble_line(pb_left - 2, y_zero, pb_right + 2, y_zero, ax_rng, amp=0.35)}" stroke="{theme["ink_1"]}" stroke-width="1.35" fill="none"/>'
    )

    # Right notes near N=100 for curves (skip if close to NTL/Go label)
    for idx, rn in enumerate(right_notes):
        ry = max(y_top + 14, min(y_zero - 26, rn["y"] - 6))
        body.append(
            f'<rect x="{pb_right - 122:.1f}" y="{ry - 9.5:.1f}" width="119" height="12.5" fill="{theme["bg"]}" fill-opacity="0.88" rx="1.5"/>'
            f'<text x="{pb_right - 4:.1f}" y="{ry:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="9.0" fill="{rn["color"]}">{esc(rn["text"])}</text>'
        )

    # Legend bar (y=83..105)
    lx = 36.0
    ly = 88.0
    d_e, b_e = draw_legend_swatch(f"p2_leg_exp_{theme_name}", lx, ly, theme["c_exp"], "exp", theme)
    defs.append(d_e); body.append(b_e)
    body.append(f'<text x="{lx + 22:.1f}" y="{ly + 9.2:.1f}" font-family="{FONT_SANS}" font-size="9.9" fill="{theme["ink_2"]}">exp() онлайн</text>')
    lx += 108.0

    d_p, b_p = draw_legend_swatch(f"p2_leg_pre_{theme_name}", lx, ly, theme["c_pre"], "pre", theme)
    defs.append(d_p); body.append(b_p)
    body.append(f'<text x="{lx + 22:.1f}" y="{ly + 9.2:.1f}" font-family="{FONT_SANS}" font-size="9.9" fill="{theme["ink_2"]}">precalc / N</text>')
    lx += 98.0

    # Line swatches for curves
    line_swatches = [
        (theme["c_exp"], "", "Lim–Lee"),
        (theme["c_repo"], "6 3", "Yao"),
        (theme["c_special"], "2.5 3", "Euclid"),
        (theme["c_base"], "6 4", "NTL эталон"),
        (theme["c_go"], "2.5 3.5", "Go (REDC)"),
    ]
    for col, dash, lbl in line_swatches:
        da = f' stroke-dasharray="{dash}"' if dash else ""
        body.append(
            f'<line x1="{lx:.1f}" y1="{ly + 5.5:.1f}" x2="{lx + 18:.1f}" y2="{ly + 5.5:.1f}" stroke="{col}" stroke-width="2.0"{da}/>'
            f'<text x="{lx + 23:.1f}" y="{ly + 9.2:.1f}" font-family="{FONT_SANS}" font-size="9.9" fill="{theme["ink_2"]}">{esc(lbl)}</text>'
        )
        lx += 23.0 + len(lbl) * 6.0 + 18.0

    cpu_short = short_cpu_label(meta["cpu"])
    extra_yao = data.get("fixed_base_extra_ms_per_call", [])
    extra_note = ""
    if extra_yao:
        ey = extra_yao[0]
        extra_note = f" • Yao по умолч. b=4: exp={ey['exp_only_ms']:.1f} мс"
    footer_left = (
        f"{cpu_short} • MSVC {meta.get('msvc_short', '/O2 x64')} • p = 2048 бит • "
        f"все 25/25 ✓{extra_note}"
    )
    footer_right = "Общие методы и stdlib — Табл. I"

    chrome = plate_chrome(
        W, H, theme,
        title="Фиксированное основание gᵉ mod p: предвычисление и амортизация",
        subtitle="Среднее время на 1 вызов (мс, 2048 бит): T_avg(N) = T_precalc / N + T_exp • общие референсы NTL и Go",
        folio="ТАБЛ. II • ED. 2",
        footer_left=footer_left,
        footer_right=footer_right,
    )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
        f'<defs>{"".join(defs)}</defs>\n'
        f'{chrome}\n'
        f'{"".join(body)}\n'
        f'</svg>'
    )


def find_browser() -> str:
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        shutil.which("chrome") or "",
        shutil.which("chromium") or "",
        shutil.which("msedge") or "",
    ]
    for path in candidates:
        if path and Path(path).exists():
            return path
    raise RuntimeError("Neither Google Chrome nor Microsoft Edge found for headless SVG rasterization.")


def rasterize_svg(browser: str, svg_text: str, out_png: Path, css_w: int, css_h: int) -> None:
    with tempfile.TemporaryDirectory(prefix="exp_plate_") as td:
        tmp = Path(td)
        html_path = tmp / "plate.html"
        raw_png = tmp / "raw.png"
        profile_dir = tmp / "profile"
        profile_dir.mkdir(parents=True, exist_ok=True)
        html_doc = (
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<style>html,body{margin:0;padding:0;overflow:hidden;background:transparent;}svg{display:block;}</style>"
            f"</head><body>{svg_text}</body></html>"
        )
        html_path.write_text(html_doc, encoding="utf-8")

        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-extensions",
            "--hide-scrollbars",
            f"--user-data-dir={profile_dir}",
            "--force-device-scale-factor=2",
            f"--window-size={css_w},{css_h + 140}",
            f"--screenshot={raw_png}",
            html_path.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if res.returncode != 0 or not raw_png.exists():
            raise RuntimeError(f"Headless rasterization failed ({res.returncode}): {res.stderr}")

        img = Image.open(raw_png).convert("RGB")
        target_w, target_h = css_w * 2, css_h * 2
        if img.width < target_w or img.height < target_h:
            raise RuntimeError(f"Screenshot smaller than expected: got {img.size}, need >= {(target_w, target_h)}")
        cropped = img.crop((0, 0, target_w, target_h))
        stddev = max(ImageStat.Stat(cropped).stddev)
        if stddev < 4.0:
            raise RuntimeError(f"Rendered plate looks blank (max channel stddev={stddev:.2f})")
        # Quantize to 128-color adaptive palette (zero dither) for crisp text & delicate grain under ~350 KB
        quant = cropped.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        out_png.parent.mkdir(parents=True, exist_ok=True)
        quant.save(out_png, format="PNG", optimize=True, compress_level=9)
        size_kb = out_png.stat().st_size / 1024.0
        print(f"Wrote {out_png.relative_to(REPO_ROOT)}  ({cropped.size[0]}x{cropped.size[1]}, {size_kb:.1f} KB)")


def main() -> None:
    data = json.loads(BENCH_JSON.read_text(encoding="utf-8"))
    browser = find_browser()
    print(f"Using browser: {browser}")

    jobs = [
        (build_plate1_svg, "light", DOCS_DIR / "fig1-general-light.png", 960, 580),
        (build_plate1_svg, "dark", DOCS_DIR / "fig1-general-dark.png", 960, 580),
        (build_plate2_svg, "light", DOCS_DIR / "fig2-fixed-base-light.png", 960, 540),
        (build_plate2_svg, "dark", DOCS_DIR / "fig2-fixed-base-dark.png", 960, 540),
    ]
    for builder, theme_name, out_png, cw, ch in jobs:
        svg_text = builder(data, theme_name)
        rasterize_svg(browser, svg_text, out_png, cw, ch)


if __name__ == "__main__":
    main()
