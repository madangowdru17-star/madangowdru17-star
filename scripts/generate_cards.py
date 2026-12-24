#!/usr/bin/env python3
"""Generate modern, dark-mode GitHub profile SVG cards from real GitHub GraphQL data.

Zero third-party dependencies (Python 3 stdlib only).
Usage:
    python3 scripts/generate_cards.py --input path/to/gh_full.json --out assets
    GITHUB_TOKEN=... python3 scripts/generate_cards.py --login madangowdru17-star --out assets
"""

from __future__ import annotations

import argparse
import html
import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            color
          }
        }
      }
    }
    repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER) {
      totalCount
      nodes {
        name
        stargazerCount
        forkCount
        languages(first: 6, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""

LANG_COLORS = {
    "Python": "#38bdf8",
    "PHP": "#a78bfa",
    "HTML": "#fb7185",
    "JavaScript": "#fbbf24",
    "TypeScript": "#60a5fa",
    "Shell": "#34d399",
    "Dockerfile": "#22d3ee",
    "CSS": "#f472b6",
    "Other": "#64748b",
}

HEATMAP_LEVELS = [
    "#161f33",  # 0
    "#0e4429",  # 1-3
    "#006d32",  # 4-9
    "#26a641",  # 10-19
    "#39d353",  # 20+
]


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def fetch_graphql(login: str, token: str) -> dict:
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": login}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "madangowdru17-star-profile-generator",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    return data


def compute_metrics(raw: dict) -> dict:
    u = raw["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    repos = u["repositories"]["nodes"]

    total_stars = sum(r["stargazerCount"] for r in repos)
    total_forks = sum(r["forkCount"] for r in repos)
    public_repos = u["repositories"]["totalCount"]
    followers = (u.get("followers") or {}).get("totalCount", 0)
    cc = u["contributionsCollection"]
    total_contribs = cal["totalContributions"]
    total_commits = cc.get("totalCommitContributions", 0)
    total_created_repos = cc.get("totalRepositoryContributions", 0)

    active_days = sum(1 for d in days if d["contributionCount"] > 0)
    max_day = max(days, key=lambda d: d["contributionCount"]) if days else {"date": "", "contributionCount": 0}

    longest_streak = 0
    cur = 0
    for d in days:
        if d["contributionCount"] > 0:
            cur += 1
            if cur > longest_streak:
                longest_streak = cur
        else:
            cur = 0

    lang_bytes: dict[str, int] = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            lang_bytes[name] = lang_bytes.get(name, 0) + edge["size"]

    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda x: -x[1])
    top_langs = sorted_langs[:4]
    other_bytes = sum(v for _, v in sorted_langs[4:])
    if other_bytes > 0:
        top_langs.append(("Shell & Infra", other_bytes))

    monthly: dict[str, int] = {}
    for d in days:
        ym = d["date"][:7]
        monthly[ym] = monthly.get(ym, 0) + d["contributionCount"]

    # Keep the last 12 months
    monthly_items = sorted(monthly.items())[-12:]

    return {
        "login": u.get("login", "madangowdru17-star"),
        "total_contribs": total_contribs,
        "total_commits": total_commits,
        "total_created_repos": total_created_repos,
        "public_repos": public_repos,
        "total_stars": total_stars,
        "total_forks": total_forks,
        "followers": followers,
        "active_days": active_days,
        "max_day_count": max_day["contributionCount"],
        "max_day_date": max_day["date"],
        "longest_streak": longest_streak,
        "weeks": weeks,
        "total_bytes": total_bytes,
        "top_langs": top_langs,
        "monthly": monthly_items,
        "updated": datetime.now(timezone.utc).strftime("%b %d, %Y"),
    }


def render_hero_banner() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" width="900" height="260" viewBox="0 0 900 260" fill="none" role="img" aria-label="Madan - Backend, Bots and Cloud API Developer">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="900" y2="260" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0a0f1c"/>
      <stop offset="50%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#17112e"/>
    </linearGradient>
    <linearGradient id="accentGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="50%" stop-color="#a78bfa"/>
      <stop offset="100%" stop-color="#34d399"/>
    </linearGradient>
    <linearGradient id="borderGrad" x1="0" y1="0" x2="900" y2="260" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.65"/>
      <stop offset="50%" stop-color="#a78bfa" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#34d399" stop-opacity="0.65"/>
    </linearGradient>
    <radialGradient id="orbCyan" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="orbViolet" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#a78bfa" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#a78bfa" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="orbMint" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#34d399" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#34d399" stop-opacity="0"/>
    </radialGradient>
    <pattern id="grid" width="36" height="36" patternUnits="userSpaceOnUse">
      <path d="M 36 0 L 0 0 0 36" fill="none" stroke="#94a3b8" stroke-opacity="0.06" stroke-width="1"/>
    </pattern>
    <clipPath id="frameClip">
      <rect x="1" y="1" width="898" height="258" rx="20"/>
    </clipPath>
    <style>
      .sans { font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif; }
      .mono { font-family: 'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
      .pulse { animation: pulse 6s ease-in-out infinite; transform-origin: center; }
      .pulse2 { animation: pulse 8s ease-in-out infinite reverse; transform-origin: center; }
      .blink { animation: blink 1.1s step-end infinite; }
      .float { animation: float 5s ease-in-out infinite; }
      @keyframes pulse { 0%, 100% { opacity: 0.75; } 50% { opacity: 1; } }
      @keyframes blink { 0%, 50% { opacity: 1; } 51%, 100% { opacity: 0; } }
      @keyframes float { 0%, 100% { transform: translateY(0px); } 50% { transform: translateY(-6px); } }
    </style>
  </defs>

  <g clip-path="url(#frameClip)">
    <rect width="900" height="260" fill="url(#bg)"/>
    <rect width="900" height="260" fill="url(#grid)"/>

    <!-- Ambient glowing orbs -->
    <circle class="pulse" cx="150" cy="60" r="220" fill="url(#orbCyan)"/>
    <circle class="pulse2" cx="760" cy="190" r="240" fill="url(#orbViolet)"/>
    <circle class="pulse" cx="560" cy="30" r="160" fill="url(#orbMint)"/>

    <!-- Top glowing ribbon -->
    <rect x="0" y="0" width="900" height="3" fill="url(#accentGrad)"/>

    <!-- Left side: status badge -->
    <rect x="44" y="34" width="218" height="28" rx="14" fill="#111c33" stroke="#38bdf8" stroke-opacity="0.35"/>
    <circle cx="62" cy="48" r="4.5" fill="#34d399">
      <animate attributeName="opacity" values="1;0.35;1" dur="2.2s" repeatCount="indefinite"/>
    </circle>
    <text x="76" y="52.5" class="mono" font-size="11.5" font-weight="600" fill="#cbd5e1" letter-spacing="0.6">ONLINE // @MADANGOWDRU17-STAR</text>

    <!-- Main display name -->
    <text x="44" y="122" class="sans" font-size="56" font-weight="800" fill="#f8fafc" letter-spacing="-1">Hi, I'm <tspan fill="url(#accentGrad)">Madan</tspan></text>

    <!-- Subtitle -->
    <text x="46" y="158" class="sans" font-size="20" font-weight="500" fill="#cbd5e1">Backend Systems, Telegram Bots &amp; Cloud API Developer</text>

    <!-- Animated terminal tagline -->
    <rect x="44" y="182" width="490" height="38" rx="10" fill="#0b1222" fill-opacity="0.88" stroke="#1e293b"/>
    <text x="60" y="205.5" class="mono" font-size="13" fill="#38bdf8">$</text>
    <text x="76" y="205.5" class="mono" font-size="13" fill="#e2e8f0">building FastAPI • Flask • Telethon • Docker</text>
    <rect class="blink" x="426" y="193" width="8" height="16" rx="1.5" fill="#34d399"/>

    <!-- Micro stack pills -->
    <g transform="translate(44, 232)">
      <text class="mono" font-size="11" fill="#64748b" letter-spacing="1.2">PYTHON  •  POSTGRESQL  •  DOCKER  •  RAILWAY  •  VERCEL</text>
    </g>

    <!-- Right side: floating futuristic code card -->
    <g class="float" transform="translate(578, 42)">
      <rect x="0" y="0" width="278" height="176" rx="16" fill="#0b1222" fill-opacity="0.92" stroke="#334155" stroke-width="1.2"/>
      <!-- Window chrome -->
      <rect x="0" y="0" width="278" height="32" rx="16" fill="#131c31"/>
      <rect x="0" y="18" width="278" height="14" fill="#131c31"/>
      <circle cx="18" cy="16" r="4.5" fill="#fb7185"/>
      <circle cx="34" cy="16" r="4.5" fill="#fbbf24"/>
      <circle cx="50" cy="16" r="4.5" fill="#34d399"/>
      <text x="139" y="20" text-anchor="middle" class="mono" font-size="10.5" fill="#94a3b8">profile.py</text>

      <!-- Code lines -->
      <text x="18" y="58" class="mono" font-size="11.5" fill="#a78bfa">class <tspan fill="#38bdf8">Madan</tspan><tspan fill="#e2e8f0">:</tspan></text>
      <text x="32" y="80" class="mono" font-size="11" fill="#94a3b8">brand   = <tspan fill="#34d399">"HEX Systems"</tspan></text>
      <text x="32" y="100" class="mono" font-size="11" fill="#94a3b8">core    = <tspan fill="#fbbf24">["APIs", "Bots"]</tspan></text>
      <text x="32" y="120" class="mono" font-size="11" fill="#94a3b8">stack   = <tspan fill="#fb7185">["Python", "SQL"]</tspan></text>
      <text x="32" y="140" class="mono" font-size="11" fill="#94a3b8">deploy  = <tspan fill="#34d399">["Docker", "Cloud"]</tspan></text>
      <text x="32" y="160" class="mono" font-size="11" fill="#94a3b8">status  = <tspan fill="#38bdf8">"Shipping daily"</tspan></text>
    </g>

    <!-- Bottom accent bar -->
    <rect x="0" y="257" width="900" height="3" fill="url(#accentGrad)" fill-opacity="0.45"/>
  </g>

  <rect x="1" y="1" width="898" height="258" rx="20" stroke="url(#borderGrad)" stroke-width="1.5"/>
</svg>
"""


def render_stats_card(m: dict) -> str:
    peak_label = "—"
    if m["max_day_date"]:
        try:
            peak_label = datetime.strptime(m["max_day_date"], "%Y-%m-%d").strftime("%b %d")
        except ValueError:
            peak_label = m["max_day_date"][5:]
    tiles = [
        (
            24, 68, "#38bdf8",
            "M12 2l2.4 7.4H22l-6.2 4.5 2.4 7.4L12 16.8 5.8 21.3l2.4-7.4L2 9.4h7.6z",
            f"{m['total_contribs']:,}", "Contributions (1Y)",
        ),
        (
            226, 68, "#a78bfa",
            "M12 3a4 4 0 0 1 3.87 3H21v2h-5.13a4 4 0 0 1-7.74 0H3V6h5.13A4 4 0 0 1 12 3zm0 2a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM5 16h14v2H5v-2z",
            f"{m['total_commits']:,}", "Public Commits",
        ),
        (
            24, 126, "#34d399",
            "M4 4a2 2 0 0 1 2-2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4zm9 0v4h4M8 13h8M8 17h5",
            f"{m['public_repos']}", f"Public Repos • {m['total_forks']} fork{'s' if m['total_forks'] != 1 else ''}",
        ),
        (
            226, 126, "#fbbf24",
            "M12 2l3.09 6.26L22 9.27l-5 4.87L18.18 22 12 18.56 5.82 22 7 14.14l-5-4.87 6.91-1.01L12 2z",
            f"{m['total_stars']}", f"Stars • {m['followers']} followers",
        ),
        (
            24, 184, "#fb7185",
            "M13 2L3 14h7l-1 8 10-12h-7l1-8z",
            f"{m['longest_streak']} days", f"Longest Streak • {m['active_days']} active",
        ),
        (
            226, 184, "#22d3ee",
            "M3 17l6-6 4 4 8-8M14 7h7v7",
            f"{m['max_day_count']}", f"Peak Day ({peak_label})",
        ),
    ]

    tile_svg = []
    for x, y, color, path_d, val, label in tiles:
        tile_svg.append(f"""
    <g transform="translate({x}, {y})">
      <rect width="190" height="46" rx="10" fill="#131c31" stroke="#24324b" stroke-width="1"/>
      <rect x="0" y="9" width="3" height="28" rx="1.5" fill="{color}"/>
      <g transform="translate(13, 13) scale(0.83)">
        <path d="{path_d}" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
      </g>
      <text x="41" y="21.5" class="sans" font-size="16" font-weight="700" fill="#f8fafc">{esc(val)}</text>
      <text x="41" y="37" class="sans" font-size="10.2" fill="#94a3b8">{esc(label)}</text>
    </g>""")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="440" height="245" viewBox="0 0 440 245" fill="none" role="img" aria-label="GitHub Analytics for {esc(m['login'])}">
  <defs>
    <linearGradient id="cardBg" x1="0" y1="0" x2="440" y2="245" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0d1424"/>
      <stop offset="100%" stop-color="#111827"/>
    </linearGradient>
    <linearGradient id="topLine" x1="0" y1="0" x2="440" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="100%" stop-color="#a78bfa"/>
    </linearGradient>
    <style>
      .sans {{ font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
    </style>
  </defs>

  <rect x="1" y="1" width="438" height="243" rx="16" fill="url(#cardBg)" stroke="#243047" stroke-width="1.3"/>
  <rect x="24" y="1" width="120" height="2.5" rx="1.25" fill="url(#topLine)"/>

  <!-- Header -->
  <g transform="translate(24, 21)">
    <rect width="26" height="26" rx="8" fill="#172542" stroke="#38bdf8" stroke-opacity="0.35"/>
    <path d="M8 17v-4m5 4V9m5 8v-6" stroke="#38bdf8" stroke-width="2" stroke-linecap="round"/>
  </g>
  <text x="58" y="34" class="sans" font-size="15.5" font-weight="700" fill="#f8fafc">GitHub Analytics</text>
  <text x="58" y="47" class="mono" font-size="10" fill="#64748b">@{esc(m['login'])}</text>
  <text x="416" y="39" text-anchor="end" class="mono" font-size="9.5" fill="#64748b">{esc(m['updated'])}</text>
  <line x1="24" y1="56" x2="416" y2="56" stroke="#1e293b" stroke-width="1"/>

  {''.join(tile_svg)}
</svg>
"""


def render_languages_card(m: dict) -> str:
    total = m["total_bytes"] or 1
    bar_x = 24
    bar_w = 392
    cursor = bar_x
    segments = []
    rows = []

    color_map = {
        "Python": "#38bdf8",
        "PHP": "#a78bfa",
        "HTML": "#fb7185",
        "JavaScript": "#fbbf24",
        "Shell & Infra": "#34d399",
    }

    for idx, (name, bcount) in enumerate(m["top_langs"]):
        pct = bcount * 100.0 / total
        seg_w = max(2.0, bar_w * (bcount / total))
        color = color_map.get(name, LANG_COLORS.get(name, "#64748b"))
        segments.append(f'<rect x="{cursor:.2f}" y="70" width="{seg_w:.2f}" height="12" fill="{color}"/>')
        cursor += seg_w

        ry = 108 + idx * 27
        fill_w = max(4.0, 178.0 * (bcount / total))
        rows.append(f"""
  <g>
    <circle cx="30" cy="{ry - 4}" r="4.5" fill="{color}"/>
    <text x="44" y="{ry}" class="sans" font-size="12.5" font-weight="600" fill="#e2e8f0">{esc(name)}</text>
    <rect x="172" y="{ry - 8}" width="178" height="7" rx="3.5" fill="#1e293b"/>
    <rect x="172" y="{ry - 8}" width="0" height="7" rx="3.5" fill="{color}">
      <animate attributeName="width" from="0" to="{fill_w:.2f}" dur="0.9s" fill="freeze"/>
    </rect>
    <text x="416" y="{ry}" text-anchor="end" class="mono" font-size="11.5" font-weight="600" fill="#cbd5e1">{pct:5.1f}%</text>
  </g>""")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="440" height="245" viewBox="0 0 440 245" fill="none" role="img" aria-label="Top Languages for {esc(m['login'])}">
  <defs>
    <linearGradient id="langBg" x1="0" y1="0" x2="440" y2="245" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0d1424"/>
      <stop offset="100%" stop-color="#111827"/>
    </linearGradient>
    <linearGradient id="langLine" x1="0" y1="0" x2="440" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#a78bfa"/>
      <stop offset="100%" stop-color="#34d399"/>
    </linearGradient>
    <clipPath id="stackBarClip">
      <rect x="24" y="70" width="392" height="12" rx="6"/>
    </clipPath>
    <style>
      .sans {{ font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
    </style>
  </defs>

  <rect x="1" y="1" width="438" height="243" rx="16" fill="url(#langBg)" stroke="#243047" stroke-width="1.3"/>
  <rect x="24" y="1" width="120" height="2.5" rx="1.25" fill="url(#langLine)"/>

  <!-- Header -->
  <g transform="translate(24, 21)">
    <rect width="26" height="26" rx="8" fill="#1e1b4b" stroke="#a78bfa" stroke-opacity="0.4"/>
    <path d="M10 9l-3 4 3 4m6-8l3 4-3 4" fill="none" stroke="#a78bfa" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  </g>
  <text x="58" y="34" class="sans" font-size="15.5" font-weight="700" fill="#f8fafc">Top Languages</text>
  <text x="58" y="47" class="mono" font-size="10" fill="#64748b">Public Codebase Breakdown</text>
  <text x="416" y="39" text-anchor="end" class="mono" font-size="9.5" fill="#64748b">{m['public_repos']} repos</text>
  <line x1="24" y1="56" x2="416" y2="56" stroke="#1e293b" stroke-width="1"/>

  <!-- Stacked bar -->
  <rect x="24" y="70" width="392" height="12" rx="6" fill="#1e293b"/>
  <g clip-path="url(#stackBarClip)">
    {''.join(segments)}
  </g>

  <!-- Rows -->
  {''.join(rows)}
</svg>
"""


def heatmap_color(count: int) -> str:
    if count <= 0:
        return HEATMAP_LEVELS[0]
    if count <= 3:
        return HEATMAP_LEVELS[1]
    if count <= 9:
        return HEATMAP_LEVELS[2]
    if count <= 19:
        return HEATMAP_LEVELS[3]
    return HEATMAP_LEVELS[4]


def render_activity_graph(m: dict) -> str:
    weeks = m["weeks"][-53:]
    grid_x = 68
    grid_y = 64
    cell = 12
    step = 15

    cells = []
    month_labels = []
    last_month = ""
    for wi, w in enumerate(weeks):
        days = w["contributionDays"]
        if days:
            first_date = days[0]["date"]
            ym = first_date[:7]
            if ym != last_month and wi < len(weeks) - 1:
                last_month = ym
                try:
                    mlabel = datetime.strptime(first_date, "%Y-%m-%d").strftime("%b")
                except ValueError:
                    mlabel = ym[5:]
                mx = grid_x + wi * step
                month_labels.append(f'<text x="{mx}" y="54" class="mono" font-size="9.5" fill="#64748b">{mlabel}</text>')
        for di, d in enumerate(days):
            cx = grid_x + wi * step
            cy = grid_y + di * step
            col = heatmap_color(d["contributionCount"])
            tip = f"{d['date']}: {d['contributionCount']} contributions"
            cells.append(
                f'<rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="2.5" fill="{col}">'
                f'<title>{esc(tip)}</title></rect>'
            )

    # Monthly bar chart (last 12 months)
    monthly = m["monthly"]
    max_m = max((v for _, v in monthly), default=1) or 1
    chart_base = 258
    chart_h = 54
    slot_w = 792 / max(len(monthly), 1)
    bar_w = min(40.0, slot_w * 0.62)

    bars = []
    for i, (ym, count) in enumerate(monthly):
        bx = grid_x + i * slot_w + (slot_w - bar_w) / 2
        bh = max(3.0, (count / max_m) * chart_h) if count > 0 else 2.0
        by = chart_base - bh
        try:
            ml = datetime.strptime(ym + "-01", "%Y-%m-%d").strftime("%b")
        except ValueError:
            ml = ym[5:]
        bcolor = "url(#barPeak)" if count == max_m and count > 0 else ("url(#barGrad)" if count > 0 else "#1e293b")
        bars.append(f"""
    <rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="4" fill="{bcolor}"/>
    <text x="{bx + bar_w / 2:.1f}" y="{by - 5:.1f}" text-anchor="middle" class="mono" font-size="9.5" fill="{'#fbbf24' if count == max_m and count > 0 else '#94a3b8'}">{count if count > 0 else ''}</text>
    <text x="{bx + bar_w / 2:.1f}" y="274" text-anchor="middle" class="mono" font-size="9.5" fill="#64748b">{ml}</text>""")

    legend_rects = []
    for i, col in enumerate(HEATMAP_LEVELS):
        lx = 788 + i * 15
        legend_rects.append(f'<rect x="{lx}" y="23" width="11" height="11" rx="2" fill="{col}"/>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="292" viewBox="0 0 900 292" fill="none" role="img" aria-label="Contribution Activity for {esc(m['login'])}">
  <defs>
    <linearGradient id="actBg" x1="0" y1="0" x2="900" y2="292" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0d1424"/>
      <stop offset="100%" stop-color="#111827"/>
    </linearGradient>
    <linearGradient id="actLine" x1="0" y1="0" x2="900" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#34d399"/>
      <stop offset="50%" stop-color="#38bdf8"/>
      <stop offset="100%" stop-color="#a78bfa"/>
    </linearGradient>
    <linearGradient id="barGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="100%" stop-color="#3b82f6" stop-opacity="0.45"/>
    </linearGradient>
    <linearGradient id="barPeak" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#34d399"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0.7"/>
    </linearGradient>
    <style>
      .sans {{ font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
    </style>
  </defs>

  <rect x="1" y="1" width="898" height="290" rx="16" fill="url(#actBg)" stroke="#243047" stroke-width="1.3"/>
  <rect x="28" y="1" width="220" height="2.5" rx="1.25" fill="url(#actLine)"/>

  <!-- Header -->
  <text x="28" y="33" class="sans" font-size="15.5" font-weight="700" fill="#f8fafc">Contribution Heatmap &amp; Monthly Momentum</text>
  <text x="358" y="33" class="mono" font-size="11" fill="#34d399">{m['total_contribs']:,} contributions in the last year</text>
  <text x="778" y="32" text-anchor="end" class="mono" font-size="9.5" fill="#64748b">Less</text>
  {''.join(legend_rects)}
  <text x="866" y="32" class="mono" font-size="9.5" fill="#64748b">More</text>

  <!-- Weekday labels -->
  <text x="28" y="88" class="mono" font-size="9.5" fill="#64748b">Mon</text>
  <text x="28" y="118" class="mono" font-size="9.5" fill="#64748b">Wed</text>
  <text x="28" y="148" class="mono" font-size="9.5" fill="#64748b">Fri</text>

  <!-- Month labels -->
  {''.join(month_labels)}

  <!-- Heatmap cells -->
  {''.join(cells)}

  <!-- Monthly sparkbar section -->
  <line x1="28" y1="181" x2="872" y2="181" stroke="#1e293b" stroke-width="1"/>
  <text x="28" y="198" class="mono" font-size="10" fill="#94a3b8" letter-spacing="0.8">MONTHLY COMMIT &amp; ACTIVITY VOLUME</text>
  <line x1="68" y1="258" x2="860" y2="258" stroke="#1e293b" stroke-width="1"/>
  {''.join(bars)}
</svg>
"""


def render_divider() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" width="900" height="20" viewBox="0 0 900 20" fill="none">
  <defs>
    <linearGradient id="divGrad" x1="0" y1="0" x2="900" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0"/>
      <stop offset="25%" stop-color="#38bdf8" stop-opacity="0.7"/>
      <stop offset="50%" stop-color="#a78bfa" stop-opacity="0.9"/>
      <stop offset="75%" stop-color="#34d399" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="#34d399" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect x="0" y="9" width="900" height="2" rx="1" fill="url(#divGrad)"/>
  <circle cx="450" cy="10" r="3.5" fill="#a78bfa">
    <animate attributeName="opacity" values="1;0.45;1" dur="2.6s" repeatCount="indefinite"/>
  </circle>
</svg>
"""


def render_footer() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" width="900" height="106" viewBox="0 0 900 106" fill="none" role="img" aria-label="Footer wave">
  <defs>
    <linearGradient id="wave1" x1="0" y1="0" x2="900" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.32"/>
      <stop offset="50%" stop-color="#a78bfa" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#34d399" stop-opacity="0.32"/>
    </linearGradient>
    <linearGradient id="wave2" x1="0" y1="0" x2="900" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#34d399" stop-opacity="0.22"/>
      <stop offset="50%" stop-color="#38bdf8" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#a78bfa" stop-opacity="0.25"/>
    </linearGradient>
    <clipPath id="footClip">
      <rect x="0" y="0" width="900" height="106" rx="16"/>
    </clipPath>
    <style>
      .mono { font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
      .sans { font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif; }
    </style>
  </defs>
  <g clip-path="url(#footClip)">
    <rect width="900" height="106" fill="#0d1424"/>
    <path d="M0 44 C180 12 360 76 540 44 C720 12 810 60 900 36 L900 106 L0 106 Z" fill="url(#wave1)"/>
    <path d="M0 62 C220 92 420 26 660 58 C780 74 845 50 900 58 L900 106 L0 106 Z" fill="url(#wave2)"/>
    <text x="450" y="54" text-anchor="middle" class="sans" font-size="15" font-weight="600" fill="#f1f5f9">Thanks for stopping by — let's build something reliable.</text>
    <text x="450" y="76" text-anchor="middle" class="mono" font-size="11" fill="#94a3b8">github.com/madangowdru17-star  •  Crafted with Python &amp; Custom SVGs</text>
  </g>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate GitHub profile SVGs")
    parser.add_argument("--input", help="Path to GraphQL JSON response file")
    parser.add_argument("--login", default="madangowdru17-star", help="GitHub username")
    parser.add_argument("--out", default="assets", help="Output directory for SVGs")
    args = parser.parse_args()

    if args.input:
        raw = json.loads(Path(args.input).read_text(encoding="utf-8"))
    else:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if not token:
            raise SystemExit("Provide --input <json> or set GITHUB_TOKEN.")
        raw = fetch_graphql(args.login, token)

    metrics = compute_metrics(raw)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    files = {
        "hero-banner.svg": render_hero_banner(),
        "stats-card.svg": render_stats_card(metrics),
        "languages-card.svg": render_languages_card(metrics),
        "activity-graph.svg": render_activity_graph(metrics),
        "divider.svg": render_divider(),
        "footer.svg": render_footer(),
    }
    for fname, content in files.items():
        (out / fname).write_text(content, encoding="utf-8")
        print(f"Wrote {out / fname} ({len(content)} bytes)")


if __name__ == "__main__":
    main()
