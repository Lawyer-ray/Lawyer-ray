#!/usr/bin/env python3
"""Build the profile README assets from data/profile.json.

Everything is drawn as vector artwork with glyph outlines (see svgkit.py), so the
banners, activity card and tables look the same everywhere and need no external
image services. Run after fetch_profile.py:

    uv run --with fonttools --with resvg-py scripts/build_assets.py
"""

from __future__ import annotations

import json
import math
import random
import re
from pathlib import Path

from svgkit import FONTS, ROOT, Face, doc, fmt

ASSETS = ROOT / "assets"
DATA = ROOT / "data" / "profile.json"
README = ROOT / "README.md"

W = 1200

PALETTES = {
    "dark": {
        "sky_top": "#2c1254",
        "sky_mid": "#1d0c3d",
        "sky_bottom": "#0e0622",
        "ridge_far": "#6b3a7f",
        "ridge_mid": "#472266",
        "ridge_near": "#2a1249",
        "ridge_fore": "#170a30",
        "lake_top": "#3a1c5c",
        "lake_bottom": "#170a30",
        "sun_core": "#fff4c8",
        "sun_mid": "#ffc05a",
        "sun_edge": "#ff7438",
        "sun_disc": "#fff3c0",
        "text": "#ffe89a",
        "tagline": "#fbefd6",
        "sub": "#bfa4e4",
        "mono": "#c8a8f0",
        "muted": "#8e72b8",
        "gold": ("#ffe896", "#ffa51f", "#ff6a2a"),
        "card": "#160b2d",
        "card_border": "#31205a",
        "rule": "#3a2566",
        "num": "#ffb52e",
        "label": "#c2a9e2",
        "cell0": "#261441",
        "cells": ["#261441", "#63306b", "#a63a5c", "#ec622e", "#ffb52e"],
        "legend": "#8e72b8",
        "star_a": "#fff2c9",
        "star_b": "#d9c7ff",
        "star_c": "#ffd98a",
    },
    "light": {
        "sky_top": "#fff7ea",
        "sky_mid": "#ffeedd",
        "sky_bottom": "#f9dfe7",
        "ridge_far": "#e6c9f2",
        "ridge_mid": "#d3aee6",
        "ridge_near": "#b58ad4",
        "ridge_fore": "#9a6bc2",
        "lake_top": "#efdef8",
        "lake_bottom": "#c8a2dd",
        "gold": ("#ff7a1a", "#ff5a1f", "#e83a52"),
        "sun_core": "#fff6d8",
        "sun_mid": "#ffc46c",
        "sun_edge": "#ff8b4d",
        "sun_disc": "#ffcf6b",
        "text": "#2a1149",
        "tagline": "#3a1b62",
        "sub": "#4c2d77",
        "mono": "#7a549e",
        "muted": "#9679b8",
        "card": "#fffaf2",
        "card_border": "#ecd7c4",
        "rule": "#e4cdbb",
        "num": "#e9571e",
        "label": "#6c4a94",
        "cell0": "#f1e4d4",
        "cells": ["#f1e4d4", "#f7cda6", "#f4a25d", "#ea6e36", "#d83b2c"],
        "legend": "#9679b8",
        "star_a": "#f5c98c",
        "star_b": "#e3b6d8",
        "star_c": "#f2b56a",
    },
}

SQUIRREL = (ROOT / "assets" / "squirrel.svg").read_text(encoding="utf-8")

SM = Face(FONTS / "SmileySans-Oblique.ttf")
JB = Face(FONTS / "JetBrainsMono-ExtraBold.ttf")
JBR = Face(FONTS / "JetBrainsMono-Regular.ttf")


# --------------------------------------------------------------------------- #
# shared helpers
# --------------------------------------------------------------------------- #
def squirrel_parts() -> tuple[str, str]:
    """Split the brand master SVG into its <defs> content and its shapes."""
    defs_start = SQUIRREL.index("<defs>") + len("<defs>")
    defs_end = SQUIRREL.index("</defs>")
    shapes = SQUIRREL[defs_end + len("</defs>") : SQUIRREL.index("</svg>")]
    return SQUIRREL[defs_start:defs_end], shapes


