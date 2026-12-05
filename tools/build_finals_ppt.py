"""Build the V2 16-slide Macau Azulejo-Ivory Finals Presentation PPTX for 《澳诡实录》.

Design System — 澳门葡式青花瓷暖白风 (Refreshing, gallery-clean, zero AI dark-box clutter):
- BG          #F7F4EC  (Warm Macau limestone ivory)
- CARD        #FFFFFF  (Crisp gallery white card + soft drop shadow)
- TINT_BLUE   #EDF3F8  (Whisper-light porcelain blue accent card)
- BLUE        #1D4B73  (Macau Azulejo cobalt blue primary accent)
- RED         #B84233  (Terracotta / red bus bell secondary highlight)
- INK         #1C2A26  (Rich charcoal ink, >12:1 contrast)
- SUB         #53635E  (Clean stone gray secondary ink)
- Minimal top horizontal progress bar across P3-P15 (no bottom footers, no tiny clutter badges)
- Varied native slide transitions + auto-sequenced component entrance animations via PowerPoint COM
- 6 embedded real looping GIFs (P3 x3, P5 x1, P6 x2) + 4 embedded clickable real WAV audio players (P10)
- P2 reserves 3/4 screen video frame + 1/4 clean sightline panel (pass --embed-media to auto-embed MP4)

Usage:
    python tools/build_finals_ppt.py --export-png --export-pdf
    python tools/build_finals_ppt.py --embed-media --export-pdf
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import subprocess
import wave
from pathlib import Path
from typing import Iterable

from lxml import etree
from PIL import Image, ImageDraw, ImageEnhance, ImageOps
import qrcode
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parent.parent
IMG_ROOT = ROOT / "finals_pack" / "03_精选高清实机图库"
MEDIA_DIR = ROOT / "finals_pack" / "05_本地试玩成品包_不入Git" / "答辩视频与GIF"
OUT_DIR = ROOT / "finals_pack" / "05_本地试玩成品包_不入Git" / "答辩PPT与讲稿"
CACHE_DIR = ROOT / "docs" / "build_reports" / "ppt_v2_assets"

PLAY_URL = "https://aomen-paranormal-records.app.workbuddy.host/?sharecode=FGJNREVVPT"

# Palette — Macau Azulejo Warm Ivory
C_BG = RGBColor(0xF7, 0xF4, 0xEC)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_TINT_BLUE = RGBColor(0xEC, 0xF2, 0xF7)
C_TINT_WARM = RGBColor(0xFA, 0xF1, 0xEE)
C_BLUE = RGBColor(0x1D, 0x4B, 0x73)
C_BLUE_SOFT = RGBColor(0x6D, 0x8F, 0xAC)
C_RED = RGBColor(0xB8, 0x42, 0x33)
C_INK = RGBColor(0x1C, 0x2A, 0x26)
C_SUB = RGBColor(0x52, 0x62, 0x5D)
C_MUTED = RGBColor(0x96, 0x9E, 0x9A)
C_LINE = RGBColor(0xDF, 0xDA, 0xCD)
C_DARK_MAT = RGBColor(0x16, 0x22, 0x1E)

FONT_SERIF = "Noto Serif SC"
FONT_SANS = "Noto Sans SC"
FONT_NUM = "Bahnschrift"

SLIDE_W = Inches(13.333333)
SLIDE_H = Inches(7.5)

PROGRESS_STAGES = [
    "玩法体验",
    "叙事结局",
    "视听艺术",
    "程序技术",
    "开发历程",
    "团队展望",
]

# Complete 16 Macau Almanac items directly mirrored from core/data/macau_guide.gd
ALMANAC_16 = [
    ("6 元投币 · 四语报站", "assets/ui/map_landmarks/stop_6_bridge_bus33.png"),
    ("蓝白葡式街砖牌", "assets/ui/map_landmarks/stop_1_tanglau.png"),
    ("安德鲁葡挞外卖档", "assets/props/macau_tart_stand_v10.png"),
    ("廿四味大铜壶凉茶", "assets/props/macau_herbal_cart_v10.png"),
    ("福荣里骑楼旧唐楼", "assets/tilesets/opening_006.png"),
    ("CTM 红色电话亭", "assets/props/payphone_booth_v9.png"),
    ("304 铁床后暗门", "assets/tilesets/room304_011.png"),
    ("大三巴牌坊墓室", "assets/ui/map_landmarks/stop_2_stpaul_crypt.png"),
    ("东望洋防空洞", "assets/ui/map_landmarks/stop_3_guia_bunker.png"),
    ("九十九级石阶", "assets/props/hill_stele_014.png"),
    ("大关斜巷老招牌", "assets/ui/map_landmarks/stop_4_amparo_alley.png"),
    ("1985 泛黄账册", "assets/ui/map_landmarks/stop_5_archive_1985.png"),
    ("收音机粤剧声", "assets/props/butcher_radio_v10.png"),
    ("路环黑沙海滩", "assets/ui/map_landmarks/stop_7_hacsa_beach.png"),
    ("沿海防洪调压廊", "assets/props/coastal_console_plate_v10.png"),
    ("百利新邨夹层", "assets/ui/map_landmarks/stop_8_bleeding_wall.png"),
]


# ---------------------------------------------------------------------------
# OpenXML Font & Shadow Primitives
# ---------------------------------------------------------------------------

def set_run_font(
    run,
    size_pt: float,
    color: RGBColor,
    bold: bool = False,
    ea_font: str = FONT_SANS,
    latin_font: str | None = None,
    letter_spacing_pt: float = 0.0,
) -> None:
    lat = latin_font or ea_font
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = lat
    rPr = run._r.get_or_add_rPr()
    if letter_spacing_pt != 0.0:
        rPr.set("spc", str(int(round(letter_spacing_pt * 100))))
    for tag, face in (("a:latin", lat), ("a:ea", ea_font), ("a:cs", lat)):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", face)


def set_shape_shadow(shape, blur_pt: float = 10.0, dist_pt: float = 3.0, alpha_pct: int = 12) -> None:
    """Subtle gallery paper shadow tailored for warm ivory backgrounds."""
    spPr = shape._element.spPr
    effectLst = spPr.find(qn("a:effectLst"))
    if effectLst is None:
        effectLst = etree.SubElement(spPr, qn("a:effectLst"))
    for old in list(effectLst):
        effectLst.remove(old)
    outerShdw = etree.SubElement(
        effectLst,
        qn("a:outerShdw"),
        attrib={
            "blurRad": str(int(blur_pt * 12700)),
            "dist": str(int(dist_pt * 12700)),
            "dir": "5400000",
            "algn": "tl",
            "rotWithShape": "0",
        },
    )
    clr = etree.SubElement(outerShdw, qn("a:srgbClr"), attrib={"val": "1A2835"})
    etree.SubElement(clr, qn("a:alpha"), attrib={"val": str(alpha_pct * 1000)})


def set_slide_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def set_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text.strip()


def tag_anim(shape, group: int, effect: str = "FADE") -> None:
    """Mark shape name so PowerPoint COM post-processor attaches clean staggered animations."""
    shape.name = f"ANIM_{group:02d}_{effect}_{shape.shape_id}"


# ---------------------------------------------------------------------------
# Visual Helper Generators (Pillow + wave + qrcode -> CACHE_DIR)
# ---------------------------------------------------------------------------

def ensure_qr_image() -> Path:
    out = CACHE_DIR / "qr_play_v2.png"
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=14, border=2)
    qr.add_data(PLAY_URL)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1D4B73", back_color="#FFFFFF").convert("RGB")
    img.save(out, "PNG")
    return out


def ensure_azulejo_light_corner(corner: str = "tr") -> Path:
    """Generate delicate cobalt-blue Azulejo tile filigree watermark for warm ivory slides."""
    out = CACHE_DIR / f"azulejo_light_{corner}.png"
    size = 640
    tile = 160
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    cobalt = (29, 75, 115, 220)
    soft_blue = (109, 143, 172, 165)

    for gx in range(0, size, tile):
        for gy in range(0, size, tile):
            cx, cy = gx + tile // 2, gy + tile // 2
            r1, r2 = tile * 0.42, tile * 0.22
            draw.rectangle([gx + 6, gy + 6, gx + tile - 6, gy + tile - 6], outline=soft_blue, width=2)
            diamond = [(cx, gy + 12), (gx + tile - 12, cy), (cx, gy + tile - 12), (gx + 12, cy)]
            draw.polygon(diamond, outline=cobalt, width=2)
            pts = []
            for k in range(16):
                ang = k * math.pi / 8.0
                rr = r1 if k % 2 == 0 else r2
                pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
            draw.polygon(pts, outline=cobalt, width=2)
            draw.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], outline=soft_blue, width=2)
            draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=cobalt)

    r, g, b, a = canvas.split()
    out_a = Image.new("L", (size, size), 0)
    apx, opx = a.load(), out_a.load()
    for y in range(size):
        for x in range(size):
            if corner == "tr":
                dx, dy = (size - x) / size, y / size
            else:  # bl
                dx, dy = x / size, (size - y) / size
            d = math.hypot(dx, dy)
            fade = max(0.0, 1.0 - d * 1.12) ** 1.75
            opx[x, y] = int((apx[x, y] / 255.0) * fade * 26)
    Image.merge("RGBA", (r, g, b, out_a)).save(out, "PNG")
    return out


def ensure_play_button_icon(name: str, bg_rgb: tuple[int, int, int], label: str = "") -> Path:
    """Create a crisp circular Azulejo/Terracotta play button PNG for PowerPoint audio shapes."""
    out = CACHE_DIR / f"btn_{name}.png"
    s = 256
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Soft outer halo ring
    d.ellipse([10, 10, s - 10, s - 10], fill=(*bg_rgb, 36))
    # Main crisp circle
    d.ellipse([24, 24, s - 24, s - 24], fill=(*bg_rgb, 255))
    # Clean centered play triangle
    tri = [(104, 80), (104, 176), (178, 128)]
    d.polygon(tri, fill=(255, 255, 255, 255))
    img.save(out, "PNG")
    return out


def ensure_waveform_png(wav_path: Path, out_name: str, bar_rgb: tuple[int, int, int], w: int = 860, h: int = 120, n_bars: int = 64) -> Path:
    """Compute a REAL visual waveform bar chart directly from the .wav PCM samples."""
    out = CACHE_DIR / f"wave_{out_name}.png"
    with wave.open(str(wav_path), "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)

    if sw == 2:
        total = len(raw) // 2
        samples = struct.unpack(f"<{total}h", raw)
        mono = [abs(samples[i]) for i in range(0, total, ch)]
    else:
        mono = [abs(b - 128) * 256 for b in raw[::ch]]

    step = max(1, len(mono) // n_bars)
    peaks = []
    for i in range(n_bars):
        chunk = mono[i * step : (i + 1) * step]
        peaks.append(max(chunk) if chunk else 0)
    mx = max(peaks) or 1

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    mid = h // 2
    slot_w = w / n_bars
    bar_w = max(4, int(slot_w * 0.56))
    for i, pk in enumerate(peaks):
        norm = max(0.10, (pk / mx) ** 0.72)
        bh = int(norm * (h * 0.86))
        x0 = int(i * slot_w + (slot_w - bar_w) / 2)
        y0 = mid - bh // 2
        y1 = mid + bh // 2
        alpha = int(130 + 115 * norm)
        d.rounded_rectangle([x0, y0, x0 + bar_w, y1], radius=bar_w // 2, fill=(*bar_rgb, alpha))
    img.save(out, "PNG")
    return out


def ensure_circular_portrait(
    src_path: Path,
    tag: str,
    ring_rgb: tuple[int, int, int],
    crop_box: tuple[float, float, float, float] | None = None,
    size: int = 440,
) -> Path:
    """Create a crisp circular avatar medallion with clean colored border."""
    out = CACHE_DIR / f"circle_{tag}.png"
    im = Image.open(src_path).convert("RGBA")
    if crop_box is not None:
        w, h = im.size
        im = im.crop((int(crop_box[0] * w), int(crop_box[1] * h), int(crop_box[2] * w), int(crop_box[3] * h)))
    # Composite onto soft dark backdrop in case sprite has transparency
    bg = Image.new("RGBA", im.size, (26, 40, 35, 255))
    im = Image.alpha_composite(bg, im).convert("RGB")
    pad = 14
    inner = size - pad * 2
    im = ImageOps.fit(im, (inner, inner), method=Image.Resampling.LANCZOS, centering=(0.5, 0.25))

    mask = Image.new("L", (inner, inner), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, inner - 1, inner - 1], fill=255)

    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    d.ellipse([2, 2, size - 3, size - 3], fill=(255, 255, 255, 255), outline=(*ring_rgb, 255), width=8)
    canvas.paste(im.convert("RGBA"), (pad, pad), mask)
    canvas.save(out, "PNG")
    return out


def ensure_grid_blueprint_304() -> Path:
    """Draw a clean 20x12 32px engineering coordinate blueprint right over room304_011.png."""
    out = CACHE_DIR / "blueprint_room304_grid.png"
    src = ROOT / "assets" / "tilesets" / "room304_011.png"
    im = Image.open(src).convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    # 20 columns x 11.25 rows (64px per 32px logical tile at 2x scale)
    grid_col = (120, 210, 255, 110)
    for x in range(0, 1281, 64):
        d.line([(x, 0), (x, 720)], fill=grid_col, width=1)
    for y in range(0, 721, 64):
        d.line([(0, y), (1280, y)], fill=grid_col, width=1)

    # Highlight wall/floor boundary and walkable bounding box in crisp engineering colors
    d.rectangle([128, 320, 1152, 668], outline=(245, 200, 76, 235), width=4)
    # Bed occluder box highlight
    d.rectangle([948, 152, 1156, 480], outline=(232, 92, 74, 240), width=4, fill=(232, 92, 74, 38))
    # Wardrobe occluder box highlight
    d.rectangle([144, 24, 396, 368], outline=(232, 92, 74, 240), width=4, fill=(232, 92, 74, 38))
    # Door portal box
    d.rectangle([576, 616, 704, 718], outline=(100, 235, 170, 245), width=4, fill=(100, 235, 170, 48))

    comp = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")
    comp.save(out, "PNG")
    return out


def ensure_three_lighting_states() -> tuple[Path, Path, Path]:
    """Generate clean visual demo of 1 neutral base plate -> 3 CanvasModulate filter states."""
    src = ROOT / "assets" / "tilesets" / "room304_011.png"
    base = Image.open(src).convert("RGB").resize((640, 360), Image.Resampling.LANCZOS)

    def tint(im: Image.Image, mult: tuple[float, float, float]) -> Image.Image:
        r, g, b = im.split()
        r = r.point(lambda v: min(255, int(v * mult[0])))
        g = g.point(lambda v: min(255, int(v * mult[1])))
        b = b.point(lambda v: min(255, int(v * mult[2])))
        return Image.merge("RGB", (r, g, b))

    p_norm = CACHE_DIR / "lit_state_normal.png"
    p_dark = CACHE_DIR / "lit_state_powerout.png"
    p_red = CACHE_DIR / "lit_state_danger.png"

    tint(base, (1.02, 0.98, 0.90)).save(p_norm, "PNG")
    tint(base, (0.34, 0.44, 0.56)).save(p_dark, "PNG")
    tint(base, (0.86, 0.34, 0.32)).save(p_red, "PNG")
    return p_norm, p_dark, p_red


def ensure_role_icon(kind: str, bg_rgb: tuple[int, int, int]) -> Path:
    """Draw clean minimalist vector-style circular role badges for the 5 teammates on P14."""
    out = CACHE_DIR / f"role_icon_{kind}.png"
    s = 240
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([8, 8, s - 8, s - 8], fill=(*bg_rgb, 24))
    d.ellipse([20, 20, s - 20, s - 20], fill=(*bg_rgb, 255))
    fg = (255, 255, 255, 255)
    cx, cy = s // 2, s // 2

    if kind == "code":
        # Crisp < / > code brackets
        d.line([(86, cy - 26), (58, cy), (86, cy + 26)], fill=fg, width=10, joint="curve")
        d.line([(154, cy - 26), (182, cy), (154, cy + 26)], fill=fg, width=10, joint="curve")
        d.line([(132, cy - 34), (108, cy + 34)], fill=fg, width=9)
    elif kind == "camera":
        # Viewfinder + lens (celebrating Hong Dianyan's camera viewfinder idea!)
        d.rounded_rectangle([64, 84, 176, 160], radius=14, outline=fg, width=8)
        d.rectangle([94, 68, 134, 84], fill=fg)
        d.ellipse([96, 98, 144, 146], outline=fg, width=8)
        d.ellipse([112, 114, 128, 130], fill=fg)
    elif kind == "audio":
        # Clean equalizer sound waves (Cantonese audio QA)
        bars = [(76, 36), (98, 68), (120, 92), (142, 62), (164, 40)]
        for bx, bh in bars:
            d.rounded_rectangle([bx - 6, cy - bh // 2, bx + 6, cy + bh // 2], radius=6, fill=fg)
    elif kind == "art":
        # Clean frame / diamond eye (Art polish)
        d.arc([58, 78, 182, 162], start=195, end=345, fill=fg, width=9)
        d.arc([58, 78, 182, 162], start=15, end=165, fill=fg, width=9)
        d.ellipse([96, 96, 144, 144], outline=fg, width=8)
        d.ellipse([112, 112, 128, 128], fill=fg)
    elif kind == "playtest":
        # Clean minimalist gamepad / compass star (Blind playtest)
        d.rounded_rectangle([58, 86, 182, 154], radius=28, outline=fg, width=8)
        d.line([(82, 120), (108, 120)], fill=fg, width=8)
        d.line([(95, 107), (95, 133)], fill=fg, width=8)
        d.ellipse([136, 108, 150, 122], fill=fg)
        d.ellipse([152, 120, 166, 134], fill=fg)
    img.save(out, "PNG")
    return out


def ensure_p2_poster() -> Path:
    out = CACHE_DIR / "p2_poster_v2.png"
    mp4_open = CACHE_DIR / "mp4_check_03s.png"
    if mp4_open.exists():
        im = Image.open(mp4_open).convert("RGB")
        im = ImageOps.fit(im, (1440, 810), method=Image.Resampling.LANCZOS)
        im.save(out, "PNG")
        return out
    src = IMG_ROOT / "01_官方宣传图" / "04_33路末班车与潜行光影.png"
    im = Image.open(src).convert("RGB")
    im = ImageOps.fit(im, (1440, 810), method=Image.Resampling.LANCZOS)
    im = ImageEnhance.Brightness(im).enhance(0.55)
    im.save(out, "PNG")
    return out


def fit_image(
    src_path: Path,
    target_w_in: float,
    target_h_in: float,
    tag: str,
    anchor: tuple[float, float] = (0.5, 0.5),
    mode: str = "cover",
    dpi: int = 180,
    bg_color: tuple[int, int, int] = (20, 32, 28),
    crop_box: tuple[float, float, float, float] | None = None,
) -> Path:
    out = CACHE_DIR / f"fit_{tag}.png"
    tw = max(48, int(round(target_w_in * dpi)))
    th = max(48, int(round(target_h_in * dpi)))
    im = Image.open(src_path).convert("RGBA")
    if crop_box is not None:
        w, h = im.size
        im = im.crop((int(crop_box[0] * w), int(crop_box[1] * h), int(crop_box[2] * w), int(crop_box[3] * h)))
    # Composite onto dark matte if transparent prop PNG
    if im.mode == "RGBA":
        bg = Image.new("RGBA", im.size, (*bg_color, 255))
        im = Image.alpha_composite(bg, im).convert("RGB")
    else:
        im = im.convert("RGB")

    if mode == "cover":
        fitted = ImageOps.fit(im, (tw, th), method=Image.Resampling.LANCZOS, centering=anchor)
    else:
        im.thumbnail((tw, th), Image.Resampling.LANCZOS)
        fitted = Image.new("RGB", (tw, th), bg_color)
        fitted.paste(im, ((tw - im.width) // 2, (th - im.height) // 2))
    fitted.save(out, "PNG")
    return out


# ---------------------------------------------------------------------------
# Reusable Slide Layout Primitives
# ---------------------------------------------------------------------------

def add_rect(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill: RGBColor | None = C_WHITE,
    border: RGBColor | None = C_LINE,
    border_pt: float = 0.85,
    rounded: bool = True,
    radius: float = 0.04,
    shadow: bool = False,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        sh.adjustments[0] = radius
    if fill is not None:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    else:
        sh.fill.background()
    if border is not None and border_pt > 0:
        sh.line.color.rgb = border
        sh.line.width = Pt(border_pt)
    else:
        sh.line.fill.background()
    if shadow:
        set_shape_shadow(sh)
    return sh


def add_textbox(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    size_pt: float = 17.0,
    color: RGBColor = C_INK,
    bold: bool = False,
    ea_font: str = FONT_SANS,
    latin_font: str | None = None,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float = 1.28,
    letter_spacing_pt: float = 0.0,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.03)
    tf.margin_right = Inches(0.03)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run()
        r.text = line
        set_run_font(r, size_pt=size_pt, color=color, bold=bold, ea_font=ea_font, latin_font=latin_font, letter_spacing_pt=letter_spacing_pt)
    return tb


def add_rich_paragraph(
    tf,
    segments: Iterable[tuple[str, float, RGBColor, bool, str, str | None]],
    align: PP_ALIGN = PP_ALIGN.LEFT,
    line_spacing: float = 1.30,
    space_after_pt: float = 0.0,
    first: bool = False,
):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.line_spacing = line_spacing
    if space_after_pt > 0:
        p.space_after = Pt(space_after_pt)
    for seg_text, sz, col, bld, eaf, latf in segments:
        r = p.add_run()
        r.text = seg_text
        set_run_font(r, size_pt=sz, color=col, bold=bld, ea_font=eaf, latin_font=latf)
    return p


def add_gallery_picture(
    slide,
    img_path: Path,
    x: float,
    y: float,
    w: float,
    h: float,
    border: RGBColor | None = C_LINE,
    border_pt: float = 0.85,
    shadow: bool = True,
):
    pic = slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), Inches(w), Inches(h))
    if shadow:
        set_shape_shadow(pic, blur_pt=10.0, dist_pt=3.0, alpha_pct=15)
    if border is not None and border_pt > 0:
        frame = add_rect(slide, x, y, w, h, fill=None, border=border, border_pt=border_pt, rounded=False)
        return pic, frame
    return pic, None


def add_top_progress_and_title(
    slide,
    page_num: int,
    active_stage: int,
    title: str,
    title_size: float = 30.0,
) -> None:
    """Ultra-slim top horizontal progress bar + short crisp headline. Zero bottom footer clutter."""
    set_slide_bg(slide, C_BG)

    # Top progress rail (y = 0.28" track, occupies < 6% height!)
    n = len(PROGRESS_STAGES)
    left_x = 0.72
    right_x = 12.60
    span = right_x - left_x
    xs = [left_x + span * (i / (n - 1)) for i in range(n)]
    track_y = 0.30

    # Full muted base rail
    add_rect(slide, left_x, track_y, span, 0.025, fill=C_LINE, border=None, rounded=False)
    # Filled progress segment up to active_stage
    if active_stage > 0:
        add_rect(slide, left_x, track_y, xs[active_stage] - left_x, 0.025, fill=C_BLUE, border=None, rounded=False)

    for i, label in enumerate(PROGRESS_STAGES):
        cx = xs[i]
        is_active = i == active_stage
        is_past = i < active_stage
        dot_d = 0.13 if is_active else 0.085
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - dot_d / 2), Inches(track_y + 0.012 - dot_d / 2), Inches(dot_d), Inches(dot_d))
        dot.fill.solid()
        dot.fill.fore_color.rgb = C_BLUE if is_active else (C_BLUE_SOFT if is_past else C_BG)
        dot.line.color.rgb = C_BLUE if (is_active or is_past) else C_MUTED
        dot.line.width = Pt(1.8 if is_active else 1.1)

        lw = 1.65
        lx = max(0.35, min(13.333 - lw - 0.35, cx - lw / 2))
        if i == 0:
            lx = left_x - 0.08
            align = PP_ALIGN.LEFT
        elif i == n - 1:
            lx = right_x - lw + 0.08
            align = PP_ALIGN.RIGHT
        else:
            align = PP_ALIGN.CENTER

        add_textbox(
            slide,
            lx,
            0.40,
            lw,
            0.26,
            label,
            size_pt=11.5 if is_active else 10.5,
            color=C_BLUE if is_active else (C_SUB if is_past else C_MUTED),
            bold=is_active,
            ea_font=FONT_SANS,
            align=align,
        )

    # Subtle separator hairline under progress zone
    add_rect(slide, 0.65, 0.72, 12.03, 0.012, fill=C_LINE, border=None, rounded=False)

    # Short, punchy gallery title
    tick = add_rect(slide, 0.65, 0.90, 0.08, 0.48, fill=C_BLUE, border=None, rounded=True, radius=0.4)
    tb_t = add_textbox(slide, 0.86, 0.84, 11.6, 0.62, title, size_pt=title_size, color=C_INK, bold=True, ea_font=FONT_SERIF, latin_font=FONT_SERIF)
    tag_anim(tick, 1, "WIPE_D")
    tag_anim(tb_t, 1, "FADE")

    # Minimal bottom-right page number ONLY (zero left footer!)
    add_textbox(slide, 11.98, 7.12, 0.72, 0.24, f"{page_num:02d} / 16", size_pt=10.5, color=C_MUTED, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM, align=PP_ALIGN.RIGHT)


# ---------------------------------------------------------------------------
# Slide Builders (P1 - P16)
# ---------------------------------------------------------------------------

def build_p1(prs: Presentation, az_bl: Path) -> None:
    """P1: Gallery-clean Macau Azulejo Cover (NO '决赛12强', NO '五位同窗')."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_BG)

    # Delicate cobalt Azulejo filigree at bottom-left corner
    slide.shapes.add_picture(str(az_bl), Inches(0.0), Inches(4.25), Inches(3.25), Inches(3.25))

    # Right clean gallery-framed Ruins of St. Paul's (cropped cleanly away from left dark void)
    hero_card = add_rect(slide, 6.18, 0.52, 6.62, 6.46, fill=C_WHITE, border=C_LINE, border_pt=1.0, rounded=True, radius=0.02, shadow=True)
    p_hero = fit_image(ROOT / "assets" / "ui" / "menu_macau_026.png", 6.30, 6.14, "p1_stpaul_v2", crop_box=(0.35, 0.0, 1.0, 1.0), dpi=180)
    pic_hero = slide.shapes.add_picture(str(p_hero), Inches(6.34), Inches(0.68), Inches(6.30), Inches(6.14))
    tag_anim(hero_card, 1, "FADE")
    tag_anim(pic_hero, 1, "FADE")

    # Left clean editorial stack
    bar = add_rect(slide, 0.86, 1.38, 0.72, 0.055, fill=C_BLUE, border=None, rounded=True, radius=0.5)
    t_comp = add_textbox(slide, 0.86, 1.56, 4.90, 0.42, "第十届 MAKERS 游戏开发大赛", size_pt=16.5, color=C_BLUE, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, letter_spacing_pt=0.6)
    tag_anim(bar, 1, "WIPE_R")
    tag_anim(t_comp, 1, "FADE")

    t_main = add_textbox(slide, 0.80, 2.26, 5.10, 1.15, "澳诡实录", size_pt=60.0, color=C_INK, bold=True, ea_font=FONT_SERIF, letter_spacing_pt=3.0)
    t_en = add_textbox(slide, 0.86, 3.48, 5.00, 0.38, "A O M E N   P A R A N O R M A L   R E C O R D S", size_pt=11.5, color=C_SUB, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM, letter_spacing_pt=1.1)
    tag_anim(t_main, 2, "FLY_UP")
    tag_anim(t_en, 2, "FADE")

    rule = add_rect(slide, 0.86, 4.16, 4.40, 0.018, fill=C_LINE, border=None, rounded=False)
    t_sub = add_textbox(slide, 0.86, 4.40, 4.90, 0.56, "澳门旧城 · 全粤语微恐解谜", size_pt=21.5, color=C_BLUE, bold=True, ea_font=FONT_SERIF)
    tag_anim(rule, 3, "WIPE_R")
    tag_anim(t_sub, 3, "FADE")

    t_team = add_textbox(slide, 0.86, 5.42, 4.80, 0.52, "菜農子弟", size_pt=22.0, color=C_INK, bold=True, ea_font=FONT_SERIF)
    t_date = add_textbox(slide, 0.86, 5.96, 4.80, 0.36, "2026.12.07  ·  南京大学", size_pt=14.0, color=C_SUB, ea_font=FONT_NUM, latin_font=FONT_NUM)
    tag_anim(t_team, 4, "FADE")
    tag_anim(t_date, 4, "FADE")

    set_notes(
        slide,
        """【P1｜封面破冰】主讲：李丞渊 ｜ 12 秒（累计 0:12）
▶ 开场口播：
  【粤语】「各位老师大家好——请紧握扶手。」（若有双麦，第一句两人齐声粤语问好）
  我们是「菜农子弟」——五个来自澳门同一所高中「菜农子弟学校」的老同学。
  接下来 1 分钟，先带各位看一看、听一听光鲜赌城背后真实的澳门旧城。
  [按翻页 → 进 P2 自动播放 60 秒宣传片]""",
    )


