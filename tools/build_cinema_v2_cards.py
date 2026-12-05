"""Render crisp 1920x1080 cinema black-card breath transitions and button-free St. Paul's endcard."""

from __future__ import annotations

import base64
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
WORK_DIR = ROOT / "docs" / "build_reports" / "trailer_v2_work"
CARDS_DIR = WORK_DIR / "cards_1080p"
FONT_SUBSET = ROOT / "assets" / "fonts" / "noto_serif_sc_subset.ttf"
MENU_COVER = ROOT / "assets" / "ui" / "menu_macau_026.png"

EDGE_CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
]


def find_browser() -> Path:
    for p in EDGE_CANDIDATES:
        if p.exists():
            return p
    raise RuntimeError("Edge/Chrome not found")


def font_face_css() -> str:
    if FONT_SUBSET.exists():
        b64 = base64.b64encode(FONT_SUBSET.read_bytes()).decode("ascii")
        return f"""
@font-face {{
  font-family: 'GameSong';
  src: url('data:font/ttf;base64,{b64}') format('truetype');
  font-weight: 100 900;
}}
"""
    return ""


def render_png(browser: Path, html_text: str, out_png: Path) -> None:
    with tempfile.TemporaryDirectory() as td:
        hp = Path(td) / "card.html"
        hp.write_text(html_text, encoding="utf-8")
        cmd = [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            "--force-device-scale-factor=1",
            "--window-size=1920,1080",
            f"--screenshot={out_png.resolve()}",
            hp.resolve().as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)


BLACK_CARDS = [
    ("card_01_weekend", "原本，只是周末两日游", "MACAU · TWO-DAY TRIP", False),
    ("card_02_real_places", "所有地标，真实存在", "EVERY LANDMARK EXISTS IN MACAU", True),
    ("card_03_bus33", "33 路末班车 · 听声辨伪", "ROUTE 33 · LAST BUS OVER THE BRIDGE", False),
]


def main() -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    browser = find_browser()
    ff = font_face_css()

    for name, title, sub_en, highlight in BLACK_CARDS:
        text_col = "#F7DF9A" if highlight else "#F5EEDB"
        glow = (
            "0 0 32px rgba(217,168,78,0.45), 0 4px 18px rgba(0,0,0,0.95)"
            if highlight
            else "0 4px 18px rgba(0,0,0,0.95)"
        )
        bg_glow = (
            "radial-gradient(ellipse at 50% 50%, rgba(28,38,31,0.55) 0%, rgba(7,12,10,0.96) 58%, #040706 100%)"
            if highlight
            else "radial-gradient(ellipse at 50% 50%, rgba(18,30,24,0.48) 0%, rgba(6,10,8,0.96) 58%, #030504 100%)"
        )
        html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
{ff}
html, body {{
  margin: 0; padding: 0; width: 1920px; height: 1080px; overflow: hidden;
  background: {bg_glow};
  display: flex; flex-direction: column; align-items: center; justify-content: center;
}}
.title {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: {'72px' if highlight else '64px'};
  font-weight: 700;
  letter-spacing: {'14px' if highlight else '10px'};
  color: {text_col};
  text-shadow: {glow};
  line-height: 1.2;
  padding-left: {'14px' if highlight else '10px'};
}}
.rule {{
  margin-top: 26px;
  width: {'240px' if highlight else '180px'};
  height: 2px;
  background: linear-gradient(90deg, rgba(217,168,78,0) 0%, rgba(217,168,78,0.92) 50%, rgba(217,168,78,0) 100%);
}}
.sub {{
  margin-top: 18px;
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 18px;
  letter-spacing: 7px;
  color: rgba(206,192,160,0.72);
  padding-left: 7px;
}}
</style></head><body>
<div class="title">{title}</div>
<div class="rule"></div>
<div class="sub">{sub_en}</div>
</body></html>"""
        out = CARDS_DIR / f"{name}.png"
        render_png(browser, html, out)
        print(f"OK  {out.name}")

    # 1920x1080 high-resolution button-free St. Paul's cover endcard
    cover_b64 = base64.b64encode(MENU_COVER.read_bytes()).decode("ascii")
    endcard_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
{ff}
html, body {{
  margin: 0; padding: 0; width: 1920px; height: 1080px; overflow: hidden;
  background: #0B1511;
}}
.bg {{
  position: absolute; inset: 0;
  background: url('data:image/png;base64,{cover_b64}') center/cover no-repeat;
}}
.veil {{
  position: absolute; inset: 0;
  background: linear-gradient(90deg, rgba(8,16,13,0.86) 0%, rgba(8,16,13,0.56) 44%, rgba(8,16,13,0.10) 76%, rgba(8,16,13,0.24) 100%);
}}
.left-block {{
  position: absolute; left: 112px; top: 294px; width: 880px;
}}
.kicker {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 30px; letter-spacing: 7.5px; color: #DFC282;
  margin-bottom: 20px;
  text-shadow: 0 3px 12px rgba(0,0,0,0.92);
}}
.rule {{
  width: 510px; height: 2px;
  background: linear-gradient(90deg, rgba(217,168,78,0.95) 0%, rgba(217,168,78,0.08) 100%);
  margin-bottom: 34px;
}}
.main-title {{
  font-family: 'GameSong', 'STZhongsong', 'SimSun', serif;
  font-size: 136px; font-weight: 900; letter-spacing: 15px;
  color: #F7F0DE;
  text-shadow: 6px 7px 0 rgba(78,34,26,0.86), 0 10px 38px rgba(0,0,0,0.96);
  line-height: 1.06;
  margin: 0;
}}
.en-sub {{
  margin-top: 18px;
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 24px; letter-spacing: 8.5px; color: #C6B797;
  text-shadow: 0 3px 10px rgba(0,0,0,0.95);
}}
.stats {{
  margin-top: 56px;
  display: inline-block;
  white-space: nowrap;
  padding: 15px 28px;
  background: rgba(12,24,19,0.84);
  border: 1px solid rgba(217,168,78,0.72);
  border-radius: 4px;
  font-family: 'Microsoft YaHei', sans-serif;
  font-size: 27px; font-weight: 600; letter-spacing: 2.6px;
  color: #F3E5BF;
  text-shadow: 0 2px 6px rgba(0,0,0,0.92);
}}
.team {{
  margin-top: 26px;
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 27px; letter-spacing: 6px; color: #C5D1C9;
  text-shadow: 0 3px 10px rgba(0,0,0,0.95);
}}
</style></head><body>
<div class="bg"></div>
<div class="veil"></div>
<div class="left-block">
  <div class="kicker">取材自澳门真实地标与民间怪谈</div>
  <div class="rule"></div>
  <h1 class="main-title">澳诡实录</h1>
  <div class="en-sub">AOMEN PARANORMAL RECORDS</div>
  <div class="stats">7 章实景 · 16 枚澳门图鉴 · 29 条纯正港澳粤语</div>
  <div class="team">菜農子弟 · 出品</div>
</div>
</body></html>"""
    end_png = CARDS_DIR / "s14_endcard_1080p.png"
    render_png(browser, endcard_html, end_png)
    print(f"OK  {end_png.name}")


if __name__ == "__main__":
    main()