def smooth_ridge(width: int, base: float, amp: float, peaks: list[float], seed: int, x0: int = 0) -> str:
    """A soft mountain silhouette path across the full width, closed at the bottom."""
    rnd = random.Random(seed)
    steps = 48
    pts: list[tuple[float, float]] = []
    for i in range(steps + 1):
        x = x0 + width * i / steps
        y = base
        for cx, height, spread in peaks:
            y -= height * math.exp(-((x - cx) ** 2) / (2 * spread**2))
        y += math.sin(x / 61.0 + seed) * amp + rnd.uniform(-amp * 0.35, amp * 0.35)
        pts.append((x, y))
    path = [f"M{pts[0][0]:.1f} {base + 90:.1f}", f"L{pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for i in range(1, len(pts)):
        px, py = pts[i - 1]
        cx, cy = pts[i]
        mx = (px + cx) / 2
        path.append(f"Q{px:.1f} {py:.1f} {mx:.1f} {(py + cy) / 2:.1f}")
    path.append(f"L{pts[-1][0]:.1f} {pts[-1][1]:.1f}")
    path.append(f"L{pts[-1][0]:.1f} {base + 90:.1f}Z")
    return " ".join(path)


def stars(seed: int = 7, count: int = 190, h: int = 380) -> str:
    rnd = random.Random(seed)
    out: list[str] = []
    twinkles = 18
    for i in range(count):
        # band runs from top-left to mid-right, with a scatter around it
        t = rnd.random()
        bx = t * 1240 - 40
        by = 24 + t * 250
        x = bx + rnd.gauss(0, 46)
        y = by + rnd.gauss(0, 64)
        if y < 6 or y > h - 90 or x < 4 or x > W - 4:
            continue
        if i < twinkles:
            r = rnd.uniform(1.3, 2.4)
            delay = rnd.uniform(0, 4.2)
            dur = rnd.uniform(2.6, 5.0)
            cls = "st tw"
            style = f' style="animation-delay:{delay:.2f}s;animation-duration:{dur:.2f}s"'
        else:
            r = rnd.uniform(0.5, 1.6)
            cls = "st"
            style = ""
        fill = rnd.choice(["url(#bn-star-a)", "url(#bn-star-a)", "url(#bn-star-b)", "url(#bn-star-c)"])
        op = rnd.uniform(0.22, 0.85)
        out.append(f'<circle class="{cls}" cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{fill}" opacity="{op:.2f}"{style}/>')
    return "".join(out)


def star_defs(p: dict) -> str:
    return (
        f'<radialGradient id="bn-star-a"><stop stop-color="{p["star_a"]}"/><stop offset="1" stop-color="{p["star_a"]}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="bn-star-b"><stop stop-color="{p["star_b"]}"/><stop offset="1" stop-color="{p["star_b"]}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="bn-star-c"><stop stop-color="{p["star_c"]}"/><stop offset="1" stop-color="{p["star_c"]}" stop-opacity="0"/></radialGradient>'
    )


MOTION_CSS = """
@media (prefers-reduced-motion: no-preference) {
  .tw { animation: tw 3.6s ease-in-out infinite; }
  @keyframes tw { 0%,100% { opacity: .25 } 50% { opacity: .95 } }
  .sh { animation: sh 5.5s ease-in-out infinite alternate; }
  @keyframes sh { from { transform: translateX(-6px); opacity: .35 } to { transform: translateX(6px); opacity: .75 } }
  .float { animation: float 7s ease-in-out infinite alternate; }
  @keyframes float { from { transform: translateY(0) } to { transform: translateY(-7px) } }
}
"""


# --------------------------------------------------------------------------- #
# banner
# --------------------------------------------------------------------------- #
def banner(p: dict) -> str:
    h = 380
    defs = (
        f'<linearGradient id="bn-sky" x1="0" y1="0" x2="1" y2="1">'
        f'<stop stop-color="{p["sky_top"]}"/><stop offset=".55" stop-color="{p["sky_mid"]}"/>'
        f'<stop offset="1" stop-color="{p["sky_bottom"]}"/></linearGradient>'
        f'<radialGradient id="bn-sun" cx="860" cy="262" r="250" gradientUnits="userSpaceOnUse">'
        f'<stop stop-color="{p["sun_core"]}"/><stop offset=".28" stop-color="{p["sun_mid"]}" stop-opacity=".75"/>'
        f'<stop offset=".6" stop-color="{p["sun_edge"]}" stop-opacity=".28"/>'
        f'<stop offset="1" stop-color="{p["sun_edge"]}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="bn-glow" cx="204" cy="204" r="200" gradientUnits="userSpaceOnUse">'
        f'<stop stop-color="{p["sun_mid"]}" stop-opacity=".26"/><stop offset="1" stop-color="{p["sun_mid"]}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="bn-gold" x1="0" y1="0" x2="0" y2="1">'
        f'<stop stop-color="{p["gold"][0]}"/><stop offset=".5" stop-color="{p["gold"][1]}"/>'
        f'<stop offset="1" stop-color="{p["gold"][2]}"/></linearGradient>'
        f'<linearGradient id="bn-lake" x1="0" y1="0" x2="0" y2="1">'
        f'<stop stop-color="{p["lake_top"]}"/><stop offset="1" stop-color="{p["lake_bottom"]}"/></linearGradient>'
        f'<radialGradient id="bn-mirror" cx="862" cy="312" r="150" gradientUnits="userSpaceOnUse">'
        f'<stop stop-color="{p["sun_mid"]}" stop-opacity=".72"/><stop offset=".5" stop-color="{p["sun_mid"]}" stop-opacity=".28"/>'
        f'<stop offset="1" stop-color="{p["sun_edge"]}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="bn-mark-glow" cx="0.5" cy="0.5" r="0.5">'
        f'<stop stop-color="{p["sun_mid"]}" stop-opacity=".30"/><stop offset="1" stop-color="{p["sun_mid"]}" stop-opacity="0"/></radialGradient>'
        + star_defs(p)
        + squirrel_parts()[0]
    )
    # horizon and silhouettes
    ridge_far = smooth_ridge(W, 284, 2.2, [(140, 44, 120), (420, 28, 90), (1080, 40, 130), (700, 14, 60)], seed=3)
    ridge_mid = smooth_ridge(W, 302, 2.0, [(60, 26, 100), (300, 22, 80), (1000, 34, 120), (640, 10, 80)], seed=11)
    # foreground banks on both corners frame the lake
    bank_left = "M0 318 Q150 324 300 344 Q392 356 452 380 L0 380Z"
    bank_right = "M1200 318 Q1060 326 920 348 Q836 360 782 380 L1200 380Z"

    # lake reflection shimmer lines
    rnd = random.Random(31)
    shim: list[str] = []
    for i in range(14):
        y = 322 + i * 4.0
        half = max(8, 64 - i * 3.4)
        w = half * rnd.uniform(0.55, 1.35)
        x = 860 - w / 2 + rnd.uniform(-10, 10)
        op = 0.6 - i * 0.036
        shim.append(
            f'<rect class="sh" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="1.8" rx="0.9" '
            f'fill="{p["sun_mid"]}" opacity="{op:.2f}" style="animation-delay:{i * 0.22:.2f}s"/>'
        )

    body = [
        f'<rect width="{W}" height="{h}" rx="26" fill="url(#bn-sky)"/>',
        stars(h=h),
        f'<rect width="{W}" height="{h}" rx="26" fill="url(#bn-sun)"/>',
        f'<rect width="{W}" height="{h}" rx="26" fill="url(#bn-glow)"/>',
        # distant glow disc behind the mountains
        f'<circle cx="862" cy="272" r="46" fill="{p["sun_disc"]}" opacity=".96"/>',
        f'<path d="{ridge_far}" fill="{p["ridge_far"]}" opacity=".8"/>',
        f'<path d="{ridge_mid}" fill="{p["ridge_mid"]}"/>',
        # lake in front of the mid ridge, with the sun's reflection
        f'<rect x="0" y="308" width="{W}" height="72" fill="url(#bn-lake)"/>',
        f'<rect x="700" y="308" width="324" height="72" fill="url(#bn-mirror)"/>',
        "".join(shim),
        f'<path d="{bank_left}" fill="{p["ridge_near"]}"/>',
        f'<path d="{bank_right}" fill="{p["ridge_near"]}"/>',
        # dark bottom strip anchors the frame
        f'<path d="M0 372 Q300 364 600 374 T1200 368 L1200 380 L0 380Z" fill="{p["ridge_fore"]}"/>',
        # squirrel sits on a soft halo, lifted slightly
        f'<circle cx="206" cy="212" r="168" fill="url(#bn-mark-glow)"/>',
        f'<g class="float" transform="translate(62 52) scale(1.02)">{squirrel_mark()}</g>',
        # typography
        f'<circle cx="386" cy="88" r="4" fill="{p["sun_mid"]}"/>',
        JB.text("LAWYER-RAY / FACHUAN", 404, 95, 18, p["mono"], tracking=4.2),
        SM.text("法穿", 376, 232, 156, "url(#bn-gold)", tracking=4),
        SM.text("推动法律科技行业进步", 382, 292, 38, p["tagline"], tracking=1.5),
        SM.text("以律师身份写代码，把实务里的确定性写进软件。", 384, 334, 21, p["sub"], tracking=0.6),
        JB.text("github.com/Lawyer-ray", W - 44, 358, 13, p["muted"], anchor="end", tracking=1.2),
    ]
    return doc(W, h, "".join(body), defs=defs, style=MOTION_CSS, title="法穿 · 推动法律科技行业进步")


def squirrel_mark() -> str:
    """Just the squirrel shapes (its gradients live in the document defs)."""
    return squirrel_parts()[1]


# --------------------------------------------------------------------------- #
# activity card
# --------------------------------------------------------------------------- #
def level(count: int) -> int:
    if count <= 0:
        return 0
    if count <= 9:
        return 1
    if count <= 39:
        return 2
    if count <= 99:
        return 3
    return 4


def activity(profile: dict, p: dict) -> str:
    days = profile["days"]
    # GitHub returns 53 weeks (some leading/trailing padding days from adjacent years)
    weeks: list[list[dict]] = [days[i : i + 7] for i in range(0, len(days), 7)]
    h = 432
    step = 18
    cell = 14
    gx, gy = 112, 250
    grid_w = len(weeks) * step - (step - cell)

    defs = (
        f'<linearGradient id="ac-bg" x1="0" y1="0" x2="1" y2="1">'
        f'<stop stop-color="{p["card"]}"/><stop offset="1" stop-color="{p["card"]}"/></linearGradient>'
        f'<linearGradient id="ac-num" x1="0" y1="0" x2="0" y2="1">'
        f'<stop stop-color="{p["num"]}"/><stop offset="1" stop-color="{p["num"]}" stop-opacity=".82"/></linearGradient>'
    )

    body: list[str] = [
        f'<rect width="{W}" height="{h}" rx="22" fill="{p["card"]}" stroke="{p["card_border"]}" stroke-width="1.5"/>',
        # header
        SM.text("年度贡献", 56, 66, 38, p["text"], tracking=2),
        SM.text(f"更新于 {profile['generated_at']} · 每日自动同步", W - 56, 62, 18, p["muted"], anchor="end", tracking=0.6),
        f'<line x1="56" y1="88" x2="{W - 56}" y2="88" stroke="{p["rule"]}" stroke-width="1"/>',
    ]

    stats = [
        (fmt(profile["contributions"]), "年度贡献"),
        (fmt(profile["commits"]), "次提交"),
        (fmt(profile["pull_requests"]), "次合并 PR"),
        (fmt(profile["longest_streak"]), "天最长连续"),
    ]
    col_w = (W - 112) / 4
    for i, (num, label) in enumerate(stats):
        x = 56 + col_w * i
        if i:
            body.append(f'<line x1="{x - 14:.1f}" y1="116" x2="{x - 14:.1f}" y2="196" stroke="{p["rule"]}" stroke-width="1"/>')
        body.append(JB.text(num, x, 166, 54, "url(#ac-num)"))
        body.append(SM.text(label, x + 1, 198, 20, p["label"], tracking=0.8))

    # month labels
    months_seen: set[str] = set()
    for wi, week in enumerate(weeks):
        for d in week:
            month = d["date"][5:7]
            key = d["date"][:7]
            if key in months_seen:
                continue
            months_seen.add(key)
            if d["date"][8:10] <= "07":
                m = int(month)
                body.append(SM.text(f"{m}月", gx + wi * step, gy - 12, 15, p["muted"], tracking=0.4))

    # weekday labels (Mon/Wed/Fri) — the grid starts on Sunday; row1 = Mon
    for row, label in ((1, "一"), (3, "三"), (5, "五")):
        body.append(SM.text(label, gx - 16, gy + row * step + 12, 14, p["muted"], anchor="end"))

    # cells
    for wi, week in enumerate(weeks):
        for ri, d in enumerate(week):
            lv = level(d["count"])
            x = gx + wi * step
            y = gy + ri * step
            if lv == 0:
                extra = f' stroke="{p["rule"]}" stroke-width="1"'
            else:
                extra = ""
            body.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3.2" '
                f'fill="{p["cells"][lv]}"{extra}/>'
            )

    # legend
    lx = gx + grid_w - 146
    ly = gy + 7 * step + 16
    body.append(SM.text("少", lx - 26, ly + 13, 15, p["legend"]))
    for i in range(5):
        body.append(
            f'<rect x="{lx + i * 20}" y="{ly}" width="{cell}" height="{cell}" rx="3.2" '
            f'fill="{p["cells"][i]}"' + (f' stroke="{p["rule"]}" stroke-width="1"' if i == 0 else "") + "/>"
        )
    body.append(SM.text("多", lx + 5 * 20 + 6, ly + 13, 15, p["legend"]))

    body.append(
        SM.text(
            f"最忙的一天 {profile['best_day']['date']} · {fmt(profile['best_day']['count'])} 次贡献",
            gx,
            ly + 13,
            15,
            p["legend"],
            tracking=0.4,
        )
    )
    return doc(W, h, "".join(body), defs=defs, title="年度贡献")


