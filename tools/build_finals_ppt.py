"""Build the V4 19-slide Finals Presentation PPTX for 《澳诡实录》 — Style C3 Refined Real-Macau-Props Edition (ZERO Animations).

Design System — 暗夜青花残砖廊 × 真实澳门历史实物卡片（彻底去除蓝图底板）:
- Background  : 100% sharp original Style C (stone arches, cracked Azulejo border, wrought iron, warm top-right streetlamp)
- Top Bar     : Clean solid midnight-slate architectural header beam (y=0..0.46in) + crisp 13pt Noto Sans SC Bold 6-stage progress bar
- Title Strip : Translucent frosted water-glass Gaussian-blurred backing behind every slide title so text stays razor-sharp while letting the stone arch breathe through
- Real Props  : 6 harmonious real-Macau-researched blank card masters (ZERO blue cyanotype cards, ZERO crude vector boxes!):
    1. Subtle-3D wall-blended 《俾利喇街》 ceramic street plaque (Cover P1 & Closing P19) + flush flat ceramic lintels (bottom rules)
    2. Antique Macao Museum dark rosewood & oxidized brass exhibition frame (P4 16-Almanac Gallery)
    3. Pre-2011 Macau enameled blue-white-yellow weathered steel bus stop plate (P5 & P14)
    4. 1985 Macau Historical Archives weathered kraft dossier with brass eyelet & cotton twine (P7, P11, P12, P13, P14, P15, P16, P17, P18)
    5. 1970s-80s Macau Wing Lok Theatre hand-torn serrated Cantonese opera ticket stub (P10 & P14)
    6. 1960s-80s Macau CTT vintage cotton-rag archival postcard (P1, P2, P3, P4, P6, P7, P8, P9, P11, P13, P16, P17, P18, P19)
- Media       : P2 auto-play 59.5s MP4 trailer + 7 looping gameplay/3D-bug GIFs + P14 4 click-to-play MP4 audio-visual comparison videos + 6 embedded TrueType fonts
- Animations  : ZERO slide transitions & ZERO component entrance animations

Usage:
    python tools/build_finals_ppt.py --embed-media --export-png
"""

from __future__ import annotations

import argparse
import json
import subprocess
import zipfile
from pathlib import Path
from typing import Iterable

from lxml import etree
from PIL import Image, ImageDraw, ImageFilter, ImageOps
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
V4_MEDIA = V3_CACHE / "v4_media"

PLAY_URL = "https://aomen-paranormal-records.app.workbuddy.host/?sharecode=FGJNREVVPT"
TOTAL_SLIDES = 19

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
INK_WALL = RGBColor(0xF3, 0xEB, 0xDC)       # Crisp warm bone-ivory on dark stone arch / rosewood frame
INK_WALL_SUB = RGBColor(0xC2, 0xD1, 0xDE)   # Crisp silver-ivory on dark wall / top bar
INK_LAMP = RGBColor(0xF2, 0xB8, 0x63)       # Glowing Macau streetlamp amber highlight
INK_ALERT = RGBColor(0xDF, 0x55, 0x44)      # Crimson vertical accent bar
INK_MUTED = RGBColor(0x88, 0x9F, 0xB3)      # Muted slate for subtle page index
INK_BRASS = RGBColor(0xC9, 0xA2, 0x5E)      # Aged antique brass accent

# Complete 16 Macau Almanac items directly mirrored from core/data/macau_guide.gd
# Item #9 (九十九级石阶) uses the in-game engraved-text stele screenshot!
ALMANAC_16 = [
    ("6 元投币 · 四语报站", ROOT / "assets/ui/map_landmarks/stop_6_bridge_bus33.png"),
    ("蓝白葡式街砖牌", ROOT / "assets/ui/map_landmarks/stop_1_tanglau.png"),
    ("安德鲁葡挞外卖档", ROOT / "assets/props/macau_tart_stand_v10.png"),
    ("廿四味大铜壶凉茶", ROOT / "assets/props/macau_herbal_cart_v10.png"),
    ("福荣里骑楼旧唐楼", ROOT / "assets/tilesets/opening_006.png"),
    ("CTM 红色电话亭", ROOT / "assets/props/payphone_booth_v9.png"),
    ("304 铁床后暗门", ROOT / "assets/tilesets/room304_011.png"),
    ("大三巴牌坊墓室", ROOT / "assets/ui/map_landmarks/stop_2_stpaul_crypt.png"),
    ("东望洋防空洞", ROOT / "assets/ui/map_landmarks/stop_3_guia_bunker.png"),
    ("九十九级石阶", V4_MEDIA / "p4_99steps_stele_clean.png"),
    ("大关斜巷老招牌", ROOT / "assets/ui/map_landmarks/stop_4_amparo_alley.png"),
    ("1985 泛黄账册", ROOT / "assets/ui/map_landmarks/stop_5_archive_1985.png"),
    ("收音机粤剧声", ROOT / "assets/props/butcher_radio_v10.png"),
    ("路环黑沙海滩", ROOT / "assets/ui/map_landmarks/stop_7_hacsa_beach.png"),
    ("沿海防洪调压廊", ROOT / "assets/props/coastal_console_plate_v10.png"),
    ("百利新邨夹层", ROOT / "assets/ui/map_landmarks/stop_8_bleeding_wall.png"),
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
# Real Macau Prop 9-Slicing, Frosted Glass & Visual Helpers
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
    """Lossless photographic 9-slice scaler preserving real Macau prop corners, rivets, ticks & borders."""
    out = V3_CACHE / f"prop_v4_{name}.png"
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
    out = V3_CACHE / f"img_v4_{tag}.png"
    bw = 6 if border_style == "dark_stone" else 4
    tw, th = max(48, int(round(w_in * dpi))), max(48, int(round(h_in * dpi)))
    iw, ih = max(24, tw - bw * 2), max(24, th - bw * 2)

    im = Image.open(src_path).convert("RGBA")
    if crop_box is not None:
        w, h = im.size
        im = im.crop((int(crop_box[0] * w), int(crop_box[1] * h), int(crop_box[2] * w), int(crop_box[3] * h)))
    bg_fill = (20, 18, 16) if border_style == "wood_cell" else (16, 26, 36)
    bg = Image.new("RGBA", im.size, (*bg_fill, 255))
    im = Image.alpha_composite(bg, im).convert("RGB")

    if mode == "cover":
        fitted = ImageOps.fit(im, (iw, ih), method=Image.Resampling.LANCZOS, centering=anchor)
    else:
        im.thumbnail((iw, ih), Image.Resampling.LANCZOS)
        fitted = Image.new("RGB", (iw, ih), bg_fill)
        fitted.paste(im, ((iw - im.width) // 2, (ih - im.height) // 2))

    if border_style == "dark_stone":
        frame = Image.new("RGB", (tw, th), (15, 25, 36))
        frame.paste(fitted, (bw, bw))
        d = ImageDraw.Draw(frame)
        d.rectangle([0, 0, tw - 1, th - 1], outline=(116, 134, 150), width=2)
        d.rectangle([bw - 1, bw - 1, tw - bw, th - bw], outline=(28, 44, 60), width=1)
    elif border_style == "wood_cell":
        frame = Image.new("RGB", (tw, th), (30, 24, 19))
        frame.paste(fitted, (bw, bw))
        d = ImageDraw.Draw(frame)
        d.rectangle([0, 0, tw - 1, th - 1], outline=(168, 138, 86), width=2)
    else:
        frame = Image.new("RGB", (tw, th), (224, 212, 192))
        frame.paste(fitted, (bw, bw))
        d = ImageDraw.Draw(frame)
        d.rectangle([0, 0, tw - 1, th - 1], outline=(84, 68, 52), width=2)

    frame.save(out, "PNG")
    return out


def ensure_frosted_title_glass(bg_path: Path, x_in: float, y_in: float, w_in: float, h_in: float, tag: str) -> Path:
    """Real Gaussian-blurred frosted water-glass backing sampled directly from underlying Style C background!"""
    out = V3_CACHE / f"frost_v4_{tag}.png"
    bg = Image.open(bg_path).convert("RGBA")
    bw, bh = bg.size
    x0 = max(0, int(round((x_in / 13.333333) * bw)))
    y0 = max(0, int(round((y_in / 7.5) * bh)))
    x1 = min(bw, int(round(((x_in + w_in) / 13.333333) * bw)))
    y1 = min(bh, int(round(((y_in + h_in) / 7.5) * bh)))

    patch = bg.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(radius=14))
    pw, ph = patch.size
    # Dark translucent smoky water-glass tint so background subtly shows through while white title pops crisply!
    glass = Image.new("RGBA", (pw, ph), (11, 20, 30, 156))
    comp = Image.alpha_composite(patch, glass)

    # Subtle specular water-glass rim + rounded alpha corners
    d = ImageDraw.Draw(comp)
    rad = 14
    d.rounded_rectangle([1, 1, pw - 2, ph - 2], radius=rad, outline=(202, 218, 232, 85), width=2)
    d.line([(rad, 2), (pw - rad, 2)], fill=(238, 224, 196, 95), width=2)

    # Rounded mask + soft horizontal fade-out on right tail so it merges effortlessly into the stone arch!
    mask = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=rad, fill=255)
    mpx = mask.load()
    fade_start = int(pw * 0.72)
    for x in range(fade_start, pw):
        frac = 1.0 - (x - fade_start) / max(1, pw - fade_start)
        # Smooth ease to 0.12 transparency on right tail
        mult = max(0.0, frac * frac)
        for y in range(ph):
            mpx[x, y] = int(mpx[x, y] * mult)
    comp.putalpha(mask)
    comp.save(out, "PNG")
    return out


def ensure_brass_nameplate(w_in: float, h_in: float, tag: str) -> Path:
    """Aged antique Macao bronze/brass plaque strip fused seamlessly beneath Cover/Closing ceramic sign."""
    out = V3_CACHE / f"brass_v4_{tag}.png"
    dpi = 180
    tw, th = int(round(w_in * dpi)), int(round(h_in * dpi))
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Shadow + dark antique bronze plate + thin double brass rules + 4 corner rivets
    d.rounded_rectangle([4, 5, tw - 2, th - 1], radius=10, fill=(4, 8, 12, 185))
    d.rounded_rectangle([2, 2, tw - 4, th - 4], radius=9, fill=(28, 36, 44, 240), outline=(194, 158, 96, 220), width=3)
    d.rounded_rectangle([10, 9, tw - 12, th - 11], radius=6, outline=(150, 122, 74, 155), width=1)
    for rx, ry in ((20, 19), (tw - 22, 19), (20, th - 21), (tw - 22, th - 21)):
        d.ellipse([rx - 4, ry - 4, rx + 4, ry + 4], fill=(198, 162, 98, 235), outline=(42, 32, 18, 255), width=1)
    im.save(out, "PNG")
    return out


def ensure_highlighter_pill(w_in: float, h_in: float, tag: str) -> Path:
    """Realistic rounded fluorescent yellow marker highlight stroke (圆头荧光黄荧光笔)."""
    out = V3_CACHE / f"hl_v4_{tag}.png"
    dpi = 180
    tw, th = int(round(w_in * dpi)), int(round(h_in * dpi))
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pad = 5
    r = (th - pad * 2) // 2
    # Warm vivid fluorescent yellow marker stroke with soft organic feel
    d.rounded_rectangle([pad, pad + 3, tw - pad, th - pad], radius=r, fill=(252, 224, 62, 205))
    d.rounded_rectangle([pad + 4, pad + 6, tw - pad - 4, th - pad - 3], radius=max(4, r - 3), fill=(255, 236, 98, 165))
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    im.save(out, "PNG")
    return out


def ensure_arrow_graphic(direction: str, color_rgb: tuple[int, int, int], tag: str) -> Path:
    """Clean stylized architectural arrow/chevron PNG (replacing ugly Unicode ↓ / →)."""
    out = V3_CACHE / f"arr_v4_{tag}.png"
    s = 120
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = (*color_rgb, 245)
    if direction == "down":
        # Sleek downward chevron + short stem
        d.line([(60, 16), (60, 82)], fill=c, width=10)
        d.polygon([(30, 62), (60, 98), (90, 62), (76, 62), (60, 80), (44, 62)], fill=c)
    else:
        # Sleek rightward arrow
        d.line([(14, 60), (84, 60)], fill=c, width=10)
        d.polygon([(64, 30), (102, 60), (64, 90), (64, 75), (82, 60), (64, 45)], fill=c)
    im.save(out, "PNG")
    return out


def ensure_ingame_circular_portrait(expr_sheet_path: Path, tag: str, rim_rgb: tuple[int, int, int], cell_col: int = 0) -> Path:
    """Crop the exact in-game 3x2 expression sheet at uniform head scale into a clean vintage circular medallion!"""
    out = V3_CACHE / f"portrait_v4_{tag}.png"
    im = Image.open(expr_sheet_path).convert("RGBA")
    sw, sh = im.size  # All three *_expressions_v10.png are 1020x840 -> exact 340x420 per cell!
    cw, ch = sw / 3.0, sh / 2.0
    x0 = int(round(cell_col * cw))
    y0 = 0
    cell = im.crop((x0, y0, int(round(x0 + cw)), int(round(y0 + ch))))

    # Trim transparent margins, then fit into a uniform 360x360 square with IDENTICAL zoom padding (head + shoulders!)
    bbox = cell.getbbox()
    if bbox:
        cell = cell.crop(bbox)
    # Place character centered cleanly inside a warm sepia archival paper disc (same 82% fill for all 3 characters!)
    size = 380
    disc = Image.new("RGBA", (size, size), (222, 206, 178, 255))
    # Gentle vintage radial shadow around disc interior
    inner = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    cell_copy = cell.copy()
    cell_copy.thumbnail((int(size * 0.86), int(size * 0.86)), Image.Resampling.LANCZOS)
    px = (size - cell_copy.width) // 2
    py = int(size * 0.12)  # Consistent headroom for all 3 characters!
    inner.paste(cell_copy, (px, py), cell_copy)
    disc = Image.alpha_composite(disc, inner)

    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([14, 14, size - 14, size - 14], fill=255)
    out_im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out_im.paste(disc, (0, 0), mask)
    d = ImageDraw.Draw(out_im)
    d.ellipse([10, 10, size - 10, size - 10], outline=(*rim_rgb, 245), width=9)
    d.ellipse([20, 20, size - 20, size - 20], outline=(238, 224, 198, 210), width=2)
    out_im.save(out, "PNG")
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

    p_norm = V3_CACHE / "lit_v4_normal.png"
    p_dark = V3_CACHE / "lit_v4_powerout.png"
    p_red = V3_CACHE / "lit_v4_danger.png"
    tint(base, (1.03, 0.98, 0.90)).save(p_norm, "PNG")
    tint(base, (0.34, 0.44, 0.56)).save(p_dark, "PNG")
    tint(base, (0.86, 0.34, 0.32)).save(p_red, "PNG")
    return p_norm, p_dark, p_red


def ensure_qr_image() -> Path:
    out = V3_CACHE / "qr_play_v4.png"
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=12, border=2)
    qr.add_data(PLAY_URL)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#112152", back_color="#EBE3D5").convert("RGB")
    img.save(out, "PNG")
    return out


