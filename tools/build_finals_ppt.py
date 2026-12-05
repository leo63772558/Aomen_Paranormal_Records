"""Build the V3 16-slide Finals Presentation PPTX for 《澳诡实录》 — Style C3 Real-Macau-Props Edition (ZERO Animations).

Design System — 暗夜青花残砖廊 × 6 套真照片级澳门历史实物卡片:
- Background  : 100% sharp original Style C (stone arches, cracked Azulejo border, wrought iron, warm top-right streetlamp)
- Top Bar     : Clean solid midnight-slate architectural header beam (y=0..0.46in) + crisp 13pt Noto Sans SC Bold progress bar
- Real Props  : 6 photorealistic real-Macau-researched blank card masters (0 crude vector boxes!):
    1. Flush flat-inlaid 《俾利喇街》 cobalt scalloped ceramic tile plaque (NO chunky 3D outer frame)
    2. Pre-2011 Macau enameled blue-white-yellow weathered steel bus stop plate
    3. 1985 Macau Historical Archives weathered kraft dossier with brass eyelet & cotton twine
    4. 1970s-80s Macau Wing Lok Theatre hand-torn serrated Cantonese opera ticket stub
    5. Macau Public Works Bureau vintage Prussian cyanotype architectural survey blueprint
    6. 1960s-80s Macau CTT vintage cotton-rag archival postcard
- Typography  : Thick, crisp Noto Serif SC Bold (headings & cards) + Noto Sans SC Bold (progress bar & buttons)
- Animations  : ZERO slide transitions & ZERO component entrance animations (only P2 auto-play MP4, 6 looping GIFs, P10 4 clickable WAVs)

Usage:
    python tools/build_finals_ppt.py --embed-media --export-png --export-pdf
"""

from __future__ import annotations

import argparse
import json
import struct
import subprocess
import wave
import zipfile
from pathlib import Path
from typing import Iterable

from lxml import etree
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps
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
PROP_DIR = ROOT / "docs" / "build_reports" / "ppt_style_c3_sample"
V3_CACHE = ROOT / "docs" / "build_reports" / "ppt_v3_cache"

PLAY_URL = "https://aomen-paranormal-records.app.workbuddy.host/?sharecode=FGJNREVVPT"

# Authoritative Crisp Typography (NO thin KaiTi!)
FONT_SERIF = "Noto Serif SC"
FONT_SANS = "Noto Sans SC"
FONT_NUM = "Bahnschrift"

SLIDE_W = Inches(13.333333)
SLIDE_H = Inches(7.5)

PROGRESS_STAGES = [
    "玩法体验",
    "叙事结局",
    "程序技术",
    "视听艺术",
    "开发历程",
    "团队展望",
]

# Harmonious Material-Matched High-Contrast Palette
INK_COBALT = RGBColor(0x11, 0x21, 0x52)     # Porcelain & bus enamel cobalt ink
INK_NAVY_SUB = RGBColor(0x28, 0x39, 0x59)   # Secondary slate-navy ink on porcelain / postcard / bus
INK_ESPRESSO = RGBColor(0x23, 0x17, 0x0F)   # Archival espresso ink on 1985 kraft dossier
INK_SEPIA_SUB = RGBColor(0x46, 0x34, 0x24)  # Secondary sepia ink on kraft dossier / ticket
INK_CRIMSON = RGBColor(0x8D, 0x1F, 0x19)    # Aged cinnabar / oxblood highlight on light props
INK_TICKET = RGBColor(0x4C, 0x17, 0x15)     # Letterpress oxblood ink on Wing Lok ticket
INK_WALL = RGBColor(0xF3, 0xEB, 0xDC)       # Crisp warm bone-ivory on dark stone arch & blueprint
INK_WALL_SUB = RGBColor(0xC2, 0xD1, 0xDE)   # Crisp silver-ivory on dark wall / blueprint / top bar
INK_BP_SUB = RGBColor(0xD4, 0xE3, 0xF0)     # High-contrast pale ice-ivory on Prussian blueprint
INK_LAMP = RGBColor(0xF2, 0xB8, 0x63)       # Glowing Macau streetlamp amber highlight
INK_ALERT = RGBColor(0xDF, 0x55, 0x44)      # Crimson vertical accent bar
INK_MUTED = RGBColor(0x7E, 0x97, 0xAC)      # Muted slate for subtle tracks / page index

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
# OpenXML Font & Primitive Helpers
# ---------------------------------------------------------------------------

