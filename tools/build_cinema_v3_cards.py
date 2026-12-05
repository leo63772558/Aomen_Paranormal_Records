"""Render crisp 1920x1080 V3 five-act cinema black cards, transparent landmark wipe badges, and upgraded St. Paul's endcard."""

from __future__ import annotations

import base64
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
WORK_DIR = ROOT / "docs" / "build_reports" / "trailer_v3_work"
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


def render_png(browser: Path, html_text: str, out_png: Path, transparent: bool = False) -> None:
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
        ]
        if transparent:
            cmd.append("--default-background-color=00000000")
        cmd.append(hp.resolve().as_uri())
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)


BLACK_CARDS = [
    ("v3_card_01_weekend", "一次普通的澳门周末行", "MACAU · TWO-DAY TRIP", "normal"),
    ("v3_card_02_night", "入夜之后，一切都变了", "WHEN NIGHT FALLS", "crimson"),
    ("v3_card_03_landmarks", "所有地标，真实存在", "实景取材 · 高度还原", "gold"),
    ("v3_card_04_opera", "非遗粤剧 · 物理实操解谜", "CANTONESE OPERA · TACTILE HORROR", "gold"),
    ("v3_card_05_bus33", "33 路末班车 · 听声辨伪", "ROUTE 33 · LAST BUS OVER THE BRIDGE", "normal"),
]

WIPE_BADGES = [
    ("badge_stpaul_real", "left", "实景摄影", "澳门 · 大三巴牌坊"),
    ("badge_stpaul_game", "right", "游戏还原", "第一章 · 大三巴雨夜"),
    ("badge_bunker_real", "left", "团队实地夜探", "澳门 · 松山防空洞"),
    ("badge_bunker_game", "right", "游戏还原", "第二章 · 松山防空洞"),
    ("badge_hacsa_real", "left", "实景摄影", "澳门 · 路环黑沙海滩"),
    ("badge_hacsa_game", "right", "游戏还原", "第五章 · 黑沙海滩夜战"),
]


