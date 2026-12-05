"""Render V6 Theatrical Cinema Master 1080p cards, updated HKZM Bridge banner (without 金巴跨海),
opera radio auto-zoom callout badge ('非遗粤剧 · 78转古唱片《蝴蝶梦》'),
landmark wipe badges, and bookend credits (without bottom school tagline)."""

from __future__ import annotations

import base64
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
SRC_2K = ROOT / "配音试玩.mp4"
WORK_DIR = ROOT / "docs" / "build_reports" / "trailer_v6_work"
CARDS_DIR = WORK_DIR / "cards_1080p"
FONT_SUBSET = ROOT / "assets" / "fonts" / "noto_serif_sc_subset.ttf"
MENU_COVER = ROOT / "assets" / "ui" / "menu_macau_026.png"
FFMPEG = Path(r"C:\Users\29613\AppData\Local\JianyingPro\Apps\9.2.0.13524\ffmpeg.exe")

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


def ensure_clean_hkzm_panorama() -> Path:
    out = WORK_DIR / "hkzm_bridge_clean_pano.png"
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    if not out.exists():
        cmd = [
            str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
            "-ss", "171.00", "-i", str(SRC_2K),
            "-vf", "crop=2516:1416:22:24,crop=2516:985:0:0,scale=1920:864:flags=lanczos",
            "-vframes", "1", str(out),
        ]
        subprocess.run(cmd, check=True)
    return out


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


CINEMA_MATTE_CSS = """
.bar-top, .bar-bot {
  position: absolute; left: 0; width: 1920px; height: 108px;
  background: #020303; z-index: 10;
}
.bar-top { top: 0; border-bottom: 1px solid rgba(222, 182, 98, 0.22); }
.bar-bot { bottom: 0; border-top: 1px solid rgba(222, 182, 98, 0.22); }
"""

CHAPTER_CARDS = [
    ("v6_card_night", "入夜，一切都变了", "crimson", 96),
    ("v6_card_landmarks", "所有地标 · 高度还原", "gold", 98),
    ("v6_card_baxian", "八仙饭店", "gold", 118),
    ("v6_card_bus33", "33 路末班车", "normal", 104),
]

# UPDATED: HKZM Bridge banner says ONLY「港珠澳大桥」(no 金巴跨海!)
LOCATION_OVERLAYS = [
    ("ov_hkzm_bus", "港珠澳大桥"),
    ("ov_transmac_bus", "澳门口岸 · 新福利巴士 MOP $6"),
]

WIPE_BADGES = [
    ("badge_stpaul_real", "left", "大三巴实景", False),
    ("badge_stpaul_game", "right", "游戏场景还原", False),
    ("badge_bunker_real", "left", "作者实地夜探 · 真实经历", True),
    ("badge_bunker_game", "right", "游戏 1:1 还原", True),
    ("badge_hacsa_real", "left", "黑沙海滩夜拍", False),
    ("badge_hacsa_game", "right", "游戏黑沙还原", False),
]


def main() -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    browser = find_browser()
    ff = font_face_css()
    bridge_pano = ensure_clean_hkzm_panorama()
    bridge_b64 = base64.b64encode(bridge_pano.read_bytes()).decode("ascii")
    menu_b64 = base64.b64encode(MENU_COVER.read_bytes()).decode("ascii")

    # 1. BOOKEND OPENING CARD (00.00s)
    opening_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
{ff}
html, body {{
  margin: 0; padding: 0; width: 1920px; height: 1080px; overflow: hidden;
  background: #020303; position: relative;
}}
.bg-bridge {{
  position: absolute; left: 0; top: 108px; width: 1920px; height: 864px;
  background: url('data:image/png;base64,{bridge_b64}') center/cover no-repeat;
  filter: blur(4px) brightness(0.30) saturate(0.75) sepia(0.18);
  transform: scale(1.03);
}}
.veil {{
  position: absolute; left: 0; top: 108px; width: 1920px; height: 864px;
  background: radial-gradient(ellipse at 50% 48%, rgba(20, 26, 22, 0.34) 0%, rgba(5, 8, 7, 0.86) 68%, rgba(2, 3, 3, 0.96) 100%);
}}
{CINEMA_MATTE_CSS}
.center {{
  position: absolute; inset: 0; z-index: 5;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
}}
.title {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 94px; font-weight: 700; letter-spacing: 16px; padding-left: 16px;
  color: #F7EFE0;
  text-shadow: 0 0 36px rgba(226, 180, 88, 0.38), 0 6px 24px rgba(0, 0, 0, 0.96);
  line-height: 1.2;
}}
.rule {{
  margin-top: 32px; width: 320px; height: 2px;
  background: linear-gradient(90deg, rgba(224,178,86,0) 0%, rgba(232,188,96,0.92) 50%, rgba(224,178,86,0) 100%);
}}
</style></head><body>
<div class="bg-bridge"></div>
<div class="veil"></div>
<div class="bar-top"></div>
<div class="bar-bot"></div>
<div class="center">
  <div class="title">原本，只是周末两日游</div>
  <div class="rule"></div>
