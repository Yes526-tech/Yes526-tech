"""Generate animated green GitHub stats and contribution snake SVGs."""

import datetime
import json
import os
import re
import ssl
import urllib.request
from typing import Dict, List, Tuple


USERNAME = os.environ.get("GITHUB_USERNAME", "Yes526-tech")
STATS_OUTPUT_PATH = os.environ.get("OUTPUT_PATH", "assets/live-stats.svg")
SNAKE_OUTPUT_PATH = os.environ.get("SNAKE_OUTPUT_PATH", "assets/snake-green.svg")

LANGUAGES: List[Tuple[str, int, str]] = [
    ("C# / .NET", 45, "#4ade80"),
    ("TypeScript", 25, "#22c55e"),
    ("Python", 15, "#10b981"),
    ("JavaScript", 10, "#34d399"),
    ("Go", 3, "#6ee7b7"),
    ("PHP", 2, "#a7f3d0"),
]

LEVEL_COLORS = {
    0: "#0c1a13",
    1: "#064e3b",
    2: "#047857",
    3: "#10b981",
    4: "#4ade80",
}


def _ssl_context() -> ssl.SSLContext:
    mac_ca = "/etc/ssl/cert.pem"
    if os.path.exists(mac_ca):
        return ssl.create_default_context(cafile=mac_ca)
    return ssl.create_default_context()


def fetch_text(url: str, headers: Dict[str, str] | None = None) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "github-profile-stats-generator",
            **(headers or {}),
        },
    )
    with urllib.request.urlopen(req, timeout=20, context=_ssl_context()) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_contributions(username: str) -> Tuple[int, List[Tuple[str, int, int]]]:
    html = fetch_text(f"https://github.com/users/{username}/contributions")

    heading_match = re.search(r"([\d,]+)\s+contributions\s+in\s+the\s+last\s+year", html)
    total_year = int(heading_match.group(1).replace(",", "")) if heading_match else 0

    tooltips: Dict[str, int] = {}
    for tid, text in re.findall(
        r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]+)</tool-tip>', html
    ):
        num_match = re.match(r"(\d+)\s+contribution", text.strip())
        tooltips[tid] = int(num_match.group(1)) if num_match else 0

    days: List[Tuple[str, int, int]] = []
    for tag in re.findall(r"<td\b[^>]*ContributionCalendar-day[^>]*>", html):
        date_m = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        id_m = re.search(r'\bid="([^"]+)"', tag)
        lvl_m = re.search(r'data-level="(\d+)"', tag)
        if not (date_m and id_m and lvl_m):
            continue
        date_str = date_m.group(1)
        level = int(lvl_m.group(1))
        count = tooltips.get(id_m.group(1), 0)
        days.append((date_str, level, count))

    days.sort(key=lambda item: item[0])
    if total_year == 0 and days:
        total_year = sum(c for _, _, c in days)
    return total_year, days


def compute_streaks(days: List[Tuple[str, int, int]]) -> Tuple[int, int, int]:
    if not days:
        return 0, 0, 0

    active_days = sum(1 for _, level, count in days if level > 0 or count > 0)

    longest = 0
    running = 0
    for _, level, count in days:
        if level > 0 or count > 0:
            running += 1
            longest = max(longest, running)
        else:
            running = 0

    current = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx][1] == 0 and days[idx][2] == 0:
        idx -= 1
    while idx >= 0 and (days[idx][1] > 0 or days[idx][2] > 0):
        current += 1
        idx -= 1

    return active_days, current, longest


def fetch_user_profile(username: str) -> Dict[str, int]:
    headers: Dict[str, str] = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        data = json.loads(fetch_text(f"https://api.github.com/users/{username}", headers))
        return {
            "public_repos": int(data.get("public_repos", 0)),
            "followers": int(data.get("followers", 0)),
        }
    except Exception:
        return {"public_repos": 0, "followers": 0}