def set_run_font(
    run,
    size_pt: float,
    color: RGBColor,
    bold: bool = False,
    ea_font: str = FONT_SERIF,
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


def set_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text.strip()


def add_rect(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill: RGBColor | None = None,
    border: RGBColor | None = None,
    border_pt: float = 0.85,
    rounded: bool = False,
    radius: float = 0.04,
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
    return sh


def add_textbox(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    size_pt: float = 16.0,
    color: RGBColor = INK_WALL,
    bold: bool = False,
    ea_font: str = FONT_SERIF,
    latin_font: str | None = None,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float = 1.26,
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


# ---------------------------------------------------------------------------
# Real Macau Prop 9-Slicing & Visual Helper Generators
# ---------------------------------------------------------------------------

def nine_slice_rgba(
    src_path: Path,
    target_w_in: float,
    target_h_in: float,
    name: str,
    left_frac: float,
    right_frac: float,
    top_frac: float,
    bot_frac: float,
    dpi: int = 180,
) -> Path:
    """Lossless photographic 9-slice scaler preserving real Macau prop corners, rivets, ticks & borders without distortion."""
    out = V3_CACHE / f"prop_{name}.png"
    im = Image.open(src_path).convert("RGBA")
    sw, sh = im.size
    tw, th = int(round(target_w_in * dpi)), int(round(target_h_in * dpi))

    sl = int(round(sw * left_frac))
    sr = int(round(sw * (1.0 - right_frac)))
    st = int(round(sh * top_frac))
    sb = int(round(sh * (1.0 - bot_frac)))

    scale = min(tw / sw, th / sh)
    dl = max(8, min(tw // 3, int(round(sl * scale))))
    dr_w = max(8, min(tw // 3, int(round((sw - sr) * scale))))
    dt = max(8, min(th // 3, int(round(st * scale))))
    db_h = max(8, min(th // 3, int(round((sh - sb) * scale))))

    dst = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    sx_b = [0, sl, sr, sw]
    sy_b = [0, st, sb, sh]
    dx_b = [0, dl, tw - dr_w, tw]
    dy_b = [0, dt, th - db_h, th]

    for row in range(3):
        for col in range(3):
            patch = im.crop((sx_b[col], sy_b[row], sx_b[col + 1], sy_b[row + 1]))
            pw = max(1, dx_b[col + 1] - dx_b[col])
            ph = max(1, dy_b[row + 1] - dy_b[row])
            dst.paste(patch.resize((pw, ph), Image.Resampling.LANCZOS), (dx_b[col], dy_b[row]))

    dst.save(out, "PNG")
    return out


def make_framed_media(
    src_path: Path,
    w_in: float,
    h_in: float,
    tag: str,
    crop_box: tuple[float, float, float, float] | None = None,
    mode: str = "cover",
    anchor: tuple[float, float] = (0.5, 0.5),
    border_style: str = "dark_stone",
    dpi: int = 180,
) -> Path:
    """Fit image inside a crisp dark-stone or archival-ink bezel frame."""
    out = V3_CACHE / f"img_{tag}.png"
    bw = 7 if border_style == "dark_stone" else 4
    tw, th = max(48, int(round(w_in * dpi))), max(48, int(round(h_in * dpi)))
    iw, ih = max(24, tw - bw * 2), max(24, th - bw * 2)

    im = Image.open(src_path).convert("RGBA")
    if crop_box is not None:
        w, h = im.size
        im = im.crop((int(crop_box[0] * w), int(crop_box[1] * h), int(crop_box[2] * w), int(crop_box[3] * h)))
    bg_fill = (16, 26, 36)
    bg = Image.new("RGBA", im.size, (*bg_fill, 255))
    im = Image.alpha_composite(bg, im).convert("RGB")

    if mode == "cover":
        fitted = ImageOps.fit(im, (iw, ih), method=Image.Resampling.LANCZOS, centering=anchor)
    else:
        im.thumbnail((iw, ih), Image.Resampling.LANCZOS)
        fitted = Image.new("RGB", (iw, ih), bg_fill)
        fitted.paste(im, ((iw - im.width) // 2, (ih - im.height) // 2))

    frame = Image.new("RGB", (tw, th), (16, 26, 40))
    fd = ImageDraw.Draw(frame)
    if border_style == "dark_stone":
        fd.rectangle((0, 0, tw - 1, th - 1), outline=(104, 118, 130), width=2)
        fd.rectangle((2, 2, tw - 3, th - 3), outline=(22, 42, 74), width=4)
        fd.rectangle((6, 6, tw - 7, th - 7), outline=(176, 166, 146), width=1)
    else:
        fd.rectangle((0, 0, tw - 1, th - 1), outline=(42, 54, 72), width=2)
        fd.rectangle((2, 2, tw - 3, th - 3), outline=(126, 114, 96), width=2)
    frame.paste(fitted, (bw, bw))
    frame.save(out, "PNG")
    return out


def ensure_qr_image() -> Path:
    """High-contrast cobalt-on-aged-ivory QR code harmonizing seamlessly on the Macau CTT postcard."""
    out = V3_CACHE / "qr_play_c3.png"
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=14, border=2)
    qr.add_data(PLAY_URL)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#112152", back_color="#D8D0BE").convert("RGB")
    img.save(out, "PNG")
    return out


def ensure_audio_btn_png(name: str, label: str, bg_rgb: tuple[int, int, int], w_in: float, h_in: float) -> Path:
    """Render a crisp rectangular Macau archival play button PNG used directly as PowerPoint clickable audio icon!"""
    out = V3_CACHE / f"audiobtn_{name}.png"
    dpi = 220
    tw, th = int(round(w_in * dpi)), int(round(h_in * dpi))
    img = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((2, 2, tw - 3, th - 3), radius=6, fill=(*bg_rgb, 255), outline=(218, 198, 162, 210), width=2)

    # Load crisp installed Chinese bold font for button caption
    font_candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\NotoSansSC-VF.ttf",
    ]
    font_px = max(24, int(th * 0.40))
    fnt = None
    for fp in font_candidates:
        if Path(fp).exists():
            try:
                fnt = ImageFont.truetype(fp, font_px)
                break
            except Exception:
                pass
    if fnt is None:
        fnt = ImageFont.load_default()

    # Measure text to center [play triangle + gap + text] horizontally
    bbox = d.textbbox((0, 0), label, font=fnt)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    tri_w = int(th * 0.24)
    gap = int(th * 0.16)
    total_w = tri_w + gap + text_w
    sx = (tw - total_w) // 2
    cy = th // 2

    # Crisp ivory play triangle
    tri = [(sx, cy - tri_w // 2), (sx, cy + tri_w // 2), (sx + tri_w, cy)]
    d.polygon(tri, fill=(244, 236, 222, 255))
    d.text((sx + tri_w + gap, cy - text_h // 2 - bbox[1]), label, font=fnt, fill=(244, 236, 222, 255))
    img.save(out, "PNG")
    return out


def ensure_waveform_png(
    wav_path: Path,
    out_name: str,
    bar_rgb: tuple[int, int, int],
    bg_rgba: tuple[int, int, int, int],
    w_in: float,
    h_in: float,
    n_bars: int = 48,
) -> Path:
    """Compute real waveform bar visualization directly from project WAV samples."""
    out = V3_CACHE / f"wave_{out_name}.png"
    tw, th = int(round(w_in * 200)), int(round(h_in * 200))
    im = Image.new("RGBA", (tw, th), bg_rgba)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, tw - 1, th - 1), outline=(*bar_rgb, 115), width=2)

    with wave.open(str(wav_path), "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if sw == 2:
        total = len(raw) // 2
        samples = struct.unpack(f"<{total}h", raw)
        mono = [abs(samples[i]) for i in range(0, total, ch)]
    else:
        mono = [abs(b - 128) * 256 for b in raw[::ch]]

    step = max(1, len(mono) // n_bars)
    peaks = [max(mono[i * step : (i + 1) * step] or [0]) for i in range(n_bars)]
    mx = max(peaks) or 1
    mid_y = th // 2
    d.line((10, mid_y, tw - 10, mid_y), fill=(*bar_rgb, 68), width=1)
    bar_span = (tw - 24) / n_bars
    for i, pk in enumerate(peaks):
        norm = max(0.10, (pk / mx) ** 0.72)
        bh = max(4, int(norm * (th * 0.78)))
        x0 = int(12 + i * bar_span)
        x1 = max(x0 + 2, int(x0 + bar_span * 0.62))
        d.rounded_rectangle((x0, mid_y - bh // 2, x1, mid_y + bh // 2), radius=2, fill=(*bar_rgb, 235))
    im.save(out, "PNG")
    return out


def ensure_circular_portrait(
    src_path: Path,
    tag: str,
    ring_rgb: tuple[int, int, int],
    crop_box: tuple[float, float, float, float] | None = None,
    size: int = 440,
) -> Path:
    """Create vintage sepia-rimmed circular portrait medallion for the 1985 archival dossier."""
    out = V3_CACHE / f"circle_{tag}.png"
    im = Image.open(src_path).convert("RGBA")
    if crop_box is not None:
        w, h = im.size
        im = im.crop((int(crop_box[0] * w), int(crop_box[1] * h), int(crop_box[2] * w), int(crop_box[3] * h)))
    bg = Image.new("RGBA", im.size, (26, 36, 32, 255))
    im = Image.alpha_composite(bg, im).convert("RGB")
    pad = 14
    inner = size - pad * 2
    im = ImageOps.fit(im, (inner, inner), method=Image.Resampling.LANCZOS, centering=(0.5, 0.25))

    mask = Image.new("L", (inner, inner), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, inner - 1, inner - 1], fill=255)

    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    d.ellipse([2, 2, size - 3, size - 3], fill=(214, 200, 174, 255), outline=(*ring_rgb, 255), width=9)
    canvas.paste(im.convert("RGBA"), (pad, pad), mask)
    canvas.save(out, "PNG")
    return out


def ensure_grid_blueprint_304() -> Path:
    """Draw clean 20x12 32px engineering coordinate overlay directly on room304_011.png."""
    out = V3_CACHE / "blueprint_room304_grid.png"
    src = ROOT / "assets" / "tilesets" / "room304_011.png"
    im = Image.open(src).convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    grid_col = (120, 210, 255, 118)
    for x in range(0, 1281, 64):
        d.line([(x, 0), (x, 720)], fill=grid_col, width=1)
    for y in range(0, 721, 64):
        d.line([(0, y), (1280, y)], fill=grid_col, width=1)
    d.rectangle([128, 320, 1152, 668], outline=(245, 200, 76, 238), width=4)
    d.rectangle([948, 152, 1156, 480], outline=(232, 92, 74, 240), width=4, fill=(232, 92, 74, 38))
    d.rectangle([144, 24, 396, 368], outline=(232, 92, 74, 240), width=4, fill=(232, 92, 74, 38))
    d.rectangle([576, 616, 704, 718], outline=(100, 235, 170, 245), width=4, fill=(100, 235, 170, 48))
    Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB").save(out, "PNG")
    return out


def ensure_three_lighting_states() -> tuple[Path, Path, Path]:
    src = ROOT / "assets" / "tilesets" / "room304_011.png"
    base = Image.open(src).convert("RGB").resize((640, 360), Image.Resampling.LANCZOS)

    def tint(im: Image.Image, mult: tuple[float, float, float]) -> Image.Image:
        r, g, b = im.split()
        return Image.merge(
            "RGB",
            (
                r.point(lambda v: min(255, int(v * mult[0]))),
                g.point(lambda v: min(255, int(v * mult[1]))),
                b.point(lambda v: min(255, int(v * mult[2]))),
            ),
        )

    p_norm = V3_CACHE / "lit_state_normal.png"
    p_dark = V3_CACHE / "lit_state_powerout.png"
    p_red = V3_CACHE / "lit_state_danger.png"
    tint(base, (1.02, 0.98, 0.90)).save(p_norm, "PNG")
    tint(base, (0.34, 0.44, 0.56)).save(p_dark, "PNG")
    tint(base, (0.86, 0.34, 0.32)).save(p_red, "PNG")
    return p_norm, p_dark, p_red


def ensure_role_icon(kind: str, bg_rgb: tuple[int, int, int]) -> Path:
    """Vintage wax/enamel circular role stamp icons for P14 team postcards."""
    out = V3_CACHE / f"role_icon_{kind}.png"
    s = 240
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([10, 10, s - 10, s - 10], fill=(*bg_rgb, 36), outline=(*bg_rgb, 180), width=4)
    d.ellipse([22, 22, s - 22, s - 22], fill=(*bg_rgb, 245))
    fg = (242, 234, 218, 255)
    cx, cy = s // 2, s // 2

    if kind == "code":
        d.line([(86, cy - 26), (58, cy), (86, cy + 26)], fill=fg, width=10, joint="curve")
        d.line([(154, cy - 26), (182, cy), (154, cy + 26)], fill=fg, width=10, joint="curve")
        d.line([(132, cy - 34), (108, cy + 34)], fill=fg, width=9)
    elif kind == "camera":
        d.rounded_rectangle([64, 84, 176, 160], radius=14, outline=fg, width=8)
        d.rectangle([94, 68, 134, 84], fill=fg)
        d.ellipse([96, 98, 144, 146], outline=fg, width=8)
        d.ellipse([112, 114, 128, 130], fill=fg)
    elif kind == "audio":
        for bx, bh in ((76, 36), (98, 68), (120, 92), (142, 62), (164, 40)):
            d.rounded_rectangle([bx - 6, cy - bh // 2, bx + 6, cy + bh // 2], radius=6, fill=fg)
    elif kind == "art":
        d.arc([58, 78, 182, 162], start=195, end=345, fill=fg, width=9)
        d.arc([58, 78, 182, 162], start=15, end=165, fill=fg, width=9)
        d.ellipse([96, 96, 144, 144], outline=fg, width=8)
        d.ellipse([112, 112, 128, 128], fill=fg)
    elif kind == "playtest":
        d.rounded_rectangle([58, 86, 182, 154], radius=28, outline=fg, width=8)
        d.line([(82, 120), (108, 120)], fill=fg, width=8)
        d.line([(95, 107), (95, 133)], fill=fg, width=8)
        d.ellipse([136, 108, 150, 122], fill=fg)
        d.ellipse([152, 120, 166, 134], fill=fg)
    img.save(out, "PNG")
    return out


def ensure_p2_poster() -> Path:
    out = V3_CACHE / "p2_poster_c3.png"
    mp4_open = CACHE_DIR / "mp4_check_03s.png"
    src = mp4_open if mp4_open.exists() else (IMG_ROOT / "01_官方宣传图" / "04_33路末班车与潜行光影.png")
    im = Image.open(src).convert("RGB")
    ImageOps.fit(im, (1440, 810), method=Image.Resampling.LANCZOS).save(out, "PNG")
    return out


# ---------------------------------------------------------------------------
# Master Chrome: Crisp Original Style C Arch + Clean Top 13pt Progress Beam
# ---------------------------------------------------------------------------

def apply_content_chrome(slide, page_num: int, active_stage: int, title: str, accent_bar: RGBColor = INK_ALERT) -> None:
    """100% sharp Style C3 background + clean top 13pt Noto Sans SC Bold progress bar + crisp Noto Serif SC title."""
    slide.shapes.add_picture(str(PROP_DIR / "bg_c3_content.png"), Inches(0), Inches(0), SLIDE_W, SLIDE_H)

    # Top crisp progress bar on solid midnight-slate beam (y=0.00..0.46in)
    n = len(PROGRESS_STAGES)
    lx0, rx0 = 1.05, 12.28
    xs = [lx0 + (rx0 - lx0) * (i / (n - 1)) for i in range(n)]
    add_rect(slide, lx0, 0.41, rx0 - lx0, 0.018, fill=RGBColor(0x3C, 0x52, 0x66))
    if active_stage > 0:
        add_rect(slide, lx0, 0.41, xs[active_stage] - lx0, 0.024, fill=INK_LAMP)

    for i, lbl in enumerate(PROGRESS_STAGES):
        cx = xs[i]
        act = i == active_stage
        passed = i < active_stage
        add_textbox(
            slide,
            cx - 0.88,
            0.05,
            1.76,
            0.30,
            lbl,
            size_pt=13.5 if act else 12.2,
            color=INK_LAMP if act else (INK_WALL if passed else INK_WALL_SUB),
            bold=act,
            ea_font=FONT_SANS,
            align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE,
        )
        d = 0.11 if act else 0.075
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - d / 2), Inches(0.42 - d / 2), Inches(d), Inches(d))
        dot.fill.solid()
        dot.fill.fore_color.rgb = INK_LAMP if act else (INK_WALL if passed else RGBColor(0x14, 0x24, 0x36))
        dot.line.color.rgb = INK_LAMP if (act or passed) else INK_MUTED
        dot.line.width = Pt(1.6 if act else 1.0)

    # Crisp Noto Serif SC Bold page title inside the arch
    add_rect(slide, 0.88, 0.68, 0.08, 0.40, fill=accent_bar)
    add_textbox(slide, 1.08, 0.60, 10.60, 0.52, title, size_pt=28.5, color=INK_WALL, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, letter_spacing_pt=0.5)

    # Subtle page index at far right above bottom Azulejo border (NO bottom-left clutter!)
    add_textbox(slide, 11.75, 6.66, 0.78, 0.24, f"{page_num:02d} / 16", size_pt=10.0, color=INK_MUTED, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM, align=PP_ALIGN.RIGHT)


# ---------------------------------------------------------------------------
# All 16 Slide Builders (Every Card Uses Real Researched Macau Props, 0 Animations!)
# ---------------------------------------------------------------------------

def build_p1(prs: Presentation) -> None:
    """P1: Cover — Flush Flat-Inlaid 《俾利喇街》 Ceramic Plaque (NO chunky 3D stone frame!) + Huge St. Paul's."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.shapes.add_picture(str(PROP_DIR / "bg_c3_cover.png"), Inches(0), Inches(0), SLIDE_W, SLIDE_H)

    # Left: Flat flush-inlaid cobalt-scalloped 2x4 Macau ceramic tile plaque (natural 1.62:1 -> 5.62 x 3.48!)
    p_flat = PROP_DIR / "prop_plaque_flat_rgba.png"
    slide.shapes.add_picture(str(p_flat), Inches(0.84), Inches(1.42), Inches(5.62), Inches(3.48))

    # Centered typography inside the flat ceramic porcelain area
    add_textbox(slide, 1.24, 1.80, 4.82, 0.36, "第十届 MAKERS 游戏开发大赛", size_pt=14.2, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, align=PP_ALIGN.CENTER, letter_spacing_pt=0.4)
    add_textbox(slide, 1.14, 2.28, 5.02, 1.08, "澳 诡 实 录", size_pt=50.0, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, letter_spacing_pt=1.8)
    add_rect(slide, 2.55, 3.48, 2.20, 0.025, fill=INK_CRIMSON)
    add_textbox(slide, 1.24, 3.66, 4.82, 0.44, "澳门旧城 · 全粤语微恐解谜", size_pt=18.0, color=INK_CRIMSON, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)

    # Team & date directly on the dark rainy stone arch below the flat tile plaque
    add_textbox(slide, 0.90, 5.26, 5.50, 0.54, "菜 農 子 弟", size_pt=26.5, color=INK_WALL, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, letter_spacing_pt=2.2)
    add_textbox(slide, 0.90, 5.88, 5.50, 0.36, "2026.12.07  ·  南京大学", size_pt=14.2, color=INK_WALL_SUB, ea_font=FONT_SANS, latin_font=FONT_NUM, align=PP_ALIGN.CENTER)

    # Right: Huge dark-stone framed rainy-night Ruins of St. Paul's
    p_hero = make_framed_media(ROOT / "assets" / "ui" / "menu_macau_026.png", 5.80, 5.12, "p1_stpaul", crop_box=(0.30, 0.0, 1.0, 1.0))
    slide.shapes.add_picture(str(p_hero), Inches(6.68), Inches(1.18), Inches(5.80), Inches(5.12))

    set_notes(
        slide,
        """【P1｜封面破冰】主讲：李丞渊 ｜ 12 秒（累计 0:12）
▶ 开场口播：
  【粤语】「各位老师大家好——请紧握扶手。」
  我们是「菜农子弟」——五个来自澳门同一所高中「菜农子弟学校」的老同学。
  接下来 1 分钟，先带各位看一看、听一听光鲜赌城背后真实的澳门旧城。
  [按翻页 → 进 P2 自动播放 60 秒宣传片]""",
    )


def build_p2(prs: Presentation, poster_path: Path, embed_media: bool, media_jobs: list[dict]) -> None:
    """P2: Left 3/4 Auto-Playing 59.5s MP4 Trailer + Right 1/4 Real Macau CTT Vintage Postcard Sightlines."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.shapes.add_picture(str(PROP_DIR / "bg_c3_cover.png"), Inches(0), Inches(0), SLIDE_W, SLIDE_H)

    add_rect(slide, 0.86, 0.80, 0.08, 0.40, fill=INK_LAMP)
    add_textbox(slide, 1.06, 0.72, 6.00, 0.50, "实机宣传片", size_pt=28.0, color=INK_WALL, bold=True, ea_font=FONT_SERIF)

    # Left 3/4 screen video frame (exact 16:9 -> 8.36" x 4.70" inside dark stone bezel!)
    vx, vy, vw, vh = 0.88, 1.48, 8.36, 4.7025
    add_rect(slide, vx - 0.06, vy - 0.06, vw + 0.12, vh + 0.12, fill=RGBColor(0x0E, 0x1A, 0x26), border=RGBColor(0x88, 0x9C, 0xAE), border_pt=1.2)

    mp4_path = MEDIA_DIR / "《澳诡实录》50秒终期答辩预告片_电影终版.mp4"
    if embed_media and mp4_path.exists():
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

    # Right 1/4: Real Macau CTT Vintage Postcard (3.08" x 4.86" -> 0.63:1, clean 9-slice!)
    sx, sy, sw, sh = 9.42, 1.40, 3.08, 4.86
    pc_p2 = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", sw, sh, "p2_postcard", 0.14, 0.24, 0.22, 0.14)
    slide.shapes.add_picture(str(pc_p2), Inches(sx), Inches(sy), Inches(sw), Inches(sh))

    add_textbox(slide, sx + 0.30, sy + 0.36, sw - 0.60, 0.42, "视频看点", size_pt=20.0, color=INK_COBALT, bold=True, ea_font=FONT_SERIF)
    add_rect(slide, sx + 0.32, sy + 0.82, 1.10, 0.024, fill=INK_CRIMSON)

    points = [
        ("01", "真澳门日常", "四语投币 · 大三巴"),
        ("02", "骤然失控", "阿豪遇袭 · 防空洞"),
        ("03", "核心玩法", "杆秤 · 调压 · 33 路"),
        ("04", "亲情悬念", "破门 · 「阿豪呢？」"),
    ]
    py = sy + 1.04
    for idx, (num, ptitle, psub) in enumerate(points):
        add_textbox(slide, sx + 0.28, py, 0.44, 0.34, num, size_pt=16.0, color=INK_CRIMSON if idx == 1 else INK_COBALT, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
        add_textbox(slide, sx + 0.72, py - 0.02, sw - 0.96, 0.34, ptitle, size_pt=16.5, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, sx + 0.72, py + 0.34, sw - 0.96, 0.30, psub, size_pt=12.0, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF)
        if idx < 3:
            add_rect(slide, sx + 0.32, py + 0.76, sw - 0.64, 0.012, fill=RGBColor(0x9E, 0x92, 0x7E))
        py += 0.90

    add_textbox(slide, 11.75, 6.66, 0.78, 0.24, "02 / 16", size_pt=10.0, color=INK_MUTED, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM, align=PP_ALIGN.RIGHT)

    set_notes(
        slide,
        """【P2｜60 秒实机宣传片（实测 59.5 秒）】静音放片 ｜ 60 秒（累计 1:12）
▶ 舞台提示：
  • 左侧 3/4 屏自动起播原声视频，右侧 1/4 澳门怀旧明信片栏帮评委实时对照 4 个核心看点；
  • 全程闭麦不插话，播完静停 0.5 秒再 [按翻页] 进 P3。""",
    )


def build_p3(prs: Presentation) -> None:
    """P3: Core Loop (探索 → 追逐 → 解谜) on 3 Real Macau CTT Vintage Postcards + 3 Real Looping GIFs + Bottom Flat Ceramic Bar."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 3, active_stage=0, title="核心玩法循环")

    items = [
        ("01", "探索", "手电探路 · 搜集线索", CACHE_DIR / "p3_gif_explore.gif", INK_COBALT),
        ("02", "追逐", "地形周旋 · 智取脱险", CACHE_DIR / "p3_gif_chase.gif", INK_CRIMSON),
        ("03", "解谜", "实物机关 · 推动主线", CACHE_DIR / "p3_gif_puzzle.gif", INK_COBALT),
    ]

    cw, ch, gap = 3.58, 4.18, 0.44
    cx, cy = 0.86, 1.32
    pc_loop = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", cw, ch, "p3_postcard", 0.14, 0.24, 0.22, 0.14)

    for idx, (num, title, sub, gif_path, accent) in enumerate(items):
        slide.shapes.add_picture(str(pc_loop), Inches(cx), Inches(cy), Inches(cw), Inches(ch))
        # Crisp exact 16:9 looping GIF inset cleanly inside the postcard border
        gx, gy, gw, gh = cx + 0.30, cy + 0.42, cw - 0.60, (cw - 0.60) * 9 / 16  # 2.98" x 1.676"
        add_rect(slide, gx - 0.04, gy - 0.04, gw + 0.08, gh + 0.08, fill=RGBColor(0x12, 0x1E, 0x2A), border=INK_COBALT, border_pt=1.0)
        slide.shapes.add_picture(str(gif_path), Inches(gx), Inches(gy), Inches(gw), Inches(gh))

        add_textbox(slide, cx + 0.32, cy + 2.26, 0.66, 0.42, num, size_pt=22.0, color=accent, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
        add_textbox(slide, cx + 0.32, cy + 2.70, cw - 0.64, 0.54, title, size_pt=28.0, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, cx + 0.32, cy + 3.34, cw - 0.64, 0.48, sub, size_pt=15.5, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF)

        if idx < 2:
            add_textbox(slide, cx + cw + 0.02, cy + 1.72, gap - 0.04, 0.58, "→", size_pt=30.0, color=INK_LAMP, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        cx += cw + gap

    # Bottom flat flush 《俾利喇街》 ceramic tile strip
    bar_flat = nine_slice_rgba(PROP_DIR / "prop_plaque_flat_rgba.png", 11.62, 0.92, "flat_bar_1162x92", 0.14, 0.14, 0.24, 0.24)
    slide.shapes.add_picture(str(bar_flat), Inches(0.86), Inches(5.68), Inches(11.62), Inches(0.92))
    add_textbox(
        slide,
        1.26,
        5.82,
        10.82,
        0.64,
        "参考《港诡实录》经典微恐节奏   ·   探索寻证 → 惊险追逐 → 实物破局",
        size_pt=17.5,
        color=INK_COBALT,
        bold=True,
        ea_font=FONT_SERIF,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    set_notes(
        slide,
        """【P3｜核心玩法循环】主讲：李丞渊 ｜ 18 秒（累计 1:30）
▶ 大字提词：
  • 参考《港诡实录》经典的「探索 → 追逐 → 解谜」三段循环
  • 顺着三个实机 GIF 讲：手电探路寻证 → 地形周旋甩开追击 → 亲手操作实物机关推进主线
  [按翻页 → 进 P4 展示完整 16 枚澳门图鉴]""",
    )


def build_p4(prs: Presentation) -> None:
    """P4: Complete 16 Macau Almanac Gallery inside a Real Macau Blueprint/Stone Exhibition Frame + Right Vintage Postcard NPC Card."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 4, active_stage=0, title="16 枚澳门打卡图鉴与街头互动")

    # Left 4x4 Gallery seated cleanly on a weathered Prussian blueprint exhibition board (8.14" x 5.26")
    bx, by, bw, bh = 0.84, 1.28, 8.18, 5.30
    bp_tray = nine_slice_rgba(PROP_DIR / "prop_blueprint_rgba.png", bw, bh, "p4_almanac_tray", 0.12, 0.12, 0.12, 0.12)
    slide.shapes.add_picture(str(bp_tray), Inches(bx), Inches(by), Inches(bw), Inches(bh))

    gx0, gy0 = bx + 0.30, by + 0.28
    cell_w, cell_h = 1.82, 1.12
    hgap, vgap = 0.10, 0.09
    for idx, (label, rel_img) in enumerate(ALMANAC_16):
        row, col = divmod(idx, 4)
        x = gx0 + col * (cell_w + hgap)
        y = gy0 + row * (cell_h + vgap)
        add_rect(slide, x, y, cell_w, cell_h, fill=RGBColor(0x0E, 0x1D, 0x30), border=RGBColor(0x5E, 0x82, 0xA2), border_pt=0.75)
        fit_mode = "contain" if "assets/props/" in rel_img else "cover"
        p_thumb = make_framed_media(ROOT / rel_img, cell_w - 0.10, 0.74, f"p4_alm_{idx:02d}", mode=fit_mode, border_style="archival", dpi=140)
        slide.shapes.add_picture(str(p_thumb), Inches(x + 0.05), Inches(y + 0.05), Inches(cell_w - 0.10), Inches(0.74))
        add_textbox(slide, x + 0.03, y + 0.82, cell_w - 0.06, 0.26, label, size_pt=10.2, color=INK_WALL, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # Right highlight: Real Macau CTT Vintage Postcard (3.32" x 5.30")
    rx, ry, rw, rh = 9.18, 1.28, 3.32, 5.30
    pc_npc = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", rw, rh, "p4_npc_postcard", 0.14, 0.24, 0.22, 0.14)
    slide.shapes.add_picture(str(pc_npc), Inches(rx), Inches(ry), Inches(rw), Inches(rh))

    p_npc = make_framed_media(IMG_ROOT / "01_官方宣传图" / "02_大三巴旧街与粤语实景互动.png", rw - 0.56, 1.88, "p4_npc_pic", anchor=(0.52, 0.45), border_style="archival")
    slide.shapes.add_picture(str(p_npc), Inches(rx + 0.28), Inches(ry + 0.44), Inches(rw - 0.56), Inches(1.88))

    add_textbox(slide, rx + 0.30, ry + 2.48, rw - 0.60, 0.90, "不止微恐\n更是澳门漫游", size_pt=22.0, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, line_spacing=1.22)
    add_rect(slide, rx + 0.32, ry + 3.44, 1.20, 0.025, fill=INK_CRIMSON)
    add_textbox(slide, rx + 0.30, ry + 3.60, rw - 0.60, 1.38, "•  完整收录 16 处澳门风貌\n•  葡挞档 / 凉茶铺 NPC 互动\n•  边玩边沉浸了解真实澳门", size_pt=13.5, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF, line_spacing=1.45)

    set_notes(
        slide,
        """【P4｜16 枚澳门打卡图鉴】主讲：李丞渊 ｜ 18 秒（累计 1:48）
▶ 大字提词：
  • 我们不想只做一款吓完就忘的恐怖游戏，而是想做一扇「了解真实澳门的窗口」
  • 完整设计了这 16 个澳门打卡图鉴（葡式街牌、安德鲁葡挞、廿四味凉茶、大三巴、松山防空洞、黑沙海滩等），并加入街头 NPC 对话互动，让玩家身临其境逛澳门
  [按翻页 → 进 P5 33 路末班车]""",
    )


def build_p5(prs: Presentation) -> None:
    """P5: Bus 33 — Huge Real Looping GIF + 2 Real Pre-2011 Macau Enameled Bus Stop Signs + Bottom Flat Ceramic Lintel."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 5, active_stage=0, title="33 路跨海末班车")

    # Left HUGE real looping GIF (7.16" x 4.03" exact 16:9 inside dark stone bezel!)
    lx, ly, lw, lh = 0.88, 1.24, 7.16, 4.0275
    add_rect(slide, lx - 0.06, ly - 0.06, lw + 0.12, lh + 0.12, fill=RGBColor(0x0E, 0x1A, 0x26), border=RGBColor(0x88, 0x9C, 0xAE), border_pt=1.2)
    gif1 = MEDIA_DIR / "P4_GIF1_33路末班车_枉死坡拉红铃.gif"
    slide.shapes.add_picture(str(gif1), Inches(lx), Inches(ly), Inches(lw), Inches(lh))

    # Right 2 REAL weathered pre-2011 Macau enameled blue-white-yellow metal bus stop plates!
    bus_wide = nine_slice_rgba(PROP_DIR / "prop_bus_rgba.png", 4.30, 1.94, "p5_bus_430x194", 0.24, 0.14, 0.28, 0.16)
    p_hand = make_framed_media(IMG_ROOT / "03_七章核心场景与机关" / "10_第四章_33路异象4_车窗苍白手印.png", 1.16, 1.16, "p5_hand", crop_box=(0.38, 0.08, 0.62, 0.42), dpi=220)
    p_bell = make_framed_media(IMG_ROOT / "03_七章核心场景与机关" / "09_第四章_33路异象3_报站屏枉死坡.png", 1.16, 1.16, "p5_bell", crop_box=(0.72, 0.38, 0.86, 0.60), dpi=220)

    rx = 8.20
    for ry, hdr_txt, img_p, ttl, sub, tcol in (
        (1.22, "33 路 · 车窗异象", p_hand, "车窗苍白手印", "五类随机异象巡检", INK_CRIMSON),
        (3.32, "33 路 · 应急铃铛", p_bell, "老巴士红铜铃", "发现异象拉铃退后门", INK_COBALT),
    ):
        slide.shapes.add_picture(str(bus_wide), Inches(rx), Inches(ry), Inches(4.30), Inches(1.94))
        add_textbox(slide, rx + 0.72, ry + 0.16, 3.24, 0.34, hdr_txt, size_pt=13.5, color=INK_WALL, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, valign=MSO_ANCHOR.MIDDLE)
        slide.shapes.add_picture(str(img_p), Inches(rx + 0.32), Inches(ry + 0.60), Inches(1.16), Inches(1.16))
        add_textbox(slide, rx + 1.60, ry + 0.68, 2.40, 0.42, ttl, size_pt=18.0, color=tcol, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, rx + 1.60, ry + 1.16, 2.40, 0.46, sub, size_pt=13.5, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF)

    # Bottom full-width flat flush 《俾利喇街》 ceramic tile lintel (NO thick 3D stone molding!)
    bar_flat = nine_slice_rgba(PROP_DIR / "prop_plaque_flat_rgba.png", 11.62, 1.00, "p5_flat_bar", 0.14, 0.14, 0.24, 0.24)
    slide.shapes.add_picture(str(bar_flat), Inches(0.88), Inches(5.52), Inches(11.62), Inches(1.00))
    tb = slide.shapes.add_textbox(Inches(1.30), Inches(5.66), Inches(10.78), Inches(0.72))
    tf = tb.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    add_rich_paragraph(
        tf,
        [
            ("异象：", 18.0, INK_COBALT, True, FONT_SERIF, FONT_SERIF),
            ("拉红铃退后门", 19.5, INK_CRIMSON, True, FONT_SERIF, FONT_SERIF),
            ("     ｜     正常：", 18.0, INK_COBALT, True, FONT_SERIF, FONT_SERIF),
            ("直走前门", 19.5, INK_COBALT, True, FONT_SERIF, FONT_SERIF),
            ("     ｜     连续 5 次正确突围", 18.0, INK_COBALT, True, FONT_SERIF, FONT_NUM),
        ],
        align=PP_ALIGN.CENTER,
        first=True,
    )

    set_notes(
        slide,
        """【P5｜33 路跨海末班车】主讲：李丞渊 ｜ 28 秒（累计 2:16）
▶ 大字提词：
  • 玩家最上头的 5 分钟循环：在 33 路跨海末班车里排查五类随机异象（红字报站屏「枉死坡」、降调粤语播报、夜窗拍出苍白手印等）
  • 还原澳门老巴士的真实仪式感：发现不对先拉响红色停车铜铃、再退向后门；完全正常就走前门
  • 连续判断对 5 次冲破迷雾翻车跌入黑沙海滩，自然衔接到下一章
  [按翻页 → 进 P6 实物解谜]""",
    )


def build_p6(prs: Presentation) -> None:
    """P6: Intuitive Physical Puzzles — 2 Real Macau CTT Vintage Cards Framing 2 Real Looping GIFs + Flat Ceramic Bottom Strip."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 6, active_stage=0, title="场景内直观实物解谜")

    cw, ch = 5.66, 4.16
    pc_p6 = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", cw, ch, "p6_postcard_566x416", 0.12, 0.20, 0.20, 0.14)

    cards = [
        (0.86, MEDIA_DIR / "P5_GIF2_第三章_十六两杆秤弹锁屠夫.gif", "十六两旧杆秤", "看现场账单配重 · 放错物理倾斜"),
        (6.82, MEDIA_DIR / "P5_GIF3_第五章_防洪调压台归零退水.gif", "防洪机械调压台", "按水工顺序拧阀 · 表针归零退水"),
    ]
    for cx, gif_p, ctitle, csub in cards:
        slide.shapes.add_picture(str(pc_p6), Inches(cx), Inches(1.26), Inches(cw), Inches(ch))
        gw, gh = 4.58, 2.576  # exact 16:9 with generous bottom caption margin inside postcard frame!
        gx, gy = cx + (cw - gw) / 2, 1.50
        add_rect(slide, gx - 0.04, gy - 0.04, gw + 0.08, gh + 0.08, fill=RGBColor(0x12, 0x1E, 0x2A), border=INK_COBALT, border_pt=1.0)
        slide.shapes.add_picture(str(gif_p), Inches(gx), Inches(gy), Inches(gw), Inches(gh))
        add_textbox(slide, cx + 0.36, 4.18, cw - 0.72, 0.42, ctitle, size_pt=20.0, color=INK_COBALT, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, cx + 0.36, 4.62, cw - 0.72, 0.36, csub, size_pt=14.5, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF)

    # Bottom flat flush 《俾利喇街》 ceramic tile strip
    bar_flat = nine_slice_rgba(PROP_DIR / "prop_plaque_flat_rgba.png", 11.62, 0.94, "p6_flat_bar", 0.14, 0.14, 0.24, 0.24)
    slide.shapes.add_picture(str(bar_flat), Inches(0.86), Inches(5.60), Inches(11.62), Inches(0.94))
    add_textbox(
        slide,
        1.26,
        5.74,
        10.82,
        0.66,
        "解谜直观好上手   ·   所有线索都在场景中自然呈现   ·   亲手操作不卡关",
        size_pt=17.5,
        color=INK_COBALT,
        bold=True,
        ea_font=FONT_SERIF,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    set_notes(
        slide,
        """【P6｜直观上手的实物解谜】主讲：李丞渊 ｜ 24 秒（累计 2:40）
▶ 大字提词：
  • 我们的推理谜题刻意做得直观好上手，不靠枯燥猜密码，所有线索在场景里转一圈就能找到
  • 左边第三章十六两旧杆秤：翻现场账单就能推配重，放错重量秤杆真的会物理倾斜
  • 右边第五章防洪调压台：按「进水→旁通→泄压」顺序拧手轮，亲眼看着 kPa 表针归零退水
  [按翻页 → 进 P7 故事主线]""",
    )


def build_p7(prs: Presentation) -> None:
    """P7: Story Main Arc — Left 1985 Macau Archival Dossier (3-Character Relationship Graph) + Right 3 Flat Ceramic Plaques."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 7, active_stage=1, title="故事主线")

    # Left: Real 1985 Macau Historical Archives Dossier holding the 3-character portrait graph!
    lx, ly, lw, lh = 0.84, 1.26, 5.54, 5.26
    dos_p7 = nine_slice_rgba(PROP_DIR / "prop_dossier_rgba.png", lw, lh, "p7_dossier_554x526", 0.20, 0.24, 0.20, 0.14)
    slide.shapes.add_picture(str(dos_p7), Inches(lx), Inches(ly), Inches(lw), Inches(lh))
    add_textbox(slide, lx + 0.24, ly + 0.16, 1.90, 0.34, "人物关系档案", size_pt=12.5, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    p_dawen = ensure_circular_portrait(ROOT / "docs" / "overhaul_v6" / "art_preview" / "dawen_portrait_v6.png", "dawen", (17, 33, 82))
    p_jiamin = ensure_circular_portrait(ROOT / "assets" / "ui" / "jiamin_expressions_v10.png", "jiamin", (17, 33, 82), crop_box=(0.0, 0.0, 0.333, 0.50))
    p_ahhao = ensure_circular_portrait(ROOT / "docs" / "overhaul_v6" / "art_preview" / "ahhao_portrait_v6.png", "ahhao", (141, 31, 25))

    # Relationship lines behind circles (lifted cleanly above bottom brass eyelet & twine!)
    add_rect(slide, lx + 1.66, ly + 1.34, 2.20, 0.035, fill=INK_COBALT)
    add_rect(slide, lx + 4.14, ly + 2.52, 0.035, 0.96, fill=INK_CRIMSON)
    add_rect(slide, lx + 3.36, ly + 3.445, 0.815, 0.035, fill=INK_CRIMSON)

    av = 1.38
    slide.shapes.add_picture(str(p_dawen), Inches(lx + 0.60), Inches(ly + 0.66), Inches(av), Inches(av))
    slide.shapes.add_picture(str(p_jiamin), Inches(lx + 3.48), Inches(ly + 0.66), Inches(av), Inches(av))
    slide.shapes.add_picture(str(p_ahhao), Inches(lx + 2.04), Inches(ly + 2.74), Inches(av), Inches(av))

    add_textbox(slide, lx + 0.38, ly + 2.08, 1.82, 0.34, "陈大文（主角）", size_pt=14.5, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
    add_textbox(slide, lx + 3.26, ly + 2.08, 1.82, 0.34, "黄嘉敏（女友）", size_pt=14.5, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
    add_textbox(slide, lx + 1.66, ly + 4.16, 2.14, 0.34, "阿豪（嘉敏亲弟）", size_pt=14.5, color=INK_CRIMSON, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)

    # Archival stamped relationship tags
    add_rect(slide, lx + 2.34, ly + 1.16, 0.82, 0.34, fill=INK_COBALT)
    add_textbox(slide, lx + 2.34, ly + 1.18, 0.82, 0.30, "恋人", size_pt=13.0, color=INK_WALL, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_rect(slide, lx + 3.68, ly + 2.80, 0.96, 0.34, fill=INK_CRIMSON)
    add_textbox(slide, lx + 3.68, ly + 2.82, 0.96, 0.30, "亲姐弟", size_pt=13.0, color=INK_WALL, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # Right: 3 Stacked Flat Flush 《俾利喇街》 Ceramic Tile Story Plaques!
    beats = [
        ("01", "晴日周末游", "三人相约来澳门逛大三巴、吃葡挞，\n在温暖日常里埋下亲情羁绊", INK_COBALT),
        ("02", "入夜骤变", "旧楼停电突发异变，阿豪挡门护主遇害，\n女友嘉敏自此下落不明", INK_CRIMSON),
        ("03", "寻踪破门重逢", "大文沿旧城暗巷与嘉敏留痕追寻真相，\n最终双视角呼应破门重逢", INK_COBALT),
    ]
    bw, bh, bgap = 5.88, 1.62, 0.16
    p7_tile = nine_slice_rgba(PROP_DIR / "prop_plaque_flat_rgba.png", bw, bh, "p7_flat_588x162", 0.14, 0.14, 0.24, 0.24)
    by = 1.34
    for num, btitle, bdesc, col in beats:
        slide.shapes.add_picture(str(p7_tile), Inches(6.60), Inches(by), Inches(bw), Inches(bh))
        add_textbox(slide, 6.96, by + 0.28, 0.62, 0.50, num, size_pt=25.0, color=col, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
        add_textbox(slide, 7.64, by + 0.26, 4.46, 0.42, btitle, size_pt=20.0, color=col, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, 7.64, by + 0.72, 4.46, 0.66, bdesc, size_pt=14.0, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF, line_spacing=1.32)
        by += bh + bgap

    set_notes(
        slide,
        """【P7｜故事主线】主讲：李丞渊 ｜ 24 秒（累计 3:04）
▶ 大字提词（对着左图右字 3 步讲透，零碎道具全不用背）：
  • 主线围绕三个人展开：主角陈大文、女友黄嘉敏，以及嘉敏的亲弟弟阿豪
  • 原本只是一场开心的澳门周末游，入夜却突发变故——弟弟阿豪为护住大文挡门牺牲、嘉敏下落不明
  • 整个游戏就是大文沿着澳门旧城暗巷一路追寻留痕、揭开旧案并破门救回亲人的故事，用亲情分量撑起恐怖体验
  [按翻页 → 进 P8 三大结局]""",
    )


def build_p8(prs: Presentation) -> None:
    """P8: Standalone 3 Endings Triptych — 3 Real Hand-Torn Macau Wing Lok Theatre Vintage Tickets Framing Pure Ending Art."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 8, active_stage=1, title="三大结局分支")

    endings = [
        ("終\n章\n·\n壹", "结局一 · 迷失闭环", "误信假门幻影\n困于无尽轮回", ROOT / "assets" / "ui" / "ending_missing_v10.png", INK_CRIMSON),
        ("終\n章\n·\n貳", "结局二 · 残缺生还", "成功救出亲人\n旧案仍被封存", ROOT / "assets" / "ui" / "ending_escape_v10.png", INK_COBALT),
        ("終\n章\n·\n參", "结局三 · 破晓真章", "集齐核心档案\n真相大白迎破晓", ROOT / "assets" / "ui" / "ending_truth_v10.png", INK_COBALT),
    ]

    p_tkt = PROP_DIR / "prop_ticket_rgba.png"
    cw, ch, gap = 3.74, 5.14, 0.22
    cx, cy = 0.84, 1.34

    for idx, (stub_v, etitle, edesc, img_p, accent) in enumerate(endings):
        # Exact natural 0.73:1 Wing Lok Theatre ticket ratio — ZERO distortion!
        slide.shapes.add_picture(str(p_tkt), Inches(cx), Inches(cy), Inches(cw), Inches(ch))
        # Left hand-torn stub vertical characters
        add_textbox(slide, cx + 0.12, cy + 1.24, 0.44, 2.80, stub_v, size_pt=13.5, color=INK_TICKET, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.28)
        # Upper header inside printed crimson key-fret border
        add_textbox(slide, cx + 0.84, cy + 0.56, 2.54, 0.54, etitle, size_pt=17.5, color=accent, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        # Pure borderless ending art framed cleanly inside the ticket body
        iw, ih = 2.48, 2.18
        p_end = make_framed_media(img_p, iw, ih, f"p8_end_{idx}", border_style="archival")
        slide.shapes.add_picture(str(p_end), Inches(cx + 0.88), Inches(cy + 1.38), Inches(iw), Inches(ih))
        # Crisp concise ending caption below art
        add_textbox(slide, cx + 0.84, cy + 3.72, 2.54, 0.84, edesc, size_pt=14.8, color=INK_SEPIA_SUB, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.35)
        cx += cw + gap

    set_notes(
        slide,
        """【P8｜三大结局分支】主讲：李丞渊 ｜ 15 秒（累计 3:19）
▶ 大字提词：
  • 根据玩家终章的关键抉择与线索收集完整度，游戏收束为三大结局：
  • 误信假门幻影进入「迷失闭环」；成功救出亲人进入「残缺生还」；集齐核心证据则触发「破晓真章」，让旧案大白、给整个故事一个温暖正向的落点
  [按翻页 → 进 P9 程序与 AI 技术 ①]""",
    )


def build_p9(prs: Presentation) -> None:
    """P9: Tech Part 1 — Real Macau Public Works Cyanotype Architectural Blueprint Cards (AI 32px Coordinate Spec)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 9, active_stage=2, title="AI 地图接口规约与切格管线", accent_bar=INK_LAMP)

    # Left: Real Macau Public Works Cyanotype Blueprint Sheet framing room304 20x12 coordinate overlay!
    lx, ly, lw, lh = 0.84, 1.28, 6.14, 5.22
    bp_left = nine_slice_rgba(PROP_DIR / "prop_blueprint_rgba.png", lw, lh, "p9_bp_left", 0.12, 0.12, 0.12, 0.12)
    slide.shapes.add_picture(str(bp_left), Inches(lx), Inches(ly), Inches(lw), Inches(lh))

    p_bp_img = make_framed_media(ensure_grid_blueprint_304(), 5.44, 3.06, "p9_room304_grid", border_style="dark_stone")
    slide.shapes.add_picture(str(p_bp_img), Inches(lx + 0.35), Inches(ly + 0.42), Inches(5.44), Inches(3.06))

    tb_leg = slide.shapes.add_textbox(Inches(lx + 0.42), Inches(ly + 3.68), Inches(lw - 0.84), Inches(1.14))
    tf = tb_leg.text_frame
    tf.word_wrap = True
    add_rich_paragraph(
        tf,
        [
            ("■ ", 14.0, RGBColor(0x78, 0xD2, 0xFF), True, FONT_SANS, None),
            ("32px 网格标尺（20×12 格）   ", 14.0, INK_WALL, True, FONT_SANS, FONT_NUM),
            ("■ ", 14.0, RGBColor(0xF5, 0xC8, 0x4C), True, FONT_SANS, None),
            ("可行走区红线\n", 14.0, INK_WALL, True, FONT_SANS, FONT_NUM),
            ("■ ", 14.0, RGBColor(0xE8, 0x62, 0x52), True, FONT_SANS, None),
            ("家具物理遮挡框（独立装配）   ", 14.0, INK_WALL, True, FONT_SANS, FONT_NUM),
            ("■ ", 14.0, RGBColor(0x64, 0xEB, 0xAA), True, FONT_SANS, None),
            ("门洞传送坐标", 14.0, INK_WALL, True, FONT_SANS, FONT_NUM),
        ],
        line_spacing=1.55,
        first=True,
    )

    # Right: 3 Stacked Macau Public Works Blueprint Specification Slips
    stages = [
        ("01", "接口规约约束 AI 出图", "写死 640×360 画布、32px 墙体坐标与无光中性底片，严禁整图漂移"),
        ("02", "运行时整图切格入库", "脚本自动切成 20×12 瓦片装入 TileMapLayer，兼得手绘氛围与网格精度"),
        ("03", "美术 · 碰撞 · 遮挡解耦", "StaticBody2D 与 LightOccluder2D 按坐标独立挂载，改门挪床永不错位"),
    ]
    rw, rh, rgap = 5.34, 1.54, 0.30
    bp_step = nine_slice_rgba(PROP_DIR / "prop_blueprint_rgba.png", rw, rh, "p9_bp_step", 0.12, 0.12, 0.16, 0.16)
    ry = 1.28
    for idx, (num, stitle, sdesc) in enumerate(stages):
        slide.shapes.add_picture(str(bp_step), Inches(7.16), Inches(ry), Inches(rw), Inches(rh))
        add_textbox(slide, 7.46, ry + 0.24, 0.56, 0.44, num, size_pt=22.0, color=INK_LAMP, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
        add_textbox(slide, 8.06, ry + 0.24, 4.14, 0.38, stitle, size_pt=18.5, color=INK_WALL, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, 8.06, ry + 0.68, 4.14, 0.64, sdesc, size_pt=13.5, color=INK_BP_SUB, ea_font=FONT_SANS, latin_font=FONT_NUM, line_spacing=1.32)
        if idx < 2:
            add_textbox(slide, 9.52, ry + rh + 0.01, 0.60, 0.28, "↓", size_pt=18.0, color=INK_LAMP, bold=True, align=PP_ALIGN.CENTER)
        ry += rh + rgap

    set_notes(
        slide,
        """【P9｜程序技术 ①：AI 地图接口规约与切格】主讲：李丞渊 ｜ 23 秒（累计 3:42）
▶ 大字提词：
  • 讲完玩法与叙事，我们来看看底层技术怎么撑住这么多精细 2D 场景：核心靠工程侧的两套硬底盘
  • 先看地图规约：出图前写死 640×360 画布、32 像素网格、墙体可行走区和门洞坐标，并要求 AI 只出无光中性底片；进引擎后再切成 20×12 瓦片装入 TileMapLayer，把美术底图、物理碰撞和光影遮挡完全解耦
  [按翻页 → 进 P10 实时灯光滤镜与手电遮挡算法]""",
    )


def build_p10(prs: Presentation) -> None:
    """P10: Tech Part 2 — 2 Real Macau Public Works Cyanotype Blueprints (Zero-Shader 3-State Filter & Real-Time Flashlight Algorithm)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 10, active_stage=2, title="实时灯光滤镜与手电遮挡算法", accent_bar=INK_LAMP)

    cw, ch, cy = 5.68, 5.22, 1.28
    bp_half = nine_slice_rgba(PROP_DIR / "prop_blueprint_rgba.png", cw, ch, "p10_bp_half", 0.12, 0.12, 0.12, 0.12)

    # Left Blueprint: CanvasModulate Zero-Shader 3-State Filter
    lx = 0.84
    slide.shapes.add_picture(str(bp_half), Inches(lx), Inches(cy), Inches(cw), Inches(ch))
    add_textbox(slide, lx + 0.36, cy + 0.30, cw - 0.72, 0.42, "零 Shader 全屏滤镜三态", size_pt=20.5, color=INK_WALL, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, align=PP_ALIGN.CENTER)

    p_raw = make_framed_media(ROOT / "assets" / "tilesets" / "room304_011.png", 3.36, 1.89, "p10_raw", border_style="dark_stone")
    slide.shapes.add_picture(str(p_raw), Inches(lx + (cw - 3.36) / 2), Inches(cy + 0.84), Inches(3.36), Inches(1.89))
    add_textbox(slide, lx + 0.36, cy + 2.80, cw - 0.72, 0.34, "↓   叠加 CanvasModulate 实时色温滤镜   ↓", size_pt=13.2, color=INK_LAMP, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, align=PP_ALIGN.CENTER)

    p_norm, p_dark, p_red = ensure_three_lighting_states()
    sw, sh_im = 1.54, 0.87
    sx = lx + 0.40
    for s_lbl, s_path in (("正常暖光", p_norm), ("停电冷暗", p_dark), ("危险红警", p_red)):
        slide.shapes.add_picture(str(make_framed_media(s_path, sw, sh_im, f"p10_{s_lbl}", border_style="archival")), Inches(sx), Inches(cy + 3.22), Inches(sw), Inches(sh_im))
        add_textbox(slide, sx, cy + 4.14, sw, 0.28, s_lbl, size_pt=12.8, color=INK_WALL, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)
        sx += sw + 0.13
    add_textbox(slide, lx + 0.36, cy + 4.54, cw - 0.72, 0.34, "1 张无光底片动态跑 3 态 · 省 2/3 美术作图量", size_pt=13.5, color=INK_BP_SUB, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, align=PP_ALIGN.CENTER)

    # Right Blueprint: Real-time Flashlight Coverage & Occlusion Algorithm
    rx = 6.82
    slide.shapes.add_picture(str(bp_half), Inches(rx), Inches(cy), Inches(cw), Inches(ch))
    add_textbox(slide, rx + 0.36, cy + 0.30, cw - 0.72, 0.42, "手电实时覆盖与遮挡算法", size_pt=20.5, color=INK_WALL, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)

    p_shd = make_framed_media(IMG_ROOT / "03_七章核心场景与机关" / "01_序章_福荣旧酒店304室与铁床光影.png", cw - 0.78, 1.98, "p10_shadow", border_style="dark_stone")
    slide.shapes.add_picture(str(p_shd), Inches(rx + 0.39), Inches(cy + 0.84), Inches(cw - 0.78), Inches(1.98))

    steps = [
        ("① 挂点锚定：", "Alpha 扫帧自动定位每帧手电筒口坐标"),
        ("② 扇形覆盖：", "鼠标向量驱动 PointLight2D 360° 旋转"),
        ("③ 动态裁影：", "LightOccluder2D 实时裁切墙角铁床阴影"),
    ]
    tb_alg = slide.shapes.add_textbox(Inches(rx + 0.36), Inches(cy + 3.04), Inches(cw - 0.72), Inches(1.86))
    tf_a = tb_alg.text_frame
    tf_a.word_wrap = True
    for idx, (k, v) in enumerate(steps):
        add_rich_paragraph(
            tf_a,
            [
                (k, 13.6, INK_LAMP, True, FONT_SANS, FONT_NUM),
                (v, 13.4, INK_WALL, False, FONT_SANS, FONT_NUM),
            ],
            line_spacing=1.38,
            space_after_pt=12,
            first=(idx == 0),
        )

    set_notes(
        slide,
        """【P10｜程序技术 ②：实时灯光滤镜与手电遮挡算法】主讲：李丞渊 ｜ 24 秒（累计 4:06）
▶ 大字提词：
  • 正因为底图完全无光，我们在引擎侧实现了两套极轻量的实时光影方案：
  • 左边「零 Shader 灯光滤镜」：1 张素颜底片叠 Godot CanvasModulate 滤镜动态切正常、停电、危险红警三态，省三分之二作图量
  • 右边「手电实时覆盖与遮挡」：Alpha 扫帧算筒口挂点、鼠标定向 PointLight2D 扇形光锥、LightOccluder2D 实时裁墙角和铁床阴影
  [按翻页 → 进 P11 美术设计]""",
    )


def build_p11(prs: Presentation) -> None:
    """P11: Standalone Art Design — 3 Real Macau Postcards (1:1 Real-to-Pixel) + 1985 Dossier CTM Red Payphone (NO glass HUD!)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 11, active_stage=3, title="美术设计 · 实景 1:1 还原", accent_bar=INK_LAMP)

    pairs = [
        ("大三巴牌坊", ROOT / "docs" / "user_references" / "macau_landmarks" / "stpaul_night_cc.jpg", ROOT / "assets" / "ui" / "menu_macau_026.png", (0.45, 0.0, 1.0, 0.90), "p11_stpaul"),
        ("松山防空洞", ROOT / "docs" / "user_references" / "2026-11-09_bunker" / "user_field_photo_group_at_entrance.jpg", ROOT / "assets" / "tilesets" / "bunker_entrance_2d_019.png", None, "p11_bunker"),
        ("路环黑沙海滩", ROOT / "docs" / "user_references" / "macau_landmarks" / "hacsa_night_cc.jpg", ROOT / "assets" / "tilesets" / "hacsa_beach_038.png", None, "p11_hacsa"),
    ]

    cw, ch, gap = 2.66, 5.18, 0.16
    cx, cy = 0.84, 1.32
    pc_art = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", cw, ch, "p11_postcard_266x518", 0.14, 0.24, 0.22, 0.14)

    for place, real_p, pix_p, pix_crop, tag in pairs:
        slide.shapes.add_picture(str(pc_art), Inches(cx), Inches(cy), Inches(cw), Inches(ch))
        add_textbox(slide, cx + 0.20, cy + 0.28, cw - 0.40, 0.36, place, size_pt=16.5, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)

        iw, ih = cw - 0.52, 1.56
        p_r = make_framed_media(real_p, iw, ih, f"{tag}_real", border_style="archival")
        p_g = make_framed_media(pix_p, iw, ih, f"{tag}_pix", crop_box=pix_crop, border_style="archival")
        slide.shapes.add_picture(str(p_r), Inches(cx + 0.26), Inches(cy + 0.72), Inches(iw), Inches(ih))
        add_textbox(slide, cx + 0.20, cy + 2.30, cw - 0.40, 0.26, "实景采风  ↓", size_pt=11.5, color=INK_CRIMSON, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)
        slide.shapes.add_picture(str(p_g), Inches(cx + 0.26), Inches(cy + 2.62), Inches(iw), Inches(ih))
        add_textbox(slide, cx + 0.20, cy + 4.24, cw - 0.40, 0.28, "1:1 像素还原", size_pt=11.5, color=INK_COBALT, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, align=PP_ALIGN.CENTER)
        cx += cw + gap

    # Right highlight: Real 1985 Macau Archival Dossier showcasing the CTM Red Payphone (NO glass HUD!)
    rx, rw = 9.32, 3.18
    dos_ctm = nine_slice_rgba(PROP_DIR / "prop_dossier_rgba.png", rw, ch, "p11_ctm_dossier", 0.22, 0.24, 0.20, 0.14)
    slide.shapes.add_picture(str(dos_ctm), Inches(rx), Inches(cy), Inches(rw), Inches(ch))
    add_textbox(slide, rx + 0.18, cy + 0.15, 1.18, 0.32, "拟真特写", size_pt=11.5, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    p_ctm = make_framed_media(IMG_ROOT / "02_核心UI与系统展示" / "07_CTM投币公用电话拨号盘.png", rw - 0.60, 2.26, "p11_ctm", crop_box=(0.24, 0.08, 0.76, 0.80), border_style="archival")
    slide.shapes.add_picture(str(p_ctm), Inches(rx + 0.30), Inches(cy + 0.74), Inches(rw - 0.60), Inches(2.26))
    add_textbox(slide, rx + 0.30, cy + 3.12, rw - 0.60, 0.42, "CTM 投币电话盘", size_pt=18.5, color=INK_CRIMSON, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, align=PP_ALIGN.CENTER)
    add_textbox(slide, rx + 0.30, cy + 3.60, rw - 0.60, 1.06, "大地图复古像素\n交互切入高精拟真\n拉满老澳门质感", size_pt=13.5, color=INK_SEPIA_SUB, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.36)

    set_notes(
        slide,
        """【P11｜美术设计】主讲：李丞渊 ｜ 24 秒（累计 4:30）
▶ 大字提词：
  • 技术底盘铺好后，来看视听呈现。先看美术：从大三巴牌坊、我们亲手夜探的松山防空洞铁门，到路环黑沙海滩，都是对照实景做的 1:1 像素还原
  • 交互上刻意做了质感反差：大地图走经典微恐像素，一点开右侧澳门 CTM 投币电话盘就切进高精拟真画面，把老澳门生活肌理做透
  [按翻页 → 进 P12 声音设计（准备点击底部试听按键！）]""",
    )


def build_p12(prs: Presentation, media_jobs: list[dict]) -> None:
    """P12: Standalone Audio Design — 3 Real Macau Props (Bus Plate + 1985 Dossier + Wing Lok Ticket) + 4 Real Clickable WAV Players!"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 12, active_stage=3, title="声音设计 · 现场试听", accent_bar=INK_LAMP)

    wav_bus = CACHE_DIR / "audio_bus_4lang.wav"
    wav_bef = CACHE_DIR / "audio_cantonese_before.wav"
    wav_aft = CACHE_DIR / "audio_cantonese_after.wav"
    wav_op = CACHE_DIR / "audio_opera_12s.wav"

    cw, ch, cy = 3.74, 5.14, 1.36

    # 1. Left: Real Pre-2011 Macau Enameled Bus Stop Sign (Real 4-lang bus broadcast + real clickable WAV!)
    bus_tall = nine_slice_rgba(PROP_DIR / "prop_bus_rgba.png", cw, ch, "p12_bus_tall", 0.25, 0.14, 0.28, 0.16)
    slide.shapes.add_picture(str(bus_tall), Inches(0.84), Inches(cy), Inches(cw), Inches(ch))
    add_textbox(slide, 1.62, cy + 0.24, 2.60, 0.40, "33 路 · 实景报站", size_pt=15.0, color=INK_WALL, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(slide, 1.12, cy + 1.12, 3.18, 0.46, "真实四语报站原声", size_pt=19.5, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
    add_textbox(slide, 1.12, cy + 1.64, 3.18, 0.64, "粤语 · 葡语 · 普通话 · 英语\n还原真实澳门巴士听觉记忆", size_pt=13.0, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.30)
    w_bus = ensure_waveform_png(wav_bus, "bus4", (18, 42, 86), (206, 200, 186, 110), 2.94, 1.00)
    slide.shapes.add_picture(str(w_bus), Inches(1.24), Inches(cy + 2.50), Inches(2.94), Inches(1.00))
    btn_bus = ensure_audio_btn_png("bus", "点击试听报站", (17, 33, 82), 2.14, 0.52)
    media_jobs.append({
        "slide_idx": 12,
        "kind": "audio",
        "path": str(wav_bus.resolve()),
        "icon": str(btn_bus.resolve()),
        "x_pt": 1.64 * 72.0,
        "y_pt": (cy + 3.86) * 72.0,
        "w_pt": 2.14 * 72.0,
        "h_pt": 0.52 * 72.0,
    })

    # 2. Middle: Real 1985 Macau Historical Archives Dossier (Before vs After Cantonese AB comparison — 2 real clickable WAVs!)
    slide.shapes.add_picture(str(PROP_DIR / "prop_dossier_rgba.png"), Inches(4.80), Inches(cy), Inches(cw), Inches(ch))
    add_textbox(slide, 5.04, cy + 0.16, 1.34, 0.34, "配音调校档案", size_pt=12.0, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(slide, 5.10, cy + 1.12, 3.14, 0.46, "五人逐句调校粤语", size_pt=19.5, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
    add_textbox(slide, 5.10, cy + 1.64, 3.14, 0.62, "从早期串音到地道口音\n大模型配音 + 音色转换", size_pt=13.0, color=INK_SEPIA_SUB, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.30)
    w_bef = ensure_waveform_png(wav_bef, "cb", (141, 31, 25), (186, 168, 138, 110), 2.90, 0.64)
    w_aft = ensure_waveform_png(wav_aft, "ca", (17, 33, 82), (186, 168, 138, 110), 2.90, 0.64)
    slide.shapes.add_picture(str(w_bef), Inches(5.22), Inches(cy + 2.36), Inches(2.90), Inches(0.64))
    slide.shapes.add_picture(str(w_aft), Inches(5.22), Inches(cy + 3.12), Inches(2.90), Inches(0.64))
    btn_bef = ensure_audio_btn_png("bef", "早期串音", (141, 31, 25), 1.40, 0.50)
    btn_aft = ensure_audio_btn_png("aft", "调校终版", (17, 33, 82), 1.40, 0.50)
    media_jobs.append({
        "slide_idx": 12,
        "kind": "audio",
        "path": str(wav_bef.resolve()),
        "icon": str(btn_bef.resolve()),
        "x_pt": 5.18 * 72.0,
        "y_pt": (cy + 3.90) * 72.0,
        "w_pt": 1.40 * 72.0,
        "h_pt": 0.50 * 72.0,
    })
    media_jobs.append({
        "slide_idx": 12,
        "kind": "audio",
        "path": str(wav_aft.resolve()),
        "icon": str(btn_aft.resolve()),
        "x_pt": 6.76 * 72.0,
        "y_pt": (cy + 3.90) * 72.0,
        "w_pt": 1.40 * 72.0,
        "h_pt": 0.50 * 72.0,
    })

    # 3. Right: Real Wing Lok Theatre Hand-Torn Perforated Opera Ticket (Butterfly Dream + real clickable WAV!)
    slide.shapes.add_picture(str(PROP_DIR / "prop_ticket_rgba.png"), Inches(8.76), Inches(cy), Inches(cw), Inches(ch))
    add_textbox(slide, 8.88, cy + 1.08, 0.44, 3.10, "永\n樂\n戲\n院\n·\n夜\n場", size_pt=12.8, color=INK_TICKET, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.22)
    add_textbox(slide, 9.64, cy + 0.60, 2.48, 0.56, "《蝴蝶梦》老粤剧", size_pt=18.5, color=INK_TICKET, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(slide, 9.64, cy + 1.54, 2.48, 0.72, "经典粤剧融入雨夜\n阴湿怀旧一秒入戏", size_pt=13.2, color=INK_SEPIA_SUB, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.34)
    w_op = ensure_waveform_png(wav_op, "opera", (112, 28, 24), (202, 184, 160, 110), 2.38, 1.02)
    slide.shapes.add_picture(str(w_op), Inches(9.70), Inches(cy + 2.50), Inches(2.38), Inches(1.02))
    btn_op = ensure_audio_btn_png("opera", "点击试听戏韵", (76, 23, 21), 2.08, 0.52)
    media_jobs.append({
        "slide_idx": 12,
        "kind": "audio",
        "path": str(wav_op.resolve()),
        "icon": str(btn_op.resolve()),
        "x_pt": 9.85 * 72.0,
        "y_pt": (cy + 3.86) * 72.0,
        "w_pt": 2.08 * 72.0,
        "h_pt": 0.52 * 72.0,
    })

    set_notes(
        slide,
        """【P12｜声音设计 · 现场可点击播放】主讲：李丞渊 ｜ 32 秒（累计 5:02）
▶ 现场交互操作（左巴士牌 / 中旧卷宗 / 右老戏票底部 4 个按钮均为真实内嵌音频，点击即响！）：
  1) 点左卡「点击试听报站」：听真实的澳门巴士四语扶手播报；
  2) 点中卡「早期串音」→ 再点「调校终版」：对比同句台词早期串音 vs 五位澳门同学反复调教后的纯正粤语；
  3) 视剩余时间点右卡「点击试听戏韵」播 3 秒老唱片粤剧《蝴蝶梦》。
  [按翻页 → 进 P13 开发历程与关键决策]""",
    )


def build_p13(prs: Presentation) -> None:
    """P13: Project Journey — 4 Real 1985 Macau Historical Archives Weathered Kraft Dossiers."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 13, active_stage=4, title="开发历程 · 从推倒重来到本土成型", accent_bar=INK_LAMP)

    steps = [
        ("01 转向", "3D 弃坑转 2D", "原 3D 海岛方案\n工期不可控\n\n参考《港诡实录》\n确立澳门本土 2D\n《澳诡实录》"),
        ("02 共创", "搜罗资料 + AI", "五位澳门同窗\n结合亲身经历\n搜集本土档案\n\nAI 辅助起草剧本\n人工把关画风细节"),
        ("03 破圈", "16 处打卡图鉴", "不只做单纯恐怖\n更想讲好澳门故事\n\n新增 16 处地标打卡\n与街坊 NPC 互动\n让玩家身临其境"),
        ("04 声效", "AI 粤语配音链", "全人声录制来不及\n\n改用大模型配粤语\n叠加音色转换模型\n五人逐句调校出\n地道街坊口音"),
    ]
    x_starts = [0.84, 3.78, 6.72, 9.66]
    dw, dh = 2.84, 4.86
    dos_tall = nine_slice_rgba(PROP_DIR / "prop_dossier_rgba.png", dw, dh, "p13_dossier_284x486", 0.22, 0.24, 0.22, 0.16)
    for idx, (tab_lbl, title_txt, body_txt) in enumerate(steps):
        sx, sy = x_starts[idx], 1.40
        slide.shapes.add_picture(str(dos_tall), Inches(sx), Inches(sy), Inches(dw), Inches(dh))
        add_textbox(slide, sx + 0.16, sy + 0.14, 1.02, 0.30, tab_lbl, size_pt=11.5, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(slide, sx + 0.28, sy + 0.88, dw - 0.56, 0.44, title_txt, size_pt=17.5, color=INK_CRIMSON if idx == 0 else INK_ESPRESSO, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, align=PP_ALIGN.CENTER)
        add_rect(slide, sx + 0.74, sy + 1.40, dw - 1.48, 0.02, fill=INK_CRIMSON if idx in (0, 2) else INK_ESPRESSO)
        add_textbox(slide, sx + 0.30, sy + 1.58, dw - 0.60, 2.58, body_txt, size_pt=13.5, color=INK_SEPIA_SUB, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, align=PP_ALIGN.CENTER, line_spacing=1.32)

    set_notes(
        slide,
        """【P13｜开发历程与关键决策 → ★ 唯一一次交棒！】主讲：李丞渊 ｜ 28 秒（累计 5:30）
▶ 大字提词（清晰一条线讲故事，不扯零碎小细节）：
  • 最开始我们试过做一款 3D 海岛游戏，但短时间开发 Bug 太多，果断止损转 2D；因为五个队员都来自澳门，便参考《港诡实录》立项《澳诡实录》
  • 接着结合亲身经历搜集资料、AI 辅助起草剧情与画风并人工核对；中期觉得澳门元素偏少，果断加入 16 个打卡点和互动 NPC，让玩家真正走进澳门
  • 后期自己配音赶不及，切换成「语音大模型 ＋ 音色转换」才调出全剧纯正粤语
  • ★ 交棒给洪鈿琰：「接下来请我的搭档洪鈿琰，分享我们的团队分工和这款作品对我们的意义！」
  [按翻页 → 进 P14，侧身递麦给洪鈿琰]""",
    )


def build_p14(prs: Presentation) -> None:
    """P14: 5-Member Team Roles — 5 Real Macau CTT Vintage Postcards + Crisp Role Emblems (NO tiny badges, NO school tagline!)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 14, active_stage=5, title="团队分工", accent_bar=INK_LAMP)

    members = [
        ("李丞渊", "code", (17, 33, 82), "全栈程序\n光影架构\nAI 管线"),
        ("洪鈿琰", "camera", (141, 31, 25), "体验打磨\n粤语试音\n文化规划"),
        ("胡允贤", "audio", (26, 78, 96), "粤语听审\n纠偏串音\n声景把关"),
        ("梁怀智", "art", (34, 78, 62), "视觉品控\n细节挑刺\n美术核对"),
        ("黄俊斌", "playtest", (96, 68, 38), "全流程盲测\n节奏反馈\n卡点排查"),
    ]

    cw, ch, gap = 2.20, 4.78, 0.16
    cx, cy = 0.84, 1.46
    pc_team = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", cw, ch, "p14_team_postcard", 0.16, 0.24, 0.22, 0.14)

    for name, icon_kind, rgb, duties in members:
        col = RGBColor(*rgb)
        slide.shapes.add_picture(str(pc_team), Inches(cx), Inches(cy), Inches(cw), Inches(ch))
        p_icon = ensure_role_icon(icon_kind, rgb)
        ic_s = 1.18
        slide.shapes.add_picture(str(p_icon), Inches(cx + (cw - ic_s) / 2), Inches(cy + 0.62), Inches(ic_s), Inches(ic_s))
        add_textbox(slide, cx + 0.18, cy + 2.02, cw - 0.36, 0.46, name, size_pt=22.0, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
        add_rect(slide, cx + 0.62, cy + 2.58, cw - 1.24, 0.025, fill=col)
        add_textbox(slide, cx + 0.18, cy + 2.82, cw - 0.36, 1.48, duties, size_pt=15.5, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.52)
        cx += cw + gap

    set_notes(
        slide,
        """【P14｜团队分工】主讲：洪鈿琰 ｜ 20 秒（累计 5:50）
▶ 大字提词：
  • 微笑接麦：20 天冲刺里我们分工极度务实——李丞渊单人全栈写代码和光影管线，省去多人合代码内耗
  • 我们另外四位老友分别盯紧体验打磨、粤语听审纠偏、画面品控和零攻略全流程盲测，比如拍照加取景框、早期试音和反复核对粤语，全靠五个人一起磨出来
  [按翻页 → 进 P15 独立澳门 IP 与我们的初心]""",
    )


def build_p15(prs: Presentation) -> None:
    """P15: Independent Macau IP (1985 Archival Dossier) + Team Meaning Climax (Macau CTT Vintage Postcard)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 15, active_stage=5, title="独立澳门 IP 与我们的初心", accent_bar=INK_LAMP)

    # Left: Real 1985 Macau Historical Archives Dossier (Commercialization & Independent Macau IP)
    lx, ly, lw, lh = 0.84, 1.28, 5.66, 5.22
    dos_ip = nine_slice_rgba(PROP_DIR / "prop_dossier_rgba.png", lw, lh, "p15_ip_dossier", 0.20, 0.24, 0.20, 0.14)
    slide.shapes.add_picture(str(dos_ip), Inches(lx), Inches(ly), Inches(lw), Inches(lh))
    add_textbox(slide, lx + 0.22, ly + 0.16, 1.94, 0.34, "本土 IP 规划", size_pt=12.5, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(slide, lx + 0.44, ly + 0.72, lw - 0.88, 0.46, "独立澳门 IP 延展", size_pt=22.0, color=INK_COBALT, bold=True, ea_font=FONT_SERIF)

    ip_pts = [
        ("01", "对标本地原创标杆", "参考校友「何小涌」澳门乌龟 IP，\n孵化澳门青年独立文化品牌"),
        ("02", "融入澳门「1+4」文旅", "以 16 处图鉴联动历史城区漫游，\n延展本土文创与实景打卡"),
        ("03", "拓展中葡文化续作", "从华人旧街出发，后续深挖\n澳门独有的中葡交融历史"),
    ]
    iy = ly + 1.32
    for num, it, idesc in ip_pts:
        add_textbox(slide, lx + 0.44, iy, 0.56, 0.40, num, size_pt=20.0, color=INK_CRIMSON, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
        add_textbox(slide, lx + 1.04, iy, lw - 1.48, 0.36, it, size_pt=17.0, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, lx + 1.04, iy + 0.38, lw - 1.48, 0.56, idesc, size_pt=13.2, color=INK_SEPIA_SUB, bold=True, ea_font=FONT_SERIF, line_spacing=1.30)
        iy += 1.02

    # Right: Real Macau CTT Vintage Postcard (Heartfelt Meaning for the 5 Teammates)
    rx, ry, rw, rh = 6.84, 1.28, 5.66, 5.22
    pc_heart = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", rw, rh, "p15_heart_postcard", 0.14, 0.24, 0.20, 0.14)
    slide.shapes.add_picture(str(pc_heart), Inches(rx), Inches(ry), Inches(rw), Inches(rh))

    p_dawn = make_framed_media(ROOT / "assets" / "ui" / "ending_truth_v10.png", rw - 0.84, 1.66, "p15_dawn", crop_box=(0.0, 0.0, 1.0, 0.72), border_style="archival")
    slide.shapes.add_picture(str(p_dawn), Inches(rx + 0.42), Inches(ry + 0.40), Inches(rw - 0.84), Inches(1.66))

    add_textbox(slide, rx + 0.42, ry + 2.20, rw - 0.84, 0.44, "这部作品对我们 5 个人的意义", size_pt=20.5, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM)

    meanings = [
        ("异乡并肩", "离开澳门来内地求学后，五位高中老友从零重来、熬夜冲刺"),
        ("乡音留存", "把记忆里的旧街烟火与粤语，做成大家玩得到的真实澳门"),
        ("青春起点", "既是难忘的青春留念，也是澳门青年打造原创 IP 的第一步"),
    ]
    my = ry + 2.78
    for idx, (mk, mv) in enumerate(meanings):
        tb_m = slide.shapes.add_textbox(Inches(rx + 0.42), Inches(my), Inches(rw - 0.84), Inches(0.62))
        tf_m = tb_m.text_frame
        tf_m.word_wrap = True
        add_rich_paragraph(
            tf_m,
            [
                (f"{mk} ｜ ", 14.5, INK_CRIMSON if idx == 0 else INK_COBALT, True, FONT_SERIF, FONT_NUM),
                (mv, 13.8, INK_NAVY_SUB, True, FONT_SERIF, FONT_NUM),
            ],
            line_spacing=1.30,
            first=True,
        )
        my += 0.70

    set_notes(
        slide,
        """【P15｜独立澳门 IP 与我们的初心（情感升华）】主讲：洪鈿琰 ｜ 40 秒（累计 6:30）
▶ 大字提词（真诚走心，放慢语速）：
  • 商业化与延展：校友「何小涌」用一个澳门乌龟做成全澳熟知的原创 IP，给了我们很大启发——我们想把《澳诡实录》打造成属于澳门青年的独立原创 IP，用 16 处图鉴融入澳门「1+4」文旅打卡，后续再展开中葡文化续作
  • 情感升华（对我们 5 个人的意义）：离开澳门来内地求学后，五个高中老友用这 20 天从零重来的熬夜并肩，把对家乡街巷和粤语的想念做成看得见、玩得到的作品——它既是我们五个人的青春留念，也是澳门年轻一代做原创文化 IP 的第一步
  [按翻页 → 进 P16 致谢与扫码游玩]""",
    )


def build_p16(prs: Presentation, qr_path: Path) -> None:
    """P16: Closing — Flat Flush 《俾利喇街》 Ceramic Thank-You Plaque + Macau CTT Vintage Postcard QR Code."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.shapes.add_picture(str(PROP_DIR / "bg_c3_cover.png"), Inches(0), Inches(0), SLIDE_W, SLIDE_H)

    # Left: Flat flush 《俾利喇街》 ceramic tile plaque (6.72 x 4.14 -> exact natural 1.62:1!)
    slide.shapes.add_picture(str(PROP_DIR / "prop_plaque_flat_rgba.png"), Inches(0.92), Inches(1.68), Inches(6.72), Inches(4.14))
    add_textbox(slide, 1.38, 2.34, 5.80, 1.06, "感谢各位聆听", size_pt=46.0, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, letter_spacing_pt=2.0)
    add_rect(slide, 3.08, 3.58, 2.40, 0.025, fill=INK_CRIMSON)
    add_textbox(slide, 1.38, 3.78, 5.80, 0.48, "敬请各位评委老师批评指正", size_pt=19.5, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
    add_textbox(slide, 1.38, 4.54, 5.80, 0.44, "菜農子弟  ·  《澳诡实录》", size_pt=19.0, color=INK_CRIMSON, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)

    # Right: Real Macau CTT Vintage Postcard holding the modest clean QR code (3.76 x 4.46)
    qx, qy, qw, qh = 8.46, 1.52, 3.76, 4.46
    pc_qr = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", qw, qh, "p16_qr_postcard", 0.14, 0.24, 0.20, 0.14)
    slide.shapes.add_picture(str(pc_qr), Inches(qx), Inches(qy), Inches(qw), Inches(qh))

    qr_s = 2.46
    add_rect(slide, qx + (qw - qr_s) / 2 - 0.06, qy + 0.66 - 0.06, qr_s + 0.12, qr_s + 0.12, fill=RGBColor(0xD8, 0xD0, 0xBE), border=INK_COBALT, border_pt=1.5)
    slide.shapes.add_picture(str(qr_path), Inches(qx + (qw - qr_s) / 2), Inches(qy + 0.66), Inches(qr_s), Inches(qr_s))
    add_textbox(slide, qx + 0.24, qy + 3.42, qw - 0.48, 0.50, "现在掏出手机即可扫码游玩", size_pt=15.5, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_textbox(slide, 11.75, 6.66, 0.78, 0.24, "16 / 16", size_pt=10.0, color=INK_MUTED, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM, align=PP_ALIGN.RIGHT)

    set_notes(
        slide,
        """【P16｜致谢与扫码游玩】主讲：洪鈿琰 ｜ 5–10 秒（停在此页致意鞠躬）
▶ 结束语：
  「谢谢各位评委老师聆听！现在掏出手机扫屏幕右侧二维码就可以直接试玩，请各位老师批评指正！」
  [保持停留在 P16，两人齐向评委致意鞠躬]""",
    )


# ---------------------------------------------------------------------------
# PowerPoint COM Post-Processor: ZERO Animations, ONLY Native MP4/WAV Embed + Fonts + PNG/PDF Export
# ---------------------------------------------------------------------------

def postprocess_in_powerpoint(
    raw_pptx_path: Path,
    final_pptx_path: Path,
    media_jobs: list[dict],
    png_dir: Path | None = None,
    pdf_path: Path | None = None,
) -> None:
    """Embed genuine P2 MP4 & P10 clickable WAV players, embed TrueType fonts, export PNG/PDF — ZERO slide transitions & ZERO entrance animations!"""
    if final_pptx_path.exists():
        final_pptx_path.unlink()

    cfg_path = V3_CACHE / "com_postprocess_cfg_v3.json"
    cfg = {
        "raw_pptx": str(raw_pptx_path.resolve()),
        "final_pptx": str(final_pptx_path.resolve()),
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

    ps_script = V3_CACHE / "run_com_postprocess_v3.ps1"
    ps_code = r"""
param([string]$CfgPath)
$ErrorActionPreference = 'Stop'
$cfg = Get-Content -Raw -Encoding UTF8 $CfgPath | ConvertFrom-Json

$ppt = New-Object -ComObject PowerPoint.Application
$pres = $ppt.Presentations.Open($cfg.raw_pptx, $false, $false, $false)

try {
  # Explicitly guarantee ZERO slide transitions across all slides!
  for ($si = 1; $si -le $pres.Slides.Count; $si++) {
    $pres.Slides.Item($si).SlideShowTransition.EntryEffect = 0
  }

  # Embed genuine clickable WAV audio players (P10) and 3/4-screen auto-play MP4 (P2)
  foreach ($job in $cfg.media_jobs) {
    $slide = $pres.Slides.Item([int]$job.slide_idx)
    $m = $slide.Shapes.AddMediaObject2($job.path, $false, $true, [single]$job.x_pt, [single]$job.y_pt, [single]$job.w_pt, [single]$job.h_pt)
    if ($job.kind -eq 'audio') {
      if ($job.icon -and (Test-Path $job.icon)) {
        $m.MediaFormat.SetDisplayPictureFromFile($job.icon)
      }
      # Re-apply exact button dimensions AFTER SetDisplayPictureFromFile!
      $m.LockAspectRatio = 0
      $m.Left   = [single]$job.x_pt
      $m.Top    = [single]$job.y_pt
      $m.Width  = [single]$job.w_pt
      $m.Height = [single]$job.h_pt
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
      $vEff = $seq.AddEffect($m, 83, 0, 2) # Auto-play MP4 on entering P2
      $vEff.Timing.TriggerDelayTime = 0.05
    }
  }

  # Save to distinct final path with TrueType fonts embedded (-1 = msoTrue, 24 = ppSaveAsOpenXMLPresentation)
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
    parser = argparse.ArgumentParser(description="Build V3 16-slide Style C3 Real-Macau-Props Finals PPTX (ZERO animations).")
    parser.add_argument("--embed-media", action="store_true", help="Embed finished 59.5s MP4 inside P2 3/4 frame")
    parser.add_argument("--export-png", action="store_true", help="Export 1920x1080 PNG of all 16 slides via PowerPoint")
    parser.add_argument("--export-pdf", action="store_true", help="Export static backup PDF via PowerPoint")
    args = parser.parse_args()

    V3_CACHE.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    qr_path = ensure_qr_image()
    poster_path = ensure_p2_poster()

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    media_jobs: list[dict] = []

    build_p1(prs)
    build_p2(prs, poster_path, embed_media=args.embed_media, media_jobs=media_jobs)
    build_p3(prs)
    build_p4(prs)
    build_p5(prs)
    build_p6(prs)
    build_p7(prs)
    build_p8(prs)
    build_p9(prs)
    build_p10(prs)
    build_p11(prs)
    build_p12(prs, media_jobs=media_jobs)
    build_p13(prs)
    build_p14(prs)
    build_p15(prs)
    build_p16(prs, qr_path)

    if args.embed_media:
        out_pptx = OUT_DIR / "《澳诡实录》终期答辩PPT_暗夜青花澳门旧物16页终版含视频_菜農子弟.pptx"
        out_pdf = OUT_DIR / "《澳诡实录》终期答辩PPT_暗夜青花澳门旧物16页静态备份_菜農子弟.pdf"
        png_dir = V3_CACHE / "preview_v3_embedded"
    else:
        out_pptx = OUT_DIR / "《澳诡实录》终期答辩PPT_暗夜青花澳门旧物16页版_菜農子弟.pptx"
        out_pdf = OUT_DIR / "《澳诡实录》终期答辩PPT_暗夜青花澳门旧物16页版_静态PDF.pdf"
        png_dir = V3_CACHE / "preview_v3_main"

    staging_pptx = V3_CACHE / "_staging_raw_v3.pptx"
    prs.save(str(staging_pptx))
    postprocess_in_powerpoint(
        staging_pptx,
        out_pptx,
        media_jobs=media_jobs,
        png_dir=png_dir if args.export_png else None,
        pdf_path=out_pdf if args.export_pdf else None,
    )

    # Hard verification inside PPTX zip archive (media, fonts, zero external links, zero transitions!)
    with zipfile.ZipFile(out_pptx) as zf:
        names = zf.namelist()
        mp4s = [n for n in names if n.startswith("ppt/media/") and n.lower().endswith(".mp4")]
        wavs = [n for n in names if n.startswith("ppt/media/") and n.lower().endswith(".wav")]
        gifs = [n for n in names if n.startswith("ppt/media/") and n.lower().endswith(".gif")]
        fnts = [n for n in names if n.startswith("ppt/fonts/")]
        ext_links = []
        for n in names:
            if n.endswith(".rels"):
                txt = zf.read(n).decode("utf-8", errors="ignore")
                if 'TargetMode="External"' in txt:
                    ext_links.append(n)
    print(f"VERIFY ZIP: mp4={len(mp4s)}, wav={len(wavs)}, gif={len(gifs)}, embedded_fonts={len(fnts)}, ext_links={len(ext_links)}")
    if len(wavs) < 4 or len(gifs) < 6:
        raise RuntimeError(f"Expected >=4 wavs and >=6 gifs inside PPTX, got wav={len(wavs)}, gif={len(gifs)}")
    if args.embed_media and len(mp4s) < 1:
        raise RuntimeError("Expected embedded MP4 inside final PPTX, found 0!")
    if ext_links:
        raise RuntimeError(f"Unexpected external media/links found: {ext_links}")

    size_mb = out_pptx.stat().st_size / (1024 * 1024)
    print(f"OK  Built 16-slide V3 Style C3 PPTX ({size_mb:.2f} MB): {out_pptx}")
    if args.export_png:
        print(f"OK  Exported 16 PNGs to: {png_dir}")
    if args.export_pdf:
        print(f"OK  Exported static PDF to: {out_pdf}")


if __name__ == "__main__":
    main()