</div>
</body></html>"""
    render_png(browser, opening_html, CARDS_DIR / "v6_card_opening.png", transparent=False)
    print("OK  v6_card_opening.png")

    # 2. Chapter cards
    for name, title, style, fsize in CHAPTER_CARDS:
        if style == "gold":
            text_col = "#FCE8AC"
            glow = "0 0 46px rgba(226,174,78,0.60), 0 6px 24px rgba(0,0,0,0.98)"
            bg = "radial-gradient(ellipse at 50% 50%, rgba(40,46,32,0.52) 0%, rgba(7,10,9,0.96) 58%, #020303 100%)"
            rule_col = "rgba(234,186,88,0.96)"
        elif style == "crimson":
            text_col = "#F9EAE0"
            glow = "0 0 42px rgba(196,42,34,0.68), 0 6px 24px rgba(0,0,0,0.98)"
            bg = "radial-gradient(ellipse at 50% 50%, rgba(56,14,14,0.62) 0%, rgba(8,4,5,0.97) 58%, #020202 100%)"
            rule_col = "rgba(214,68,54,0.96)"
        else:
            text_col = "#F6EFE0"
            glow = "0 0 32px rgba(180,206,192,0.28), 0 6px 24px rgba(0,0,0,0.98)"
            bg = "radial-gradient(ellipse at 50% 50%, rgba(16,32,28,0.54) 0%, rgba(5,9,8,0.96) 58%, #020303 100%)"
            rule_col = "rgba(222,176,84,0.92)"

        letter_sp = 24 if len(title) <= 4 else 14
        html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
{ff}
html, body {{
  margin: 0; padding: 0; width: 1920px; height: 1080px; overflow: hidden;
  background: {bg}; position: relative;
}}
{CINEMA_MATTE_CSS}
.center {{
  position: absolute; inset: 0; z-index: 5;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
}}
.title {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: {fsize}px; font-weight: 700; letter-spacing: {letter_sp}px; padding-left: {letter_sp}px;
  color: {text_col}; text-shadow: {glow}; line-height: 1.2;
}}
.rule {{
  margin-top: 32px; width: 320px; height: 2px;
  background: linear-gradient(90deg, rgba(217,168,78,0) 0%, {rule_col} 50%, rgba(217,168,78,0) 100%);
}}
</style></head><body>
<div class="bar-top"></div>
<div class="bar-bot"></div>
<div class="center">
  <div class="title">{title}</div>
  <div class="rule"></div>
</div>
</body></html>"""
        out = CARDS_DIR / f"{name}.png"
        render_png(browser, html, out, transparent=False)
        print(f"OK  {out.name}")

    # 3. Prominent opening Macau landmark top banners
    for name, label in LOCATION_OVERLAYS:
        html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html, body {{
  margin: 0; padding: 0; width: 1920px; height: 1080px; overflow: hidden; background: transparent;
}}
.top-veil {{
  position: absolute; top: 0; left: 0; width: 1920px; height: 190px;
  background: linear-gradient(180deg, rgba(5,11,9,0.92) 0%, rgba(5,11,9,0.62) 56%, rgba(5,11,9,0.0) 100%);
  display: flex; flex-direction: column; align-items: center; justify-content: flex-start;
  padding-top: 26px; box-sizing: border-box;
}}
.loc {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 68px; font-weight: 700; letter-spacing: 10px; padding-left: 10px;
  color: #FCE9B0;
  text-shadow: 0 0 28px rgba(224,174,78,0.52), 0 4px 16px rgba(0,0,0,0.98);
  line-height: 1.15;
}}
.rule {{
  margin-top: 14px; width: 320px; height: 3px;
  background: linear-gradient(90deg, rgba(232,184,88,0) 0%, rgba(232,184,88,0.96) 50%, rgba(232,184,88,0) 100%);
}}
</style></head><body>
<div class="top-veil"><div class="loc">{label}</div><div class="rule"></div></div>
</body></html>"""
        out = CARDS_DIR / f"{name}.png"
        render_png(browser, html, out, transparent=True)
        print(f"OK  {out.name}")

    # 4. Sleek golden filmic callout badge for Butcher Shop Radio Auto-Zoom ('非遗粤剧 · 78转古唱片《蝴蝶梦》')
    # Positioned neatly below center so it frames right underneath the zoomed '[E] 调听桌角旧收音机（粤剧）' prompt!
    opera_badge_html = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html, body {
  margin: 0; padding: 0; width: 1920px; height: 1080px; overflow: hidden; background: transparent;
}
.callout {
  position: absolute; left: 50%; bottom: 118px; transform: translateX(-50%);
  padding: 22px 52px;
  background: rgba(8, 15, 12, 0.92);
  border: 2px solid rgba(242, 200, 108, 0.80);
  border-left: 9px solid #F4CE74;
  border-radius: 5px;
  box-shadow: 0 14px 40px rgba(0, 0, 0, 0.88), 0 0 26px rgba(226, 178, 84, 0.28);
  display: flex; flex-direction: column; align-items: center;
}
.main {
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 54px; font-weight: 700; letter-spacing: 8px; padding-left: 8px;
  color: #FCE9AE;
  text-shadow: 0 0 22px rgba(232,184,88,0.52), 0 4px 14px rgba(0,0,0,0.98);
  white-space: nowrap;
}
.sub {
  margin-top: 8px;
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 28px; letter-spacing: 6px; padding-left: 6px;
  color: rgba(240, 224, 188, 0.88);
  white-space: nowrap;
}
</style></head><body>
<div class="callout">
  <div class="main">非遗粤剧 ·《蝴蝶梦》</div>
  <div class="sub">真实 1930s 78转古唱片实录唱腔</div>
</div>
</body></html>"""
    render_png(browser, opera_badge_html, CARDS_DIR / "ov_opera_callout.png", transparent=True)
    print("OK  ov_opera_callout.png")

    # 5. Huge 58~64px high-contrast corner plaques for the 3 GPU gold-line landmark wipes
    for name, side, label, gold_hi in WIPE_BADGES:
        is_left = side == "left"
        pos_css = "left: 48px; bottom: 44px;" if is_left else "right: 48px; bottom: 44px;"
        border_side = "border-left: 8px solid #F2CE74;" if is_left else "border-right: 8px solid #F2CE74;"
        txt_col = "#FCE9A8" if gold_hi else "#FAF4E6"
        fsize = "58px" if len(label) >= 10 else "64px"
        html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html, body {{
  margin: 0; padding: 0; width: 1920px; height: 1080px; overflow: hidden; background: transparent;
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
  white-space: nowrap; line-height: 1.15;
}}
</style></head><body>
<div class="badge">{label}</div>
</body></html>"""
        out = CARDS_DIR / f"{name}.png"
        render_png(browser, html, out, transparent=True)
        print(f"OK  {out.name}")

    # 6. CLOSING STAGE 1: Dawn St. Paul's「澳诡实录」
    title_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
{ff}
html, body {{
  margin: 0; padding: 0; width: 1920px; height: 1080px; overflow: hidden;
  background: #020303; position: relative;
}}
.bg-stpaul {{
  position: absolute; left: 0; top: 108px; width: 1920px; height: 864px;
  background: url('data:image/png;base64,{menu_b64}') 68% 44%/cover no-repeat;
  filter: brightness(0.78) contrast(1.08) saturate(0.95);
}}
.veil {{
  position: absolute; left: 0; top: 108px; width: 1920px; height: 864px;
  background:
    radial-gradient(ellipse at 50% 50%, rgba(6, 11, 9, 0.42) 0%, rgba(4, 8, 7, 0.78) 68%, rgba(2, 4, 4, 0.94) 100%),
    linear-gradient(180deg, rgba(2,4,4,0.45) 0%, rgba(2,4,4,0.08) 45%, rgba(2,4,4,0.52) 100%);
}}
{CINEMA_MATTE_CSS}
.center {{
  position: absolute; inset: 0; z-index: 5;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
}}
.kicker {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 30px; letter-spacing: 12px; padding-left: 12px;
  color: rgba(242, 206, 128, 0.90);
  text-shadow: 0 3px 14px rgba(0,0,0,0.96);
  margin-bottom: 24px;
}}
.main-title {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 162px; font-weight: 700; letter-spacing: 34px; padding-left: 34px;
  color: #FAF2DF;
  text-shadow: 0 0 64px rgba(232, 182, 86, 0.56), 0 10px 34px rgba(0, 0, 0, 0.98);
  line-height: 1.08;
}}
.rule {{
  margin-top: 32px; width: 460px; height: 2px;
  background: linear-gradient(90deg, rgba(232,184,88,0) 0%, rgba(238,194,102,0.95) 50%, rgba(232,184,88,0) 100%);
}}
.en-sub {{
  margin-top: 22px;
  font-family: 'Times New Roman', Georgia, serif;
  font-size: 24px; letter-spacing: 11px; padding-left: 11px;
  color: rgba(232, 212, 174, 0.78);
  text-shadow: 0 2px 10px rgba(0,0,0,0.96);
}}
</style></head><body>
<div class="bg-stpaul"></div>
<div class="veil"></div>
<div class="bar-top"></div>
<div class="bar-bot"></div>
<div class="center">
  <div class="kicker">取材自澳门都市传说 · 实地夜探改编</div>
  <div class="main-title">澳诡实录</div>
  <div class="rule"></div>
  <div class="en-sub">AOMEN PARANORMAL RECORDS</div>
</div>
</body></html>"""
    render_png(browser, title_html, CARDS_DIR / "v6_end_title.png", transparent=False)
    print("OK  v6_end_title.png")

    # 7. CLOSING STAGE 2: HKZM Bridge Bookend Credits (bottom school line DELETED per user request!)
    credits_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
{ff}
html, body {{
  margin: 0; padding: 0; width: 1920px; height: 1080px; overflow: hidden;
  background: #020303; position: relative;
}}
.bg-bridge {{
  position: absolute; left: 0; top: 108px; width: 1920px; height: 864px;
  background: url('data:image/png;base64,{bridge_b64}') center/cover no-repeat;
  filter: blur(5px) brightness(0.24) saturate(0.65) hue-rotate(-8deg);
  transform: scale(1.03);
}}
.veil {{
  position: absolute; left: 0; top: 108px; width: 1920px; height: 864px;
  background: radial-gradient(ellipse at 50% 48%, rgba(16, 24, 22, 0.40) 0%, rgba(4, 7, 7, 0.88) 66%, rgba(2, 3, 3, 0.97) 100%);
}}
{CINEMA_MATTE_CSS}
.center {{
  position: absolute; inset: 0; z-index: 5;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
}}
.present-label {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 32px; letter-spacing: 14px; padding-left: 14px;
  color: rgba(232, 214, 178, 0.84);
  text-shadow: 0 3px 12px rgba(0,0,0,0.96);
  margin-bottom: 22px;
}}
.team-name {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 102px; font-weight: 700; letter-spacing: 24px; padding-left: 24px;
  color: #FCE9B0;
  text-shadow: 0 0 48px rgba(232, 184, 88, 0.56), 0 8px 26px rgba(0,0,0,0.98);
  line-height: 1.15;
}}
.rule {{
  margin: 36px 0 36px 0; width: 420px; height: 2px;
  background: linear-gradient(90deg, rgba(232,184,88,0) 0%, rgba(236,192,98,0.94) 50%, rgba(232,184,88,0) 100%);
}}
.members {{
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 48px; font-weight: 600; letter-spacing: 8px; padding-left: 8px;
  color: #FAF3E3;
  text-shadow: 0 4px 18px rgba(0,0,0,0.98);
  line-height: 1.35;
}}
.origin {{
  margin-top: 32px;
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 38px; letter-spacing: 8px; padding-left: 8px;
  color: rgba(238, 214, 166, 0.92);
  text-shadow: 0 4px 16px rgba(0,0,0,0.98);
}}
</style></head><body>
<div class="bg-bridge"></div>
<div class="veil"></div>
<div class="bar-top"></div>
<div class="bar-bot"></div>
<div class="center">
  <div class="present-label">原 创 团 队 出 品</div>
  <div class="team-name">菜農子弟</div>
  <div class="rule"></div>
  <div class="members">李丞渊 · 洪鈿琰 · 胡允贤 · 梁怀智 · 黄俊斌</div>
  <div class="origin">五位来自同一所高中的澳门学子</div>
</div>
</body></html>"""
    render_png(browser, credits_html, CARDS_DIR / "v6_end_credits.png", transparent=False)
    print("OK  v6_end_credits.png")


if __name__ == "__main__":
    main()
