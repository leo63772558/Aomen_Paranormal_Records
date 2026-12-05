"""Render transparent 1280x720 cinema title/subtitle overlays and S14 endcard via headless Edge."""

from __future__ import annotations

import base64
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
WORK_DIR = ROOT / "docs" / "build_reports" / "trailer_work"
OVERLAY_DIR = WORK_DIR / "overlays"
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


TOP_CARDS = [
    ("top_01_macau", "真实澳门 · 实景取材", False),
    ("top_02_weekend", "原本，只是周末两日游", False),
    ("top_03_stairs", "直到他倒在楼梯口……", False),
    ("top_04_real_places", "所有地标，真实存在", True),
    ("top_05_light", "实时遮挡光影 · 光停暗动", False),
    ("top_06_physical", "动手操作 · 真实物理机关", False),
    ("top_07_bus33", "33 路末班车 · 听声辨伪", False),
]

SUBTITLES = [
    ("sub_01_handrail", "（粤 / 葡 / 普 / 英）", "「请紧握扶手」"),
    ("sub_02_ahhao_happy", "阿豪", "「前面就是大三巴！哥，你和我姐站近一点，我来选拍照的位置。」"),
    ("sub_03_ahhao_dying", "阿豪", "「姐……姐夫……别管我……快去救我姐……」"),
    ("sub_04_bus_anomaly", "降调粤语广播", "「下一站，枉死坡……」"),
    ("sub_05_pipe_code", "两短一长暗号", "「当、当……当」"),
    ("sub_06_where_ahhao", "嘉敏", "「阿豪呢？」"),
]


def render_png(browser: Path, html_text: str, out_png: Path, transparent: bool = True) -> None:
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
            "--window-size=1280,720",
            f"--screenshot={out_png.resolve()}",
        ]
        if transparent:
            cmd.append("--default-background-color=00000000")
        cmd.append(hp.resolve().as_uri())
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)