# --------------------------------------------------------------------------- #
# README tables
# --------------------------------------------------------------------------- #
BLURBS = {
    "FachuanHybridSystem": "法穿SI Copilot —— 一线执业律师主导研发的办案系统。收材料 → 办案件 → 归档，按诉讼 / 非诉两条主线组织，AI 能操作整个系统而不只是聊天。",
    "godjango": "用 Go 重写 Django 内核：ORM · 迁移 · Admin · Auth · Signals · 任务队列 · SSE，只依赖 pgx 与 x/crypto。",
    "OneClickNamer": "一键正名 —— 从法律文书内容提取核心类型与当事人，生成规范化文件名，批量重命名。",
    "vibe-coding-scaffold": "面向 Vibe Coding 竞赛的全栈脚手架，复制即用，专注业务。",
}

LANG_BADGE = {
    "Python": ("python", "3776AB"),
    "Go": ("go", "00ADD8"),
    "Swift": ("swift", "F05138"),
    "TypeScript": ("typescript", "3178C6"),
}


def projects_table(profile: dict) -> str:
    rows = [
        "| 项目 | 是什么 | 语言 | 社区 |",
        "| :--- | :--- | :--- | ---: |",
    ]
    for r in profile["repositories"][:4]:
        name = r["name"]
        blurb = BLURBS.get(name) or r["description"] or "—"
        lang = r["language"]
        if lang in LANG_BADGE:
            logo, color = LANG_BADGE[lang]
            lang_cell = f"![{lang}](https://img.shields.io/badge/{lang}-{color}?style=flat-square&logo={logo}&logoColor=white)"
        else:
            lang_cell = lang or "—"
        star = f"★ {fmt(r['stars'])}" if r["stars"] else "—"
        rows.append(f"| **[{name}]({r['url']})** | {blurb} | {lang_cell} | {star} |")
    return "\n".join(rows)