def build_p2(prs: Presentation, poster_path: Path, embed_media: bool, media_jobs: list[dict]) -> None:
    """P2: 3/4 screen Video Frame + 1/4 clean right sightlines panel."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_BG)

    # Short clean header (no progress bar on intro trailer)
    tick = add_rect(slide, 0.65, 0.42, 0.08, 0.44, fill=C_BLUE, border=None, rounded=True, radius=0.4)
    tb_h = add_textbox(slide, 0.86, 0.36, 9.5, 0.56, "实机宣传片", size_pt=28.0, color=C_INK, bold=True, ea_font=FONT_SERIF)
    tag_anim(tick, 1, "WIPE_D")
    tag_anim(tb_h, 1, "FADE")

    # Left 3/4 Video Canvas (exact 16:9: 9.12" x 5.13" inside clean white mat)
    vx, vy, vw, vh = 0.72, 1.24, 9.04, 5.085
    mat = add_rect(slide, vx - 0.10, vy - 0.10, vw + 0.20, vh + 0.20, fill=C_WHITE, border=C_LINE, border_pt=1.0, rounded=True, radius=0.02, shadow=True)
    tag_anim(mat, 1, "FADE")

    mp4_path = MEDIA_DIR / "《澳诡实录》50秒终期答辩预告片_电影终版.mp4"
    if embed_media and mp4_path.exists():
        # Embedded cleanly via PowerPoint COM inside exact 3/4 coordinates (auto-play on entry!)
        media_jobs.append({
            "slide_idx": 2,
            "kind": "video",
            "path": str(mp4_path.resolve()),
            "poster": str(poster_path.resolve()),
            "x_pt": vx * 72.0,
            "y_pt": vy * 72.0,
            "w_pt": vw * 72.0,
            "h_pt": vh * 72.0,
            "autoplay": True,
        })
    else:
        slide.shapes.add_picture(str(poster_path), Inches(vx), Inches(vy), Inches(vw), Inches(vh))
        # Crisp center play badge
        cx, cy = vx + vw / 2, vy + vh / 2 - 0.20
        ring = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - 0.56), Inches(cy - 0.56), Inches(1.12), Inches(1.12))
        ring.fill.solid()
        ring.fill.fore_color.rgb = C_WHITE
        ring.line.color.rgb = C_BLUE
        ring.line.width = Pt(2.5)
        tri = slide.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, Inches(cx - 0.17), Inches(cy - 0.24), Inches(0.44), Inches(0.48))
        tri.rotation = 90.0
        tri.fill.solid()
        tri.fill.fore_color.rgb = C_BLUE
        tri.line.fill.background()
        add_textbox(slide, vx + 1.0, vy + vh - 1.32, vw - 2.0, 0.52, "50 秒实机宣传片（待审片后一键嵌入）", size_pt=20.0, color=C_WHITE, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)

    # Right 1/4 Sightline Panel (x=10.06, w=2.66, h=5.28)
    sx, sy, sw, sh = 10.06, 1.14, 2.66, 5.285
    scard = add_rect(slide, sx, sy, sw, sh, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.04, shadow=True)
    sbar = add_rect(slide, sx, sy, sw, 0.08, fill=C_BLUE, border=None, rounded=False)
    shdr = add_textbox(slide, sx + 0.22, sy + 0.26, sw - 0.44, 0.42, "视频看点", size_pt=20.0, color=C_BLUE, bold=True, ea_font=FONT_SERIF)
    tag_anim(scard, 2, "FADE")
    tag_anim(sbar, 2, "WIPE_R")
    tag_anim(shdr, 2, "FADE")

    points = [
        ("01", "真澳门日常", "四语投币 · 大三巴"),
        ("02", "骤然失控", "阿豪遇袭 · 防空洞"),
        ("03", "核心玩法", "杆秤 · 调压 · 33 路"),
        ("04", "亲情悬念", "破门 · 「阿豪呢？」"),
    ]
    py = sy + 0.92
    for idx, (num, ptitle, psub) in enumerate(points):
        g = 3 + idx
        n_tb = add_textbox(slide, sx + 0.20, py, 0.44, 0.36, num, size_pt=17.0, color=C_RED if idx == 1 else C_BLUE, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
        t_tb = add_textbox(slide, sx + 0.64, py - 0.02, sw - 0.76, 0.36, ptitle, size_pt=17.5, color=C_INK, bold=True, ea_font=FONT_SERIF)
        d_tb = add_textbox(slide, sx + 0.64, py + 0.38, sw - 0.76, 0.34, psub, size_pt=12.5, color=C_SUB, ea_font=FONT_SANS)
        tag_anim(n_tb, g, "FADE")
        tag_anim(t_tb, g, "FLY_UP")
        tag_anim(d_tb, g, "FADE")
        if idx < 3:
            add_rect(slide, sx + 0.22, py + 0.84, sw - 0.44, 0.012, fill=C_LINE, border=None, rounded=False)
        py += 1.04

    add_textbox(slide, 11.98, 7.12, 0.72, 0.24, "02 / 16", size_pt=10.5, color=C_MUTED, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM, align=PP_ALIGN.RIGHT)

    set_notes(
        slide,
        """【P2｜60 秒实机宣传片（实测 59.5 秒）】静音放片 ｜ 60 秒（累计 1:12）