def build_stats_svg(
    username: str,
    total_year: int,
    active_days: int,
    current_streak: int,
    longest_streak: int,
    days: List[Tuple[str, int, int]],
    profile: Dict[str, int],
) -> str:
    now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    total_fmt = f"{total_year:,}"

    recent = days[-28:] if len(days) >= 28 else days
    max_recent = max((c for _, _, c in recent), default=1) or 1
    spark_bars = []
    bar_w = 8
    gap = 4
    base_x = 466
    base_y = 216
    max_h = 46
    for i, (d_str, lvl, cnt) in enumerate(recent):
        val = cnt if cnt > 0 else lvl
        h = max(4, int((val / max_recent) * max_h)) if val > 0 else 3
        x = base_x + i * (bar_w + gap)
        y = base_y - h
        fill = "#0f2e20" if val == 0 else ("#16a34a" if lvl <= 2 else "#4ade80")
        delay = round(0.03 * i, 2)
        spark_bars.append(
            f'<rect x="{x}" y="{y}" width="{bar_w}" height="{h}" rx="2.5" fill="{fill}">'
            f'<animate attributeName="height" from="0" to="{h}" dur="0.6s" begin="{delay}s" fill="freeze"/>'
            f'<animate attributeName="y" from="{base_y}" to="{y}" dur="0.6s" begin="{delay}s" fill="freeze"/>'
            f"<title>{d_str}: {cnt} katki</title>"
            f"</rect>"
        )

    lang_rows = []
    row_y = 92
    for idx, (name, pct, color) in enumerate(LANGUAGES):
        y = row_y + idx * 24
        track_w = 220
        fill_w = max(8, int(track_w * (pct / 100)))
        delay = round(0.1 + idx * 0.08, 2)
        lang_rows.append(
            f'<text x="36" y="{y}" fill="#d1fae5" font-size="12" font-weight="600" '
            f'font-family="Segoe UI, Ubuntu, sans-serif">{name}</text>'
            f'<rect x="148" y="{y - 10}" width="{track_w}" height="8" rx="4" fill="#0d261b"/>'
            f'<rect x="148" y="{y - 10}" width="0" height="8" rx="4" fill="{color}">'
            f'<animate attributeName="width" from="0" to="{fill_w}" dur="0.9s" begin="{delay}s" fill="freeze"/>'
            f"</rect>"
            f'<text x="380" y="{y}" fill="#6ee7b7" font-size="11.5" font-weight="700" '
            f'font-family="Segoe UI, Ubuntu, sans-serif">{pct}%</text>'
        )

    return f'''<svg width="840" height="256" viewBox="0 0 840 256" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#050d0a"/>
      <stop offset="55%" stop-color="#081712"/>
      <stop offset="100%" stop-color="#0b2219"/>
    </linearGradient>
    <linearGradient id="borderGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#065f46"/>
      <stop offset="50%" stop-color="#4ade80"/>
      <stop offset="100%" stop-color="#10b981"/>
    </linearGradient>
    <linearGradient id="sweepGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#22c55e" stop-opacity="0"/>
      <stop offset="50%" stop-color="#4ade80" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#22c55e" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="cardClip">
      <rect x="1" y="1" width="838" height="254" rx="16"/>
    </clipPath>
  </defs>

  <g clip-path="url(#cardClip)">
    <rect x="1" y="1" width="838" height="254" rx="16" fill="url(#bgGrad)" stroke="url(#borderGrad)" stroke-width="1.5"/>

    <rect x="-260" y="0" width="260" height="256" fill="url(#sweepGrad)">
      <animate attributeName="x" from="-260" to="920" dur="5.5s" repeatCount="indefinite"/>
    </rect>

    <circle cx="38" cy="34" r="5" fill="#4ade80">
      <animate attributeName="opacity" values="1;0.3;1" dur="1.8s" repeatCount="indefinite"/>
    </circle>
    <circle cx="38" cy="34" r="9" stroke="#22c55e" stroke-opacity="0.4" stroke-width="1.5" fill="none">
      <animate attributeName="r" values="6;13;6" dur="1.8s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.7;0;0.7" dur="1.8s" repeatCount="indefinite"/>
    </circle>
    <text x="56" y="39" fill="#ecfdf5" font-size="16" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">
      @{username} · Canlı Geliştirici Özeti
    </text>
    <rect x="650" y="21" width="160" height="24" rx="12" fill="#0d291d" stroke="#16a34a" stroke-opacity="0.6"/>
    <text x="730" y="37" text-anchor="middle" fill="#86efac" font-size="10.5" font-weight="600" font-family="Segoe UI, Ubuntu, sans-serif">
      SYNC · {now_str}
    </text>

    <line x1="28" y1="56" x2="812" y2="56" stroke="#14532d" stroke-opacity="0.6" stroke-width="1"/>

    <text x="36" y="74" fill="#6ee7b7" font-size="11" font-weight="700" letter-spacing="1.2" font-family="Segoe UI, Ubuntu, sans-serif">
      TEKNOLOJİ VE DİL DAĞILIMI
    </text>
    {''.join(lang_rows)}

    <line x1="436" y1="68" x2="436" y2="232" stroke="#14532d" stroke-opacity="0.6" stroke-width="1"/>

    <text x="466" y="74" fill="#6ee7b7" font-size="11" font-weight="700" letter-spacing="1.2" font-family="Segoe UI, Ubuntu, sans-serif">
      SON 12 AY KATKI PERFORMANSI
    </text>

    <rect x="466" y="88" width="166" height="58" rx="10" fill="#0c1f17" stroke="#166534"/>
    <text x="480" y="114" fill="#4ade80" font-size="22" font-weight="800" font-family="Segoe UI, Ubuntu, sans-serif">{total_fmt}</text>
    <text x="480" y="133" fill="#a7f3d0" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">Yıllık Toplam Katkı</text>

    <rect x="646" y="88" width="164" height="58" rx="10" fill="#0c1f17" stroke="#166534"/>
    <text x="660" y="114" fill="#22c55e" font-size="22" font-weight="800" font-family="Segoe UI, Ubuntu, sans-serif">{active_days} gün</text>
    <text x="660" y="133" fill="#a7f3d0" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">Aktif Seri: {current_streak}g · En Uzun: {longest_streak}g</text>

    <text x="466" y="164" fill="#86efac" font-size="10.5" font-weight="600" font-family="Segoe UI, Ubuntu, sans-serif">
      Son 28 Gün Aktivite Nabzı · Açık Repo: {profile["public_repos"]} (Özel repolar dahil)
    </text>
    {''.join(spark_bars)}
  </g>
</svg>
'''


