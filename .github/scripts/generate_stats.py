"""Generate a minimal dark-green contribution wave SVG card."""

import datetime
import os
import re
import ssl
import urllib.request
from typing import Dict, List, Tuple


USERNAME = os.environ.get("GITHUB_USERNAME", "Yes526-tech")
OUTPUT_PATH = os.environ.get("OUTPUT_PATH", "assets/activity-wave.svg")

# Deep forest-green palette (no bright neon tones)
LEVEL_COLORS = {
    0: "#09150e",
    1: "#063b22",
    2: "#14532d",
    3: "#166534",
    4: "#15803d",
}

WAVE_HIGHLIGHT = {
    1: "#14532d",
    2: "#166534",
    3: "#15803d",
    4: "#22c55e",
}


def _ssl_context() -> ssl.SSLContext:
    mac_ca = "/etc/ssl/cert.pem"
    if os.path.exists(mac_ca):
        return ssl.create_default_context(cafile=mac_ca)
    return ssl.create_default_context()


def fetch_text(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "github-profile-wave-generator"},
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


def build_wave_svg(total_year: int, days: List[Tuple[str, int, int]]) -> str:
    cols = 53
    rows = 7
    cell = 11
    step = 14.2
    x0 = 34.0
    y0 = 46.0
    wave_dur = 7.0

    grid_days = days[-(cols * rows) :]
    active_days = sum(1 for _, lvl, cnt in grid_days if lvl > 0 or cnt > 0)
    cells: List[str] = []

    for idx, (d_str, level, count) in enumerate(grid_days):
        c = idx // rows
        r = idx % rows
        if c >= cols:
            continue
        x = round(x0 + c * step, 1)
        y = round(y0 + r * step, 1)
        base_color = LEVEL_COLORS.get(level, "#09150e")
        if level > 0:
            peak_color = WAVE_HIGHLIGHT.get(level, "#15803d")
            begin = round((c * 0.11 + r * 0.09) % wave_dur, 2)
            cells.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" fill="{base_color}">'
                f'<animate attributeName="fill" values="{base_color};{peak_color};{base_color};{base_color}" '
                f'keyTimes="0;0.18;0.42;1" dur="{wave_dur}s" begin="{begin}s" repeatCount="indefinite"/>'
                f"<title>{d_str}: {count} katki</title>"
                f"</rect>"
            )
        else:
            cells.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" fill="{base_color}">'
                f"<title>{d_str}: 0 katki</title>"
                f"</rect>"
            )

    now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    total_fmt = f"{total_year:,}"

    return f'''<svg width="820" height="190" viewBox="0 0 820 190" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="bgDarkGreen" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#030a06"/>
      <stop offset="100%" stop-color="#07170e"/>
    </linearGradient>
    <linearGradient id="waveBeam" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#15803d" stop-opacity="0"/>
      <stop offset="50%" stop-color="#16a34a" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#15803d" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="waveCardClip">
      <rect x="1" y="1" width="818" height="188" rx="12"/>
    </clipPath>
  </defs>

  <g clip-path="url(#waveCardClip)">
    <rect x="1" y="1" width="818" height="188" rx="12" fill="url(#bgDarkGreen)" stroke="#14532d" stroke-width="1.2"/>

    <rect x="-220" y="0" width="220" height="190" fill="url(#waveBeam)">
      <animate attributeName="x" from="-220" to="900" dur="7s" repeatCount="indefinite"/>
    </rect>

    <circle cx="38" cy="24" r="3.8" fill="#16a34a">
      <animate attributeName="opacity" values="0.9;0.35;0.9" dur="2.6s" repeatCount="indefinite"/>
    </circle>
    <text x="50" y="28" fill="#a7c4b5" font-size="12" font-weight="600" letter-spacing="0.6" font-family="Segoe UI, Ubuntu, sans-serif">
      KATKI HARİTASI · SON 52 HAFTA
    </text>
    <text x="786" y="28" text-anchor="end" fill="#6ca383" font-size="11.5" font-weight="600" font-family="Segoe UI, Ubuntu, sans-serif">
      Son 1 Yıl: {total_fmt} katkı · {active_days} aktif gün
    </text>

    {''.join(cells)}

    <line x1="34" y1="156" x2="786" y2="156" stroke="#0d2e1b" stroke-width="1"/>
    <text x="34" y="174" fill="#6ca383" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">
      C# 45%  ·  TypeScript 25%  ·  Python 15%  ·  JavaScript 10%  ·  Go 3%  ·  PHP 2%
    </text>
    <text x="786" y="174" text-anchor="end" fill="#467259" font-size="10.5" font-family="Segoe UI, Ubuntu, sans-serif">
      Güncelleme: {now_str}
    </text>
  </g>
</svg>
'''


def main() -> None:
    total_year, days = fetch_contributions(USERNAME)
    svg = build_wave_svg(total_year, days)
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {OUTPUT_PATH}: total_year={total_year}")


if __name__ == "__main__":
    main()