def replace_block(text: str, start: str, end: str, inner: str, *, inline: bool = False) -> str:
    pattern = re.compile(rf"({re.escape(start)}).*?({re.escape(end)})", re.S)
    if not pattern.search(text):
        raise SystemExit(f"marker block not found: {start}")
    if inline:
        return pattern.sub(lambda m: f"{start}{inner}{end}", text, count=1)
    return pattern.sub(lambda m: f"{start}\n{inner}\n{end}", text, count=1)


def update_readme(profile: dict) -> None:
    text = README.read_text(encoding="utf-8")
    text = replace_block(text, "<!-- PROJECTS:START -->", "<!-- PROJECTS:END -->", projects_table(profile))
    line = (
        f"`{fmt(profile['contributions'])}` 年度贡献 · `{fmt(profile['commits'])}` 次提交 · "
        f"`{fmt(profile['pull_requests'])}` 次合并 PR · 全站开源项目 `{fmt(profile['stars'])}` ★"
    )
    text = replace_block(text, "<!-- STATS:START -->", "<!-- STATS:END -->", line)
    text = replace_block(
        text,
        "<!-- UPDATED:START -->",
        "<!-- UPDATED:END -->",
        f"更新于 {profile['generated_at']}",
        inline=True,
    )
    README.write_text(text, encoding="utf-8")


# --------------------------------------------------------------------------- #
def build(profile: dict) -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    for name, p in PALETTES.items():
        suffix = "" if name == "dark" else "-light"
        (ASSETS / f"banner{suffix}.svg").write_text(banner(p), encoding="utf-8")
        (ASSETS / f"activity{suffix}.svg").write_text(activity(profile, p), encoding="utf-8")
    update_readme(profile)
    print("built assets + README")


def main() -> None:
    profile = json.loads(DATA.read_text(encoding="utf-8"))
    build(profile)


if __name__ == "__main__":
    main()