def ensure_p2_poster() -> Path:
    out = V3_CACHE / "p2_poster_v4.png"
    mp4_open = CACHE_DIR / "mp4_check_03s.png"
    src = mp4_open if mp4_open.exists() else (IMG_ROOT / "01_官方宣传图" / "04_33路末班车与潜行光影.png")
    im = Image.open(src).convert("RGB")
    ImageOps.fit(im, (1440, 810), method=Image.Resampling.LANCZOS).save(out, "PNG")
    return out


# ---------------------------------------------------------------------------
# Master Chrome: Sharp Style C Arch + Clean Top Bar + Frosted Water-Glass Title Strip
# ---------------------------------------------------------------------------

def apply_content_chrome(slide, page_num: int, active_stage: int, title: str, accent_bar: RGBColor = INK_ALERT) -> None:
    """100% sharp Style C3 background + top 6-stage progress bar + frosted glass blurred title ribbon."""
    bg_p = PROP_DIR / "bg_c3_content.png"
    slide.shapes.add_picture(str(bg_p), Inches(0), Inches(0), SLIDE_W, SLIDE_H)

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

    # Frosted Gaussian-blurred water-glass strip behind the page title (keeps background visible + title razor crisp!)
    fx, fy, fw, fh = 0.72, 0.57, 9.60, 0.58
    frost = ensure_frosted_title_glass(bg_p, fx, fy, fw, fh, "content_title")
    slide.shapes.add_picture(str(frost), Inches(fx), Inches(fy), Inches(fw), Inches(fh))

    add_rect(slide, 0.88, 0.68, 0.08, 0.37, fill=accent_bar)
    add_textbox(slide, 1.08, 0.60, 10.60, 0.50, title, size_pt=27.5, color=INK_WALL, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, letter_spacing_pt=0.4)

    # Subtle page index at far right above bottom Azulejo border
    add_textbox(slide, 11.72, 6.66, 0.82, 0.24, f"{page_num:02d} / {TOTAL_SLIDES:02d}", size_pt=10.0, color=INK_MUTED, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM, align=PP_ALIGN.RIGHT)


# ---------------------------------------------------------------------------
# All 19 Slide Builders
# ---------------------------------------------------------------------------

def build_p1(prs: Presentation) -> None:
    """P1: Cover — Subtle-3D Wall-Blended Ceramic Street Plaque + Integrated Brass Plate + Right Vintage Postcard Hero with Selling Points."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.shapes.add_picture(str(PROP_DIR / "bg_c3_cover.png"), Inches(0), Inches(0), SLIDE_W, SLIDE_H)

    # Left Hero Block (Unified): Subtle-3D Wall-Blended 《俾利喇街》 Plaque + Fused Brass Nameplate directly below!
    px, py, pw, ph = 0.78, 1.18, 5.76, 4.02
    slide.shapes.add_picture(str(PROP_DIR / "prop_plaque_cover_rgba.png"), Inches(px), Inches(py), Inches(pw), Inches(ph))

    add_textbox(slide, px + 0.52, py + 0.78, pw - 1.04, 0.34, "第十届 MAKERS 游戏开发大赛", size_pt=13.2, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, align=PP_ALIGN.CENTER, letter_spacing_pt=0.5)
    add_textbox(slide, px + 0.42, py + 1.18, pw - 0.84, 1.04, "澳 诡 实 录", size_pt=50.0, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, letter_spacing_pt=1.8)
    add_rect(slide, px + 1.78, py + 2.38, 2.20, 0.025, fill=INK_CRIMSON)
    add_textbox(slide, px + 0.52, py + 2.56, pw - 1.04, 0.44, "澳门旧城 · 全粤语微恐解谜", size_pt=18.0, color=INK_CRIMSON, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)

    # Integrated Aged Brass Nameplate fused right beneath the street sign (eliminates floating lonely text!)
    bx, by, bw, bh = 0.96, 5.14, 5.40, 1.12
    slide.shapes.add_picture(str(ensure_brass_nameplate(bw, bh, "p1_team")), Inches(bx), Inches(by), Inches(bw), Inches(bh))
    add_textbox(slide, bx + 0.24, by + 0.14, bw - 0.48, 0.44, "菜 農 子 弟", size_pt=23.5, color=INK_WALL, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, letter_spacing_pt=2.4)
    add_textbox(slide, bx + 0.24, by + 0.64, bw - 0.48, 0.32, "五位澳门同窗共创   ·   2026.12.07  南京大学", size_pt=12.5, color=INK_LAMP, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, align=PP_ALIGN.CENTER)

    # Right Hero Block (Balanced): Vintage Macau CTT Postcard framing St. Paul's + 3 Concise Selling-Point Tags!
    rx, ry, rw, rh = 6.74, 1.12, 5.76, 5.20
    pc_hero = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", rw, rh, "p1_hero_postcard", 0.12, 0.20, 0.18, 0.12)
    slide.shapes.add_picture(str(pc_hero), Inches(rx), Inches(ry), Inches(rw), Inches(rh))

    p_hero = make_framed_media(ROOT / "assets" / "ui" / "menu_macau_026.png", rw - 0.66, 3.22, "p1_stpaul_v4", crop_box=(0.24, 0.0, 1.0, 0.96), border_style="archival")
    slide.shapes.add_picture(str(p_hero), Inches(rx + 0.33), Inches(ry + 0.34), Inches(rw - 0.66), Inches(3.22))

    add_textbox(slide, rx + 0.36, ry + 3.68, rw - 0.72, 0.38, "走进光鲜赌城背后的真实澳门旧城", size_pt=17.5, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
    add_rect(slide, rx + 1.48, ry + 4.10, rw - 2.96, 0.02, fill=INK_CRIMSON)
    add_textbox(slide, rx + 0.36, ry + 4.22, rw - 0.72, 0.64, "实景 1:1 像素还原   ·   全角色地道粤语配音\n16 处澳门风貌打卡   ·   33 路异常微恐探索", size_pt=13.0, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, align=PP_ALIGN.CENTER, line_spacing=1.35)

    set_notes(
        slide,
        """【P1｜封面破冰】主讲：李丞渊 ｜ 13 秒（累计 0:13）
▶ 顺畅口语稿：
  【粤语】「各位老师大家好——请紧握扶手。」（停半秒，切自然普通话）
  我们是五个澳门老同学组成的「菜农子弟」。平时大家提起澳门，第一反应可能都是赌场或者打卡拍照，但今天我们想带你看看霓虹背后真正的澳门老城。