def main() -> None:
    OVERLAY_DIR.mkdir(parents=True, exist_ok=True)
    browser = find_browser()
    ff = font_face_css()

    # 1. Top title cards (transparent RGBA, subtle top dark vignette + refined Songti serif + thin brass rule)
    for name, text, highlight in TOP_CARDS:
        text_col = "#F7DF9A" if highlight else "#F5EEDB"
        glow = "0 2px 18px rgba(217,168,78,0.55), 0 2px 8px rgba(0,0,0,0.95)" if highlight else "0 2px 12px rgba(0,0,0,0.95)"
        rule_w = "132px" if highlight else "88px"
        html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
{ff}
html, body {{
  margin: 0; padding: 0; width: 1280px; height: 720px; overflow: hidden;
  background: transparent;
}}
.top-veil {{
  position: absolute; top: 0; left: 0; width: 1280px; height: 112px;
  background: linear-gradient(180deg, rgba(8,16,13,0.88) 0%, rgba(8,16,13,0.44) 56%, rgba(8,16,13,0.0) 100%);
  display: flex; flex-direction: column; align-items: center; justify-content: flex-start;
  padding-top: 10px; box-sizing: border-box;
}}
.title-wrap {{
  display: flex; flex-direction: column; align-items: center;
  padding: 4px 36px 8px;
  background: radial-gradient(ellipse at center, rgba(8,16,13,0.86) 46%, rgba(8,16,13,0.0) 100%);
}}
.title {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: {'34px' if highlight else '30px'};
  font-weight: 700;
  letter-spacing: {'6px' if highlight else '4.5px'};
  color: {text_col};
  text-shadow: {glow};
  line-height: 1.15;
}}
.rule {{
  margin-top: 6px;
  width: {rule_w};
  height: 2px;
  background: linear-gradient(90deg, rgba(217,168,78,0) 0%, rgba(217,168,78,0.92) 50%, rgba(217,168,78,0) 100%);
}}
</style></head><body>
<div class="top-veil"><div class="title-wrap"><div class="title">{text}</div><div class="rule"></div></div></div>
</body></html>"""
        out = OVERLAY_DIR / f"{name}.png"
        render_png(browser, html, out, transparent=True)
        print(f"OK  {out.name}")

    # 2. Bottom Cantonese-to-Chinese movie subtitles (clean cinema style, bottom safe area)
    for name, speaker, line in SUBTITLES:
        html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
{ff}
html, body {{
  margin: 0; padding: 0; width: 1280px; height: 720px; overflow: hidden;
  background: transparent;
}}
.bot-veil {{
  position: absolute; bottom: 0; left: 0; width: 1280px; height: 118px;
  background: linear-gradient(0deg, rgba(6,11,9,0.96) 0%, rgba(6,11,9,0.88) 46%, rgba(6,11,9,0.35) 78%, rgba(6,11,9,0.0) 100%);
  display: flex; align-items: flex-end; justify-content: center;
  padding-bottom: 22px; box-sizing: border-box;
}}
.sub {{
  font-family: 'Microsoft YaHei', 'PingFang SC', 'Noto Sans SC', sans-serif;
  font-size: 24px;
  font-weight: 500;
  letter-spacing: 1.2px;
  color: #F4EFE3;
  text-shadow: 0 2px 8px rgba(0,0,0,0.98), 0 0 3px rgba(0,0,0,0.95);
  max-width: 1120px;
  text-align: center;
  line-height: 1.35;
}}
.spk {{
  color: #E2BA68;
  font-weight: 700;
  margin-right: 6px;
}}
</style></head><body>
<div class="bot-veil"><div class="sub"><span class="spk">{speaker}</span>{line}</div></div>
</body></html>"""
        out = OVERLAY_DIR / f"{name}.png"
        render_png(browser, html, out, transparent=True)
        print(f"OK  {out.name}")

    # 3. S14 Official Cover Endcard (button-free menu_macau_026.png + crisp Songti title & 3 metrics)
    cover_b64 = base64.b64encode(MENU_COVER.read_bytes()).decode("ascii")
    endcard_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
{ff}
html, body {{
  margin: 0; padding: 0; width: 1280px; height: 720px; overflow: hidden;
  background: #0E1B16;
}}
.bg {{
  position: absolute; inset: 0;
  background: url('data:image/png;base64,{cover_b64}') center/cover no-repeat;
}}
.veil {{
  position: absolute; inset: 0;
  background: linear-gradient(90deg, rgba(10,20,16,0.82) 0%, rgba(10,20,16,0.52) 44%, rgba(10,20,16,0.10) 76%, rgba(10,20,16,0.22) 100%);
}}
.left-block {{
  position: absolute; left: 74px; top: 196px; width: 580px;
}}
.kicker {{
  font-family: 'GameSong', 'STZhongsong', 'SimSun', serif;
  font-size: 20px; letter-spacing: 5px; color: #DFC282;
  margin-bottom: 14px;
  text-shadow: 0 2px 8px rgba(0,0,0,0.9);
}}
.rule {{
  width: 340px; height: 2px;
  background: linear-gradient(90deg, rgba(217,168,78,0.95) 0%, rgba(217,168,78,0.1) 100%);
  margin-bottom: 22px;
}}
.main-title {{
  font-family: 'GameSong', 'STZhongsong', 'SimSun', serif;
  font-size: 90px; font-weight: 900; letter-spacing: 10px;
  color: #F7F0DE;
  text-shadow: 4px 5px 0 rgba(78,34,26,0.85), 0 6px 26px rgba(0,0,0,0.95);
  line-height: 1.06;
  margin: 0;
}}
.en-sub {{
  margin-top: 12px;
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 16px; letter-spacing: 5.5px; color: #C6B797;
  text-shadow: 0 2px 6px rgba(0,0,0,0.95);
}}
.stats {{
  margin-top: 38px;
  display: inline-block;
  white-space: nowrap;
  padding: 10px 18px;
  background: rgba(14,27,22,0.82);
  border: 1px solid rgba(217,168,78,0.68);
  border-radius: 3px;
  font-family: 'Microsoft YaHei', sans-serif;
  font-size: 18px; font-weight: 600; letter-spacing: 1.8px;
  color: #F3E5BF;
  text-shadow: 0 1px 4px rgba(0,0,0,0.9);
}}
.team {{
  margin-top: 18px;
  font-family: 'GameSong', 'STZhongsong', 'SimSun', serif;
  font-size: 18px; letter-spacing: 4px; color: #C5D1C9;
  text-shadow: 0 2px 6px rgba(0,0,0,0.95);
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
    end_png = OVERLAY_DIR / "s14_endcard.png"
    render_png(browser, endcard_html, end_png, transparent=False)
    print(f"OK  {end_png.name}")


if __name__ == "__main__":
    main()