▶ 舞台提示：
  • 左侧 3/4 屏自动起播原声视频，右侧 1/4 栏帮评委实时对照 4 个核心看点；
  • 全程闭麦不插话，让原声粤语、实景闪切、粤剧红铃和结尾「菜農子弟」片尾字幕自然推满情绪；
  • 播完静停 0.5 秒再 [按翻页] 进 P3。""",
    )


def build_p3(prs: Presentation) -> None:
    """P3: Clean Core Loop (探索 -> 追逐 -> 解谜) with 3 REAL looping GIFs!"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_top_progress_and_title(slide, 3, active_stage=0, title="核心玩法循环")

    items = [
        ("01", "探索", "手电探路 · 搜集线索", CACHE_DIR / "p3_gif_explore.gif", C_BLUE),
        ("02", "追逐", "地形周旋 · 智取脱险", CACHE_DIR / "p3_gif_chase.gif", C_RED),
        ("03", "解谜", "实物机关 · 推动主线", CACHE_DIR / "p3_gif_puzzle.gif", C_BLUE),
    ]

    cw = 3.68
    ch = 4.66
    gap = 0.50
    cx = 0.65
    cy = 1.82

    for idx, (num, title, sub, gif_path, accent) in enumerate(items):
        g = 2 + idx * 2
        card = add_rect(slide, cx, cy, cw, ch, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.04, shadow=True)
        top_bar = add_rect(slide, cx, cy, cw, 0.08, fill=accent, border=None, rounded=False)

        # Crisp exact 16:9 looping GIF (3.36" x 1.89")
        gx, gy, gw, gh = cx + 0.16, cy + 0.24, cw - 0.32, 1.89
        pic = slide.shapes.add_picture(str(gif_path), Inches(gx), Inches(gy), Inches(gw), Inches(gh))

        tb_n = add_textbox(slide, cx + 0.22, cy + 2.34, 0.72, 0.44, num, size_pt=24.0, color=accent, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
        tb_t = add_textbox(slide, cx + 0.22, cy + 2.86, cw - 0.44, 0.56, title, size_pt=30.0, color=C_INK, bold=True, ea_font=FONT_SERIF)
        tb_s = add_textbox(slide, cx + 0.22, cy + 3.58, cw - 0.44, 0.60, sub, size_pt=17.5, color=C_SUB, ea_font=FONT_SANS)

        for sh in (card, top_bar, pic, tb_n, tb_t, tb_s):
            tag_anim(sh, g, "FLY_UP" if sh is card else "FADE")

        if idx < 2:
            arr = add_textbox(slide, cx + cw + 0.03, cy + 1.88, gap - 0.06, 0.64, "→", size_pt=32.0, color=C_BLUE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
            tag_anim(arr, g + 1, "WIPE_R")
        cx += cw + gap

    # Clean loop-back subtle line at bottom
    loop_txt = add_textbox(slide, 0.65, 6.62, 12.03, 0.36, "参考《港诡实录》经典微恐节奏  ·  探索寻证 → 惊险追逐 → 实物破局", size_pt=16.0, color=C_SUB, bold=True, align=PP_ALIGN.CENTER)
    tag_anim(loop_txt, 8, "FADE")

    set_notes(
        slide,
        """【P3｜核心玩法循环】主讲：李丞渊 ｜ 20 秒（累计 1:25）
▶ 大字提词：
  • 参考《港诡实录》经典的「探索 → 追逐 → 解谜」三段循环
  • 顺着三个实机 GIF 讲：手电探路寻证 → 地形周旋甩开追击 → 亲手操作实物机关推进主线
  [按翻页 → 进 P4 展示完整 16 枚澳门图鉴]""",
    )


def build_p4(prs: Presentation) -> None:
    """P4: Complete 16 Macau Almanac Gallery (all 16 visible!) + Street NPC interaction."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_top_progress_and_title(slide, 4, active_stage=0, title="16 枚澳门打卡图鉴与街头互动")

    # Left/Main 4x4 Gallery of ALL 16 authentic Macau Almanac items! (x=0.65, y=1.66, w=8.36, h=5.20)
    gx0, gy0 = 0.65, 1.66
    cell_w, cell_h = 1.98, 1.21
    hgap, vgap = 0.14, 0.12

    for idx, (label, rel_img) in enumerate(ALMANAC_16):
        row, col = divmod(idx, 4)
        x = gx0 + col * (cell_w + hgap)
        y = gy0 + row * (cell_h + vgap)
        g = 2 + row  # Row-by-row gentle wave entrance!

        card = add_rect(slide, x, y, cell_w, cell_h, fill=C_WHITE, border=C_LINE, border_pt=0.75, rounded=True, radius=0.06, shadow=True)
        fit_mode = "contain" if "assets/props/" in rel_img else "cover"
        p_thumb = fit_image(ROOT / rel_img, cell_w - 0.14, 0.78, f"p4_alm_{idx:02d}", mode=fit_mode, dpi=140, bg_color=(20, 32, 28))
        pic = slide.shapes.add_picture(str(p_thumb), Inches(x + 0.07), Inches(y + 0.06), Inches(cell_w - 0.14), Inches(0.78))
        tb = add_textbox(slide, x + 0.05, y + 0.87, cell_w - 0.10, 0.28, label, size_pt=10.8, color=C_INK, bold=True, align=PP_ALIGN.CENTER)

        tag_anim(card, g, "FADE")
        tag_anim(pic, g, "FADE")
        tag_anim(tb, g, "FADE")

    # Right highlight panel: Street NPC interaction (x=9.30, y=1.66, w=3.38, h=5.20)
    rx, ry, rw, rh = 9.30, 1.66, 3.38, 5.20
    rcard = add_rect(slide, rx, ry, rw, rh, fill=C_TINT_BLUE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.04, shadow=True)
    rbar = add_rect(slide, rx, ry, rw, 0.08, fill=C_BLUE, border=None, rounded=False)

    p_npc = fit_image(IMG_ROOT / "01_官方宣传图" / "02_大三巴旧街与粤语实景互动.png", rw - 0.28, 2.02, "p4_npc", mode="cover", anchor=(0.52, 0.45))
    pic_npc = slide.shapes.add_picture(str(p_npc), Inches(rx + 0.14), Inches(ry + 0.22), Inches(rw - 0.28), Inches(2.02))

    rt1 = add_textbox(slide, rx + 0.20, ry + 2.46, rw - 0.40, 0.92, "不止微恐\n更是澳门漫游", size_pt=23.0, color=C_BLUE, bold=True, ea_font=FONT_SERIF, line_spacing=1.22)
    rt2 = add_textbox(slide, rx + 0.20, ry + 3.52, rw - 0.40, 1.40, "•  完整收录 16 处澳门风貌\n•  葡挞档 / 凉茶铺 NPC 互动\n•  边玩边沉浸了解真实澳门", size_pt=14.8, color=C_INK, line_spacing=1.48)

    for sh in (rcard, rbar, pic_npc, rt1, rt2):
        tag_anim(sh, 6, "FLY_UP" if sh is rcard else "FADE")

    set_notes(
        slide,
        """【P4｜16 枚澳门打卡图鉴】主讲：李丞渊 ｜ 20 秒（累计 1:45）
▶ 大字提词：
  • 我们不想只做一款吓完就忘的恐怖游戏，而是想做一扇「了解真实澳门的窗口」
  • 完整设计了这 16 个澳门打卡图鉴（葡式街牌、安德鲁葡挞、廿四味凉茶、大三巴、松山防空洞、黑沙海滩等），并加入街头 NPC 对话互动，让玩家身临其境逛澳门
  [按翻页 → 进 P5 33 路末班车]""",
    )


def build_p5(prs: Presentation) -> None:
    """P5: Bus 33 — Large GIF on left + 2 zoomed-in detail macro crops on right (NO full-bus duplicates, NO '紧握扶手' rule)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_top_progress_and_title(slide, 5, active_stage=0, title="33 路跨海末班车")

    # Left large GIF card (x=0.65, y=1.68, w=7.52, h=4.46)
    lx, ly, lw, lh = 0.65, 1.68, 7.52, 4.46
    lcard = add_rect(slide, lx, ly, lw, lh, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.03, shadow=True)
    gif1 = MEDIA_DIR / "P4_GIF1_33路末班车_枉死坡拉红铃.gif"
    gw, gh = 7.20, 4.05  # exact 16:9!
    pic_g1 = slide.shapes.add_picture(str(gif1), Inches(lx + 0.16), Inches(ly + 0.20), Inches(gw), Inches(gh))
    tag_anim(lcard, 2, "FADE")
    tag_anim(pic_g1, 2, "FADE")

    # Right 2 zoomed-in MACRO DETAIL cards (x=8.46, w=4.22)
    rx, rw = 8.46, 4.22
    details = [
        (
            1.68,
            IMG_ROOT / "03_七章核心场景与机关" / "10_第四章_33路异象4_车窗苍白手印.png",
            "p5_macro_hand",
            (0.38, 0.08, 0.62, 0.42),  # tight macro zoom on the pale hands!
            "车窗苍白手印",
            "五类随机异象巡检",
            C_RED,
            3,
        ),
        (
            4.02,
            IMG_ROOT / "03_七章核心场景与机关" / "09_第四章_33路异象3_报站屏枉死坡.png",
            "p5_macro_bell",
            (0.72, 0.38, 0.86, 0.60),  # tight macro zoom on the red bus bell!
            "老巴士红铜铃",
            "发现异象拉铃退后门",
            C_BLUE,
            4,
        ),
    ]

    for ry, src_p, tag, cbox, dtitle, dsub, col, grp in details:
        rh = 2.12
        dcard = add_rect(slide, rx, ry, rw, rh, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.04, shadow=True)
        iw, ih = 1.82, 1.82
        p_mac = fit_image(src_p, iw, ih, tag, crop_box=cbox, dpi=220)
        pic_m = slide.shapes.add_picture(str(p_mac), Inches(rx + 0.15), Inches(ry + 0.15), Inches(iw), Inches(ih))
        tx = rx + iw + 0.30
        tw = rw - iw - 0.42
        dt = add_textbox(slide, tx, ry + 0.48, tw, 0.56, dtitle, size_pt=19.0, color=col, bold=True, ea_font=FONT_SERIF)
        ds = add_textbox(slide, tx, ry + 1.10, tw, 0.50, dsub, size_pt=15.0, color=C_SUB, ea_font=FONT_SANS)
        for sh in (dcard, pic_m, dt, ds):
            tag_anim(sh, grp, "FLY_UP" if sh is dcard else "FADE")

    # Bottom crisp 1-line gameplay rule (NO mention of memorizing handrail broadcast!)
    rule_card = add_rect(slide, 0.65, 6.32, 12.03, 0.64, fill=C_TINT_BLUE, border=C_LINE, border_pt=0.8, rounded=True, radius=0.14)
    tb_r = slide.shapes.add_textbox(Inches(0.85), Inches(6.36), Inches(11.63), Inches(0.56))
    tf = tb_r.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    add_rich_paragraph(
        tf,
        [
            ("异象：", 18.0, C_INK, True, FONT_SANS, FONT_NUM),
            ("拉红铃退后门", 18.5, C_RED, True, FONT_SERIF, FONT_SERIF),
            ("     ｜     正常：", 18.0, C_INK, True, FONT_SANS, FONT_NUM),
            ("直走前门", 18.5, C_BLUE, True, FONT_SERIF, FONT_SERIF),
            ("     ｜     ", 18.0, C_MUTED, False, FONT_SANS, FONT_NUM),
            ("连续 5 次正确突围", 18.0, C_INK, True, FONT_SANS, FONT_NUM),
        ],
        align=PP_ALIGN.CENTER,
        first=True,
    )
    tag_anim(rule_card, 5, "FADE")
    tag_anim(tb_r, 5, "FADE")

    set_notes(
        slide,
        """【P5｜33 路跨海末班车】主讲：李丞渊 ｜ 35 秒（累计 2:20）
▶ 大字提词：
  • 玩家最上头的 5 分钟循环：在 33 路跨海末班车里排查五类随机异象（红字报站屏「枉死坡」、降调粤语播报、夜窗拍出苍白手印等）
  • 还原澳门老巴士的真实仪式感：发现不对先拉响红色停车铜铃、再退向后门；完全正常就走前门
  • 连续判断对 5 次冲破迷雾翻车跌入黑沙海滩，自然衔接到下一章
  [按翻页 → 进 P6 实物解谜]""",
    )


def build_p6(prs: Presentation) -> None:
    """P6: Intuitive Physical Puzzles — Real Balance Scale GIF + Pressure Valve GIF (ZERO standing-on-table screenshot, ZERO H-key clutter!)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_top_progress_and_title(slide, 6, active_stage=0, title="场景内直观实物解谜")

    cards = [
        (
            0.65,
            MEDIA_DIR / "P5_GIF2_第三章_十六两杆秤弹锁屠夫.gif",
            "十六两旧杆秤",
            "看现场账单配重 · 放错物理倾斜",
            2,
        ),
        (
            6.86,
            MEDIA_DIR / "P5_GIF3_第五章_防洪调压台归零退水.gif",
            "防洪机械调压台",
            "按水工顺序拧阀 · 表针归零退水",
            3,
        ),
    ]

    cw = 5.82
    ch = 4.46
    for cx, gif_p, ctitle, csub, grp in cards:
        card = add_rect(slide, cx, 1.68, cw, ch, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.03, shadow=True)
        gw, gh = 5.50, 3.09  # exact 16:9!
        pic = slide.shapes.add_picture(str(gif_p), Inches(cx + 0.16), Inches(1.84), Inches(gw), Inches(gh))
        tb_t = add_textbox(slide, cx + 0.22, 5.06, cw - 0.44, 0.46, ctitle, size_pt=22.0, color=C_BLUE, bold=True, ea_font=FONT_SERIF)
        tb_s = add_textbox(slide, cx + 0.22, 5.56, cw - 0.44, 0.42, csub, size_pt=16.5, color=C_SUB, ea_font=FONT_SANS)
        for sh in (card, pic, tb_t, tb_s):
            tag_anim(sh, grp, "FLY_UP" if sh is card else "FADE")

    # Clean minimal summary (NO '公平手感护航', NO 'H键三段提示'!)
    foot = add_rect(slide, 0.65, 6.32, 12.03, 0.64, fill=C_TINT_BLUE, border=C_LINE, border_pt=0.8, rounded=True, radius=0.14)
    tb_f = add_textbox(slide, 0.85, 6.44, 11.63, 0.42, "解谜直观好上手   ·   所有线索都在场景中自然呈现   ·   亲手操作不卡关", size_pt=17.5, color=C_INK, bold=True, align=PP_ALIGN.CENTER)
    tag_anim(foot, 4, "FADE")
    tag_anim(tb_f, 4, "FADE")

    set_notes(
        slide,
        """【P6｜直观上手的实物解谜】主讲：李丞渊 ｜ 30 秒（累计 2:50）
▶ 大字提词：
  • 我们的推理谜题刻意做得直观好上手，不靠枯燥猜密码，所有线索在场景里转一圈就能找到
  • 左边第三章十六两旧杆秤：翻现场账单就能推配重，放错重量秤杆真的会物理倾斜
  • 右边第五章防洪调压台：按「进水→旁通→泄压」顺序拧手轮，亲眼看着 kPa 表针归零退水
  [按翻页 → 进 P7 故事主线]""",
    )


def build_p7(prs: Presentation) -> None:
    """P7: Crystal-clear Story Arc — 3-Character Portrait Relationship Graph + 3 Clean Beats."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_top_progress_and_title(slide, 7, active_stage=1, title="故事主线")

    # Left panel: Visual 3-Character Relationship Graph (x=0.65, y=1.68, w=5.75, h=5.12)
    lx, ly, lw, lh = 0.65, 1.68, 5.75, 5.12
    lcard = add_rect(slide, lx, ly, lw, lh, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.04, shadow=True)
    tag_anim(lcard, 2, "FADE")

    p_dawen = ensure_circular_portrait(ROOT / "docs" / "overhaul_v6" / "art_preview" / "dawen_portrait_v6.png", "dawen", (29, 75, 115))
    p_jiamin = ensure_circular_portrait(ROOT / "assets" / "ui" / "jiamin_expressions_v10.png", "jiamin", (29, 75, 115), crop_box=(0.0, 0.0, 0.333, 0.50))
    p_ahhao = ensure_circular_portrait(ROOT / "docs" / "overhaul_v6" / "art_preview" / "ahhao_portrait_v6.png", "ahhao", (184, 66, 51))

    # Connecting relationship lines (behind portraits)
    # Horizontal line Dawen <-> Jiamin
    l_love = add_rect(slide, lx + 1.80, ly + 1.18, 2.15, 0.035, fill=C_BLUE_SOFT, border=None, rounded=False)
    # Clean L-connector from below Jiamin's name -> right side of Ah Hao's circle
    l_sib = add_rect(slide, lx + 4.46, ly + 2.58, 0.035, 1.22, fill=C_RED, border=None, rounded=False)
    l_sib2 = add_rect(slide, lx + 3.56, ly + 3.765, 0.935, 0.035, fill=C_RED, border=None, rounded=False)
    tag_anim(l_love, 3, "WIPE_R")
    tag_anim(l_sib, 4, "WIPE_D")
    tag_anim(l_sib2, 4, "WIPE_R")

    # Portraits
    av_d = 1.66
    pic_d = slide.shapes.add_picture(str(p_dawen), Inches(lx + 0.44), Inches(ly + 0.38), Inches(av_d), Inches(av_d))
    pic_j = slide.shapes.add_picture(str(p_jiamin), Inches(lx + 3.65), Inches(ly + 0.38), Inches(av_d), Inches(av_d))
    pic_a = slide.shapes.add_picture(str(p_ahhao), Inches(lx + 2.04), Inches(ly + 2.92), Inches(av_d), Inches(av_d))

    # Character names
    n_d = add_textbox(slide, lx + 0.28, ly + 2.10, 1.98, 0.40, "陈大文（主角）", size_pt=16.5, color=C_INK, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
    n_j = add_textbox(slide, lx + 3.49, ly + 2.10, 1.98, 0.40, "黄嘉敏（女友）", size_pt=16.5, color=C_INK, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
    n_a = add_textbox(slide, lx + 1.72, ly + 4.64, 2.30, 0.40, "阿豪（嘉敏亲弟）", size_pt=16.5, color=C_RED, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)

    # Relationship tags
    rel1 = add_rect(slide, lx + 2.44, ly + 0.98, 0.88, 0.38, fill=C_TINT_BLUE, border=C_BLUE, border_pt=1.0, rounded=True, radius=0.3)
    rel1_t = add_textbox(slide, lx + 2.44, ly + 1.00, 0.88, 0.34, "恋人", size_pt=14.0, color=C_BLUE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    rel2 = add_rect(slide, lx + 3.96, ly + 2.98, 1.04, 0.38, fill=C_TINT_WARM, border=C_RED, border_pt=1.0, rounded=True, radius=0.3)
    rel2_t = add_textbox(slide, lx + 3.96, ly + 3.00, 1.04, 0.34, "亲姐弟", size_pt=14.0, color=C_RED, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    for sh in (pic_d, n_d, pic_j, n_j, rel1, rel1_t):
        tag_anim(sh, 3, "FADE")
    for sh in (pic_a, n_a, rel2, rel2_t):
        tag_anim(sh, 4, "FADE")

    # Right column: 3 Big, Effortless Story Beats (x=6.72, w=5.96)
    beats = [
        ("01", "晴日周末游", "三人相约来澳门逛大三巴、吃葡挞，在温暖日常里埋下亲情羁绊", C_BLUE),
        ("02", "入夜骤变", "旧楼停电突发异变，弟弟阿豪为挡门护住主角遇害，女友嘉敏失踪", C_RED),
        ("03", "寻踪破门重逢", "大文沿旧城暗巷与嘉敏留痕追寻真相，最终双视角呼应破门重逢", C_BLUE),
    ]
    by = 1.68
    bh = 1.54
    bgap = 0.25
    for idx, (num, btitle, bdesc, col) in enumerate(beats):
        g = 5 + idx
        bcard = add_rect(slide, 6.72, by, 5.96, bh, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.04, shadow=True)
        bbar = add_rect(slide, 6.72, by, 0.09, bh, fill=col, border=None, rounded=False)
        bn = add_textbox(slide, 7.00, by + 0.24, 0.68, 0.56, num, size_pt=28.0, color=col, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
        bt = add_textbox(slide, 7.72, by + 0.24, 4.76, 0.44, btitle, size_pt=22.0, color=C_INK, bold=True, ea_font=FONT_SERIF)
        bd = add_textbox(slide, 7.72, by + 0.74, 4.76, 0.66, bdesc, size_pt=15.5, color=C_SUB, line_spacing=1.36)
        for sh in (bcard, bbar, bn, bt, bd):
            tag_anim(sh, g, "FLY_UP" if sh is bcard else "FADE")
        by += bh + bgap

    set_notes(
        slide,
        """【P7｜故事主线】主讲：李丞渊 ｜ 25 秒（累计 3:15）
▶ 大字提词（对着左图右字 3 步讲透，零碎道具全不用背）：
  • 主线围绕三个人展开：主角陈大文、女友黄嘉敏，以及嘉敏的亲弟弟阿豪
  • 原本只是一场开心的澳门周末游，入夜却突发变故——弟弟阿豪为护住大文挡门牺牲、嘉敏下落不明
  • 整个游戏就是大文沿着澳门旧城暗巷一路追寻留痕、揭开旧案并破门救回亲人的故事，用亲情分量撑起恐怖体验
  [按翻页 → 进 P8 三大结局]""",
    )


def build_p8(prs: Presentation) -> None:
    """P8: Standalone 3 Endings Triptych using pure borderless ending illustrations."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_top_progress_and_title(slide, 8, active_stage=1, title="三大结局分支")

    endings = [
        ("结局一", "迷失闭环", "误信假门幻影，困于无尽轮回", ROOT / "assets" / "ui" / "ending_missing_v10.png", C_RED),
        ("结局二", "残缺生还", "成功救出亲人，但旧案仍被封存", ROOT / "assets" / "ui" / "ending_escape_v10.png", C_BLUE_SOFT),
        ("结局三", "破晓真章", "集齐核心档案，公开真相迎破晓", ROOT / "assets" / "ui" / "ending_truth_v10.png", C_BLUE),
    ]

    cw = 3.82
    ch = 4.92
    gap = 0.285
    cx = 0.65
    cy = 1.78

    for idx, (tag, etitle, edesc, img_p, accent) in enumerate(endings):
        g = 2 + idx
        card = add_rect(slide, cx, cy, cw, ch, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.04, shadow=True)
        bar = add_rect(slide, cx, cy, cw, 0.08, fill=accent, border=None, rounded=False)

        iw, ih = cw - 0.28, 2.38
        p_end = fit_image(img_p, iw, ih, f"p8_end_{idx}", mode="cover")
        pic = slide.shapes.add_picture(str(p_end), Inches(cx + 0.14), Inches(cy + 0.22), Inches(iw), Inches(ih))

        t_tag = add_textbox(slide, cx + 0.20, cy + 2.82, cw - 0.40, 0.34, tag, size_pt=14.5, color=accent, bold=True, ea_font=FONT_SANS)
        t_tit = add_textbox(slide, cx + 0.20, cy + 3.20, cw - 0.40, 0.52, etitle, size_pt=25.0, color=C_INK, bold=True, ea_font=FONT_SERIF)
        t_des = add_textbox(slide, cx + 0.20, cy + 3.84, cw - 0.40, 0.80, edesc, size_pt=16.0, color=C_SUB, line_spacing=1.38)

        for sh in (card, bar, pic, t_tag, t_tit, t_des):
            tag_anim(sh, g, "FLY_UP" if sh is card else "FADE")
        cx += cw + gap

    set_notes(
        slide,
        """【P8｜三大结局分支】主讲：李丞渊 ｜ 20 秒（累计 3:35）
▶ 大字提词：
  • 根据玩家终章的关键抉择与线索收集完整度，游戏收束为三大结局：
  • 误信假门幻影进入「迷失闭环」；成功救出亲人进入「残缺生还」；集齐核心证据则触发「破晓真章」，让旧案大白、给整个故事一个温暖正向的落点
  [按翻页 → 进 P9 美术设计]""",
    )


def build_p9(prs: Presentation) -> None:
    """P9: Standalone Art Design — 3 Real-to-Pixel 1:1 Landmark Pairs + CTM Payphone (NO ugly HUD!)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_top_progress_and_title(slide, 9, active_stage=2, title="美术设计 · 实景 1:1 还原")

    pairs = [
        (
            "大三巴牌坊",
            ROOT / "docs" / "user_references" / "macau_landmarks" / "stpaul_night_cc.jpg",
            ROOT / "assets" / "ui" / "menu_macau_026.png",
            (0.45, 0.0, 1.0, 0.90),
            "p9_stpaul",
        ),
        (
            "松山防空洞",
            ROOT / "docs" / "user_references" / "2026-11-09_bunker" / "user_field_photo_group_at_entrance.jpg",
            ROOT / "assets" / "tilesets" / "bunker_entrance_2d_019.png",
            None,
            "p9_bunker",
        ),
        (
            "路环黑沙海滩",
            ROOT / "docs" / "user_references" / "macau_landmarks" / "hacsa_night_cc.jpg",
            ROOT / "assets" / "tilesets" / "hacsa_beach_038.png",
            None,
            "p9_hacsa",
        ),
    ]

    # Left 3 columns: Real -> Pixel vertical comparison cards (x=0.65 .. 9.05)
    cw = 2.68
    ch = 5.14
    gap = 0.22
    cx = 0.65
    cy = 1.68

    for idx, (place, real_p, pix_p, pix_crop, tag) in enumerate(pairs):
        g = 2 + idx
        card = add_rect(slide, cx, cy, cw, ch, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.04, shadow=True)
        t_p = add_textbox(slide, cx + 0.12, cy + 0.14, cw - 0.24, 0.40, place, size_pt=18.5, color=C_BLUE, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)

        iw, ih = cw - 0.26, 1.72
        p_r = fit_image(real_p, iw, ih, f"{tag}_real")
        p_g = fit_image(pix_p, iw, ih, f"{tag}_pix", crop_box=pix_crop)

        pic_r = slide.shapes.add_picture(str(p_r), Inches(cx + 0.13), Inches(cy + 0.60), Inches(iw), Inches(ih))
        l_r = add_textbox(slide, cx + 0.13, cy + 2.34, iw, 0.28, "实景采风", size_pt=12.5, color=C_SUB, bold=True, align=PP_ALIGN.CENTER)
        arr = add_textbox(slide, cx + 0.13, cy + 2.58, iw, 0.34, "↓", size_pt=18.0, color=C_BLUE, bold=True, align=PP_ALIGN.CENTER)
        pic_g = slide.shapes.add_picture(str(p_g), Inches(cx + 0.13), Inches(cy + 2.94), Inches(iw), Inches(ih))
        l_g = add_textbox(slide, cx + 0.13, cy + 4.70, iw, 0.30, "像素还原", size_pt=12.5, color=C_BLUE, bold=True, align=PP_ALIGN.CENTER)

        for sh in (card, t_p, pic_r, l_r, arr, pic_g, l_g):
            tag_anim(sh, g, "FLY_UP" if sh is card else "FADE")
        cx += cw + gap

    # Right highlight column: CTM Red Payphone (NO glass HUD!)
    rx, rw = 9.35, 3.33
    rcard = add_rect(slide, rx, cy, rw, ch, fill=C_TINT_BLUE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.04, shadow=True)
    rbar = add_rect(slide, rx, cy, rw, 0.08, fill=C_RED, border=None, rounded=False)

    p_ctm = fit_image(IMG_ROOT / "02_核心UI与系统展示" / "07_CTM投币公用电话拨号盘.png", rw - 0.28, 2.52, "p9_ctm", crop_box=(0.24, 0.08, 0.76, 0.80))
    pic_ctm = slide.shapes.add_picture(str(p_ctm), Inches(rx + 0.14), Inches(cy + 0.26), Inches(rw - 0.28), Inches(2.52))

    rt1 = add_textbox(slide, rx + 0.20, cy + 3.00, rw - 0.40, 0.50, "拟真交互特写", size_pt=21.0, color=C_INK, bold=True, ea_font=FONT_SERIF)
    rt2 = add_textbox(slide, rx + 0.20, cy + 3.58, rw - 0.40, 1.32, "大地图复古像素\n点开 CTM 投币电话盘\n切入高精拟真质感", size_pt=16.0, color=C_SUB, line_spacing=1.42)

    for sh in (rcard, rbar, pic_ctm, rt1, rt2):
        tag_anim(sh, 5, "FLY_UP" if sh is rcard else "FADE")

    set_notes(
        slide,
        """【P9｜美术设计】主讲：李丞渊 ｜ 25 秒（累计 4:00）
▶ 大字提词：
  • 我们的像素场景不是凭空画的，而是结合实地采风与真实地标做 1:1 还原：大三巴牌坊、我们亲手夜探的松山防空洞铁门、还有黑沙海滩
  • 同时在交互上刻意做质感反差：大地图走经典微恐像素，一点开澳门 CTM 投币公用电话机就切进高精拟真画面，把老澳门的生活肌理拉满
  [按翻页 → 进 P10 音频设计（准备点播放键！）]""",
    )


def build_p10(prs: Presentation, media_jobs: list[dict]) -> None:
    """P10: Standalone Audio Design — 4 GENUINE CLICKABLE WAV PLAYERS + real computed waveforms!"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_top_progress_and_title(slide, 10, active_stage=2, title="音频设计 · 现场试听")

    wav_bus = CACHE_DIR / "audio_bus_4lang.wav"
    wav_bef = CACHE_DIR / "audio_cantonese_before.wav"
    wav_aft = CACHE_DIR / "audio_cantonese_after.wav"
    wav_op = CACHE_DIR / "audio_opera_12s.wav"

    wf_bus = ensure_waveform_png(wav_bus, "bus", (29, 75, 115), w=760, h=96, n_bars=56)
    wf_bef = ensure_waveform_png(wav_bef, "bef", (160, 140, 130), w=420, h=86, n_bars=36)
    wf_aft = ensure_waveform_png(wav_aft, "aft", (29, 75, 115), w=420, h=86, n_bars=36)
    wf_op = ensure_waveform_png(wav_op, "op", (184, 66, 51), w=760, h=96, n_bars=56)

    btn_blue = ensure_play_button_icon("play_blue", (29, 75, 115))
    btn_gray = ensure_play_button_icon("play_gray", (130, 136, 134))
    btn_red = ensure_play_button_icon("play_red", (184, 66, 51))

    # Row 1: Real Macau Bus 4-Lang PA (y=1.66, h=1.52)
    r1_y, r1_h = 1.66, 1.52
    c1 = add_rect(slide, 0.65, r1_y, 12.03, r1_h, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.06, shadow=True)
    b1 = add_rect(slide, 0.65, r1_y, 0.09, r1_h, fill=C_BLUE, border=None, rounded=False)
    t1 = add_textbox(slide, 1.00, r1_y + 0.24, 3.80, 0.44, "真人四语巴士播报", size_pt=21.0, color=C_INK, bold=True, ea_font=FONT_SERIF)
    s1 = add_textbox(slide, 1.00, r1_y + 0.78, 3.90, 0.44, "真实澳门街头每天可听见的四语原声", size_pt=15.0, color=C_SUB)
    p_wf1 = slide.shapes.add_picture(str(wf_bus), Inches(5.15), Inches(r1_y + 0.28), Inches(5.90), Inches(0.96))
    for sh in (c1, b1, t1, s1, p_wf1):
        tag_anim(sh, 2, "FADE")

    # Clickable native PowerPoint audio button on right of Row 1
    media_jobs.append({
        "slide_idx": 10,
        "kind": "audio",
        "path": str(wav_bus.resolve()),
        "icon": str(btn_blue.resolve()),
        "x_pt": 11.42 * 72.0,
        "y_pt": (r1_y + 0.30) * 72.0,
        "w_pt": 0.92 * 72.0,
        "h_pt": 0.92 * 72.0,
    })

    # Row 2: Cantonese AI Voice Before vs After AB Comparison (y=3.38, h=1.84) — HERO INTERACTION!
    r2_y, r2_h = 3.38, 1.84
    c2 = add_rect(slide, 0.65, r2_y, 12.03, r2_h, fill=C_TINT_BLUE, border=C_BLUE, border_pt=1.2, rounded=True, radius=0.05, shadow=True)
    t2 = add_textbox(slide, 0.96, r2_y + 0.16, 11.4, 0.42, "粤语配音调教对比  ·  五人反复听审打磨", size_pt=20.0, color=C_BLUE, bold=True, ea_font=FONT_SERIF)

    # Left sub-deck: BEFORE (串音 / 机械腔)
    bx, by, bw, bh = 0.96, r2_y + 0.68, 5.10, 0.96
    bc = add_rect(slide, bx, by, bw, bh, fill=C_WHITE, border=C_LINE, border_pt=0.8, rounded=True, radius=0.10)
    bt = add_textbox(slide, bx + 0.18, by + 0.10, 1.90, 0.34, "调教前 · 早期串音", size_pt=14.5, color=C_SUB, bold=True)
    pw_b = slide.shapes.add_picture(str(wf_bef), Inches(bx + 0.18), Inches(by + 0.44), Inches(3.85), Inches(0.44))
    media_jobs.append({
        "slide_idx": 10,
        "kind": "audio",
        "path": str(wav_bef.resolve()),
        "icon": str(btn_gray.resolve()),
        "x_pt": (bx + 4.22) * 72.0,
        "y_pt": (by + 0.12) * 72.0,
        "w_pt": 0.72 * 72.0,
        "h_pt": 0.72 * 72.0,
    })

    # Center arrow
    arr_ab = add_textbox(slide, 6.12, by + 0.16, 0.80, 0.62, "→", size_pt=30.0, color=C_BLUE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # Right sub-deck: AFTER (纯正地道粤语)
    ax, ay, aw, ah = 6.96, r2_y + 0.68, 5.42, 0.96
    ac = add_rect(slide, ax, ay, aw, ah, fill=C_WHITE, border=C_BLUE, border_pt=1.2, rounded=True, radius=0.10)
    at = add_textbox(slide, ax + 0.18, ay + 0.10, 2.20, 0.34, "调教后 · 纯正港澳粤语", size_pt=14.5, color=C_BLUE, bold=True)
    pw_a = slide.shapes.add_picture(str(wf_aft), Inches(ax + 0.18), Inches(ay + 0.44), Inches(4.15), Inches(0.44))
    media_jobs.append({
        "slide_idx": 10,
        "kind": "audio",
        "path": str(wav_aft.resolve()),
        "icon": str(btn_blue.resolve()),
        "x_pt": (ax + 4.54) * 72.0,
        "y_pt": (ay + 0.12) * 72.0,
        "w_pt": 0.72 * 72.0,
        "h_pt": 0.72 * 72.0,
    })

    for sh in (c2, t2, bc, bt, pw_b, arr_ab, ac, at, pw_a):
        tag_anim(sh, 3, "FADE")

    # Row 3: Cantonese Opera《蝴蝶梦》 (y=5.42, h=1.48)
    r3_y, r3_h = 5.42, 1.48
    c3 = add_rect(slide, 0.65, r3_y, 12.03, r3_h, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.06, shadow=True)
    b3 = add_rect(slide, 0.65, r3_y, 0.09, r3_h, fill=C_RED, border=None, rounded=False)
    t3 = add_textbox(slide, 1.00, r3_y + 0.24, 3.80, 0.44, "百年粤剧《蝴蝶梦》", size_pt=21.0, color=C_INK, bold=True, ea_font=FONT_SERIF)
    s3 = add_textbox(slide, 1.00, r3_y + 0.78, 3.90, 0.44, "78 转老唱片唱腔营造岭南微恐反差", size_pt=15.0, color=C_SUB)
    p_wf3 = slide.shapes.add_picture(str(wf_op), Inches(5.15), Inches(r3_y + 0.26), Inches(5.90), Inches(0.96))
    for sh in (c3, b3, t3, s3, p_wf3):
        tag_anim(sh, 4, "FADE")

    media_jobs.append({
        "slide_idx": 10,
        "kind": "audio",
        "path": str(wav_op.resolve()),
        "icon": str(btn_red.resolve()),
        "x_pt": 11.42 * 72.0,
        "y_pt": (r3_y + 0.28) * 72.0,
        "w_pt": 0.92 * 72.0,
        "h_pt": 0.92 * 72.0,
    })

    set_notes(
        slide,
        """【P10｜音频设计 · 现场可点击播放】主讲：李丞渊 ｜ 35 秒（累计 4:35）
▶ 现场交互操作（本页 4 个圆形 ▶ 按钮均为真实内嵌音频，直接点击即响！）：
  1) 点第一行蓝键：听真实的澳门巴士四语扶手播报——「这是每天在澳门巴士上真实能听到的声音」；
  2) 点第二行灰键 → 再点蓝键：对比同句台词「早期普通话串音/机械感」vs「我们五位澳门同学反复调教后的纯正港澳粤语」；
  3) 视时间点第三行红键播 3 秒老唱片粤剧《蝴蝶梦》，带出岭南老唱腔的反差氛围。
  [按翻页 → 进 P11 程序与 AI 技术 ①]""",
    )


def build_p11(prs: Presentation) -> None:
    """P11: Tech Part 1 — AI Map Coordinate Interface Spec & 32px Tile-Slicing Pipeline."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_top_progress_and_title(slide, 11, active_stage=3, title="AI 地图接口规约与切格管线")

    # Left: Visual 32px Coordinate Blueprint over real room304_011.png (x=0.65, y=1.68, w=6.28, h=5.08)
    lx, ly, lw, lh = 0.65, 1.68, 6.28, 5.08
    lcard = add_rect(slide, lx, ly, lw, lh, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.04, shadow=True)
    p_bp = ensure_grid_blueprint_304()
    iw, ih = lw - 0.32, 3.36  # exact 16:9!
    pic_bp = slide.shapes.add_picture(str(p_bp), Inches(lx + 0.16), Inches(ly + 0.20), Inches(iw), Inches(ih))

    # Crisp 3-color legend below blueprint
    tb_leg = slide.shapes.add_textbox(Inches(lx + 0.20), Inches(ly + 3.74), Inches(lw - 0.40), Inches(1.12))
    tf = tb_leg.text_frame
    tf.word_wrap = True
    add_rich_paragraph(
        tf,
        [
            ("■ ", 15.0, RGBColor(0x3B, 0x8F, 0xC2), True, FONT_SANS, None),
            ("32px 网格标尺（20×12 格）    ", 15.0, C_INK, True, FONT_SANS, FONT_NUM),
            ("■ ", 15.0, RGBColor(0xD4, 0x9B, 0x26), True, FONT_SANS, None),
            ("可行走区红线\n", 15.0, C_INK, True, FONT_SANS, FONT_NUM),
            ("■ ", 15.0, C_RED, True, FONT_SANS, None),
            ("家具物理遮挡框（独立装配）    ", 15.0, C_INK, True, FONT_SANS, FONT_NUM),
            ("■ ", 15.0, RGBColor(0x2E, 0x9E, 0x6B), True, FONT_SANS, None),
            ("门洞传送坐标", 15.0, C_INK, True, FONT_SANS, FONT_NUM),
        ],
        line_spacing=1.55,
        first=True,
    )
    for sh in (lcard, pic_bp, tb_leg):
        tag_anim(sh, 2, "FADE")

    # Right: 3-Stage Decoupled Pipeline Diagram (x=7.26, w=5.42)
    stages = [
        ("01", "接口规约约束 AI 出图", "写死 640×360 画布、32px 墙体坐标与无光中性底片，严禁整图漂移"),
        ("02", "运行时整图切格入库", "脚本自动切成 20×12 瓦片装入 TileMapLayer，兼得手绘氛围与网格精度"),
        ("03", "美术 · 碰撞 · 遮挡解耦", "StaticBody2D 与 LightOccluder2D 按坐标独立挂载，改门挪床永不错位"),
    ]
    ry = 1.68
    rh = 1.44
    rgap = 0.38
    for idx, (num, stitle, sdesc) in enumerate(stages):
        g = 3 + idx
        sc = add_rect(slide, 7.26, ry, 5.42, rh, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.05, shadow=True)
        sb = add_rect(slide, 7.26, ry, 0.09, rh, fill=C_BLUE, border=None, rounded=False)
        sn = add_textbox(slide, 7.50, ry + 0.18, 0.62, 0.48, num, size_pt=24.0, color=C_BLUE, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
        st = add_textbox(slide, 8.16, ry + 0.18, 4.36, 0.40, stitle, size_pt=19.5, color=C_INK, bold=True, ea_font=FONT_SERIF)
        sd = add_textbox(slide, 8.16, ry + 0.64, 4.36, 0.68, sdesc, size_pt=14.5, color=C_SUB, line_spacing=1.34)
        for sh in (sc, sb, sn, st, sd):
            tag_anim(sh, g, "FLY_UP" if sh is sc else "FADE")
        if idx < 2:
            arr = add_textbox(slide, 9.65, ry + rh + 0.01, 0.64, 0.34, "↓", size_pt=20.0, color=C_BLUE, bold=True, align=PP_ALIGN.CENTER)
            tag_anim(arr, g, "WIPE_D")
        ry += rh + rgap

    set_notes(
        slide,
        """【P11｜程序技术 ①：AI 地图接口规约与切格】主讲：李丞渊 ｜ 25 秒（累计 5:00）
▶ 大字提词：
  • 怎么让 AI 出图不是盲盒、还能和程序碰撞严丝合缝？靠的是我们定死的一套「地图接口规约」
  • 生成前把 640×360 画布、32 像素网格、墙体可行走区和门洞坐标全写成硬规格，而且要求 AI 只出无光中性底片
  • 进引擎后运行时自动切成 20×12 瓦片装进 TileMapLayer，把美术底图、碰撞体和光影遮挡完全解耦
  [按翻页 → 进 P12 实时灯光滤镜与手电遮挡算法]""",
    )


def build_p12(prs: Presentation) -> None:
    """P12: Tech Part 2 — CanvasModulate Zero-Shader Filter + Real-time Flashlight Occlusion Algorithm."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_top_progress_and_title(slide, 12, active_stage=3, title="实时灯光滤镜与手电遮挡算法")

    # Left Card: CanvasModulate 3-State Filter Pipeline (x=0.65, y=1.68, w=5.82, h=5.10)
    lx, ly, lw, lh = 0.65, 1.68, 5.82, 5.10
    lc = add_rect(slide, lx, ly, lw, lh, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.04, shadow=True)
    lb = add_rect(slide, lx, ly, lw, 0.08, fill=C_BLUE, border=None, rounded=False)
    lt = add_textbox(slide, lx + 0.24, ly + 0.24, lw - 0.48, 0.44, "零 Shader 全屏滤镜三态", size_pt=22.0, color=C_INK, bold=True, ea_font=FONT_SERIF)

    # Top raw base image
    p_raw = fit_image(ROOT / "assets" / "tilesets" / "room304_011.png", 3.52, 1.98, "p12_raw", mode="cover")
    pic_raw = slide.shapes.add_picture(str(p_raw), Inches(lx + 1.15), Inches(ly + 0.80), Inches(3.52), Inches(1.98))
    arr_f = add_textbox(slide, lx + 0.24, ly + 2.84, lw - 0.48, 0.36, "↓   叠加 CanvasModulate 实时色温滤镜   ↓", size_pt=14.0, color=C_BLUE, bold=True, align=PP_ALIGN.CENTER)

    # 3 real live filter states below
    p_norm, p_dark, p_red = ensure_three_lighting_states()
    states = [("正常暖光", p_norm), ("停电冷暗", p_dark), ("危险红警", p_red)]
    sw, sh_im = 1.66, 0.94
    sx = lx + 0.24
    for s_lbl, s_path in states:
        slide.shapes.add_picture(str(s_path), Inches(sx), Inches(ly + 3.28), Inches(sw), Inches(sh_im))
        add_textbox(slide, sx, ly + 4.26, sw, 0.32, s_lbl, size_pt=13.5, color=C_INK, bold=True, align=PP_ALIGN.CENTER)
        sx += sw + 0.18

    lsum = add_textbox(slide, lx + 0.24, ly + 4.66, lw - 0.48, 0.34, "1 张无光底片动态跑 3 态 · 省 2/3 美术作图量", size_pt=14.5, color=C_SUB, bold=True, align=PP_ALIGN.CENTER)
    for sh in (lc, lb, lt, pic_raw, arr_f, lsum):
        tag_anim(sh, 2, "FADE")

    # Right Card: Real-time Flashlight Coverage & Occlusion Algorithm (x=6.86, y=1.68, w=5.82, h=5.10)
    rx, ry, rw, rh = 6.86, 1.68, 5.82, 5.10
    rc = add_rect(slide, rx, ry, rw, rh, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.04, shadow=True)
    rb = add_rect(slide, rx, ry, rw, 0.08, fill=C_RED, border=None, rounded=False)
    rt = add_textbox(slide, rx + 0.24, ry + 0.24, rw - 0.48, 0.44, "手电实时覆盖与遮挡算法", size_pt=22.0, color=C_INK, bold=True, ea_font=FONT_SERIF)

    p_shd = fit_image(IMG_ROOT / "03_七章核心场景与机关" / "01_序章_福荣旧酒店304室与铁床光影.png", rw - 0.48, 2.02, "p12_shadow", mode="cover")
    pic_shd = slide.shapes.add_picture(str(p_shd), Inches(rx + 0.24), Inches(ry + 0.78), Inches(rw - 0.48), Inches(2.02))

    steps = [
        ("① 挂点锚定：", "Alpha 扫帧自动定位每帧手电筒口坐标"),
        ("② 扇形覆盖：", "鼠标向量驱动 PointLight2D 360° 旋转"),
        ("③ 动态裁影：", "LightOccluder2D 实时裁切墙角与铁床阴影"),
    ]
    tb_alg = slide.shapes.add_textbox(Inches(rx + 0.24), Inches(ry + 2.98), Inches(rw - 0.48), Inches(1.94))
    tf_a = tb_alg.text_frame
    tf_a.word_wrap = True
    for idx, (k, v) in enumerate(steps):
        add_rich_paragraph(
            tf_a,
            [
                (k, 14.8, C_BLUE, True, FONT_SANS, FONT_NUM),
                (v, 14.5, C_INK, False, FONT_SANS, FONT_NUM),
            ],
            line_spacing=1.36,
            space_after_pt=10,
            first=(idx == 0),
        )
    for sh in (rc, rb, rt, pic_shd, tb_alg):
        tag_anim(sh, 3, "FADE")

    set_notes(
        slide,
        """【P12｜程序技术 ②：实时灯光滤镜与手电遮挡算法】主讲：李丞渊 ｜ 25 秒（累计 5:25）
▶ 大字提词：
  • 左边是「零 Shader 灯光滤镜」：只靠一张素颜底片，叠加 Godot 内置 CanvasModulate 色温滤镜，就能实时切正常暖光、停电冷暗和危险红警三态，省掉三分之二作图量
  • 右边是「手电筒实时覆盖与遮挡」：脚本从人物透明通道自动算手电挂点，鼠标实时定向 PointLight2D 扇形光锥，再由 LightOccluder2D 多边形实时裁出墙角和铁床阴影，家具一挪动影子立刻跟着变
  [按翻页 → 进 P13 开发历程]""",
    )


def build_p13(prs: Presentation) -> None:
    """P13: Clean Linear Project Journey Timeline (3D island drop -> 2D Aomen -> 16 Macau spots -> LLM Voice)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_top_progress_and_title(slide, 13, active_stage=4, title="开发历程与关键决策")

    # Clean horizontal timeline track across middle-top (y=2.36)
    line_t = add_rect(slide, 1.35, 2.36, 10.62, 0.045, fill=C_BLUE_SOFT, border=None, rounded=False)
    tag_anim(line_t, 2, "WIPE_R")

    milestones = [
        ("01", "弃 3D 转 2D 立项", "初版 3D 海岛 Bug 多、短赛期难控稳；果断转 2D，结合 5 位澳门人身份参考《港诡实录》立项", C_RED),
        ("02", "搜罗资料 · AI 共创", "结合亲身经历收集澳门素材，用 AI 辅助起草剧情与画风初稿，团队逐项人工核对定标", C_BLUE),
        ("03", "注入澳门打卡体验", "中期发现澳门元素偏少，不只做恐怖——新增 16 处打卡点与街头 NPC，让玩家沉浸逛澳门", C_BLUE),
        ("04", "大模型攻克粤语", "亲自录制时间来不及，改用「语音大模型生成 ＋ 音色转换模型」，快速实现多角色地道粤语", C_BLUE),
    ]

    cw = 2.82
    ch = 3.72
    gap = 0.25
    cx = 0.65

    for idx, (num, mtitle, mdesc, col) in enumerate(milestones):
        g = 2 + idx
        center_x = cx + cw / 2
        # Node circle sitting right on timeline
        node = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(center_x - 0.34), Inches(2.04), Inches(0.68), Inches(0.68))
        node.fill.solid()
        node.fill.fore_color.rgb = col
        node.line.color.rgb = C_WHITE
        node.line.width = Pt(3.0)
        set_shape_shadow(node)

        n_txt = add_textbox(slide, center_x - 0.34, 2.13, 0.68, 0.48, num, size_pt=19.0, color=C_WHITE, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        stem = add_rect(slide, center_x - 0.015, 2.74, 0.03, 0.30, fill=col, border=None, rounded=False)

        card = add_rect(slide, cx, 3.04, cw, ch, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.05, shadow=True)
        cbar = add_rect(slide, cx, 3.04, cw, 0.07, fill=col, border=None, rounded=False)
        ct = add_textbox(slide, cx + 0.18, 3.30, cw - 0.36, 0.68, mtitle, size_pt=19.5, color=C_INK, bold=True, ea_font=FONT_SERIF, line_spacing=1.2)
        cd = add_textbox(slide, cx + 0.18, 4.14, cw - 0.36, 2.40, mdesc, size_pt=15.0, color=C_SUB, line_spacing=1.45)

        for sh in (node, n_txt, stem, card, cbar, ct, cd):
            tag_anim(sh, g, "FLY_UP" if sh is card else "FADE")
        cx += cw + gap

    set_notes(
        slide,
        """【P13｜开发历程与关键决策 → ★ 唯一一次交棒！】主讲：李丞渊 ｜ 30 秒（累计 5:55）
▶ 大字提词（清晰一条线讲故事，不扯零碎小细节）：
  • 最开始我们试过做一款 3D 海岛游戏，但短时间开发 Bug 太多，果断止损转 2D；因为五个队员都来自澳门，便参考《港诡实录》立项《澳诡实录》
  • 接着结合亲身经历搜集资料、AI 辅助起草剧情与画风并人工核对；中期觉得澳门元素偏少，果断加入 16 个打卡点和互动 NPC，让玩家真正走进澳门
  • 后期自己配音赶不及，切换成「语音大模型 ＋ 音色转换」才调出全剧纯正粤语
  • ★ 交棒给洪鈿琰：「接下来请我的搭档洪鈿琰，分享我们的团队分工和这款作品对我们的意义！」
  [按翻页 → 进 P14，侧身递麦给洪鈿琰]""",
    )


def build_p14(prs: Presentation) -> None:
    """P14: Visual 5-Member Team Cards (ZERO dense text walls, ZERO tiny badges, ZERO school tagline!)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_top_progress_and_title(slide, 14, active_stage=5, title="团队分工")

    members = [
        ("李丞渊", "code", (29, 75, 115), "全栈程序\n光影架构\nAI 管线"),
        ("洪鈿琰", "camera", (184, 66, 51), "体验打磨\n粤语试音\n文化规划"),
        ("胡允贤", "audio", (45, 112, 130), "粤语听审\n纠偏串音\n声景把关"),
        ("梁怀智", "art", (58, 102, 86), "视觉品控\n细节挑刺\n美术核对"),
        ("黄俊斌", "playtest", (112, 92, 62), "全流程盲测\n节奏反馈\n卡点排查"),
    ]

    cw = 2.22
    ch = 4.62
    gap = 0.232
    cx = 0.65
    cy = 1.88

    for idx, (name, icon_kind, rgb, duties) in enumerate(members):
        g = 2 + idx
        col = RGBColor(*rgb)
        card = add_rect(slide, cx, cy, cw, ch, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.05, shadow=True)
        bar = add_rect(slide, cx, cy, cw, 0.08, fill=col, border=None, rounded=False)

        p_icon = ensure_role_icon(icon_kind, rgb)
        ic_s = 1.32
        pic_i = slide.shapes.add_picture(str(p_icon), Inches(cx + (cw - ic_s) / 2), Inches(cy + 0.42), Inches(ic_s), Inches(ic_s))

        t_name = add_textbox(slide, cx + 0.12, cy + 1.96, cw - 0.24, 0.50, name, size_pt=24.0, color=C_INK, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
        div = add_rect(slide, cx + 0.66, cy + 2.58, cw - 1.32, 0.02, fill=col, border=None, rounded=False)
        t_dut = add_textbox(slide, cx + 0.14, cy + 2.82, cw - 0.28, 1.56, duties, size_pt=17.0, color=C_SUB, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, line_spacing=1.55)

        for sh in (card, bar, pic_i, t_name, div, t_dut):
            tag_anim(sh, g, "FLY_UP" if sh is card else "FADE")
        cx += cw + gap

    set_notes(
        slide,
        """【P14｜团队分工】主讲：洪鈿琰 ｜ 20 秒（累计 6:15）
▶ 大字提词：
  • 微笑接麦：20 天冲刺里我们分工极度务实——李丞渊单人全栈写代码和光影管线，省去多人合代码内耗
  • 我们另外四位老友分别盯紧体验打磨、粤语听审纠偏、画面品控和零攻略全流程盲测，比如拍照加取景框、早期试音和反复核对粤语，全靠五个人一起磨出来
  [按翻页 → 进 P15 独立澳门 IP 与我们的初心]""",
    )


def build_p15(prs: Presentation) -> None:
    """P15: Commercialization (Independent Macau IP + 1+4 Culture, NO Steam Next Fest) + Team Meaning Climax."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_top_progress_and_title(slide, 15, active_stage=5, title="独立澳门 IP 与我们的初心")

    # Left Card: Commercialization & Independent Macau IP (x=0.65, y=1.68, w=5.80, h=5.12)
    lx, ly, lw, lh = 0.65, 1.68, 5.80, 5.12
    lc = add_rect(slide, lx, ly, lw, lh, fill=C_WHITE, border=C_LINE, border_pt=0.9, rounded=True, radius=0.04, shadow=True)
    lb = add_rect(slide, lx, ly, lw, 0.09, fill=C_BLUE, border=None, rounded=False)
    lt = add_textbox(slide, lx + 0.30, ly + 0.34, lw - 0.60, 0.50, "独立澳门 IP 延展", size_pt=24.0, color=C_BLUE, bold=True, ea_font=FONT_SERIF)

    ip_pts = [
        ("01", "对标本地原创标杆", "参考校友「何小涌」澳门乌龟 IP 路径，孵化青年独立文化品牌"),
        ("02", "融入澳门「1+4」文旅", "以 16 处打卡图鉴联动历史城区实景漫游与文创周边"),
        ("03", "拓展中葡文化续作", "从华人旧街出发，后续深挖澳门独有的中葡交融历史"),
    ]
    iy = ly + 1.12
    for idx, (num, it, idesc) in enumerate(ip_pts):
        g = 2 + idx
        n_t = add_textbox(slide, lx + 0.30, iy, 0.58, 0.44, num, size_pt=22.0, color=C_BLUE, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
        h_t = add_textbox(slide, lx + 0.96, iy, lw - 1.26, 0.40, it, size_pt=19.0, color=C_INK, bold=True, ea_font=FONT_SERIF)
        d_t = add_textbox(slide, lx + 0.96, iy + 0.44, lw - 1.26, 0.64, idesc, size_pt=15.0, color=C_SUB, line_spacing=1.34)
        for sh in (n_t, h_t, d_t):
            tag_anim(sh, g, "FADE")
        iy += 1.24

    tag_anim(lc, 2, "FADE")
    tag_anim(lb, 2, "WIPE_R")
    tag_anim(lt, 2, "FADE")

    # Right Card: Heartfelt Meaning for the 5 Teammates (x=6.88, y=1.68, w=5.80, h=5.12)
    rx, ry, rw, rh = 6.88, 1.68, 5.80, 5.12
    rc = add_rect(slide, rx, ry, rw, rh, fill=C_TINT_BLUE, border=C_BLUE, border_pt=1.0, rounded=True, radius=0.04, shadow=True)
    rb = add_rect(slide, rx, ry, rw, 0.09, fill=C_RED, border=None, rounded=False)

    # Warm golden dawn visual banner on top of right card (pure art, NO tiny caption!)
    p_dawn = fit_image(ROOT / "assets" / "ui" / "ending_truth_v10.png", rw - 0.52, 1.82, "p15_dawn", crop_box=(0.0, 0.0, 1.0, 0.72))
    pic_dawn = slide.shapes.add_picture(str(p_dawn), Inches(rx + 0.26), Inches(ry + 0.26), Inches(rw - 0.52), Inches(1.82))

    rt = add_textbox(slide, rx + 0.30, ry + 2.28, rw - 0.60, 0.48, "这部作品对我们 5 个人的意义", size_pt=22.0, color=C_INK, bold=True, ea_font=FONT_SERIF)

    meanings = [
        ("异乡并肩", "离开澳门来内地求学后，五位高中老友从零重来、熬夜冲刺"),
        ("乡音留存", "把记忆里的旧街烟火与粤语，做成大家玩得到的真实澳门"),
        ("青春起点", "既是难忘的青春留念，也是澳门青年打造原创 IP 的第一步"),
    ]
    my = ry + 2.90
    for idx, (mk, mv) in enumerate(meanings):
        tb_m = slide.shapes.add_textbox(Inches(rx + 0.30), Inches(my), Inches(rw - 0.60), Inches(0.62))
        tf_m = tb_m.text_frame
        tf_m.word_wrap = True
        add_rich_paragraph(
            tf_m,
            [
                (f"{mk}  ｜  ", 16.0, C_RED if idx == 0 else C_BLUE, True, FONT_SANS, FONT_NUM),
                (mv, 15.0, C_INK, False, FONT_SANS, FONT_NUM),
            ],
            line_spacing=1.32,
            first=True,
        )
        tag_anim(tb_m, 5 + idx, "FLY_UP")
        my += 0.68

    for sh in (rc, rb, pic_dawn, rt):
        tag_anim(sh, 5, "FADE")

    set_notes(
        slide,
        """【P15｜独立澳门 IP 与我们的初心（情感升华）】主讲：洪鈿琰 ｜ 35 秒（累计 6:50，或控在 6:35）
▶ 大字提词（真诚走心，放慢语速）：
  • 商业化与延展：校友「何小涌」用一个澳门乌龟做成全澳熟知的原创 IP，给了我们很大启发——我们想把《澳诡实录》打造成属于澳门青年的独立原创 IP，用 16 处图鉴融入澳门「1+4」文旅打卡，后续再展开中葡文化续作
  • 情感升华（对我们 5 个人的意义）：离开澳门来内地求学后，五个高中老友用这 20 天从零重来的熬夜并肩，把对家乡街巷和粤语的想念做成看得见、玩得到的作品——它既是我们五个人的青春留念，也是澳门年轻一代做原创文化 IP 的第一步
  [按翻页 → 进 P16 致谢与扫码游玩]""",
    )


def build_p16(prs: Presentation, az_tr: Path, az_bl: Path, qr_path: Path) -> None:
    """P16: Minimalist Standalone Thank-You + Modest Clean QR Code (NO '国内直连/免梯/走进赌城'!)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_BG)

    # Delicate Azulejo corner filigrees
    slide.shapes.add_picture(str(az_tr), Inches(10.20), Inches(0.0), Inches(3.13), Inches(3.13))
    slide.shapes.add_picture(str(az_bl), Inches(0.0), Inches(4.37), Inches(3.13), Inches(3.13))

    # Left clean Thank-you typography
    bar = add_rect(slide, 1.15, 2.28, 0.90, 0.06, fill=C_BLUE, border=None, rounded=True, radius=0.5)
    t_thx = add_textbox(slide, 1.12, 2.52, 6.80, 1.10, "感谢各位聆听", size_pt=52.0, color=C_INK, bold=True, ea_font=FONT_SERIF, letter_spacing_pt=2.5)
    t_sub = add_textbox(slide, 1.15, 3.74, 6.40, 0.56, "敬请各位评委老师批评指正", size_pt=21.0, color=C_SUB, ea_font=FONT_SANS)
    t_sig = add_textbox(slide, 1.15, 4.78, 6.40, 0.50, "菜農子弟  ·  《澳诡实录》", size_pt=20.0, color=C_BLUE, bold=True, ea_font=FONT_SERIF)

    for sh in (bar, t_thx, t_sub, t_sig):
        tag_anim(sh, 1, "FLY_UP" if sh is t_thx else "FADE")

    # Right modest, clean QR code card (2.30" x 2.30" QR — balanced & crisp!)
    qx, qy, qw, qh = 8.76, 1.96, 3.16, 3.58
    qcard = add_rect(slide, qx, qy, qw, qh, fill=C_WHITE, border=C_LINE, border_pt=1.0, rounded=True, radius=0.05, shadow=True)
    qr_s = 2.36
    pic_qr = slide.shapes.add_picture(str(qr_path), Inches(qx + (qw - qr_s) / 2), Inches(qy + 0.30), Inches(qr_s), Inches(qr_s))
    t_qr = add_textbox(slide, qx + 0.14, qy + 2.86, qw - 0.28, 0.48, "现在掏出手机即可扫码游玩", size_pt=15.5, color=C_BLUE, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)

    for sh in (qcard, pic_qr, t_qr):
        tag_anim(sh, 2, "FADE")

    add_textbox(slide, 11.98, 7.12, 0.72, 0.24, "16 / 16", size_pt=10.5, color=C_MUTED, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM, align=PP_ALIGN.RIGHT)

    set_notes(
        slide,
        """【P16｜致谢与扫码游玩】主讲：洪鈿琰 ｜ 5–10 秒（停在此页致意鞠躬）
▶ 结束语：
  「谢谢各位评委老师聆听！现在掏出手机扫屏幕右侧二维码就可以直接试玩，请各位老师批评指正！」
  [保持停留在 P16，两人齐向评委致意鞠躬]""",
    )


# ---------------------------------------------------------------------------
# PowerPoint COM Post-Processor: Varied Transitions + Staggered Animations + Native Audio/Video + PNG/PDF Export
# ---------------------------------------------------------------------------

# Native PowerPoint EntryEffect constants per slide (1-indexed 1..16)
SLIDE_TRANSITIONS = {
    1: (3849, 0.45),   # ppEffectFadeSmoothly
    2: (3849, 0.45),   # ppEffectFadeSmoothly
    3: (3852, 0.50),   # ppEffectPushLeft  (Enter 玩法体验)
    4: (1284, 0.42),   # ppEffectCoverLeft
    5: (2819, 0.42),   # ppEffectWipeLeft
    6: (3849, 0.38),   # ppEffectFadeSmoothly
    7: (3852, 0.50),   # ppEffectPushLeft  (Enter 叙事结局)
    8: (2052, 0.45),   # ppEffectUncoverLeft
    9: (3852, 0.50),   # ppEffectPushLeft  (Enter 视听艺术)
    10: (3849, 0.40),  # ppEffectFadeSmoothly
    11: (3852, 0.50),  # ppEffectPushLeft  (Enter 程序技术)
    12: (2819, 0.42),  # ppEffectWipeLeft
    13: (3852, 0.50),  # ppEffectPushLeft  (Enter 开发历程)
    14: (3852, 0.50),  # ppEffectPushLeft  (Enter 团队展望)
    15: (3849, 0.45),  # ppEffectFadeSmoothly
    16: (3849, 0.55),  # ppEffectFadeSmoothly
}


def postprocess_in_powerpoint(
    raw_pptx_path: Path,
    final_pptx_path: Path,
    media_jobs: list[dict],
    png_dir: Path | None = None,
    pdf_path: Path | None = None,
) -> None:
    """Apply varied native transitions, staggered auto-animations, real WAV/MP4 embeds, font embedding, and PNG/PDF exports via PowerPoint COM."""
    if final_pptx_path.exists():
        final_pptx_path.unlink()

    cfg_path = CACHE_DIR / "com_postprocess_cfg.json"
    cfg = {
        "raw_pptx": str(raw_pptx_path.resolve()),
        "final_pptx": str(final_pptx_path.resolve()),
        "transitions": {str(k): {"effect": v[0], "dur": v[1]} for k, v in SLIDE_TRANSITIONS.items()},
        "media_jobs": media_jobs,
        "png_dir": str(png_dir.resolve()) if png_dir else "",
        "pdf_path": str(pdf_path.resolve()) if pdf_path else "",
    }
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    if png_dir is not None:
        png_dir.mkdir(parents=True, exist_ok=True)
        for old in png_dir.glob("*.PNG"):
            old.unlink()
    if pdf_path is not None:
        pdf_path.parent.mkdir(parents=True, exist_ok=True)

    ps_script = CACHE_DIR / "run_com_postprocess.ps1"
    ps_code = r"""
param([string]$CfgPath)
$ErrorActionPreference = 'Stop'
$cfg = Get-Content -Raw -Encoding UTF8 $CfgPath | ConvertFrom-Json

$ppt = New-Object -ComObject PowerPoint.Application
$pres = $ppt.Presentations.Open($cfg.raw_pptx, $false, $false, $false)

try {
  # 1. Varied slide transitions + staggered auto-sequenced entrance animations
  for ($si = 1; $si -le $pres.Slides.Count; $si++) {
    $slide = $pres.Slides.Item($si)
    $tkey = [string]$si
    if ($cfg.transitions.PSObject.Properties.Name -contains $tkey) {
      $tr = $cfg.transitions.$tkey
      $slide.SlideShowTransition.EntryEffect = [int]$tr.effect
      $slide.SlideShowTransition.Duration = [single]$tr.dur
    }

    # Collect ANIM_GG_EFFECT_* shapes and sort by group GG
    $items = @()
    foreach ($sh in $slide.Shapes) {
      if ($sh.Name -match '^ANIM_(\d+)_(FADE|FLY_UP|WIPE_R|WIPE_D|ZOOM)_') {
        $items += [PSCustomObject]@{
          Shape  = $sh
          Group  = [int]$Matches[1]
          Effect = $Matches[2]
        }
      }
    }
    $sorted = $items | Sort-Object Group
    $seq = $slide.TimeLine.MainSequence
    foreach ($it in $sorted) {
      $delay = [single]([Math]::Max(0.0, ($it.Group - 1) * 0.13))
      $effId = 10   # msoAnimEffectFade
      $dirId = 0
      $dur   = 0.36
      if ($it.Effect -eq 'FLY_UP') {
        $effId = 2   # msoAnimEffectFly
        $dirId = 13  # msoAnimDirectionUp (from bottom)
        $dur   = 0.42
      } elseif ($it.Effect -eq 'WIPE_R') {
        $effId = 22  # msoAnimEffectWipe
        $dirId = 14  # msoAnimDirectionLeft -> wipes left-to-right!
        $dur   = 0.36
      } elseif ($it.Effect -eq 'WIPE_D') {
        $effId = 22
        $dirId = 10  # msoAnimDirectionDown
        $dur   = 0.32
      } elseif ($it.Effect -eq 'ZOOM') {
        $effId = 23  # msoAnimEffectZoom
        $dirId = 0
        $dur   = 0.38
      }
      # Trigger = 2 (msoAnimTriggerWithPrevious) -> plays automatically on slide entry, zero extra clicks!
      $eff = $seq.AddEffect($it.Shape, $effId, 0, 2)
      if ($dirId -ne 0) {
        try { $eff.EffectParameters.Direction = $dirId } catch {}
      }
      $eff.Timing.Duration = [single]$dur
      $eff.Timing.TriggerDelayTime = $delay
      if ($effId -eq 2) {
        try { $eff.Timing.SmoothEnd = 0.25 } catch {}
      }
    }
  }

  # 2. Embed genuine clickable WAV audio players (P10) and/or 3/4-screen auto-play MP4 (P2)
  foreach ($job in $cfg.media_jobs) {
    $slide = $pres.Slides.Item([int]$job.slide_idx)
    $m = $slide.Shapes.AddMediaObject2($job.path, $false, $true, [single]$job.x_pt, [single]$job.y_pt, [single]$job.w_pt, [single]$job.h_pt)
    if ($job.kind -eq 'audio') {
      if ($job.icon -and (Test-Path $job.icon)) {
        $m.MediaFormat.SetDisplayPictureFromFile($job.icon)
      }
      # Re-apply exact dimensions AFTER SetDisplayPictureFromFile (which resets W/H to PNG raw px!)
      $m.LockAspectRatio = 0
      $m.Left   = [single]$job.x_pt
      $m.Top    = [single]$job.y_pt
      $m.Width  = [single]$job.w_pt
      $m.Height = [single]$job.h_pt
      # AddMediaObject2 already attaches native click-to-play/pause interactive sequence (MainSeq=0)!
      $m.AnimationSettings.PlaySettings.PlayOnEntry = 0
      $m.AnimationSettings.PlaySettings.HideWhileNotPlaying = 0
    } elseif ($job.kind -eq 'video') {
      if ($job.poster -and (Test-Path $job.poster)) {
        $m.MediaFormat.SetDisplayPictureFromFile($job.poster)
      }
      $m.LockAspectRatio = 0
      $m.Left   = [single]$job.x_pt
      $m.Top    = [single]$job.y_pt
      $m.Width  = [single]$job.w_pt
      $m.Height = [single]$job.h_pt
      $m.AnimationSettings.PlaySettings.PlayOnEntry = -1
      $m.AnimationSettings.PlaySettings.HideWhileNotPlaying = 0
      $seq = $slide.TimeLine.MainSequence
      for ($ei = $seq.Count; $ei -ge 1; $ei--) {
        $e = $seq.Item($ei)
        if ($e.Shape.Id -eq $m.Id) { $e.Delete() }
      }
      $vEff = $seq.AddEffect($m, 83, 0, 2) # Auto-play on entry!
      $vEff.Timing.TriggerDelayTime = 0.05
    }
  }

  # Save to distinct final_pptx path with TrueType fonts embedded (-1 = msoTrue, 24 = ppSaveAsOpenXMLPresentation)
  try {
    $pres.SaveAs($cfg.final_pptx, 24, -1)
    Write-Output 'EMBED_FONTS_OK'
  } catch {
    $pres.SaveAs($cfg.final_pptx, 24)
    Write-Output ('EMBED_FONTS_FALLBACK: ' + $_.Exception.Message)
  }

  if ($cfg.png_dir -ne '') {
    $pres.Export($cfg.png_dir, 'PNG', 1920, 1080)
  }
  if ($cfg.pdf_path -ne '') {
    $pres.SaveAs($cfg.pdf_path, 32)
  }
} finally {
  $pres.Close()
  $ppt.Quit()
  [System.Runtime.Interopservices.Marshal]::ReleaseComObject($pres) | Out-Null
  [System.Runtime.Interopservices.Marshal]::ReleaseComObject($ppt) | Out-Null
}
"""
    ps_script.write_text(ps_code, encoding="utf-8-sig")
    res = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps_script), "-CfgPath", str(cfg_path)],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"PowerPoint COM post-processing failed:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
    if res.stdout.strip():
        print(res.stdout.strip())


def main() -> None:
    parser = argparse.ArgumentParser(description="Build V2 16-slide Azulejo-Ivory Finals PPTX.")
    parser.add_argument("--embed-media", action="store_true", help="Embed finished 50s MP4 inside P2 3/4 frame")
    parser.add_argument("--export-png", action="store_true", help="Export 1920x1080 PNG of all 16 slides via PowerPoint")
    parser.add_argument("--export-pdf", action="store_true", help="Export static backup PDF via PowerPoint")
    args = parser.parse_args()

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    qr_path = ensure_qr_image()
    az_tr = ensure_azulejo_light_corner("tr")
    az_bl = ensure_azulejo_light_corner("bl")
    poster_path = ensure_p2_poster()

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    media_jobs: list[dict] = []

    build_p1(prs, az_bl)
    build_p2(prs, poster_path, embed_media=args.embed_media, media_jobs=media_jobs)
    build_p3(prs)
    build_p4(prs)
    build_p5(prs)
    build_p6(prs)
    build_p7(prs)
    build_p8(prs)
    build_p9(prs)
    build_p10(prs, media_jobs=media_jobs)
    build_p11(prs)
    build_p12(prs)
    build_p13(prs)
    build_p14(prs)
    build_p15(prs)
    build_p16(prs, az_tr, az_bl, qr_path)

    if args.embed_media:
        out_pptx = OUT_DIR / "《澳诡实录》终期答辩PPT_清爽16页终版含视频_菜農子弟.pptx"
        out_pdf = OUT_DIR / "《澳诡实录》终期答辩PPT_清爽16页无动画备份_菜農子弟.pdf"
        png_dir = CACHE_DIR / "preview_v2_embedded"
    else:
        out_pptx = OUT_DIR / "《澳诡实录》终期答辩PPT_清爽16页版_菜農子弟.pptx"
        out_pdf = OUT_DIR / "《澳诡实录》终期答辩PPT_清爽16页版_静态PDF.pdf"
        png_dir = CACHE_DIR / "preview_v2_main"

    staging_pptx = CACHE_DIR / "_staging_raw.pptx"
    prs.save(str(staging_pptx))
    postprocess_in_powerpoint(
        staging_pptx,
        out_pptx,
        media_jobs=media_jobs,
        png_dir=png_dir if args.export_png else None,
        pdf_path=out_pdf if args.export_pdf else None,
    )

    # Hard verification inside PPTX zip archive!
    import zipfile
    with zipfile.ZipFile(out_pptx) as zf:
        names = zf.namelist()
        mp4s = [n for n in names if n.startswith("ppt/media/") and n.lower().endswith(".mp4")]
        wavs = [n for n in names if n.startswith("ppt/media/") and n.lower().endswith(".wav")]
        gifs = [n for n in names if n.startswith("ppt/media/") and n.lower().endswith(".gif")]
        fnts = [n for n in names if n.startswith("ppt/fonts/")]
    print(f"VERIFY ZIP: mp4={len(mp4s)}, wav={len(wavs)}, gif={len(gifs)}, embedded_fonts={len(fnts)}")
    if len(wavs) < 4 or len(gifs) < 6:
        raise RuntimeError(f"Expected >=4 wavs and >=6 gifs inside PPTX, got wav={len(wavs)}, gif={len(gifs)}")
    if args.embed_media and len(mp4s) < 1:
        raise RuntimeError("Expected embedded MP4 inside final PPTX, found 0!")

    size_mb = out_pptx.stat().st_size / (1024 * 1024)
    print(f"OK  Built 16-slide V2 PPTX ({size_mb:.2f} MB): {out_pptx}")
    if args.export_png:
        print(f"OK  Exported 16 PNGs to: {png_dir}")
    if args.export_pdf:
        print(f"OK  Exported static PDF to: {out_pdf}")


if __name__ == "__main__":
    main()