▶ 衔接下页：「话不多说，先看一分钟实机！」[按翻页 → 进 P2 自动放片]""",
    )


def build_p2(prs: Presentation, poster_path: Path, embed_media: bool, media_jobs: list[dict]) -> None:
    """P2: Left 3/4 Auto-Playing 59.5s MP4 Trailer + Right 1/4 Clear 4-Step Viewing Guide Postcard."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg_p = PROP_DIR / "bg_c3_cover.png"
    slide.shapes.add_picture(str(bg_p), Inches(0), Inches(0), SLIDE_W, SLIDE_H)

    # Frosted water-glass backing behind P2 title too!
    frost = ensure_frosted_title_glass(bg_p, 0.72, 0.66, 6.20, 0.58, "p2_title")
    slide.shapes.add_picture(str(frost), Inches(0.72), Inches(0.66), Inches(6.20), Inches(0.58))
    add_rect(slide, 0.88, 0.77, 0.08, 0.37, fill=INK_LAMP)
    add_textbox(slide, 1.08, 0.69, 5.80, 0.50, "实机宣传片", size_pt=27.5, color=INK_WALL, bold=True, ea_font=FONT_SERIF)

    # Left 3/4 screen video frame (exact 16:9 -> 8.36" x 4.70")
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

    # Right 1/4: Clear 4-Step Viewing Guide on Macau CTT Vintage Postcard (NO 四语投币!)
    sx, sy, sw, sh = 9.42, 1.40, 3.08, 4.86
    pc_p2 = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", sw, sh, "p2_postcard", 0.14, 0.24, 0.22, 0.14)
    slide.shapes.add_picture(str(pc_p2), Inches(sx), Inches(sy), Inches(sw), Inches(sh))

    add_textbox(slide, sx + 0.30, sy + 0.34, sw - 0.60, 0.40, "观片导览", size_pt=20.0, color=INK_COBALT, bold=True, ea_font=FONT_SERIF)
    add_rect(slide, sx + 0.32, sy + 0.80, 1.10, 0.024, fill=INK_CRIMSON)

    points = [
        ("01", "澳门老街开篇", "大三巴晴日街景与末班巴士"),
        ("02", "入夜骤然失控", "旧楼停电异变，诡夜降临"),
        ("03", "核心玩法一览", "探索寻证 · 机关解谜 · 追逐"),
        ("04", "亲情叙事悬念", "亲人失踪，步步揭开旧案"),
    ]
    py = sy + 1.00
    for idx, (num, ptitle, psub) in enumerate(points):
        add_textbox(slide, sx + 0.26, py, 0.44, 0.34, num, size_pt=16.0, color=INK_CRIMSON if idx == 1 else INK_COBALT, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
        add_textbox(slide, sx + 0.70, py - 0.02, sw - 0.94, 0.34, ptitle, size_pt=15.8, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, sx + 0.70, py + 0.34, sw - 0.94, 0.32, psub, size_pt=11.0, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF, line_spacing=1.22)
        if idx < 3:
            add_rect(slide, sx + 0.30, py + 0.78, sw - 0.60, 0.012, fill=RGBColor(0x9E, 0x92, 0x7E))
        py += 0.92

    add_textbox(slide, 11.72, 6.66, 0.82, 0.24, f"02 / {TOTAL_SLIDES:02d}", size_pt=10.0, color=INK_MUTED, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM, align=PP_ALIGN.RIGHT)

    set_notes(
        slide,
        """【P2｜实机宣传片（实测 59.5 秒）】静音放片 ｜ 60 秒（累计 1:13）
▶ 舞台提示：
  • 左侧 3/4 屏自动起播原声宣传片，右侧 1/4 观片导览帮评委顺着看：老街开篇 → 入夜失控 → 探索解谜追逐 → 亲情悬念
  • 全程闭麦不插话，画面定格、余音收完后静半秒再 [按翻页 → 进 P3]""",
    )


def build_p3(prs: Presentation) -> None:
    """P3: Core Loop — Genuine Stone-Room 3-Evidence Exploration GIF + Chase + Puzzle + Fluorescent Yellow Highlighter Strip."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 3, active_stage=0, title="核心玩法循环")

    items = [
        ("01", "探索", "石室搜集三份证据 · 拼凑线索", V4_MEDIA / "p3_explore_crypt.gif", INK_COBALT),
        ("02", "追逐", "利用地形周旋 · 惊险脱身", CACHE_DIR / "p3_gif_chase.gif", INK_CRIMSON),
        ("03", "解谜", "破解现场实物机关 · 推进主线", CACHE_DIR / "p3_gif_puzzle.gif", INK_COBALT),
    ]

    cw, ch, gap = 3.58, 4.18, 0.44
    cx, cy = 0.86, 1.32
    pc_loop = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", cw, ch, "p3_postcard", 0.14, 0.24, 0.22, 0.14)
    arr_r = ensure_arrow_graphic("right", (242, 184, 99), "p3_right")

    for idx, (num, title, sub, gif_path, accent) in enumerate(items):
        slide.shapes.add_picture(str(pc_loop), Inches(cx), Inches(cy), Inches(cw), Inches(ch))
        gx, gy, gw, gh = cx + 0.30, cy + 0.40, cw - 0.60, (cw - 0.60) * 9 / 16
        add_rect(slide, gx - 0.04, gy - 0.04, gw + 0.08, gh + 0.08, fill=RGBColor(0x12, 0x1E, 0x2A), border=INK_COBALT, border_pt=1.0)
        slide.shapes.add_picture(str(gif_path), Inches(gx), Inches(gy), Inches(gw), Inches(gh))

        add_textbox(slide, cx + 0.32, cy + 2.24, 0.66, 0.42, num, size_pt=22.0, color=accent, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
        add_textbox(slide, cx + 0.32, cy + 2.68, cw - 0.64, 0.54, title, size_pt=28.0, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, cx + 0.32, cy + 3.32, cw - 0.64, 0.50, sub, size_pt=14.2, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF)

        if idx < 2:
            slide.shapes.add_picture(str(arr_r), Inches(cx + cw + 0.05), Inches(cy + 1.84), Inches(0.34), Inches(0.34))
        cx += cw + gap

    # Bottom flat ceramic bar with rounded fluorescent yellow highlighter strokes behind 探索 / 追逐 / 解谜!
    bar_flat = nine_slice_rgba(PROP_DIR / "prop_plaque_flat_rgba.png", 11.62, 0.94, "flat_bar_1162x94", 0.14, 0.14, 0.24, 0.24)
    slide.shapes.add_picture(str(bar_flat), Inches(0.86), Inches(5.66), Inches(11.62), Inches(0.94))

    hl_pill = ensure_highlighter_pill(1.16, 0.46, "p3_word")
    # Left context label + 3 fluorescent-highlighted core pillars!
    add_textbox(slide, 1.38, 5.84, 4.46, 0.56, "参考《港诡实录》经典微恐节奏：", size_pt=18.5, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)

    # 3 exact highlighter pills + crisp overlaid bold words & arrows!
    for i, (wx, word) in enumerate(((6.08, "探索"), (7.86, "追逐"), (9.64, "解谜"))):
        slide.shapes.add_picture(str(hl_pill), Inches(wx), Inches(5.90), Inches(1.18), Inches(0.46))
        add_textbox(slide, wx, 5.84, 1.18, 0.56, word, size_pt=21.5, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        if i < 2:
            add_textbox(slide, wx + 1.18, 5.84, 0.60, 0.56, "→", size_pt=21.0, color=INK_CRIMSON, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    set_notes(
        slide,
        """【P3｜核心玩法循环】主讲：李丞渊 ｜ 18 秒（累计 1:31）
▶ 顺畅口语稿：
  刚视频里那股压迫感，落实到玩起来其实很清晰，就是参考《港诡实录》经典的「探索 → 追逐 → 解谜」三段循环：在石室搜证据拼线索、遇到追击靠地形周旋脱身，再亲手解机关推进。
▶ 衔接下页：「不过说实话，如果只是吓完就忘，那挺可惜的——」[按翻页 → 进 P4]""",
    )


def build_p4(prs: Presentation) -> None:
    """P4: Complete 16 Macau Almanac inside Antique Macao Rosewood & Brass Frame (NO blue blueprint!) + Inscribed 99-Step Stele + Right Postcard."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 4, active_stage=0, title="16 枚澳门打卡图鉴与街头互动")

    # Left 4x4 Gallery inside Antique Macao Museum Dark Rosewood & Brass Collector Frame!
    bx, by, bw, bh = 0.80, 1.24, 8.26, 5.38
    wood_tray = nine_slice_rgba(PROP_DIR / "prop_wood_frame_rgba.png", bw, bh, "p4_rosewood_tray", 0.11, 0.11, 0.14, 0.14)
    slide.shapes.add_picture(str(wood_tray), Inches(bx), Inches(by), Inches(bw), Inches(bh))

    gx0, gy0 = bx + 0.42, by + 0.36
    cell_w, cell_h = 1.78, 1.10
    hgap, vgap = 0.10, 0.08
    for idx, (label, img_path) in enumerate(ALMANAC_16):
        row, col = divmod(idx, 4)
        x = gx0 + col * (cell_w + hgap)
        y = gy0 + row * (cell_h + vgap)
        add_rect(slide, x, y, cell_w, cell_h, fill=RGBColor(0x1B, 0x16, 0x12), border=RGBColor(0x9E, 0x81, 0x52), border_pt=0.8)
        fit_mode = "contain" if "assets\\props" in str(img_path) or "assets/props" in str(img_path) else "cover"
        p_thumb = make_framed_media(img_path, cell_w - 0.10, 0.72, f"p4_alm_{idx:02d}", mode=fit_mode, border_style="wood_cell", dpi=140)
        slide.shapes.add_picture(str(p_thumb), Inches(x + 0.05), Inches(y + 0.05), Inches(cell_w - 0.10), Inches(0.72))
        add_textbox(slide, x + 0.03, y + 0.80, cell_w - 0.06, 0.26, label, size_pt=10.0, color=INK_WALL, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # Right highlight: Real Macau CTT Vintage Postcard (User explicitly approved as-is!)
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
        """【P4｜16 枚澳门图鉴与街头互动】主讲：李丞渊 ｜ 17 秒（累计 1:48）
▶ 顺畅口语稿：
  我们更想把它做成一扇看真实澳门的窗。所以你一进老街，就能逛葡挞档、喝凉茶跟街坊聊天，边玩边集齐这 16 枚澳门图鉴。
▶ 衔接下页：「白天逛得挺惬意，可一入夜、坐上这班车，画风就彻底变了——」[按翻页 → 进 P5]""",
    )


def build_p5(prs: Presentation) -> None:
    """P5: Bus 33 — Exact Terminology ('异常', '按红铃从后门下车', '从前门下车', '连续5次过关', '参考《8号出口》玩法')."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 5, active_stage=0, title="33 路跨海末班车")

    # Left HUGE real looping GIF
    lx, ly, lw, lh = 0.88, 1.24, 7.16, 4.0275
    add_rect(slide, lx - 0.06, ly - 0.06, lw + 0.12, lh + 0.12, fill=RGBColor(0x0E, 0x1A, 0x26), border=RGBColor(0x88, 0x9C, 0xAE), border_pt=1.2)
    gif1 = MEDIA_DIR / "P4_GIF1_33路末班车_枉死坡拉红铃.gif"
    slide.shapes.add_picture(str(gif1), Inches(lx), Inches(ly), Inches(lw), Inches(lh))

    # Right 2 weathered pre-2011 Macau bus stop plates
    bus_wide = nine_slice_rgba(PROP_DIR / "prop_bus_rgba.png", 4.30, 1.94, "p5_bus_430x194", 0.24, 0.14, 0.28, 0.16)
    p_hand = make_framed_media(IMG_ROOT / "03_七章核心场景与机关" / "10_第四章_33路异象4_车窗苍白手印.png", 1.16, 1.16, "p5_hand", crop_box=(0.38, 0.08, 0.62, 0.42), dpi=220)
    p_bell = make_framed_media(IMG_ROOT / "03_七章核心场景与机关" / "09_第四章_33路异象3_报站屏枉死坡.png", 1.16, 1.16, "p5_bell", crop_box=(0.72, 0.38, 0.86, 0.60), dpi=220)

    rx = 8.20
    for ry, hdr_txt, img_p, ttl, sub, tcol in (
        (1.22, "33 路 · 车厢异常", p_hand, "五类异常随机出现", "参考《8 号出口》观察玩法", INK_CRIMSON),
        (3.32, "33 路 · 应急红铃", p_bell, "老巴士红色铃铛", "发现异常按红铃从后门下车", INK_COBALT),
    ):
        slide.shapes.add_picture(str(bus_wide), Inches(rx), Inches(ry), Inches(4.30), Inches(1.94))
        add_textbox(slide, rx + 0.72, ry + 0.16, 3.24, 0.34, hdr_txt, size_pt=13.5, color=INK_WALL, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, valign=MSO_ANCHOR.MIDDLE)
        slide.shapes.add_picture(str(img_p), Inches(rx + 0.32), Inches(ry + 0.60), Inches(1.16), Inches(1.16))
        add_textbox(slide, rx + 1.60, ry + 0.68, 2.46, 0.42, ttl, size_pt=17.5, color=tcol, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, rx + 1.60, ry + 1.14, 2.46, 0.52, sub, size_pt=13.0, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF, line_spacing=1.24)

    # Bottom flat ceramic rule bar
    bar_flat = nine_slice_rgba(PROP_DIR / "prop_plaque_flat_rgba.png", 11.62, 1.00, "p5_flat_bar", 0.14, 0.14, 0.24, 0.24)
    slide.shapes.add_picture(str(bar_flat), Inches(0.88), Inches(5.52), Inches(11.62), Inches(1.00))
    tb = slide.shapes.add_textbox(Inches(1.20), Inches(5.66), Inches(10.98), Inches(0.72))
    tf = tb.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    add_rich_paragraph(
        tf,
        [
            ("发现异常：", 17.5, INK_COBALT, True, FONT_SERIF, FONT_SERIF),
            ("按红铃从后门下车", 19.0, INK_CRIMSON, True, FONT_SERIF, FONT_SERIF),
            ("   ｜   正常：", 17.5, INK_COBALT, True, FONT_SERIF, FONT_SERIF),
            ("从前门下车", 19.0, INK_COBALT, True, FONT_SERIF, FONT_SERIF),
            ("   ｜   连续 5 次即可过关", 17.5, INK_COBALT, True, FONT_SERIF, FONT_NUM),
        ],
        align=PP_ALIGN.CENTER,
        first=True,
    )

    set_notes(
        slide,
        """【P5｜33 路跨海末班车】主讲：李丞渊 ｜ 20 秒（累计 2:08）
▶ 顺畅口语稿：
  这就是玩家最上头的 33 路末班车，参考了《8 号出口》的观察玩法。车厢会随机刷五类异常——比如报站屏变「枉死坡」、车窗冷不防印出苍白手印。规则很简单：有异常就按红铃走后门，正常走前门，连对 5 次才能冲出去。
▶ 衔接下页：「好不容易下车逃进室内，光躲不够，还得动手——」[按翻页 → 进 P6]""",
    )


def build_p6(prs: Presentation) -> None:
    """P6: Intuitive Physical Puzzles — Plain Human Copy ('旧杆秤' & '防洪机械调压台')."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 6, active_stage=0, title="场景内直观实物解谜")

    cw, ch = 5.66, 4.16
    pc_p6 = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", cw, ch, "p6_postcard_566x416", 0.12, 0.20, 0.20, 0.14)

    cards = [
        (0.86, MEDIA_DIR / "P5_GIF2_第三章_十六两杆秤弹锁屠夫.gif", "旧杆秤", "翻看现场配送单与账单，推测砝码如何摆放"),
        (6.82, MEDIA_DIR / "P5_GIF3_第五章_防洪调压台归零退水.gif", "防洪机械调压台", "对照现场线索推理阀门开启顺序，看着表针归零退水"),
    ]
    for cx, gif_p, ctitle, csub in cards:
        slide.shapes.add_picture(str(pc_p6), Inches(cx), Inches(1.26), Inches(cw), Inches(ch))
        gw, gh = 4.58, 2.576
        gx, gy = cx + (cw - gw) / 2, 1.50
        add_rect(slide, gx - 0.04, gy - 0.04, gw + 0.08, gh + 0.08, fill=RGBColor(0x12, 0x1E, 0x2A), border=INK_COBALT, border_pt=1.0)
        slide.shapes.add_picture(str(gif_p), Inches(gx), Inches(gy), Inches(gw), Inches(gh))
        add_textbox(slide, cx + 0.36, 4.18, cw - 0.72, 0.42, ctitle, size_pt=20.5, color=INK_COBALT, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, cx + 0.36, 4.62, cw - 0.72, 0.44, csub, size_pt=13.8, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF)

    bar_flat = nine_slice_rgba(PROP_DIR / "prop_plaque_flat_rgba.png", 11.62, 0.94, "p6_flat_bar", 0.14, 0.14, 0.24, 0.24)
    slide.shapes.add_picture(str(bar_flat), Inches(0.86), Inches(5.60), Inches(11.62), Inches(0.94))
    add_textbox(
        slide,
        1.20,
        5.74,
        10.94,
        0.66,
        "我们的解谜都很好上手   ·   所有线索都在场景里找到   ·   操作有趣不卡关",
        size_pt=17.8,
        color=INK_COBALT,
        bold=True,
        ea_font=FONT_SERIF,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    set_notes(
        slide,
        """【P6｜场景内直观实物解谜】主讲：李丞渊 ｜ 18 秒（累计 2:26）
▶ 顺畅口语稿：
  解谜我们只守一条：线索全在现场，好上手、绝不让玩家干卡关。左边旧杆秤，翻配送单就能推砝码怎么放；右边防洪调压台，顺线索拧开阀门、看着表针归零退水，特别解压。
▶ 衔接下页：「那问题来了，主角大半夜为什么满城闯这些怪地方？这就得说到故事了——」[按翻页 → 进 P7]""",
    )


def build_p7(prs: Presentation) -> None:
    """P7 (NEW Dedicated Slide): 人物关系档案 — Authentic In-Game Dialogue Portraits + Full Name 黄梓豪 + 明暗双线."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 7, active_stage=1, title="人物关系档案与双线叙事")

    # Left: 1985 Macau Historical Archives Dossier holding the 3 matched in-game portraits!
    lx, ly, lw, lh = 0.84, 1.26, 6.22, 5.26
    dos_p7 = nine_slice_rgba(PROP_DIR / "prop_dossier_rgba.png", lw, lh, "p7_dossier_622x526", 0.18, 0.22, 0.20, 0.14)
    slide.shapes.add_picture(str(dos_p7), Inches(lx), Inches(ly), Inches(lw), Inches(lh))
    add_textbox(slide, lx + 0.26, ly + 0.16, 2.02, 0.34, "核心人物关系档案", size_pt=12.5, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # EXACT in-game dialogue portraits from assets/ui/*_expressions_v10.png at IDENTICAL scale!
    p_dawen = ensure_ingame_circular_portrait(ROOT / "assets" / "ui" / "dawen_expressions_v10.png", "dawen", (17, 33, 82), cell_col=0)
    p_jiamin = ensure_ingame_circular_portrait(ROOT / "assets" / "ui" / "jiamin_expressions_v10.png", "jiamin", (17, 33, 82), cell_col=0)
    p_zihao = ensure_ingame_circular_portrait(ROOT / "assets" / "ui" / "ahhao_expressions_v10.png", "zihao", (141, 31, 25), cell_col=0)

    # Clean relationship connectors behind circular medallions
    add_rect(slide, lx + 1.80, ly + 1.38, 2.60, 0.036, fill=INK_COBALT)
    add_rect(slide, lx + 4.74, ly + 2.52, 0.036, 0.94, fill=INK_CRIMSON)
    add_rect(slide, lx + 3.80, ly + 3.43, 0.976, 0.036, fill=INK_CRIMSON)

    av = 1.40
    slide.shapes.add_picture(str(p_dawen), Inches(lx + 0.68), Inches(ly + 0.68), Inches(av), Inches(av))
    slide.shapes.add_picture(str(p_jiamin), Inches(lx + 4.04), Inches(ly + 0.68), Inches(av), Inches(av))
    slide.shapes.add_picture(str(p_zihao), Inches(lx + 2.36), Inches(ly + 2.74), Inches(av), Inches(av))

    add_textbox(slide, lx + 0.36, ly + 2.12, 2.04, 0.34, "陈大文（主角）", size_pt=14.5, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
    add_textbox(slide, lx + 3.72, ly + 2.12, 2.04, 0.34, "黄嘉敏（女友）", size_pt=14.5, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
    add_textbox(slide, lx + 1.76, ly + 4.18, 2.60, 0.34, "黄梓豪（嘉敏亲弟）", size_pt=14.5, color=INK_CRIMSON, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)

    # Stamped relationship tags
    add_rect(slide, lx + 2.66, ly + 1.20, 0.88, 0.34, fill=INK_COBALT)
    add_textbox(slide, lx + 2.66, ly + 1.22, 0.88, 0.30, "恋人", size_pt=13.0, color=INK_WALL, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_rect(slide, lx + 4.24, ly + 2.80, 1.00, 0.34, fill=INK_CRIMSON)
    add_textbox(slide, lx + 4.24, ly + 2.82, 1.00, 0.30, "亲姐弟", size_pt=13.0, color=INK_WALL, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # Right: Real Macau CTT Vintage Postcard explaining the Dual-Thread Story Structure (明线 + 暗线)!
    rx, ry, rw, rh = 7.26, 1.26, 5.22, 5.26
    pc_arc = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", rw, rh, "p7_arc_postcard", 0.14, 0.22, 0.20, 0.14)
    slide.shapes.add_picture(str(pc_arc), Inches(rx), Inches(ry), Inches(rw), Inches(rh))

    add_textbox(slide, rx + 0.38, ry + 0.40, rw - 0.76, 0.44, "明暗双线叙事结构", size_pt=21.5, color=INK_COBALT, bold=True, ea_font=FONT_SERIF)
    add_rect(slide, rx + 0.40, ry + 0.90, 1.60, 0.025, fill=INK_CRIMSON)

    threads = [
        ("明线 · 寻亲逃生", "三人原本来澳门过周末，入夜老楼骤变——\n黄梓豪挡门遇害、黄嘉敏下落不明，\n陈大文沿着女友沿途留下的记号一路追寻。", INK_COBALT),
        ("暗线 · 都市传说与旧案", "在寻人过程中，将大三巴秘道、松山防空洞、\n旧肉铺、33 路末班车与石屎夹层串成同一宗\n旧案，层层查明背后真正的原因。", INK_CRIMSON),
    ]
    ty = ry + 1.14
    for title_t, body_t, col in threads:
        add_rect(slide, rx + 0.38, ty + 0.06, 0.07, 0.32, fill=col)
        add_textbox(slide, rx + 0.54, ty, rw - 0.92, 0.40, title_t, size_pt=17.5, color=col, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, rx + 0.42, ty + 0.46, rw - 0.84, 1.22, body_t, size_pt=13.5, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF, line_spacing=1.38)
        ty += 1.90

    set_notes(
        slide,
        """【P7｜人物关系档案与双线叙事】主讲：李丞渊 ｜ 18 秒（累计 2:44）
▶ 顺畅口语稿：
  故事围着三个人转：主角陈大文、女友黄嘉敏，还有她亲弟弟黄梓豪。我们做了明暗双线——明线是入夜出事后，大文顺着嘉敏留下的记号一路找人；暗线则是在找人的过程中，把五段澳门怪谈串成同一宗旧案，一层层查明背后真正的原因。
▶ 衔接下页：「全游戏一共七关，我两句话带大家走一遍——」[按翻页 → 进 P8]""",
    )


def build_p8(prs: Presentation) -> None:
    """P8 (NEW): Full 7-Chapter Horizontal Timeline Part 1 (Prologue + Ch1 + Ch2 + Ch3 -> flows to P9!)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 8, active_stage=1, title="全七章故事主线 ① · 旧城入局（1–4 关）")

    # Continuous horizontal golden timeline rail running right off to the continuation edge!
    rail_y = 1.66
    add_rect(slide, 0.84, rail_y, 11.76, 0.045, fill=INK_LAMP)
    arr_r = ensure_arrow_graphic("right", (242, 184, 99), "p8_cont")

    chapters = [
        ("序章", "福荣旧影", "老唐楼怪谈起端", IMG_ROOT / "03_七章核心场景与机关" / "01_序章_福荣旧酒店304室与铁床光影.png", "老楼入夜骤变，\n从 304 暗门脱身"),
        ("第一章", "牌坊地宫", "传说 · 大三巴地下秘道", IMG_ROOT / "03_七章核心场景与机关" / "03_第一章_大三巴地宫证物与年代档案.png", "潜入大三巴地宫，\n搜集证据查去向"),
        ("第二章", "松山断香", "地标 · 防空洞与99级鬼阶", IMG_ROOT / "03_七章核心场景与机关" / "04_第二章_松山防空洞锁门与油壶机关.png", "夜探松山防空洞，\n破九十九级鬼阶"),
        ("第三章", "骨肉长楼", "传说 · 大关斜巷旧肉铺", IMG_ROOT / "03_七章核心场景与机关" / "06_第三章_大关斜巷旧肉铺椭圆抠图血盆柜台.png", "闯入大关旧肉铺，\n躲屠夫解杆秤逃生"),
    ]

    cw, ch, gap = 2.68, 4.46, 0.30
    cx, cy = 0.84, 1.98
    pc_ch = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", cw, ch, "p8_ch_card", 0.14, 0.22, 0.20, 0.14)

    for idx, (ch_no, ch_name, legend_tag, img_p, desc) in enumerate(chapters):
        # Node dot & chapter pill right on top timeline rail!
        nx = cx + cw / 2
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(nx - 0.11), Inches(rail_y - 0.09), Inches(0.22), Inches(0.22))
        dot.fill.solid()
        dot.fill.fore_color.rgb = INK_CRIMSON if idx == 0 else INK_LAMP
        dot.line.color.rgb = INK_WALL
        dot.line.width = Pt(1.8)
        add_textbox(slide, cx + 0.10, 1.24, cw - 0.20, 0.32, ch_no, size_pt=14.0, color=INK_LAMP, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)

        slide.shapes.add_picture(str(pc_ch), Inches(cx), Inches(cy), Inches(cw), Inches(ch))
        # Crisp 16:9 chapter gameplay still
        iw, ih = cw - 0.44, (cw - 0.44) * 9 / 16
        p_im = make_framed_media(img_p, iw, ih, f"p8_ch_{idx}", border_style="archival")
        slide.shapes.add_picture(str(p_im), Inches(cx + 0.22), Inches(cy + 0.30), Inches(iw), Inches(ih))

        add_textbox(slide, cx + 0.20, cy + 1.66, cw - 0.40, 0.40, ch_name, size_pt=19.5, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
        # Urban legend pill
        add_rect(slide, cx + 0.22, cy + 2.12, cw - 0.44, 0.34, fill=RGBColor(0xE8, 0xDB, 0xC3), border=INK_CRIMSON, border_pt=0.8, rounded=True, radius=0.14)
        add_textbox(slide, cx + 0.22, cy + 2.13, cw - 0.44, 0.32, legend_tag, size_pt=10.6, color=INK_CRIMSON, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(slide, cx + 0.22, cy + 2.76, cw - 0.44, 1.20, desc, size_pt=13.6, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.45)

        if idx < 3:
            slide.shapes.add_picture(str(arr_r), Inches(cx + cw + 0.02), Inches(cy + 1.98), Inches(0.26), Inches(0.26))
        cx += cw + gap

    # Right continuation cue placed cleanly in top-right title band (ZERO overlap with 第三章!)
    add_rect(slide, 10.48, 0.66, 2.02, 0.38, fill=RGBColor(0x28, 0x1A, 0x16), border=INK_LAMP, border_pt=1.0, rounded=True, radius=0.20)
    add_textbox(slide, 10.50, 0.67, 1.98, 0.36, "主线续接下页 →", size_pt=11.5, color=INK_LAMP, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    set_notes(
        slide,
        """【P8｜全七章故事主线 ①（1–4 关）】主讲：李丞渊 ｜ 12 秒（累计 2:56）
▶ 顺畅口语稿（与 P9 连成一句话，不停顿！）：
  前四关从老唐楼 304 暗门逃生开始，一路穿过大三巴地宫、松山防空洞和九十九级鬼阶，追到大关旧肉铺——
▶ [不停顿直接按翻页 → 进 P9]""",
    )


def build_p9(prs: Presentation) -> None:
    """P9 (NEW): Full 7-Chapter Horizontal Timeline Part 2 (Ch4 + Ch5 + Final Ch -> Explicit 3-Way Fork into 3 Endings!)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 9, active_stage=1, title="全七章故事主线 ② · 终局分岔（5–7 关）")

    # Left continuation rail flowing cleanly from P8 across Ch4 -> Ch5 -> Final Ch!
    rail_y = 1.66
    add_rect(slide, 0.72, rail_y, 8.76, 0.045, fill=INK_LAMP)
    # Continuation badge placed cleanly in top-right title band (ZERO overlap with 第四章!)
    add_rect(slide, 10.22, 0.66, 2.28, 0.38, fill=RGBColor(0x28, 0x1A, 0x16), border=INK_LAMP, border_pt=1.0, rounded=True, radius=0.20)
    add_textbox(slide, 10.24, 0.67, 2.24, 0.36, "→ 承接上页 1–4 关", size_pt=11.5, color=INK_LAMP, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    arr_r = ensure_arrow_graphic("right", (242, 184, 99), "p9_cont")

    chapters = [
        ("第四章", "诡夜末班", "怪谈 · 33 路末班车", IMG_ROOT / "03_七章核心场景与机关" / "09_第四章_33路异象3_报站屏枉死坡.png", "搭 33 路末班车，\n识破异象冲出迷雾"),
        ("第五章", "黑沙溯潮", "地标 · 黑沙海滩与工事", IMG_ROOT / "03_七章核心场景与机关" / "13_第五章_黑沙海滩潮线三证物与拎刀屠夫追逐.png", "赴黑沙海滩工事，\n调压退水进暗门"),
        ("最终章", "石屎筹局", "旧案 · 百利新邨夹层", IMG_ROOT / "03_七章核心场景与机关" / "14_终章_嘉敏双视角切换敲管求救.png", "双视角破门救人，\n直面终局抉择"),
    ]

    cw, ch, gap = 2.68, 4.46, 0.28
    cx, cy = 0.84, 1.98
    pc_ch = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", cw, ch, "p9_ch_card", 0.14, 0.22, 0.20, 0.14)

    for idx, (ch_no, ch_name, legend_tag, img_p, desc) in enumerate(chapters):
        nx = cx + cw / 2
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(nx - 0.11), Inches(rail_y - 0.09), Inches(0.22), Inches(0.22))
        dot.fill.solid()
        dot.fill.fore_color.rgb = INK_CRIMSON if idx == 2 else INK_LAMP
        dot.line.color.rgb = INK_WALL
        dot.line.width = Pt(1.8)
        add_textbox(slide, cx + 0.10, 1.24, cw - 0.20, 0.32, ch_no, size_pt=14.0, color=INK_LAMP, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)

        slide.shapes.add_picture(str(pc_ch), Inches(cx), Inches(cy), Inches(cw), Inches(ch))
        iw, ih = cw - 0.44, (cw - 0.44) * 9 / 16
        p_im = make_framed_media(img_p, iw, ih, f"p9_ch_{idx}", border_style="archival")
        slide.shapes.add_picture(str(p_im), Inches(cx + 0.22), Inches(cy + 0.30), Inches(iw), Inches(ih))

        add_textbox(slide, cx + 0.20, cy + 1.66, cw - 0.40, 0.40, ch_name, size_pt=19.5, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
        add_rect(slide, cx + 0.22, cy + 2.12, cw - 0.44, 0.34, fill=RGBColor(0xE8, 0xDB, 0xC3), border=INK_CRIMSON, border_pt=0.8, rounded=True, radius=0.14)
        add_textbox(slide, cx + 0.22, cy + 2.13, cw - 0.44, 0.32, legend_tag, size_pt=10.6, color=INK_CRIMSON, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(slide, cx + 0.22, cy + 2.76, cw - 0.44, 1.20, desc, size_pt=13.6, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.45)

        if idx < 2:
            slide.shapes.add_picture(str(arr_r), Inches(cx + cw + 0.01), Inches(cy + 1.98), Inches(0.26), Inches(0.26))
        cx += cw + gap

    # Explicit 3-Way Fork branching cleanly from Final Chapter right edge into the 3 Endings!
    # Vertical fork trunk at x=9.76, horizontal stub from x=9.44..9.76 at y=4.21, 3 branches to x=10.08!
    add_rect(slide, 9.46, 4.19, 0.34, 0.045, fill=INK_LAMP)
    add_rect(slide, 9.78, 2.54, 0.045, 3.34, fill=INK_LAMP)

    fork_targets = [
        (2.04, "结局一 · 迷失闭环", "轻信假门里的「亲人」", INK_CRIMSON),
        (3.66, "结局二 · 残缺生还", "救出嘉敏，真相未明", INK_COBALT),
        (5.28, "结局三 · 破晓真章", "集齐证据，真相大白", RGBColor(0x1E, 0x56, 0x3C)),
    ]
    plq_sm = nine_slice_rgba(PROP_DIR / "prop_plaque_flat_rgba.png", 2.48, 1.12, "p9_fork_plaque", 0.14, 0.14, 0.22, 0.22)
    for fy, ettl, esub, col in fork_targets:
        mid_y = fy + 0.56
        add_rect(slide, 9.80, mid_y - 0.022, 0.28, 0.045, fill=INK_LAMP)
        slide.shapes.add_picture(str(plq_sm), Inches(10.06), Inches(fy), Inches(2.48), Inches(1.12))
        add_textbox(slide, 10.22, fy + 0.18, 2.16, 0.36, ettl, size_pt=14.2, color=col, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
        add_textbox(slide, 10.22, fy + 0.58, 2.16, 0.36, esub, size_pt=11.0, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)

    set_notes(
        slide,
        """【P9｜全七章故事主线 ②（5–7 关 → 终局分三叉）】主讲：李丞渊 ｜ 13 秒（累计 3:09）
▶ 顺畅口语稿：
  紧接着搭 33 路末班车冲到黑沙海滩调压退水，最后钻进百利新邨夹层，双视角破门救人——
▶ 衔接下页：「而你前面怎么选、证据收没收齐，直接把故事劈成三条结局！」[按翻页 → 进 P10]""",
    )


def build_p10(prs: Presentation) -> None:
    """P10 (formerly P8): Three Endings — Character-Inclusive 16:9 Proper-Ratio Screenshots + Colloquial Plain Copy."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 10, active_stage=1, title="三大结局分支")

    # Official clean UI-free 16:9 Ending CGs: Crimson Loop -> Blue Pre-Dawn -> Golden Sunrise + Sepia Archive Photo
    endings = [
        (
            "終\n章\n·\n壹",
            "结局一 · 迷失闭环",
            "轻信假门里的「亲人」\n永远困在无限循环的假象里",
            ROOT / "assets" / "ui" / "ending_missing_v10.png",
            None,
            INK_CRIMSON,
        ),
        (
            "終\n章\n·\n貳",
            "结局二 · 残缺生还",
            "成功把嘉敏救了出来\n但所有旧案真相仍下落不明",
            ROOT / "assets" / "ui" / "ending_escape_v10.png",
            None,
            INK_COBALT,
        ),
        (
            "終\n章\n·\n參",
            "结局三 · 破晓真章",
            "集齐全部关键证据救出亲人\n让尘封旧案彻底真相大白",
            ROOT / "assets" / "ui" / "ending_truth_v10.png",
            None,
            INK_COBALT,
        ),
    ]

    p_tkt = PROP_DIR / "prop_ticket_rgba.png"
    cw, ch, gap = 3.74, 5.14, 0.22
    cx, cy = 0.84, 1.34

    for idx, (stub_v, etitle, edesc, img_p, cbox, accent) in enumerate(endings):
        slide.shapes.add_picture(str(p_tkt), Inches(cx), Inches(cy), Inches(cw), Inches(ch))
        add_textbox(slide, cx + 0.12, cy + 1.24, 0.44, 2.80, stub_v, size_pt=13.5, color=INK_TICKET, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.28)
        add_textbox(slide, cx + 0.80, cy + 0.54, 2.62, 0.54, etitle, size_pt=17.5, color=accent, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

        # Clean 16:9 ratio (2.38" x 1.35") centered safely inside the red ticket inner frame (ZERO overhang!)
        iw, ih = 2.38, 1.35
        p_end = make_framed_media(img_p, iw, ih, f"p10_end_{idx}", crop_box=cbox, mode="cover", border_style="archival")
        slide.shapes.add_picture(str(p_end), Inches(cx + 0.93), Inches(cy + 1.60), Inches(iw), Inches(ih))

        add_textbox(slide, cx + 0.78, cy + 3.42, 2.66, 1.04, edesc, size_pt=13.6, color=INK_SEPIA_SUB, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.42)
        cx += cw + gap

    set_notes(
        slide,
        """【P10｜三大结局分支】主讲：李丞渊 ｜ 18 秒（累计 3:27）
▶ 顺畅口语稿：
  看大屏这三张结局图，光看色调一眼就分得清：暗红是轻信假门里的「亲人」，永远困死循环；冷蓝是救出了嘉敏，但旧案真相还是没查明；只有集齐全部证据，才能迎来暖金的破晓真章。
▶ 衔接下页：「讲到这，估计有老师会好奇：你们几个学生，怎么做出这么多精细 2D 房间、而且不穿模不卡死的？」[按翻页 → 进 P11]""",
    )


def build_p11(prs: Presentation) -> None:
    """P11 (formerly P9): Tech ① — NO BLUE CARDS! Warm 1985 Dossier + Rigorous 32px Furniture/Walkable Grid + Plain Concrete Examples."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 11, active_stage=2, title="AI 地图接口规约与切格管线", accent_bar=INK_LAMP)

    # Left: Warm 1985 Macau Archival Dossier (ZERO blue!) holding the rigorous Room 304 collision/walkable diagram!
    lx, ly, lw, lh = 0.84, 1.26, 6.26, 5.26
    dos_left = nine_slice_rgba(PROP_DIR / "prop_dossier_rgba.png", lw, lh, "p11_dos_left", 0.18, 0.22, 0.20, 0.14)
    slide.shapes.add_picture(str(dos_left), Inches(lx), Inches(ly), Inches(lw), Inches(lh))
    add_textbox(slide, lx + 0.24, ly + 0.16, 2.16, 0.34, "304 房地图规约实测", size_pt=12.2, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    p_grid = make_framed_media(V4_MEDIA / "p11_room304_grid_strict.png", 5.56, 3.13, "p11_strict_grid", border_style="archival", dpi=200)
    slide.shapes.add_picture(str(p_grid), Inches(lx + 0.35), Inches(ly + 0.64), Inches(5.56), Inches(3.13))

    tb_leg = slide.shapes.add_textbox(Inches(lx + 0.40), Inches(ly + 3.92), Inches(lw - 0.80), Inches(1.06))
    tf = tb_leg.text_frame
    tf.word_wrap = True
    add_rich_paragraph(
        tf,
        [
            ("■ ", 13.5, RGBColor(0x1D, 0x7A, 0x9E), True, FONT_SANS, None),
            ("只保留可走区域的 32px 格子   ", 13.0, INK_ESPRESSO, True, FONT_SANS, FONT_NUM),
            ("■ ", 13.5, RGBColor(0xC9, 0x8F, 0x00), True, FONT_SANS, None),
            ("可行走边界黄线\n", 13.0, INK_ESPRESSO, True, FONT_SANS, FONT_NUM),
            ("■ ", 13.5, INK_CRIMSON, True, FONT_SANS, None),
            ("每件家具独立红框（严禁穿模）  ", 13.0, INK_ESPRESSO, True, FONT_SANS, FONT_NUM),
            ("■ ", 13.5, RGBColor(0x1E, 0x7E, 0x52), True, FONT_SANS, None),
            ("门洞传送点", 13.0, INK_ESPRESSO, True, FONT_SANS, FONT_NUM),
        ],
        line_spacing=1.50,
        first=True,
    )

    # Right: 3 Stacked Warm Macau Postcard Slips with Concrete, Plain, Judge-Friendly Examples (ZERO raw Godot jargon!)
    stages = [
        ("01", "先画好「规矩」再出图", "每做一个房间都提前定死门开在哪、衣柜和铁床占哪几格，AI 只按坐标画无光底图，不会画歪。"),
        ("02", "自动切格划清哪里能走", "程序把整图切成 20×12 小方格，自动挖掉所有红框家具占的位置，只在黄线范围内让人走动。"),
        ("03", "画面、撞墙、挡光分开管", "比如游戏里推开铁床露出暗门，只需挪开铁床这一块判定，人立刻能走过去、灯光也照得进。"),
    ]
    rw, rh, rgap = 5.20, 1.56, 0.28
    pc_step = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", rw, rh, "p11_step_pc", 0.12, 0.20, 0.22, 0.16)
    arr_d = ensure_arrow_graphic("down", (242, 184, 99), "p11_down")
    ry = 1.26
    for idx, (num, stitle, sdesc) in enumerate(stages):
        slide.shapes.add_picture(str(pc_step), Inches(7.28), Inches(ry), Inches(rw), Inches(rh))
        add_textbox(slide, 7.56, ry + 0.22, 0.52, 0.42, num, size_pt=21.0, color=INK_CRIMSON, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
        add_textbox(slide, 8.12, ry + 0.22, 4.10, 0.36, stitle, size_pt=17.5, color=INK_COBALT, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, 8.12, ry + 0.62, 4.10, 0.76, sdesc, size_pt=12.4, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, line_spacing=1.30)
        if idx < 2:
            slide.shapes.add_picture(str(arr_d), Inches(9.72), Inches(ry + rh + 0.01), Inches(0.26), Inches(0.26))
        ry += rh + rgap

    set_notes(
        slide,
        """【P11｜程序技术 ①：AI 地图接口规约与切格管线】主讲：李丞渊 ｜ 22 秒（累计 3:49）
▶ 顺畅口语稿：
  秘密就在这：我们用 AI 辅助出图，但绝不让 AI 乱画。看左边 304 房，每做一个房间先按 32 像素定死门洞和家具位置，每件家具套红框、不能走的格子全挖掉，画面、撞墙和挡光彻底分开管——比如推开铁床露暗门，只要挪开铁床那一块判定，人立刻能走、光也照得进，绝不会错位。
▶ 衔接下页：「而且底图本身完全不带光，还直接解锁了下一页的大招——」[按翻页 → 进 P12]""",
    )


def build_p12(prs: Presentation) -> None:
    """P12 (formerly P10): Tech ② — NO BLUE CARDS! Warm 1985 Archival Dossiers + Self-Explanatory Visual Flashlight Occlusion Diagram."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 12, active_stage=2, title="实时灯光滤镜与手电遮挡原理", accent_bar=INK_LAMP)

    cw, ch, cy = 5.68, 5.26, 1.26
    dos_half = nine_slice_rgba(PROP_DIR / "prop_dossier_rgba.png", cw, ch, "p12_dos_half", 0.18, 0.22, 0.20, 0.14)

    # Left Dossier: 1 Unlit Image -> 3 Real-Time Atmosphere States! (All text kept strictly inside y = cy+0.68..4.52, ZERO eyelet overlap!)
    lx = 0.84
    slide.shapes.add_picture(str(dos_half), Inches(lx), Inches(cy), Inches(cw), Inches(ch))
    add_textbox(slide, lx + 0.22, cy + 0.15, 2.04, 0.34, "一图三用 · 动态滤镜", size_pt=12.0, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(slide, lx + 0.36, cy + 0.68, cw - 0.72, 0.36, "一张无光底图，实时切出三种氛围", size_pt=17.2, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)

    p_raw = make_framed_media(ROOT / "assets" / "tilesets" / "room304_011.png", 2.92, 1.64, "p12_raw", border_style="archival")
    slide.shapes.add_picture(str(p_raw), Inches(lx + (cw - 2.92) / 2), Inches(cy + 1.08), Inches(2.92), Inches(1.64))
    add_textbox(slide, lx + 0.36, cy + 2.74, cw - 0.72, 0.26, "↓   算法实时叠加不同灯光滤镜   ↓", size_pt=12.0, color=INK_CRIMSON, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)

    p_norm, p_dark, p_red = ensure_three_lighting_states()
    sw, sh_im = 1.50, 0.84
    sx = lx + 0.44
    for s_lbl, s_path in (("正常暖光", p_norm), ("停电冷暗", p_dark), ("危险红警", p_red)):
        slide.shapes.add_picture(str(make_framed_media(s_path, sw, sh_im, f"p12_{s_lbl}", border_style="archival")), Inches(sx), Inches(cy + 3.04), Inches(sw), Inches(sh_im))
        add_textbox(slide, sx, cy + 3.90, sw, 0.24, s_lbl, size_pt=11.5, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)
        sx += sw + 0.15
    add_textbox(slide, lx + 0.40, cy + 4.18, cw - 0.80, 0.36, "画 1 张无光底图叠滤镜跑 3 态 · 省 2/3 美术作图量", size_pt=12.0, color=INK_SEPIA_SUB, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, align=PP_ALIGN.CENTER)

    # Right Dossier: Crystal-Clear Illustrated Flashlight Fan-Filter & Occlusion Diagram! (Strictly above bottom eyelet!)
    rx = 6.82
    slide.shapes.add_picture(str(dos_half), Inches(rx), Inches(cy), Inches(cw), Inches(ch))
    add_textbox(slide, rx + 0.22, cy + 0.15, 2.04, 0.34, "手电光照与挡光原理", size_pt=12.0, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(slide, rx + 0.36, cy + 0.68, cw - 0.72, 0.36, "扇形滤镜照亮 ＋ 遇家具自动遮光", size_pt=17.2, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)

    p_diag = make_framed_media(V4_MEDIA / "p12_flashlight_occlusion_diagram.png", 4.54, 2.55, "p12_diag", border_style="archival", dpi=200)
    slide.shapes.add_picture(str(p_diag), Inches(rx + (cw - 4.54) / 2), Inches(cy + 1.08), Inches(4.54), Inches(2.55))

    tb_alg = slide.shapes.add_textbox(Inches(rx + 0.42), Inches(cy + 3.70), Inches(cw - 0.84), Inches(0.84))
    tf_a = tb_alg.text_frame
    tf_a.word_wrap = True
    add_rich_paragraph(
        tf_a,
        [
            ("① 扇形照亮：", 11.8, INK_CRIMSON, True, FONT_SANS, None),
            ("开手电给前方扇形区叠亮光滤镜；", 11.5, INK_ESPRESSO, True, FONT_SERIF, None),
        ],
        line_spacing=1.26,
        space_after_pt=4,
        first=True,
    )
    add_rich_paragraph(
        tf_a,
        [
            ("② 实时裁影：", 11.8, INK_COBALT, True, FONT_SANS, None),
            ("光线碰到红框家具即消去背后光，形成真实阴影。", 11.5, INK_ESPRESSO, True, FONT_SERIF, None),
        ],
        line_spacing=1.26,
        first=False,
    )

    set_notes(
        slide,
        """【P12｜程序技术 ②：实时灯光滤镜与手电遮挡原理】主讲：李丞渊 ｜ 19 秒（累计 4:08）
▶ 顺畅口语稿：
  左边，一张底图叠算法滤镜，实时切出正常、停电、红警三种氛围，直接省下三分之二画图量；右边手电也一样直观——给前方扇形叠亮光，光线一碰到红框家具就自动消掉后面那截，实时阴影一下就有了。
▶ 衔接下页：「技术架子搭稳了，怎么让玩家一眼觉得『这就是澳门』？先看美术——」[按翻页 → 进 P13]""",
    )


def build_p13(prs: Presentation) -> None:
    """P13 (formerly P11): Art Design — Honest Real-Photo Sources + Clean Graphic Arrows + 3 Realistic Close-Ups."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 13, active_stage=3, title="美术设计 · 实景 1:1 还原与拟真特写", accent_bar=INK_LAMP)

    pairs = [
        ("大三巴牌坊", "网络实景参考", ROOT / "docs" / "user_references" / "macau_landmarks" / "stpaul_night_cc.jpg", ROOT / "assets" / "ui" / "menu_macau_026.png", (0.45, 0.0, 1.0, 0.90), "p13_stpaul"),
        ("松山防空洞", "团队亲赴实景探访", ROOT / "docs" / "user_references" / "2026-11-09_bunker" / "user_field_photo_group_at_entrance.jpg", ROOT / "assets" / "tilesets" / "bunker_entrance_2d_019.png", None, "p13_bunker"),
        ("路环黑沙海滩", "网络实景参考", ROOT / "docs" / "user_references" / "macau_landmarks" / "hacsa_night_cc.jpg", ROOT / "assets" / "tilesets" / "hacsa_beach_038.png", None, "p13_hacsa"),
    ]

    cw, ch, gap = 2.58, 5.20, 0.16
    cx, cy = 0.84, 1.30
    pc_art = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", cw, ch, "p13_postcard", 0.14, 0.24, 0.22, 0.14)
    arr_d = ensure_arrow_graphic("down", (141, 31, 25), "p13_down")

    for place, src_lbl, real_p, pix_p, pix_crop, tag in pairs:
        slide.shapes.add_picture(str(pc_art), Inches(cx), Inches(cy), Inches(cw), Inches(ch))
        add_textbox(slide, cx + 0.16, cy + 0.24, cw - 0.32, 0.36, place, size_pt=16.5, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)

        iw, ih = cw - 0.46, 1.48
        p_r = make_framed_media(real_p, iw, ih, f"{tag}_real", border_style="archival")
        p_g = make_framed_media(pix_p, iw, ih, f"{tag}_pix", crop_box=pix_crop, border_style="archival")
        slide.shapes.add_picture(str(p_r), Inches(cx + 0.23), Inches(cy + 0.68), Inches(iw), Inches(ih))

        # Honest source caption + crisp custom graphic chevron arrow!
        add_textbox(slide, cx + 0.16, cy + 2.20, cw - 0.32, 0.24, src_lbl, size_pt=10.8, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)
        slide.shapes.add_picture(str(arr_d), Inches(cx + cw / 2 - 0.13), Inches(cy + 2.45), Inches(0.26), Inches(0.26))

        slide.shapes.add_picture(str(p_g), Inches(cx + 0.23), Inches(cy + 2.76), Inches(iw), Inches(ih))
        add_textbox(slide, cx + 0.16, cy + 4.30, cw - 0.32, 0.28, "1:1 像素还原", size_pt=11.8, color=INK_COBALT, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, align=PP_ALIGN.CENTER)
        cx += cw + gap

    # Right Highlight: 1985 Dossier showcasing 3 Realistic Close-Ups (1 image + 1 short line each!)
    rx, rw = 9.08, 3.42
    dos_cl = nine_slice_rgba(PROP_DIR / "prop_dossier_rgba.png", rw, ch, "p13_closeup_dossier", 0.20, 0.24, 0.20, 0.14)
    slide.shapes.add_picture(str(dos_cl), Inches(rx), Inches(cy), Inches(rw), Inches(ch))
    add_textbox(slide, rx + 0.18, cy + 0.15, 1.30, 0.32, "拟真特写", size_pt=11.8, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # Keep outer dossier geometry unchanged; showcase 2 enlarged, 100% uncropped close-ups safely inside y=1.96..5.72 (Valve already has big GIF on P6!)
    p_ctm = make_framed_media(
        IMG_ROOT / "02_核心UI与系统展示" / "07_CTM投币公用电话拨号盘.png",
        1.84,
        1.55,
        "p13_cl_ctm_v2",
        crop_box=(0.24, 0.02, 0.76, 0.80),
        mode="cover",
        border_style="archival",
        dpi=240,
    )
    slide.shapes.add_picture(str(p_ctm), Inches(rx + (rw - 1.84) / 2), Inches(cy + 0.66), Inches(1.84), Inches(1.55))
    add_textbox(slide, rx + 0.24, cy + 2.23, rw - 0.48, 0.24, "CTM 投币电话盘", size_pt=12.4, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, align=PP_ALIGN.CENTER)

    p_phone = make_framed_media(
        IMG_ROOT / "02_核心UI与系统展示" / "02_高拟真手机终端界面.png",
        1.00,
        1.63,
        "p13_cl_phone_v2",
        crop_box=(0.330, 0.0, 0.670, 1.0),
        mode="cover",
        border_style="archival",
        dpi=240,
    )
    slide.shapes.add_picture(str(p_phone), Inches(rx + (rw - 1.00) / 2), Inches(cy + 2.53), Inches(1.00), Inches(1.63))
    add_textbox(slide, rx + 0.24, cy + 4.18, rw - 0.48, 0.24, "高拟真手机终端", size_pt=12.4, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, align=PP_ALIGN.CENTER)

    set_notes(
        slide,
        """【P13｜美术设计 · 实景 1:1 还原与拟真特写】主讲：李丞渊 ｜ 18 秒（累计 4:26）
▶ 顺畅口语稿：
  大三巴和黑沙海滩我们对照实景做了 1:1 像素还原，中间松山防空洞更是我们自己亲身去现场探访还原的；右边大地图保持复古像素，一交互就切高精实物特写——CTM 投币电话盘和拟真手机，老澳门的质感一下就立住了。
▶ 衔接下页：「眼睛看到了澳门，耳朵也得跟上——这页我不吹，直接放给老师听！」[按翻页，手放鼠标准备点播]""",
    )


def build_p14(prs: Presentation, embed_media: bool, media_jobs: list[dict]) -> None:
    """P14 (formerly P12): Audio Design — 4 Click-to-Play Embedded MP4 Videos (Bus 4-Lang, Stacked Before/After Cantonese Qwen+Seed-VC, Butcher Opera PiP)!"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 14, active_stage=3, title="声音设计 · 现场视听对比", accent_bar=INK_LAMP)

    cw, ch, cy = 3.74, 5.20, 1.30

    def add_click_video(slide_obj, mp4_p: Path, poster_p: Path, x: float, y: float, w: float, h: float):
        add_rect(slide_obj, x - 0.04, y - 0.04, w + 0.08, h + 0.08, fill=RGBColor(0x12, 0x1E, 0x2A), border=INK_COBALT, border_pt=1.0)
        if embed_media and mp4_p.exists():
            media_jobs.append({
                "slide_idx": 14,
                "kind": "video",
                "path": str(mp4_p.resolve()),
                "poster": str(poster_p.resolve()),
                "x_pt": x * 72.0,
                "y_pt": y * 72.0,
                "w_pt": w * 72.0,
                "h_pt": h * 72.0,
                "autoplay": False,  # Click-to-play during presentation!
            })
        else:
            slide_obj.shapes.add_picture(str(poster_p), Inches(x), Inches(y), Inches(w), Inches(h))

    # 1. Left: Pre-2011 Macau Bus Stop Plate — Bus 33 Animation + 4-Language Broadcast Video!
    bus_tall = nine_slice_rgba(PROP_DIR / "prop_bus_rgba.png", cw, ch, "p14_bus_tall", 0.25, 0.14, 0.28, 0.16)
    slide.shapes.add_picture(str(bus_tall), Inches(0.84), Inches(cy), Inches(cw), Inches(ch))
    add_textbox(slide, 1.62, cy + 0.24, 2.60, 0.38, "33 路 · 四语报站", size_pt=14.8, color=INK_WALL, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(slide, 1.08, cy + 1.04, 3.26, 0.44, "澳门巴士四语播报", size_pt=19.0, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
    add_textbox(slide, 1.08, cy + 1.54, 3.26, 0.72, "还原澳门巴士最经典的四语报站\n是每个澳门人心目中的共同记忆", size_pt=12.4, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.34)
    add_click_video(slide, V4_MEDIA / "p14_bus_4lang.mp4", V4_MEDIA / "p14_bus_poster.png", 1.18, cy + 2.48, 3.06, 1.72)
    add_textbox(slide, 1.18, cy + 4.30, 3.06, 0.32, "点击视频试听车厢四语播报", size_pt=11.5, color=INK_COBALT, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)

    # 2. Middle: 1985 Archival Dossier — Stacked Top/Bottom Video Comparison (Cleanly inside frame & above bottom eyelet!)
    slide.shapes.add_picture(str(PROP_DIR / "prop_dossier_rgba.png"), Inches(4.80), Inches(cy), Inches(cw), Inches(ch))
    add_textbox(slide, 5.02, cy + 0.15, 1.48, 0.32, "粤语调教对比", size_pt=11.8, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(slide, 5.04, cy + 0.66, 3.26, 0.34, "千问大模型 ＋ Seed-VC 调教", size_pt=14.6, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, align=PP_ALIGN.CENTER)

    # Top video: Early garbled Mandarin-mixed robotic AI Cantonese
    add_textbox(slide, 5.14, cy + 1.04, 3.06, 0.24, "▲ 早期串音（混普通话 · 机械 AI 味）", size_pt=10.6, color=INK_CRIMSON, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)
    add_click_video(slide, V4_MEDIA / "p14_cantonese_before.mp4", V4_MEDIA / "p14_before_poster.png", 5.48, cy + 1.32, 2.38, 1.34)

    # Bottom video: Tuned authentic Macau Cantonese (directly BELOW early garbled, safely above eyelet!)
    add_textbox(slide, 5.14, cy + 2.76, 3.06, 0.24, "▼ 调校终版（地道澳门粤语）", size_pt=10.6, color=INK_COBALT, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)
    add_click_video(slide, V4_MEDIA / "p14_cantonese_after.mp4", V4_MEDIA / "p14_after_poster.png", 5.48, cy + 3.04, 2.38, 1.34)

    # 3. Right: Wing Lok Opera Ticket — Butcher Shop + Cantonese Opera Stage PiP Video (Crisply centered inside red frame!)
    slide.shapes.add_picture(str(PROP_DIR / "prop_ticket_rgba.png"), Inches(8.76), Inches(cy), Inches(cw), Inches(ch))
    add_textbox(slide, 8.88, cy + 1.08, 0.44, 3.10, "永\n樂\n戲\n院\n·\n夜\n場", size_pt=12.8, color=INK_TICKET, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.22)
    add_textbox(slide, 9.56, cy + 0.56, 2.66, 0.52, "《蝴蝶梦》老粤剧", size_pt=18.2, color=INK_TICKET, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(slide, 9.56, cy + 1.32, 2.66, 0.90, "在旧肉铺房间响起经典老粤剧，\n把澳门独有的戏曲文化自然\n带进游戏里。", size_pt=12.2, color=INK_SEPIA_SUB, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.34)
    add_click_video(slide, V4_MEDIA / "p14_opera_pip.mp4", V4_MEDIA / "p14_opera_poster.png", 9.66, cy + 2.52, 2.46, 1.38)
    add_textbox(slide, 9.58, cy + 4.06, 2.62, 0.34, "点击播放肉铺画中画粤剧", size_pt=11.2, color=INK_TICKET, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)

    set_notes(
        slide,
        """【P14｜声音设计 · 4 段点击试听高潮】主讲：李丞渊 ｜ 30 秒（累计 4:56，每段只播 2–2.5 秒！）
▶ 顺畅口语稿 + 鼠标点播节奏：
  • 先听一段刻在澳门人 DNA 里的巴士四语报站——（点左视频播 2.5s）
  • 游戏里全粤语配音我们用的是千问大模型加 Seed-VC。最开始调出来简直没法听，普通话串音、满满 AI 机械味——（点中上视频播 2s，微笑看评委）——后来把我们自己录的粤语干声喂进去反复调，才变成现在这种地道澳门粤语——（点中下视频播 2.5s）
  • 甚至旧肉铺里还飘着经典老粤剧《蝴蝶梦》——（点右视频播 2s）
▶ 衔接下页：「听完这些，老师可能以为我们做了好几个月——」[按翻页 → 进 P15]""",
    )


def build_p15(prs: Presentation) -> None:
    """P15 (formerly P13): Project Journey (~20 Days!) — 3D Island Bug GIF -> 2D Game, Folklore Doc Screenshot, Iteration & Cantonese Training."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 15, active_stage=4, title="项目开发历程 · 约 20 天敏捷落地", accent_bar=INK_LAMP)

    # Top-right compact timeline badge highlighting ~20-day sprint
    add_rect(slide, 9.38, 0.66, 3.12, 0.40, fill=RGBColor(0x28, 0x1A, 0x16), border=INK_LAMP, border_pt=1.0, rounded=True, radius=0.22)
    add_textbox(slide, 9.42, 0.68, 3.04, 0.36, "11 月 9 日推倒重做 → 11 月底完赛", size_pt=11.5, color=INK_LAMP, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    x_starts = [0.84, 3.78, 6.72, 9.66]
    dw, dh, sy = 2.84, 5.14, 1.34
    dos_tall = nine_slice_rgba(PROP_DIR / "prop_dossier_rgba.png", dw, dh, "p15_dos_tall", 0.22, 0.24, 0.20, 0.14)
    arr_r = ensure_arrow_graphic("right", (141, 31, 25), "p15_arrow")

    # Card 1: 弃坑 3D -> 2D (Real 2s looping 3D island bug GIF -> arrow -> 《澳诡实录》!)
    sx = x_starts[0]
    slide.shapes.add_picture(str(dos_tall), Inches(sx), Inches(sy), Inches(dw), Inches(dh))
    add_textbox(slide, sx + 0.16, sy + 0.14, 1.12, 0.30, "01 弃坑转向", size_pt=11.2, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(slide, sx + 0.22, sy + 0.64, dw - 0.44, 0.38, "3D 止损转 2D", size_pt=17.5, color=INK_CRIMSON, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, align=PP_ALIGN.CENTER)

    # Side-by-side: 3D island bug looping GIF -> arrow -> 2D game!
    g_w, g_h = 0.96, 1.56
    add_rect(slide, sx + 0.24, sy + 1.14, g_w + 0.06, g_h + 0.06, fill=RGBColor(0x16, 0x1A, 0x20), border=INK_CRIMSON, border_pt=1.0)
    slide.shapes.add_picture(str(V4_MEDIA / "p15_island_bug.gif"), Inches(sx + 0.27), Inches(sy + 1.17), Inches(g_w), Inches(g_h))
    slide.shapes.add_picture(str(arr_r), Inches(sx + 1.30), Inches(sy + 1.82), Inches(0.24), Inches(0.24))
    p_now = make_framed_media(ROOT / "assets" / "ui" / "menu_macau_026.png", 0.98, 1.56, "p15_now_2d_v2", crop_box=(0.48, 0.04, 0.98, 0.96), border_style="archival")
    slide.shapes.add_picture(str(p_now), Inches(sx + 1.58), Inches(sy + 1.17), Inches(0.98), Inches(1.56))
    add_textbox(slide, sx + 0.22, sy + 2.86, dw - 0.44, 1.80, "前期 3D 海岛原型一堆\nBug 改不完，11 月 9 日\n果断止损转向 2D 赛道，\n立项《澳诡实录》。", size_pt=12.4, color=INK_SEPIA_SUB, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, align=PP_ALIGN.CENTER, line_spacing=1.38)

    # Card 2: 搜罗资料 (Real folklore research doc screenshot — NO "AI 辅助画风细节"!)
    sx = x_starts[1]
    slide.shapes.add_picture(str(dos_tall), Inches(sx), Inches(sy), Inches(dw), Inches(dh))
    add_textbox(slide, sx + 0.16, sy + 0.14, 1.12, 0.30, "02 搜罗资料", size_pt=11.2, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(slide, sx + 0.22, sy + 0.64, dw - 0.44, 0.38, "考据澳门怪谈", size_pt=17.5, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
    p_doc = make_framed_media(V4_MEDIA / "p15_folklore_doc.png", 2.36, 1.56, "p15_doc_shot", border_style="archival")
    slide.shapes.add_picture(str(p_doc), Inches(sx + 0.24), Inches(sy + 1.17), Inches(2.36), Inches(1.56))
    add_textbox(slide, sx + 0.22, sy + 2.86, dw - 0.44, 1.80, "翻查澳门历史资料与\n都市传说，整理成完整\n调研文档，把真实地标\n与恐怖故事扎实串起。", size_pt=12.4, color=INK_SEPIA_SUB, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.38)

    # Card 3: 搭建关卡与反复试玩打磨
    sx = x_starts[2]
    slide.shapes.add_picture(str(dos_tall), Inches(sx), Inches(sy), Inches(dw), Inches(dh))
    add_textbox(slide, sx + 0.16, sy + 0.14, 1.12, 0.30, "03 关卡打磨", size_pt=11.2, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(slide, sx + 0.22, sy + 0.64, dw - 0.44, 0.38, "搭关卡 · 揪 Bug", size_pt=17.5, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
    p_lvl = make_framed_media(IMG_ROOT / "03_七章核心场景与机关" / "11_第四章_33路红色铜铃拉铃退后门操作.png", 2.36, 1.56, "p15_lvl_shot", border_style="archival")
    slide.shapes.add_picture(str(p_lvl), Inches(sx + 0.24), Inches(sy + 1.17), Inches(2.36), Inches(1.56))
    add_textbox(slide, sx + 0.22, sy + 2.86, dw - 0.44, 1.80, "把精力集中在叙事、\n恐怖解谜与游玩流畅度，\n让不同玩家反复试玩、\n揪出各种 Bug 逐步修通。", size_pt=12.4, color=INK_SEPIA_SUB, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.38)

    # Card 4: 注入澳门文化 & 粤语配音破圈
    sx = x_starts[3]
    slide.shapes.add_picture(str(dos_tall), Inches(sx), Inches(sy), Inches(dw), Inches(dh))
    add_textbox(slide, sx + 0.16, sy + 0.14, 1.12, 0.30, "04 文化破圈", size_pt=11.2, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(slide, sx + 0.22, sy + 0.64, dw - 0.44, 0.38, "注入文化与粤语", size_pt=17.5, color=INK_CRIMSON, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
    p_cul = make_framed_media(IMG_ROOT / "01_官方宣传图" / "03_拟真手机与16枚澳门见闻图鉴.png", 2.36, 1.56, "p15_cul_shot", border_style="archival")
    slide.shapes.add_picture(str(p_cul), Inches(sx + 0.24), Inches(sy + 1.17), Inches(2.36), Inches(1.56))
    add_textbox(slide, sx + 0.22, sy + 2.86, dw - 0.44, 1.80, "借恐怖游戏讲好澳门故\n事，让玩家边玩边懂澳\n门；初期真人试录干声\n喂给 AI 训练出地道粤语。", size_pt=12.4, color=INK_SEPIA_SUB, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.38)

    set_notes(
        slide,
        """【P15｜开发历程 · 20 天反转交棒（★唯一递麦）】主讲：李丞渊 ｜ 23 秒（累计 5:19）
▶ 顺畅口语稿：
  其实从 11 月 9 号推倒重做到月底完赛，满打满算也就 20 天！最开始我们做了个 3D 海岛原型，像左图动图那样满屏 Bug 改到崩溃，咬牙砍掉转 2D；接着查资料考据澳门怪谈、搭关卡找人反复盲玩揪 Bug，最后把文化和粤语灌进去，才磨出今天这个版本。
▶ 交棒递麦：「但这 20 天肯定不是我一个人熬出来的——下面把话筒交给我的搭档洪鈿琰，聊聊我们五个老同学的分工，以及这款游戏对我们的意义！」[按翻页，微笑递麦]""",
    )


def build_p16(prs: Presentation) -> None:
    """P16 (formerly P14): Team Roles — 2 Enlarged Detailed Speaker Cards (李丞渊 & 洪鈿琰) + 1 Combined Clear Card (胡允贤 · 梁怀智 · 黄俊斌)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 16, active_stage=5, title="团队分工 · 菜農子弟", accent_bar=INK_LAMP)

    # Top Row: 2 LARGE, Detailed Macau Vintage Postcards with Plain Language + Visual Thumbnails!
    tw, th, ty = 5.66, 3.24, 1.28
    pc_big = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", tw, th, "p16_big_pc", 0.12, 0.20, 0.20, 0.14)

    # Card A: 李丞渊 (Clean non-UI thumbnail + zero orphan line wraps!)
    lx = 0.84
    slide.shapes.add_picture(str(pc_big), Inches(lx), Inches(ty), Inches(tw), Inches(th))
    p_li = make_framed_media(ROOT / "assets" / "tilesets" / "room304_011.png", 1.84, 2.30, "p16_li_pic_v2", anchor=(0.55, 0.5), border_style="archival")
    slide.shapes.add_picture(str(p_li), Inches(lx + 0.30), Inches(ty + 0.46), Inches(1.84), Inches(2.30))
    add_textbox(slide, lx + 2.30, ty + 0.40, 3.08, 0.44, "李丞渊", size_pt=23.5, color=INK_COBALT, bold=True, ea_font=FONT_SERIF)
    add_textbox(slide, lx + 2.30, ty + 0.86, 3.08, 0.32, "主创负责人 · 游戏实现与搭建", size_pt=12.2, color=INK_CRIMSON, bold=True, ea_font=FONT_SANS)
    add_rect(slide, lx + 2.30, ty + 1.22, 2.86, 0.02, fill=INK_COBALT)
    add_textbox(
        slide,
        lx + 2.30,
        ty + 1.38,
        3.08,
        1.52,
        "•  剧本、关卡与机关设计\n•  程序架构与实时灯光\n•  美术整合与粤语配音",
        size_pt=13.5,
        color=INK_NAVY_SUB,
        bold=True,
        ea_font=FONT_SERIF,
        line_spacing=1.58,
    )

    # Card B: 洪鈿琰 (Clean street visual + zero orphan line wraps!)
    rx = 6.84
    slide.shapes.add_picture(str(pc_big), Inches(rx), Inches(ty), Inches(tw), Inches(th))
    p_hong = make_framed_media(ROOT / "assets" / "ui" / "menu_macau_026.png", 1.84, 2.30, "p16_hong_pic_v2", crop_box=(0.45, 0.04, 0.98, 0.96), border_style="archival")
    slide.shapes.add_picture(str(p_hong), Inches(rx + 0.30), Inches(ty + 0.46), Inches(1.84), Inches(2.30))
    add_textbox(slide, rx + 2.30, ty + 0.40, 3.08, 0.44, "洪鈿琰", size_pt=23.5, color=INK_CRIMSON, bold=True, ea_font=FONT_SERIF)
    add_textbox(slide, rx + 2.30, ty + 0.86, 3.08, 0.32, "体验打磨 · 粤语素材与文化规划", size_pt=12.2, color=INK_COBALT, bold=True, ea_font=FONT_SANS)
    add_rect(slide, rx + 2.30, ty + 1.22, 2.86, 0.02, fill=INK_CRIMSON)
    add_textbox(
        slide,
        rx + 2.30,
        ty + 1.38,
        3.08,
        1.52,
        "•  本地视角试玩打磨\n•  录制粤语干声样本\n•  文化与本土 IP 规划",
        size_pt=13.5,
        color=INK_NAVY_SUB,
        bold=True,
        ea_font=FONT_SERIF,
        line_spacing=1.58,
    )

    # Bottom Row: ONE Generous Wide Macau Postcard Card for the Other 3 Teammates (3 crisp bullets!)
    bx, by, bw, bh = 0.84, 4.74, 11.66, 1.78
    pc_bot = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", bw, bh, "p16_bot_pc", 0.12, 0.16, 0.22, 0.18)
    slide.shapes.add_picture(str(pc_bot), Inches(bx), Inches(by), Inches(bw), Inches(bh))

    add_textbox(slide, bx + 0.44, by + 0.34, 3.40, 0.44, "胡允贤 · 梁怀智 · 黄俊斌", size_pt=19.5, color=INK_COBALT, bold=True, ea_font=FONT_SERIF)
    add_textbox(slide, bx + 0.44, by + 0.84, 3.40, 0.36, "核心协作成员 · 粤语审核与盲玩试玩", size_pt=11.8, color=INK_CRIMSON, bold=True, ea_font=FONT_SANS)
    add_rect(slide, bx + 4.00, by + 0.36, 0.024, 1.04, fill=RGBColor(0x9C, 0x84, 0x62))
    add_textbox(
        slide,
        bx + 4.26,
        by + 0.22,
        7.04,
        1.30,
        "•  粤语口音审核与台词校对\n•  多轮盲玩试玩与 Bug 排查\n•  画面细节与游玩节奏把关",
        size_pt=13.2,
        color=INK_NAVY_SUB,
        bold=True,
        ea_font=FONT_SERIF,
        valign=MSO_ANCHOR.MIDDLE,
        line_spacing=1.36,
    )

    set_notes(
        slide,
        """【P16｜团队分工 · 快速笼统带过】主讲：洪鈿琰 ｜ 12 秒（累计 5:31）
▶ 顺畅口语稿（微笑接麦，干脆利落）：
  各位老师好，我是洪鈿琰。我们五个人分工很明确：李丞渊把程序、剧本关卡和音画全部落地；我负责站在澳门本地人视角反复挑刺打磨、录早期粤语干声和后续文化规划；胡允贤、梁怀智、黄俊斌三位老友全程帮我们校对粤语、反复盲玩测 Bug、把关细节。
▶ [按翻页 → 进 P17]""",
    )


def build_p17(prs: Presentation) -> None:
    """P17 (NEW Split Slide 1 of 2): 澳门本土 IP 规划 — Official 何小涌 Photo + 16-Almanac Cloud Travel + Sino-Portuguese Sequel."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 17, active_stage=5, title="澳门本土 IP 规划", accent_bar=INK_LAMP)

    # Left: 1985 Archival Dossier with 3 crisp, natural IP planning points
    lx, ly, lw, lh = 0.84, 1.28, 6.00, 5.24
    dos_ip = nine_slice_rgba(PROP_DIR / "prop_dossier_rgba.png", lw, lh, "p17_ip_dos", 0.18, 0.22, 0.20, 0.14)
    slide.shapes.add_picture(str(dos_ip), Inches(lx), Inches(ly), Inches(lw), Inches(lh))
    add_textbox(slide, lx + 0.22, ly + 0.15, 2.04, 0.34, "未来延展路线", size_pt=12.0, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    ip_pts = [
        ("01", "校友启发 · 立足专业展示家乡", "受母校学长「何小涌」启发，将身边事物\n与专业结合，成为向外展示家乡的方式。"),
        ("02", "打破刻板印象 · 用游戏走近视野", "不止「1+4」政策转型，技术人才也能用游\n戏破圈——这也是加入 16 枚真实图鉴的用意。"),
        ("03", "图鉴之外 · 中葡文化续作延展", "图鉴并不代表全部，后续将把澳门最具特\n色的中葡交融文化，继续以游戏方式呈现。"),
    ]
    iy = ly + 0.72
    for idx, (num, it, idesc) in enumerate(ip_pts):
        add_textbox(slide, lx + 0.42, iy, 0.56, 0.40, num, size_pt=21.0, color=INK_CRIMSON if idx == 0 else INK_COBALT, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
        add_textbox(slide, lx + 1.04, iy, lw - 1.46, 0.38, it, size_pt=17.2, color=INK_ESPRESSO, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM)
        add_textbox(slide, lx + 1.04, iy + 0.42, lw - 1.46, 0.68, idesc, size_pt=13.0, color=INK_SEPIA_SUB, bold=True, ea_font=FONT_SERIF, latin_font=FONT_NUM, line_spacing=1.34)
        if idx < 2:
            add_rect(slide, lx + 0.46, iy + 1.14, lw - 0.92, 0.015, fill=RGBColor(0xA6, 0x90, 0x6E))
        iy += 1.24

    # Right: Visual Showcase Postcard holding 3 matching images (Official 何小涌 + 16-Almanac + Real Senado Square Sino-Portuguese Photo)!
    rx, ry, rw, rh = 7.06, 1.28, 5.44, 5.24
    pc_vis = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", rw, rh, "p17_vis_pc", 0.14, 0.22, 0.20, 0.14)
    slide.shapes.add_picture(str(pc_vis), Inches(rx), Inches(ry), Inches(rw), Inches(rh))

    # Top-left: Official gov.mo 何小涌 at Taipa Houses!
    p_hxc = make_framed_media(V4_MEDIA / "hexiaochong" / "taipa_1.jpg", 2.26, 2.66, "p17_hxc", anchor=(0.5, 0.35), border_style="archival")
    slide.shapes.add_picture(str(p_hxc), Inches(rx + 0.32), Inches(ry + 0.38), Inches(2.26), Inches(2.66))
    add_textbox(slide, rx + 0.32, ry + 3.10, 2.26, 0.32, "标杆：校友原创「何小涌」", size_pt=11.4, color=INK_COBALT, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)

    # Top-right: 16-Almanac in-game UI for 「云上旅行」!
    p_alm = make_framed_media(IMG_ROOT / "02_核心UI与系统展示" / "03_16枚澳门见闻成就图鉴实机.png", 2.42, 1.36, "p17_alm16", border_style="archival")
    slide.shapes.add_picture(str(p_alm), Inches(rx + 2.70), Inches(ry + 0.38), Inches(2.42), Inches(1.36))
    add_textbox(slide, rx + 2.70, ry + 1.78, 2.42, 0.28, "16 处图鉴 · 云上逛澳门", size_pt=11.0, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)

    # Mid-right: Real Macau Sino-Portuguese architecture photo (Senado Square at night, Public Domain)
    p_seq = make_framed_media(ROOT / "docs" / "user_references" / "macau_landmarks" / "senado_square_pd.jpg", 2.42, 1.36, "p17_seq_senado", anchor=(0.5, 0.52), border_style="archival")
    slide.shapes.add_picture(str(p_seq), Inches(rx + 2.70), Inches(ry + 2.14), Inches(2.42), Inches(1.36))
    add_textbox(slide, rx + 2.70, ry + 3.54, 2.42, 0.28, "中葡交融 · 议事亭前地实景", size_pt=11.0, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)

    # Bottom caption band inside right postcard
    add_rect(slide, rx + 0.36, ry + 3.94, rw - 0.72, 0.02, fill=INK_CRIMSON)
    add_textbox(slide, rx + 0.36, ry + 4.08, rw - 0.72, 0.80, "以技术人才的方式打破刻板印象，\n借游戏把真实立体的澳门带进大家视野。", size_pt=13.2, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, line_spacing=1.38)

    set_notes(
        slide,
        """【P17｜澳门本土 IP 规划（团队展望）】主讲：洪鈿琰 ｜ 27 秒（累计 5:58）
▶ 顺畅口语稿（洪鈿琰原稿）：
  接下来聊聊团队展望。受母校学长「何小涌」的启发，我们想把身边熟悉的事物与专业结合，变成一个向外展示自己、展示家乡的方式。
  另外，现在的澳门迫切需要转型，需要向外界去打破刻板印象。除了「1+4」政策以外，难道技术人才就不能用自己的方式去打破吗？不是的，我们可以通过游戏走进大家的视野——这也是我们在游戏中加入 16 枚真实图鉴的用意。
  当然，图鉴并不代表全部，后续我们会把澳门最具特色的中葡文化，继续以游戏的方式呈现出来。
▶ [按翻页 → 进 P18]""",
    )


def build_p18(prs: Presentation) -> None:
    """P18 (NEW Split Slide 2 of 2): 这部作品对我们 5 个人的意义 — Heartfelt Emotional Climax!"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    apply_content_chrome(slide, 18, active_stage=5, title="这部作品对我们 5 个人的意义", accent_bar=INK_LAMP)

    # Left: Warm Macau CTT Postcard framing golden dawn & Macau street memory!
    lx, ly, lw, lh = 0.84, 1.28, 5.26, 5.22
    pc_mem = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", lw, lh, "p18_mem_pc", 0.14, 0.22, 0.20, 0.14)
    slide.shapes.add_picture(str(pc_mem), Inches(lx), Inches(ly), Inches(lw), Inches(lh))

    p_mem1 = make_framed_media(IMG_ROOT / "01_官方宣传图" / "01_封面宣传图.png", lw - 0.72, 2.22, "p18_mem_cover_v2", border_style="archival")
    slide.shapes.add_picture(str(p_mem1), Inches(lx + 0.36), Inches(ly + 0.36), Inches(lw - 0.72), Inches(2.22))

    p_mem2 = make_framed_media(ROOT / "assets" / "ui" / "ending_truth_v10.png", lw - 0.72, 1.62, "p18_mem_dawn_v3", crop_box=(0.0, 0.06, 1.0, 0.94), anchor=(0.5, 0.45), border_style="archival")
    slide.shapes.add_picture(str(p_mem2), Inches(lx + 0.36), Inches(ly + 2.74), Inches(lw - 0.72), Inches(1.62))
    add_textbox(slide, lx + 0.36, ly + 4.46, lw - 0.72, 0.32, "把记忆中的老澳门，永远留存进游戏里", size_pt=12.4, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)

    # Right: Warm 1985 Archival Dossier holding the heartfelt message & closing quote (Safely above brass eyelet!)
    rx, ry, rw, rh = 6.34, 1.28, 6.16, 5.22
    dos_h = nine_slice_rgba(PROP_DIR / "prop_dossier_rgba.png", rw, rh, "p18_heart_dos", 0.18, 0.22, 0.20, 0.14)
    slide.shapes.add_picture(str(dos_h), Inches(rx), Inches(ry), Inches(rw), Inches(rh))
    add_textbox(slide, rx + 0.22, ry + 0.15, 2.18, 0.34, "写给家乡的青春答卷", size_pt=12.0, color=INK_ESPRESSO, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    story_blocks = [
        ("长于澳门，异地重聚", "我们小组都成长于澳门，也很喜欢打游戏。\n来到内地升学之后，我们想念彼此，也深深想念着澳门。"),
        ("留住正在消逝的日常", "我们意识到时代在飞速发展，许多习以为常的街景与声音\n或许不久后便会消失——想趁现在把它们留在游戏里。"),
    ]
    sy = ry + 0.72
    for st, sb in story_blocks:
        add_rect(slide, rx + 0.44, sy + 0.06, 0.07, 0.30, fill=INK_CRIMSON)
        add_textbox(slide, rx + 0.60, sy, rw - 1.04, 0.36, st, size_pt=17.5, color=INK_COBALT, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, rx + 0.46, sy + 0.40, rw - 0.92, 0.96, sb, size_pt=13.2, color=INK_SEPIA_SUB, bold=True, ea_font=FONT_SERIF, line_spacing=1.38)
        sy += 1.42

    # Highlighted Climax Quote Box lifted safely ABOVE the bottom brass eyelet!
    add_rect(slide, rx + 0.44, ry + 3.56, rw - 0.88, 0.94, fill=RGBColor(0xE8, 0xDB, 0xC2), border=INK_CRIMSON, border_pt=1.2, rounded=True, radius=0.08)
    add_textbox(
        slide,
        rx + 0.50,
        ry + 3.62,
        rw - 1.00,
        0.82,
        "「这不仅是我们小组的记忆，也是我们这代澳门人的记忆，\n借游戏之手，带大家看看我们生活着的澳门。」",
        size_pt=13.2,
        color=INK_CRIMSON,
        bold=True,
        ea_font=FONT_SERIF,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
        line_spacing=1.38,
    )

    set_notes(
        slide,
        """【P18｜这部作品对我们 5 个人的意义（情感高潮）】主讲：洪鈿琰 ｜ 27 秒（累计 6:25）
▶ 顺畅口语稿（放慢语速，真诚走心）：
  最后谈谈这部作品对于我们团队的意义。我们小组都长于澳门，也很喜欢打游戏；到内地升学后，我们想念彼此，也想念着澳门。
  我们意识到时代的飞速发展，许多习以为常的东西将在不久之后消失。所以这不仅仅是我们小组的记忆，也是我们这代澳门人的记忆——借游戏之手，带大家看看我们生活着的澳门。
▶ [按翻页 → 进 P19]""",
    )


def build_p19(prs: Presentation, qr_path: Path) -> None:
    """P19 (formerly P16): Closing — Matching Subtle-3D Wall-Blended Ceramic Street Plaque + Integrated Brass Plate + QR Postcard."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.shapes.add_picture(str(PROP_DIR / "bg_c3_cover.png"), Inches(0), Inches(0), SLIDE_W, SLIDE_H)

    # Left: Matching P1 Subtle-3D Wall-Blended 《俾利喇街》 Plaque + Integrated Brass Plate!
    px, py, pw, ph = 0.84, 1.18, 6.72, 4.18
    slide.shapes.add_picture(str(PROP_DIR / "prop_plaque_cover_rgba.png"), Inches(px), Inches(py), Inches(pw), Inches(ph))
    add_textbox(slide, px + 0.56, py + 0.94, pw - 1.12, 1.06, "感谢各位聆听", size_pt=46.0, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, letter_spacing_pt=2.0)
    add_rect(slide, px + 2.16, py + 2.22, 2.40, 0.025, fill=INK_CRIMSON)
    add_textbox(slide, px + 0.56, py + 2.46, pw - 1.12, 0.48, "敬请各位评委老师批评指正", size_pt=19.5, color=INK_NAVY_SUB, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)

    bx, by, bw, bh = 1.12, 5.26, 6.16, 0.98
    slide.shapes.add_picture(str(ensure_brass_nameplate(bw, bh, "p19_team")), Inches(bx), Inches(by), Inches(bw), Inches(bh))
    add_textbox(slide, bx + 0.24, by + 0.12, bw - 0.48, 0.38, "菜 農 子 弟   ·   《澳诡实录》", size_pt=18.0, color=INK_WALL, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER)
    add_textbox(slide, bx + 0.24, by + 0.54, bw - 0.48, 0.30, "李丞渊  ·  洪鈿琰  ·  胡允贤  ·  梁怀智  ·  黄俊斌", size_pt=12.0, color=INK_LAMP, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)

    # Right: Real Macau CTT Vintage Postcard holding the clean QR code (User approved!)
    qx, qy, qw, qh = 8.46, 1.46, 3.80, 4.56
    pc_qr = nine_slice_rgba(PROP_DIR / "prop_postcard_rgba.png", qw, qh, "p19_qr_postcard", 0.14, 0.24, 0.20, 0.14)
    slide.shapes.add_picture(str(pc_qr), Inches(qx), Inches(qy), Inches(qw), Inches(qh))

    qr_s = 2.52
    add_rect(slide, qx + (qw - qr_s) / 2 - 0.06, qy + 0.64 - 0.06, qr_s + 0.12, qr_s + 0.12, fill=RGBColor(0xD8, 0xD0, 0xBE), border=INK_COBALT, border_pt=1.5)
    slide.shapes.add_picture(str(qr_path), Inches(qx + (qw - qr_s) / 2), Inches(qy + 0.64), Inches(qr_s), Inches(qr_s))
    add_textbox(slide, qx + 0.24, qy + 3.46, qw - 0.48, 0.56, "现在掏出手机即可扫码游玩", size_pt=15.5, color=INK_COBALT, bold=True, ea_font=FONT_SERIF, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_textbox(slide, 11.72, 6.66, 0.82, 0.24, f"{TOTAL_SLIDES:02d} / {TOTAL_SLIDES:02d}", size_pt=10.0, color=INK_MUTED, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM, align=PP_ALIGN.RIGHT)

    set_notes(
        slide,
        """【P19｜致谢与扫码游玩】主讲：洪鈿琰 ｜ 9 秒（累计 6:34，稳留 26 秒安全缓冲！）
▶ 结束语（手势引向大屏右侧二维码）：
  「谢谢各位评委老师的聆听！现在掏出手机扫屏幕右侧二维码就能直接试玩，敬请各位老师批评指正！」
▶ [停留在 P19，两人齐向评委致意鞠躬]""",
    )


# ---------------------------------------------------------------------------
# PowerPoint COM Post-Processor: ZERO Animations, Native MP4 Embed + Fonts + PNG Export
# ---------------------------------------------------------------------------

def postprocess_in_powerpoint(
    raw_pptx_path: Path,
    final_pptx_path: Path,
    media_jobs: list[dict],
    png_dir: Path | None = None,
    pdf_path: Path | None = None,
) -> None:
    """Embed P2 auto-play MP4 + P14 4 click-to-play MP4s, embed TrueType fonts, export PNG — ZERO transitions/animations!"""
    if final_pptx_path.exists():
        final_pptx_path.unlink()

    cfg_path = V3_CACHE / "com_postprocess_cfg_v4.json"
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

    ps_script = V3_CACHE / "run_com_postprocess_v4.ps1"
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

  foreach ($job in $cfg.media_jobs) {
    $slide = $pres.Slides.Item([int]$job.slide_idx)
    $m = $slide.Shapes.AddMediaObject2($job.path, $false, $true, [single]$job.x_pt, [single]$job.y_pt, [single]$job.w_pt, [single]$job.h_pt)
    if ($job.kind -eq 'video') {
      if ($job.poster -and (Test-Path $job.poster)) {
        $m.MediaFormat.SetDisplayPictureFromFile($job.poster)
      }
      # Re-apply exact dimensions AFTER SetDisplayPictureFromFile!
      $m.LockAspectRatio = 0
      $m.Left   = [single]$job.x_pt
      $m.Top    = [single]$job.y_pt
      $m.Width  = [single]$job.w_pt
      $m.Height = [single]$job.h_pt
      $m.AnimationSettings.PlaySettings.HideWhileNotPlaying = 0

      if ($job.autoplay -eq $true) {
        $m.AnimationSettings.PlaySettings.PlayOnEntry = -1
        $seq = $slide.TimeLine.MainSequence
        for ($ei = $seq.Count; $ei -ge 1; $ei--) {
          $e = $seq.Item($ei)
          if ($e.Shape.Id -eq $m.Id) { $e.Delete() }
        }
        $vEff = $seq.AddEffect($m, 83, 0, 2) # Auto-play on entering P2
        $vEff.Timing.TriggerDelayTime = 0.05
      } else {
        # Click-to-play video (P14): do NOT auto-play on slide entry; explicitly ensure interactive click-trigger!
        $m.AnimationSettings.PlaySettings.PlayOnEntry = 0
        $seq = $slide.TimeLine.MainSequence
        for ($ei = $seq.Count; $ei -ge 1; $ei--) {
          $e = $seq.Item($ei)
          if ($e.Shape.Id -eq $m.Id) { $e.Delete() }
        }
        $iSeq = $slide.TimeLine.InteractiveSequences.Add()
        $iSeq.AddTriggerEffect($m, 84, 0, 1, $m) | Out-Null # msoAnimEffectMediaTogglePause on clicking itself
      }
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
    parser = argparse.ArgumentParser(description="Build V4 19-slide Style C3 Real-Macau-Props Finals PPTX (ZERO animations).")
    parser.add_argument("--embed-media", action="store_true", help="Embed finished P2 59.5s MP4 & P14 4 click-to-play MP4s")
    parser.add_argument("--export-png", action="store_true", help="Export 1920x1080 PNG of all 19 slides via PowerPoint")
    parser.add_argument("--export-pdf", action="store_true", help="Optional static backup PDF (normally omitted per user preference)")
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
    build_p12(prs)
    build_p13(prs)
    build_p14(prs, embed_media=args.embed_media, media_jobs=media_jobs)
    build_p15(prs)
    build_p16(prs)
    build_p17(prs)
    build_p18(prs)
    build_p19(prs, qr_path)

    assert len(prs.slides) == TOTAL_SLIDES, f"Expected {TOTAL_SLIDES} slides, built {len(prs.slides)}"

    if args.embed_media:
        out_pptx = OUT_DIR / "《澳诡实录》终期答辩PPT_暗夜青花澳门旧物19页终版含视频_菜農子弟.pptx"
        out_pdf = OUT_DIR / "《澳诡实录》终期答辩PPT_暗夜青花澳门旧物19页静态备份_菜農子弟.pdf"
        png_dir = V3_CACHE / "preview_v4_embedded"
    else:
        out_pptx = OUT_DIR / "《澳诡实录》终期答辩PPT_暗夜青花澳门旧物19页版_菜農子弟.pptx"
        out_pdf = OUT_DIR / "《澳诡实录》终期答辩PPT_暗夜青花澳门旧物19页版_静态PDF.pdf"
        png_dir = V3_CACHE / "preview_v4_main"

    staging_pptx = V3_CACHE / "_staging_raw_v4.pptx"
    prs.save(str(staging_pptx))
    postprocess_in_powerpoint(
        staging_pptx,
        out_pptx,
        media_jobs=media_jobs,
        png_dir=png_dir if args.export_png else None,
        pdf_path=out_pdf if args.export_pdf else None,
    )

    # Hard verification inside PPTX zip archive (media, fonts, zero external links!)
    with zipfile.ZipFile(out_pptx) as zf:
        names = zf.namelist()
        mp4s = [n for n in names if n.startswith("ppt/media/") and n.lower().endswith(".mp4")]
        gifs = [n for n in names if n.startswith("ppt/media/") and n.lower().endswith(".gif")]
        fnts = [n for n in names if n.startswith("ppt/fonts/")]
        ext_links = []
        for n in names:
            if n.endswith(".rels"):
                txt = zf.read(n).decode("utf-8", errors="ignore")
                if 'TargetMode="External"' in txt:
                    ext_links.append(n)
    print(f"VERIFY ZIP: slides={TOTAL_SLIDES}, mp4={len(mp4s)}, gif={len(gifs)}, embedded_fonts={len(fnts)}, ext_links={len(ext_links)}")
    if len(gifs) < 7:
        raise RuntimeError(f"Expected >=7 gifs inside PPTX (P3x3 + P5 + P6x2 + P15 3D-bug), got gif={len(gifs)}")
    if args.embed_media and len(mp4s) < 5:
        raise RuntimeError(f"Expected 5 embedded MP4s (P2 trailer + P14 x4 videos), got mp4={len(mp4s)}")
    if ext_links:
        raise RuntimeError(f"Unexpected external media/links found: {ext_links}")

    size_mb = out_pptx.stat().st_size / (1024 * 1024)
    print(f"OK  Built {TOTAL_SLIDES}-slide V4 Style C3 PPTX ({size_mb:.2f} MB): {out_pptx}")
    if args.export_png:
        print(f"OK  Exported {TOTAL_SLIDES} PNGs to: {png_dir}")


if __name__ == "__main__":
    main()
