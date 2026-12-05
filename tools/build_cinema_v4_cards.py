"""Render V4 minimalist big-type Chinese-only 1080p cinema cards, prominent Act I Macau location tags,
huge clean landmark wipe badges, Dawn Escape card, and clean St. Paul's endcard."""

from __future__ import annotations

import base64
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
WORK_DIR = ROOT / "docs" / "build_reports" / "trailer_v4_work"
CARDS_DIR = WORK_DIR / "cards_1080p"
FONT_SUBSET = ROOT / "assets" / "fonts" / "noto_serif_sc_subset.ttf"
MENU_COVER = ROOT / "assets" / "ui" / "menu_macau_026.png"
ESCAPE_DAWN = ROOT / "assets" / "ui" / "ending_escape_v10.png"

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


# ZERO unnecessary tiny English filler — BIG, CLEAN, COMMANDING CHINESE TITLES!
BLACK_CARDS = [
    ("v4_card_opening", "原本，只是周末两日游", "normal", 94),
    ("v4_card_night", "入夜，一切都变了", "crimson", 94),
    ("v4_card_landmarks", "所有地标 · 高度还原", "gold", 98),
    ("v4_card_opera", "非遗粤剧 · 肉铺追魂", "gold", 94),
    ("v4_card_bus33", "33 路末班车", "normal", 102),
]

# Prominent opening Macau landmark location overlays (68px HUGE centered top banner!)
LOCATION_OVERLAYS = [
    ("ov_hkzm_bus", "港珠澳大桥 · 金巴跨海"),
    ("ov_transmac_bus", "澳门口岸 · 新福利巴士 MOP $6"),
]

# Huge, crisp, minimal corner badges for the 3 GPU gold-line landmark wipes!
WIPE_BADGES = [
    ("badge_stpaul_real", "left", "大三巴实景", False),
    ("badge_stpaul_game", "right", "游戏雨夜还原", False),
    ("badge_bunker_real", "left", "作者实地夜探 · 真实经历", True),
    ("badge_bunker_game", "right", "游戏 1:1 还原", True),
    ("badge_hacsa_real", "left", "黑沙海滩夜拍", False),
    ("badge_hacsa_game", "right", "游戏黑沙夜战", False),
]