def build_snake_svg(total_year: int, days: List[Tuple[str, int, int]]) -> str:
    cols = 53
    rows = 7
    cell = 11
    step = 14.5
    x0 = 36.0
    y0 = 44.0
    dur = 22.0

    # Pad or trim to 53x7 grid aligned by week columns
    grid_days = days[-(cols * rows) :]
    cells: List[str] = []
    path_points: List[Tuple[float, float]] = []

    # Build serpentine order for snake traversal
    order: List[Tuple[int, int]] = []
    for c in range(cols):
        row_iter = range(rows) if c % 2 == 0 else range(rows - 1, -1, -1)
        for r in row_iter:
            order.append((c, r))

    visit_frac: Dict[Tuple[int, int], float] = {}
    total_steps = max(1, len(order) - 1)
    for idx, (c, r) in enumerate(order):
        cx = x0 + c * step + cell / 2
        cy = y0 + r * step + cell / 2
        path_points.append((round(cx, 1), round(cy, 1)))
        visit_frac[(c, r)] = idx / total_steps

    for idx, (d_str, level, count) in enumerate(grid_days):
        c = idx // rows
        r = idx % rows
        if c >= cols:
            continue
        x = round(x0 + c * step, 1)
        y = round(y0 + r * step, 1)
        base_color = LEVEL_COLORS.get(level, "#0c1a13")
        if level > 0:
            t = visit_frac.get((c, r), 0.5)
            t0 = max(0.0, round(t - 0.01, 4))
            t1 = round(t, 4)
            t2 = min(0.999, round(t + 0.025, 4))
            cells.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" fill="{base_color}">'
                f'<animate attributeName="fill" '
                f'values="{base_color};{base_color};#bbf7d0;#0c1a13;#0c1a13;{base_color}" '
                f'keyTimes="0;{t0};{t1};{t2};0.96;1" '
                f'dur="{dur}s" repeatCount="indefinite"/>'
                f"<title>{d_str}: {count} katki</title>"
                f"</rect>"
            )
        else:
            cells.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" fill="{base_color}">'
                f"<title>{d_str}: 0 katki</title>"
                f"</rect>"
            )

    path_d = "M " + " L ".join(f"{px} {py}" for px, py in path_points)

    snake_segments = []
    seg_specs = [
        (5.6, "#bef264", "0s"),
        (4.9, "#4ade80", "-0.14s"),
        (4.3, "#22c55e", "-0.28s"),
        (3.7, "#10b981", "-0.42s"),
        (3.0, "#059669", "-0.56s"),
    ]
    for radius, color, begin in seg_specs:
        snake_segments.append(
            f'<circle r="{radius}" fill="{color}">'
            f'<animateMotion path="{path_d}" dur="{dur}s" begin="{begin}" repeatCount="indefinite"/>'
            f"</circle>"
        )

    total_fmt = f"{total_year:,}"
    return f'''<svg width="840" height="168" viewBox="0 0 840 168" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="snakeBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#050d0a"/>
      <stop offset="100%" stop-color="#091a13"/>
    </linearGradient>
    <linearGradient id="snakeBorder" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#065f46"/>
      <stop offset="50%" stop-color="#22c55e"/>
      <stop offset="100%" stop-color="#065f46"/>
    </linearGradient>
  </defs>

  <rect x="1" y="1" width="838" height="166" rx="16" fill="url(#snakeBg)" stroke="url(#snakeBorder)" stroke-width="1.5"/>

  <circle cx="36" cy="24" r="4.5" fill="#4ade80">
    <animate attributeName="opacity" values="1;0.35;1" dur="1.6s" repeatCount="indefinite"/>
  </circle>
  <text x="50" y="28" fill="#d1fae5" font-size="12.5" font-weight="700" letter-spacing="0.8" font-family="Segoe UI, Ubuntu, sans-serif">
    YEŞİL KATKI YILANI · SON 52 HAFTA AKTİVİTE HARİTASI
  </text>
  <rect x="698" y="13" width="112" height="22" rx="11" fill="#0d291d" stroke="#16a34a" stroke-opacity="0.6"/>
  <text x="754" y="28" text-anchor="middle" fill="#86efac" font-size="11" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">
    {total_fmt} KATKI
  </text>

  {''.join(cells)}
  {''.join(snake_segments)}
</svg>
'''


def main() -> None:
    total_year, days = fetch_contributions(USERNAME)
    active_days, current_streak, longest_streak = compute_streaks(days)
    profile = fetch_user_profile(USERNAME)

    stats_svg = build_stats_svg(
        USERNAME,
        total_year,
        active_days,
        current_streak,
        longest_streak,
        days,
        profile,
    )
    snake_svg = build_snake_svg(total_year, days)

    os.makedirs(os.path.dirname(STATS_OUTPUT_PATH), exist_ok=True)
    with open(STATS_OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(stats_svg)

    os.makedirs(os.path.dirname(SNAKE_OUTPUT_PATH), exist_ok=True)
    with open(SNAKE_OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(snake_svg)

    print(
        f"Generated {STATS_OUTPUT_PATH} & {SNAKE_OUTPUT_PATH}: total_year={total_year}, "
        f"active_days={active_days}, current_streak={current_streak}, longest_streak={longest_streak}"
    )


if __name__ == "__main__":
    main()