def main() -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    browser = find_browser()
    ff = font_face_css()

    for name, title, sub_line, style in BLACK_CARDS:
        if style == "gold":
            text_col = "#F9E2A0"
            glow = "0 0 36px rgba(217,168,78,0.52), 0 4px 18px rgba(0,0,0,0.96)"
            bg = "radial-gradient(ellipse at 50% 50%, rgba(34,42,32,0.58) 0%, rgba(7,11,9,0.96) 58%, #030504 100%)"
            rule_col = "rgba(225,176,84,0.95)"
        elif style == "crimson":
            text_col = "#F5E8DC"
            glow = "0 0 34px rgba(178,42,34,0.58), 0 4px 18px rgba(0,0,0,0.98)"
            bg = "radial-gradient(ellipse at 50% 50%, rgba(44,14,14,0.56) 0%, rgba(8,5,6,0.97) 58%, #020202 100%)"
            rule_col = "rgba(196,64,52,0.95)"
        else:
            text_col = "#F5EEDB"
            glow = "0 4px 18px rgba(0,0,0,0.95)"
            bg = "radial-gradient(ellipse at 50% 50%, rgba(18,30,24,0.48) 0%, rgba(6,10,8,0.96) 58%, #030504 100%)"
            rule_col = "rgba(217,168,78,0.92)"

        sub_is_cn = any("\u4e00" <= ch <= "\u9fff" for ch in sub_line)
        sub_font = "'STZhongsong', 'FangSong', 'SimSun', serif" if sub_is_cn else "Georgia, 'Times New Roman', serif"
        sub_size = "28px" if sub_is_cn else "18px"
        sub_ls = "10px" if sub_is_cn else "7px"

        html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
{ff}
html, body {{
  margin: 0; padding: 0; width: 1920px; height: 1080px; overflow: hidden;
  background: {bg};
  display: flex; flex-direction: column; align-items: center; justify-content: center;
}}
.title {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: {'74px' if style == 'gold' else '66px'};
  font-weight: 700;
  letter-spacing: {'14px' if style == 'gold' else '10px'};
  color: {text_col};
  text-shadow: {glow};
  line-height: 1.2;
  padding-left: {'14px' if style == 'gold' else '10px'};
}}
.rule {{
  margin-top: 26px;
  width: {'260px' if style == 'gold' else '200px'};
  height: 2px;
  background: linear-gradient(90deg, rgba(217,168,78,0) 0%, {rule_col} 50%, rgba(217,168,78,0) 100%);
}}
.sub {{
  margin-top: 20px;
  font-family: {sub_font};
  font-size: {sub_size};
  letter-spacing: {sub_ls};
  color: rgba(232,212,168,0.84);
  padding-left: {sub_ls};
}}
</style></head><body>
<div class="title">{title}</div>
<div class="rule"></div>
<div class="sub">{sub_line}</div>
</body></html>"""
        out = CARDS_DIR / f"{name}.png"
        render_png(browser, html, out, transparent=False)
        print(f"OK  {out.name}")

    # Transparent 1920x1080 corner comparison badges for the 3 GPU gold-line landmark wipes
    for name, side, tag, place in WIPE_BADGES:
        is_left = side == "left"
        pos_css = "left: 56px; bottom: 52px;" if is_left else "right: 56px; bottom: 52px;"
        border_side = "border-left: 4px solid #E8C06A;" if is_left else "border-right: 4px solid #E8C06A;"
        align_css = "align-items: flex-start; text-align: left;" if is_left else "align-items: flex-end; text-align: right;"
        html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html, body {{
  margin: 0; padding: 0; width: 1920px; height: 1080px; overflow: hidden;
  background: transparent;
}}
.badge {{
  position: absolute; {pos_css}
  display: flex; flex-direction: column; {align_css}
  padding: 16px 28px;
  background: rgba(9, 17, 14, 0.84);
  border: 1px solid rgba(226, 184, 96, 0.45);
  {border_side}
  border-radius: 3px;
  box-shadow: 0 8px 28px rgba(0, 0, 0, 0.72);
}}
.kicker {{
  font-family: 'Microsoft YaHei', sans-serif;
  font-size: 18px; font-weight: 700; letter-spacing: 4px;
  color: #E8C06A;
  margin-bottom: 6px;
}}
.place {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 34px; font-weight: 700; letter-spacing: 4px;
  color: #F7F1E2;
  text-shadow: 0 2px 8px rgba(0,0,0,0.9);
}}
</style></head><body>
<div class="badge"><div class="kicker">{tag}</div><div class="place">{place}</div></div>
</body></html>"""
        out = CARDS_DIR / f"{name}.png"
        render_png(browser, html, out, transparent=True)
        print(f"OK  {out.name}")

    # Upgraded 1920x1080 button-free St. Paul's cover endcard highlighting Cantonese opera + 7 real landmarks + 29 Cantonese lines!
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
  background: linear-gradient(90deg, rgba(8,16,13,0.88) 0%, rgba(8,16,13,0.58) 44%, rgba(8,16,13,0.10) 76%, rgba(8,16,13,0.24) 100%);
}}
.left-block {{
  position: absolute; left: 112px; top: 290px; width: 900px;
}}
.kicker {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 30px; letter-spacing: 7.5px; color: #DFC282;
  margin-bottom: 20px;
  text-shadow: 0 3px 12px rgba(0,0,0,0.92);
}}
.rule {{
  width: 520px; height: 2px;
  background: linear-gradient(90deg, rgba(217,168,78,0.95) 0%, rgba(217,168,78,0.08) 100%);
  margin-bottom: 34px;
}}
.main-title {{
  font-family: 'GameSong', 'STZhongsong', 'SimSun', serif;
  font-size: 138px; font-weight: 900; letter-spacing: 15px;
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
  background: rgba(12,24,19,0.86);
  border: 1px solid rgba(217,168,78,0.75);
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
  <div class="stats">7 章实景 · 非遗粤剧 · 29 条纯正港澳粤语</div>
  <div class="team">菜農子弟 · 出品</div>
</div>
</body></html>"""
    end_png = CARDS_DIR / "v3_endcard_1080p.png"
    render_png(browser, endcard_html, end_png, transparent=False)
    print(f"OK  {end_png.name}")


if __name__ == "__main__":
    main()