def main() -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    browser = find_browser()
    ff = font_face_css()

    # 1. Big minimalist Chinese-only black cards
    for name, title, style, fsize in BLACK_CARDS:
        if style == "gold":
            text_col = "#FCE6A6"
            glow = "0 0 42px rgba(224,174,78,0.58), 0 5px 20px rgba(0,0,0,0.96)"
            bg = "radial-gradient(ellipse at 50% 50%, rgba(36,44,32,0.58) 0%, rgba(7,11,9,0.96) 58%, #030504 100%)"
            rule_col = "rgba(232,184,88,0.96)"
        elif style == "crimson":
            text_col = "#F7E9DE"
            glow = "0 0 38px rgba(188,42,34,0.62), 0 5px 20px rgba(0,0,0,0.98)"
            bg = "radial-gradient(ellipse at 50% 50%, rgba(48,14,14,0.58) 0%, rgba(8,5,6,0.97) 58%, #020202 100%)"
            rule_col = "rgba(206,66,54,0.96)"
        else:
            text_col = "#F6EFE0"
            glow = "0 5px 20px rgba(0,0,0,0.95)"
            bg = "radial-gradient(ellipse at 50% 50%, rgba(18,32,26,0.50) 0%, rgba(6,10,8,0.96) 58%, #030504 100%)"
            rule_col = "rgba(220,174,82,0.92)"

        html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
{ff}
html, body {{
  margin: 0; padding: 0; width: 1920px; height: 1080px; overflow: hidden;
  background: {bg};
  display: flex; flex-direction: column; align-items: center; justify-content: center;
}}
.title {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: {fsize}px;
  font-weight: 700;
  letter-spacing: 14px;
  color: {text_col};
  text-shadow: {glow};
  line-height: 1.2;
  padding-left: 14px;
}}
.rule {{
  margin-top: 30px;
  width: 300px;
  height: 3px;
  background: linear-gradient(90deg, rgba(217,168,78,0) 0%, {rule_col} 50%, rgba(217,168,78,0) 100%);
}}
</style></head><body>
<div class="title">{title}</div>
<div class="rule"></div>
</body></html>"""
        out = CARDS_DIR / f"{name}.png"
        render_png(browser, html, out, transparent=False)
        print(f"OK  {out.name}")

    # 2. HUGE 68px centered top-banner opening Macau landmark tags (unmistakable from back row, zero face/coin-box blocking!)
    for name, label in LOCATION_OVERLAYS:
        html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html, body {{
  margin: 0; padding: 0; width: 1920px; height: 1080px; overflow: hidden;
  background: transparent;
}}
.top-veil {{
  position: absolute; top: 0; left: 0; width: 1920px; height: 190px;
  background: linear-gradient(180deg, rgba(6,13,10,0.92) 0%, rgba(6,13,10,0.62) 56%, rgba(6,13,10,0.0) 100%);
  display: flex; flex-direction: column; align-items: center; justify-content: flex-start;
  padding-top: 26px; box-sizing: border-box;
}}
.loc {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 68px; font-weight: 700; letter-spacing: 8px;
  padding-left: 8px;
  color: #FCE9B0;
  text-shadow: 0 0 28px rgba(224,174,78,0.52), 0 4px 16px rgba(0,0,0,0.98);
  line-height: 1.15;
}}
.rule {{
  margin-top: 14px;
  width: 340px; height: 3px;
  background: linear-gradient(90deg, rgba(232,184,88,0) 0%, rgba(232,184,88,0.96) 50%, rgba(232,184,88,0) 100%);
}}
</style></head><body>
<div class="top-veil"><div class="loc">{label}</div><div class="rule"></div></div>
</body></html>"""
        out = CARDS_DIR / f"{name}.png"
        render_png(browser, html, out, transparent=True)
        print(f"OK  {out.name}")

    # 3. Huge 58~64px, high-contrast corner plaques for the 3 GPU gold-line landmark wipes
    for name, side, label, gold_hi in WIPE_BADGES:
        is_left = side == "left"
        pos_css = "left: 48px; bottom: 44px;" if is_left else "right: 48px; bottom: 44px;"
        border_side = "border-left: 8px solid #F2CE74;" if is_left else "border-right: 8px solid #F2CE74;"
        txt_col = "#FCE9A8" if gold_hi else "#FAF4E6"
        fsize = "58px" if len(label) >= 10 else "64px"
        html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html, body {{
  margin: 0; padding: 0; width: 1920px; height: 1080px; overflow: hidden;
  background: transparent;
}}
.badge {{
  position: absolute; {pos_css}
  padding: 20px 38px;
  background: rgba(7, 15, 12, 0.91);
  border: 2px solid rgba(238, 194, 100, 0.68);
  {border_side}
  border-radius: 4px;
  box-shadow: 0 12px 34px rgba(0, 0, 0, 0.84);
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: {fsize}; font-weight: 700; letter-spacing: 6px;
  color: {txt_col};
  text-shadow: 0 0 22px rgba(224,174,78,0.40), 0 4px 14px rgba(0,0,0,0.96);
  white-space: nowrap;
  line-height: 1.15;
}}
</style></head><body>
<div class="badge">{label}</div>
</body></html>"""
        out = CARDS_DIR / f"{name}.png"
        render_png(browser, html, out, transparent=True)
        print(f"OK  {out.name}")

    # 4. Dawn Escape「逃出生天」1080p full-bleed cinema climax visual
    dawn_b64 = base64.b64encode(ESCAPE_DAWN.read_bytes()).decode("ascii")
    dawn_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
{ff}
html, body {{
  margin: 0; padding: 0; width: 1920px; height: 1080px; overflow: hidden;
  background: #0B1210;
}}
.bg {{
  position: absolute; inset: 0;
  background: url('data:image/png;base64,{dawn_b64}') center/cover no-repeat;
  filter: brightness(1.06) contrast(1.05);
}}
.veil {{
  position: absolute; inset: 0;
  background: radial-gradient(ellipse at 50% 50%, rgba(12,18,16,0.34) 0%, rgba(6,10,9,0.68) 100%);
}}
.center {{
  position: absolute; inset: 0;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
}}
.title {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 112px; font-weight: 700; letter-spacing: 24px;
  padding-left: 24px;
  color: #FCF0D0;
  text-shadow: 0 0 46px rgba(235,186,92,0.72), 0 6px 26px rgba(0,0,0,0.96);
}}
.rule {{
  margin-top: 26px; width: 320px; height: 3px;
  background: linear-gradient(90deg, rgba(235,186,92,0) 0%, rgba(235,186,92,0.95) 50%, rgba(235,186,92,0) 100%);
}}
</style></head><body>
<div class="bg"></div>
<div class="veil"></div>
<div class="center">
  <div class="title">逃出生天</div>
  <div class="rule"></div>
</div>
</body></html>"""
    dawn_png = CARDS_DIR / "v4_escape_dawn.png"
    render_png(browser, dawn_html, dawn_png, transparent=False)
    print(f"OK  {dawn_png.name}")

    # 5. Clean 1080p St. Paul's cover endcard (fewer, bigger, cleaner Chinese text!)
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
  background: linear-gradient(90deg, rgba(8,16,13,0.88) 0%, rgba(8,16,13,0.56) 44%, rgba(8,16,13,0.08) 76%, rgba(8,16,13,0.22) 100%);
}}
.left-block {{
  position: absolute; left: 112px; top: 296px; width: 900px;
}}
.kicker {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 34px; letter-spacing: 8px; color: #E4C682;
  margin-bottom: 22px;
  text-shadow: 0 3px 12px rgba(0,0,0,0.92);
}}
.rule {{
  width: 520px; height: 2px;
  background: linear-gradient(90deg, rgba(217,168,78,0.95) 0%, rgba(217,168,78,0.08) 100%);
  margin-bottom: 34px;
}}
.main-title {{
  font-family: 'GameSong', 'STZhongsong', 'SimSun', serif;
  font-size: 144px; font-weight: 900; letter-spacing: 16px;
  color: #F7F0DE;
  text-shadow: 6px 7px 0 rgba(78,34,26,0.86), 0 10px 38px rgba(0,0,0,0.96);
  line-height: 1.06;
  margin: 0;
}}
.stats {{
  margin-top: 52px;
  display: inline-block;
  white-space: nowrap;
  padding: 16px 30px;
  background: rgba(12,24,19,0.86);
  border: 1px solid rgba(217,168,78,0.78);
  border-radius: 4px;
  font-family: 'Microsoft YaHei', sans-serif;
  font-size: 30px; font-weight: 600; letter-spacing: 3px;
  color: #F5E6C0;
  text-shadow: 0 2px 6px rgba(0,0,0,0.92);
}}
.team {{
  margin-top: 28px;
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 30px; letter-spacing: 6px; color: #C5D1C9;
  text-shadow: 0 3px 10px rgba(0,0,0,0.95);
}}
</style></head><body>
<div class="bg"></div>
<div class="veil"></div>
<div class="left-block">
  <div class="kicker">澳门真实地标 · 民间怪谈实录</div>
  <div class="rule"></div>
  <h1 class="main-title">澳诡实录</h1>
  <div class="stats">7 章实景 · 非遗粤剧 · 纯正港澳粤语</div>
  <div class="team">菜農子弟 · 出品</div>
</div>
</body></html>"""
    end_png = CARDS_DIR / "v4_endcard_1080p.png"
    render_png(browser, endcard_html, end_png, transparent=False)
    print(f"OK  {end_png.name}")


if __name__ == "__main__":
    main()
