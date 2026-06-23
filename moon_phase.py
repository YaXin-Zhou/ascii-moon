#!/usr/bin/env python3
"""
Display the moon phase as dynamically-rendered ASCII art.

    python moon_phase.py                  # today
    python moon_phase.py -d 2026-12-25    # Christmas 2026
    python moon_phase.py -C               # no ANSI colours
    python moon_phase.py -r 16            # larger moon
"""

from __future__ import annotations

import argparse
import hashlib
import math
import re
import shutil
import sys
from datetime import date

# ── ANSI colour support ────────────────────────────────────────────

def _enable_win_vt() -> None:
    """Enable ANSI escape processing on Windows consoles (ConHost / Terminal)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        STD_OUTPUT_HANDLE = -11
        ENABLE_VT = 0x0004
        handle = kernel32.GetStdHandle(STD_OUTPUT_HANDLE)
        mode = ctypes.c_uint32()
        kernel32.GetConsoleMode(handle, ctypes.byref(mode))
        kernel32.SetConsoleMode(handle, mode.value | ENABLE_VT)
    except Exception:
        pass  # best-effort


_enable_win_vt()

# Force UTF-8 so Chinese characters render correctly on Windows
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

GOLD     = "\033[38;5;220m"   # sunlit side — warm gold
DIM_BLUE = "\033[38;5;24m"    # dark side — visible moonlight blue
STAR_CLR = "\033[90m"          # background stars — subtle gray
RESET    = "\033[0m"

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _visible_len(s: str) -> int:
    """String length ignoring ANSI escape sequences."""
    return len(_ANSI_RE.sub("", s))


# ── Data ────────────────────────────────────────────────────────────

# Character gradient — darkest → brightest (no space, all chars visible)
CHARS = "'-:~=+*#%@"       # 9 levels

# (English, Chinese)
PHASE_NAMES = [
    ("New Moon",       "新月"),
    ("Waxing Cr.",     "蛾眉月"),
    ("First Qtr.",     "上弦月"),
    ("Waxing Gib.",    "盈凸月"),
    ("Full Moon",      "满月"),
    ("Waning Gib.",    "亏凸月"),
    ("Last Qtr.",      "下弦月"),
    ("Waning Cr.",     "残月"),
]

# ── Astronomy helpers ───────────────────────────────────────────────

_KNOWN_NEW_MOON = 2451550.26   # Julian date of 2000-01-06 18:14 UTC
_SYNODIC_MONTH  = 29.530588853


def julian_date(d: date) -> float:
    """Gregorian date → Julian Date (noon UTC)."""
    y, m = d.year, d.month
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d.day + b - 1524.5


def moon_phase(d: date) -> float:
    """Phase fraction.  0 / 1 = new, 0.5 = full."""
    days = julian_date(d) - _KNOWN_NEW_MOON
    return (days / _SYNODIC_MONTH) % 1.0


def phase_index(p: float) -> int:
    """Map phase fraction → index 0..7."""
    return int(p * 8 + 0.5) % 8


def visible_illumination(p: float) -> float:
    """Lit fraction of the visible disk (0 → 1 → 0 across a lunation)."""
    return (1 - math.cos(2 * math.pi * p)) / 2


def next_major_phase(p: float) -> tuple[str, str, float]:
    """
    Return (zh_name, en_name, days_until) for the next major phase
    (new-moon, first-quarter, full-moon, last-quarter).
    """
    MAJOR: dict[float, tuple[str, str]] = {
        0.00: ("新月",   "New Moon"),
        0.25: ("上弦月", "First Qtr."),
        0.50: ("满月",   "Full Moon"),
        0.75: ("下弦月", "Last Qtr."),
        1.00: ("新月",   "New Moon"),
    }
    for target in [0.25, 0.50, 0.75, 1.00]:
        if p < target:
            zh, en = MAJOR[target]
            return zh, en, (target - p) * _SYNODIC_MONTH
    zh, en = MAJOR[1.0]
    return zh, en, (1.0 - p) * _SYNODIC_MONTH


# ── Star field ──────────────────────────────────────────────────────

def _star_hash(col: int, row: int, seed: int) -> float:
    """Pseudo-random value in [0, 1) for a given grid cell + seed."""
    h = (col * 7919 + row * 6271 + seed) * 2654435761
    return ((h & 0xFFFFFFFF) + ((h >> 32) & 0xFFFFFFFF)) / 0x1_0000_0000


def _is_star(col: int, row: int, seed: int, density: float = 0.006) -> bool:
    """Whether (col, row) should show a background star."""
    return _star_hash(col, row, seed) < density


# ── Moon renderer ───────────────────────────────────────────────────

def render_moon(
    phase: float,
    radius: int = 12,
    color: bool = True,
    stars: bool = True,
    seed: int | None = None,
    term_width: int | None = None,
) -> str:
    """
    Dynamically render the moon as ASCII art.

    Every "pixel" inside the lunar disk is lit by computing the dot
    product of its 3-D surface normal with the sun direction — no
    pre-baked templates.

    Parameters
    ----------
    phase : float
        0 = new, 0.25 = first quarter, 0.5 = full, 0.75 = last quarter.
    radius : int
        Moon radius in character rows (12 → ~25 rows tall).
    color : bool
        Apply ANSI colours to lit / dark sides.
    stars : bool
        Sprinkle background stars around the moon.
    seed : int | None
        Deterministic star seed (defaults to today-based hash).
    term_width : int | None
        Terminal width for centering (auto-detected if None).
    """
    phi = 2 * math.pi * phase
    sx = math.sin(phi)          # sun x-component
    sz = -math.cos(phi)         # sun z-component (toward / away from viewer)

    n_levels = len(CHARS)
    r2 = radius * radius

    # Character aspect ratio: terminal cells are ~2× taller than wide.
    # Using round() so the logical (x, y) radii match exactly — otherwise
    # truncation makes the circle an ellipse before aspect compensation.
    ASPECT = 2.0
    max_col = round(radius * ASPECT)

    if term_width is None:
        term_width = shutil.get_terminal_size((80, 24)).columns

    raw_lines: list[str] = []

    # Use pixel-centre sampling: y = row + 0.5 so that the topmost and
    # bottommost rows sample the interior of the disk rather than its exact
    # tangent point (which would produce a lone 1-character spike and make
    # the moon look like a vertical ellipse).  The row range is therefore
    # [-radius, radius) — 2*radius rows total, matching 2*radius+1 columns
    # after the ×ASPECT horizontal stretch.
    for row in range(-radius, radius):
        buf: list[str] = []
        for col in range(-max_col, max_col + 1):
            x = col / ASPECT
            y = row + 0.5
            dist2 = x * x + y * y

            # ── outside the disk: background / star ──
            if dist2 > r2:
                if stars and _is_star(col, row, seed):
                    buf.append(f"{STAR_CLR}·{RESET}" if color else "·")
                else:
                    buf.append(" ")
                continue

            # ── inside the disk: compute lighting ──
            z = math.sqrt(r2 - dist2)          # surface height
            brightness = (x * sx + z * sz) / radius

            # Limb darkening — edges recede into shadow
            limb = z / radius
            brightness *= 0.30 + 0.70 * limb

            brightness = max(-1.0, min(1.0, brightness))
            idx = int((brightness + 1) / 2 * (n_levels - 1) + 0.5)
            ch = CHARS[idx]

            if color:
                if brightness > 0.05:
                    buf.append(f"{GOLD}{ch}{RESET}")
                else:
                    # Moonlight blue — visible on any background, contrasts with gold
                    buf.append(f"{DIM_BLUE}{ch}{RESET}")
            else:
                buf.append(ch)

        # Drop blank / star-only lines
        full = "".join(buf)
        # Only keep lines that have actual moon content, not just stars
        visible = _ANSI_RE.sub("", full)
        if not visible.replace("·", "").replace(" ", "").strip():
            continue
        raw_lines.append(full)

    if not raw_lines:
        return ""

    # ── Centre the moon in the terminal ──
    # Every line is the same length (full buffer width), so moon content
    # is already aligned; we only need to add the left margin.
    visible_widths = [_visible_len(ln) for ln in raw_lines]
    moon_width = max(visible_widths)
    left_pad = max(0, (term_width - moon_width) // 2)

    centred: list[str] = []
    for ln in raw_lines:
        centred.append(" " * left_pad + ln)

    return "\n".join(centred)


# ── CLI ─────────────────────────────────────────────────────────────

def main() -> None:
    ap = argparse.ArgumentParser(
        description="Display the moon phase as dynamically-rendered ASCII art."
    )
    ap.add_argument(
        "-d", "--date",
        help="Date in YYYY-MM-DD (default: today)",
    )
    ap.add_argument(
        "-C", "--no-color", action="store_true",
        help="Disable ANSI colour output",
    )
    ap.add_argument(
        "-S", "--no-stars", action="store_true",
        help="Hide background stars",
    )
    ap.add_argument(
        "-r", "--radius", type=int, default=12,
        help="Moon radius in character rows (default: 12)",
    )
    args = ap.parse_args()

    # Parse date
    if args.date:
        try:
            d = date.fromisoformat(args.date)
        except ValueError:
            print(f"Invalid date: {args.date!r}.  Use YYYY-MM-DD.", file=sys.stderr)
            sys.exit(1)
    else:
        d = date.today()

    color       = not args.no_color
    show_stars  = not args.no_stars
    phase       = moon_phase(d)
    idx         = phase_index(phase)
    en_name, zh_name = PHASE_NAMES[idx]
    illum       = visible_illumination(phase)
    moon_age    = phase * _SYNODIC_MONTH
    next_zh, _, next_days = next_major_phase(phase)
    seed        = int(hashlib.md5(d.isoformat().encode()).hexdigest()[:8], 16)

    term_width = shutil.get_terminal_size((80, 24)).columns

    # ── Header ──
    wday_cn = ["一", "二", "三", "四", "五", "六", "日"][d.weekday()]
    print()
    print(f"  Date:      {d.strftime('%Y-%m-%d')} (周{wday_cn})")
    print(f"  Phase:     {en_name}  {zh_name}")
    print(f"  Illum:     {illum:.1%}")
    print(f"  Moon age:  {moon_age:.1f} 天")
    print(f"  Next:      {next_zh}  in {next_days:.1f} 天")
    print()
    print(render_moon(phase, radius=args.radius, color=color,
                      stars=show_stars, seed=seed, term_width=term_width))
    print()


if __name__ == "__main__":
    main()
