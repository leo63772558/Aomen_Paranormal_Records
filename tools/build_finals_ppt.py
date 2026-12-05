"""Build the 11-slide MAKERS Finals Presentation PPTX for 《澳诡实录》.

Design baseline:
- 16:9 widescreen (13.333 in x 7.5 in)
- Classic Macau dark-emerald & vintage brass editorial palette:
    BG      #0E1B16  (Deep Macau emerald matte)
    CARD    #162A22  (Floating slate-emerald card)
    CARD2   #1D362C  (Highlighted sub-card / pill)
    TITLE   #F5EEDB  (Warm ivory white, >13:1 contrast)
    BODY    #D2DCD5  (Soft celadon off-white)
    MUTED   #97ABA0  (Subtle metadata / footer)
    GOLD    #D9A84E  (Vintage brass gold accent)
    BORDER  #8C7242  (Muted brass 1pt frame stroke)
    RED     #B83B32  (Cinnabar red dramatic accent)
    CREAM   #EFE6D0  (Vintage Polaroid photo paper mat)
- Two build modes:
    1) Default (placeholder preview): Uses crisp curated HD screenshots with clean
       media-slot badges on P2 / P4 / P5 so you can inspect & tweak before video review.
    2) --embed-media: Automatically embeds the finished 50s trailer MP4 (auto-play
       full-screen on P2) and the 3 looping gameplay GIFs on P4 & P5, and optionally
       exports a static backup PDF via Microsoft PowerPoint (--export-pdf).

Usage:
    python tools/build_finals_ppt.py
    python tools/build_finals_ppt.py --embed-media --export-pdf
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Iterable

from lxml import etree
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps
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
CACHE_DIR = ROOT / "docs" / "build_reports" / "ppt_assets"

# Direct no-VPN playable URL confirmed by user
PLAY_URL = "https://aomen-paranormal-records.app.workbuddy.host/?sharecode=FGJNREVVPT"

# Palette
C_BG = RGBColor(0x0E, 0x1B, 0x16)
C_CINEMA = RGBColor(0x08, 0x10, 0x0D)
C_CARD = RGBColor(0x16, 0x2A, 0x22)
C_CARD_HI = RGBColor(0x1E, 0x38, 0x2D)
C_CARD_DARK = RGBColor(0x11, 0x21, 0x1B)
C_TITLE = RGBColor(0xF5, 0xEE, 0xDB)
C_BODY = RGBColor(0xD2, 0xDC, 0xD5)
C_MUTED = RGBColor(0x95, 0xAA, 0x9F)
C_GOLD = RGBColor(0xD9, 0xA8, 0x4E)
C_BORDER = RGBColor(0x8C, 0x72, 0x42)
C_BORDER_SOFT = RGBColor(0x4F, 0x46, 0x31)
C_RED = RGBColor(0xB8, 0x3B, 0x32)
C_RED_DARK = RGBColor(0x47, 0x1A, 0x17)
C_CREAM = RGBColor(0xED, 0xE3, 0xCC)
C_INK_DARK = RGBColor(0x14, 0x23, 0x1C)

FONT_SERIF = "Noto Serif SC"
FONT_SANS = "Noto Sans SC"
FONT_NUM = "Bahnschrift"

SLIDE_W = Inches(13.333333)
SLIDE_H = Inches(7.5)


# ---------------------------------------------------------------------------
# OpenXML helpers (fonts, shadows, transitions, video auto-play)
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
    """Apply crisp East-Asian + Latin fonts so PowerPoint never falls back to SimSun/Calibri."""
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


def set_shape_shadow(shape, blur_pt: float = 8.0, dist_pt: float = 3.0, alpha_pct: int = 42) -> None:
    """Add subtle soft drop shadow to a shape or picture."""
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
    clr = etree.SubElement(outerShdw, qn("a:srgbClr"), attrib={"val": "000000"})
    etree.SubElement(clr, qn("a:alpha"), attrib={"val": str(alpha_pct * 1000)})


def set_line_alpha(shape, alpha_pct: int) -> None:
    """Set transparency on shape stroke (e.g. 65% opacity for #8C7242 borders)."""
    ln = shape._element.spPr.find(qn("a:ln"))
    if ln is None:
        return
    solidFill = ln.find(qn("a:solidFill"))
    if solidFill is None:
        return
    clr = solidFill.find(qn("a:srgbClr"))
    if clr is None:
        return
    for old in clr.findall(qn("a:alpha")):
        clr.remove(old)
    etree.SubElement(clr, qn("a:alpha"), attrib={"val": str(alpha_pct * 1000)})


def set_fill_alpha(shape, alpha_pct: int) -> None:
    """Set opacity on solid fill of a shape."""
    solidFill = shape._element.spPr.find(qn("a:solidFill"))
    if solidFill is None:
        return
    clr = solidFill.find(qn("a:srgbClr"))
    if clr is None:
        return
    for old in clr.findall(qn("a:alpha")):
        clr.remove(old)
    etree.SubElement(clr, qn("a:alpha"), attrib={"val": str(alpha_pct * 1000)})


def add_fade_transition(slide, dur_ms: int = 350) -> None:
    """Attach clean 0.35s fade slide transition (PowerPoint + WPS friendly)."""
    sld = slide._element
    for old in sld.findall(qn("p:transition")):
        sld.remove(old)
    P14_NS = "http://schemas.microsoft.com/office/powerpoint/2010/main"
    trans = etree.Element(
        qn("p:transition"),
        attrib={"spd": "med", f"{{{P14_NS}}}dur": str(dur_ms)},
    )
    etree.SubElement(trans, qn("p:fade"))
    # Insert right after cSld (and before timing if any)
    cSld = sld.find(qn("p:cSld"))
    if cSld is not None:
        idx = list(sld).index(cSld) + 1
        sld.insert(idx, trans)
    else:
        sld.append(trans)


def configure_video_autoplay(slide, movie_shape) -> None:
    """Modify python-pptx's click-triggered video timing XML so P2 auto-plays on slide entry."""
    spid = str(movie_shape.shape_id)
    sld = slide._element
    for old in sld.findall(qn("p:timing")):
        sld.remove(old)

    timing_xml = f"""
    <p:timing xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
              xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
      <p:tnLst>
        <p:par>
          <p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">
            <p:childTnLst>
              <p:seq concurrent="1" nextAc="seek">
                <p:cTn id="2" dur="indefinite" nodeType="mainSeq">
                  <p:childTnLst>
                    <p:par>
                      <p:cTn id="3" fill="hold">
                        <p:stCondLst>
                          <p:cond delay="0"/>
                        </p:stCondLst>
                        <p:childTnLst>
                          <p:par>
                            <p:cTn id="4" fill="hold">
                              <p:stCondLst>
                                <p:cond delay="0"/>
                              </p:stCondLst>
                              <p:childTnLst>
                                <p:par>
                                  <p:cTn id="5" presetID="1" presetClass="mediacall" presetSubtype="0"
                                         fill="hold" nodeType="afterEffect">
                                    <p:stCondLst>
                                      <p:cond delay="0"/>
                                    </p:stCondLst>
                                    <p:childTnLst>
                                      <p:cmd type="call" cmd="playFrom(0.0)">
                                        <p:cBhvr>
                                          <p:cTn id="6" dur="1" fill="hold"/>
                                          <p:tgtEl>
                                            <p:spTgt spid="{spid}"/>
                                          </p:tgtEl>
                                        </p:cBhvr>
                                      </p:cmd>
                                    </p:childTnLst>
                                  </p:cTn>
                                </p:par>
                              </p:childTnLst>
                            </p:cTn>
                          </p:par>
                        </p:childTnLst>
                      </p:cTn>
                    </p:par>
                  </p:childTnLst>
                </p:cTn>
                <p:prevCondLst>
                  <p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>
                </p:prevCondLst>
                <p:nextCondLst>
                  <p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>
                </p:nextCondLst>
              </p:seq>
              <p:video>
                <p:cMediaNode vol="100000" mute="0">
                  <p:cTn id="7" fill="hold" display="0">
                    <p:stCondLst>
                      <p:cond delay="indefinite"/>
                    </p:stCondLst>
                    <p:endCondLst>
                      <p:cond evt="onStopAudio" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>
                    </p:endCondLst>
                  </p:cTn>
                  <p:tgtEl>
                    <p:spTgt spid="{spid}"/>
                  </p:tgtEl>
                </p:cMediaNode>
              </p:video>
            </p:childTnLst>
          </p:cTn>
        </p:par>
      </p:tnLst>
    </p:timing>
    """
    sld.append(etree.fromstring(timing_xml.encode("utf-8")))


def set_slide_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def set_notes(slide, text: str) -> None:
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = text.strip()


# ---------------------------------------------------------------------------
# Visual helper asset generation (Pillow + qrcode -> CACHE_DIR)
# ---------------------------------------------------------------------------

def ensure_qr_image() -> Path:
    """Generate high-error-correction crisp scannable QR code for the no-VPN URL."""
    out = CACHE_DIR / "qr_workbuddy_play.png"
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=14,
        border=3,
    )
    qr.add_data(PLAY_URL)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0A1410", back_color="#FFFFFF").convert("RGB")
    img.save(out, "PNG")
    return out


def ensure_azulejo_watermark() -> Path:
    """Generate subtle 8% opacity Portuguese Azulejo geometric corner tile watermark."""
    out = CACHE_DIR / "azulejo_watermark.png"
    size = 760
    tile = 190
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    cobalt = (82, 148, 224, 215)
    ivory = (232, 240, 250, 165)

    for gx in range(0, size, tile):
        for gy in range(0, size, tile):
            cx, cy = gx + tile // 2, gy + tile // 2
            r1 = tile * 0.44
            r2 = tile * 0.24
            # Outer square & diamond lattice
            draw.rectangle([gx + 6, gy + 6, gx + tile - 6, gy + tile - 6], outline=ivory, width=2)
            diamond = [(cx, gy + 12), (gx + tile - 12, cy), (cx, gy + tile - 12), (gx + 12, cy)]
            draw.polygon(diamond, outline=cobalt, width=3)
            # 8-pointed Azulejo rosette star
            pts = []
            for k in range(16):
                ang = k * math.pi / 8.0
                rr = r1 if k % 2 == 0 else r2
                pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
            draw.polygon(pts, outline=cobalt, width=3)
            # Inner medallions & corner petals
            draw.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], outline=ivory, width=2)
            draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=cobalt)
            for ox, oy in ((gx, gy), (gx + tile, gy), (gx, gy + tile), (gx + tile, gy + tile)):
                draw.ellipse([ox - 26, oy - 26, ox + 26, oy + 26], outline=cobalt, width=2)

    # Apply smooth corner radial falloff (strongest at top-right, fading cleanly to 0)
    alpha_mask = Image.new("L", (size, size), 0)
    px = alpha_mask.load()
    for y in range(size):
        for x in range(size):
            # Distance from top-right corner (size, 0)
            dx = (size - x) / size
            dy = y / size
            d = math.hypot(dx, dy)
            fade = max(0.0, 1.0 - d * 1.08) ** 1.65
            px[x, y] = int(fade * 24)  # ~9.4% peak alpha -> ultra-refined subtle watermark

    r, g, b, a = canvas.split()
    # Combine original stroke alpha with radial fade
    out_a = Image.new("L", (size, size), 0)
    a_px, m_px, oa_px = a.load(), alpha_mask.load(), out_a.load()
    for y in range(size):
        for x in range(size):
            oa_px[x, y] = (a_px[x, y] * m_px[x, y]) // 255
    result = Image.merge("RGBA", (r, g, b, out_a))
    result.save(out, "PNG")
    return out


def ensure_cover_scrim() -> Path:
    """Create directional left + bottom dark emerald scrim for P1 hero readability."""
    out = CACHE_DIR / "cover_scrim.png"
    w, h = 1600, 900
    left_a = []
    for x in range(w):
        nx = x / w
        if nx <= 0.30:
            left_a.append(0.86)
        elif nx <= 0.66:
            t = min(1.0, max(0.0, (nx - 0.30) / 0.36))
            left_a.append(0.86 * ((1.0 - t) ** 1.5))
        else:
            left_a.append(0.0)
    bot_a = [0.62 * (max(0.0, (y / h - 0.72) / 0.28) ** 1.3) for y in range(h)]

    img = Image.new("RGBA", (w, h), (14, 27, 22, 0))
    px = img.load()
    for y in range(h):
        ba = bot_a[y]
        for x in range(w):
            a = min(0.92, max(left_a[x], ba))
            px[x, y] = (14, 27, 22, int(a * 255))
    img.save(out, "PNG")
    return out


def ensure_p2_cinema_poster() -> Path:
    """Build moody 16:9 poster backdrop for P2 (used both as placeholder and video poster)."""
    out = CACHE_DIR / "p2_cinema_poster.png"
    src = IMG_ROOT / "01_官方宣传图" / "04_33路末班车与潜行光影.png"
    im = Image.open(src).convert("RGB")
    im = ImageOps.fit(im, (1600, 900), method=Image.Resampling.LANCZOS)
    im = ImageEnhance.Brightness(im).enhance(0.38)
    im = ImageEnhance.Contrast(im).enhance(1.12)
    # Subtle dark radial vignette
    vig = Image.new("RGBA", (1600, 900), (8, 16, 13, 0))
    vpx = vig.load()
    for y in range(900):
        dy = (y - 450) / 450
        for x in range(1600):
            dx = (x - 800) / 800
            d = min(1.0, math.hypot(dx * 0.88, dy) ** 1.45)
            vpx[x, y] = (8, 16, 13, int(d * 185))
    comp = Image.alpha_composite(im.convert("RGBA"), vig).convert("RGB")
    comp.save(out, "PNG")
    return out


def fit_image(
    src_path: Path,
    target_w_in: float,
    target_h_in: float,
    tag: str,
    anchor: tuple[float, float] = (0.5, 0.5),
    mode: str = "cover",
    dpi: int = 180,
    bg_color: tuple[int, int, int] = (11, 20, 16),
    crop_box: tuple[float, float, float, float] | None = None,
) -> Path:
    """Pre-fit image cleanly to exact frame aspect ratio with zero stretching."""
    out = CACHE_DIR / f"fit_{tag}.png"
    tw = max(64, int(round(target_w_in * dpi)))
    th = max(64, int(round(target_h_in * dpi)))
    im = Image.open(src_path).convert("RGB")
    if crop_box is not None:
        w, h = im.size
        im = im.crop((int(crop_box[0] * w), int(crop_box[1] * h), int(crop_box[2] * w), int(crop_box[3] * h)))
    if mode == "cover":
        fitted = ImageOps.fit(im, (tw, th), method=Image.Resampling.LANCZOS, centering=anchor)
    else:
        im.thumbnail((tw, th), Image.Resampling.LANCZOS)
        fitted = Image.new("RGB", (tw, th), bg_color)
        fitted.paste(im, ((tw - im.width) // 2, (th - im.height) // 2))
    fitted.save(out, "PNG")
    return out


# ---------------------------------------------------------------------------
# Reusable Slide Building Primitives
# ---------------------------------------------------------------------------

def add_rect(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill: RGBColor | None = C_CARD,
    border: RGBColor | None = C_BORDER,
    border_pt: float = 1.0,
    border_alpha: int = 68,
    rounded: bool = False,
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
        if border_alpha < 100:
            set_line_alpha(sh, border_alpha)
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
    color: RGBColor = C_BODY,
    bold: bool = False,
    ea_font: str = FONT_SANS,
    latin_font: str | None = None,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float = 1.25,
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

    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run()
        r.text = line
        set_run_font(
            r,
            size_pt=size_pt,
            color=color,
            bold=bold,
            ea_font=ea_font,
            latin_font=latin_font,
            letter_spacing_pt=letter_spacing_pt,
        )
    return tb


def add_rich_paragraph(
    tf,
    segments: Iterable[tuple[str, float, RGBColor, bool, str, str | None]],
    align: PP_ALIGN = PP_ALIGN.LEFT,
    line_spacing: float = 1.28,
    space_after_pt: float = 0.0,
    first: bool = False,
):
    """Add a styled paragraph with mixed color/weight/font segments."""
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


def add_pill(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    fill: RGBColor = C_CARD_HI,
    border: RGBColor | None = C_BORDER,
    text_color: RGBColor = C_TITLE,
    size_pt: float = 14.0,
    bold: bool = True,
    ea_font: str = FONT_SANS,
    latin_font: str | None = None,
    border_alpha: int = 80,
):
    sh = add_rect(
        slide,
        x,
        y,
        w,
        h,
        fill=fill,
        border=border,
        border_pt=1.0 if border else 0,
        border_alpha=border_alpha,
        rounded=True,
        radius=0.18,
    )
    tf = sh.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.01)
    tf.margin_bottom = Inches(0.01)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    set_run_font(r, size_pt=size_pt, color=text_color, bold=bold, ea_font=ea_font, latin_font=latin_font)
    return sh


def add_framed_picture(
    slide,
    img_path: Path,
    x: float,
    y: float,
    w: float,
    h: float,
    border_color: RGBColor = C_BORDER,
    border_pt: float = 1.1,
    border_alpha: int = 75,
    shadow: bool = True,
):
    pic = slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), Inches(w), Inches(h))
    if shadow:
        set_shape_shadow(pic, blur_pt=7.0, dist_pt=2.5, alpha_pct=46)
    if border_pt > 0:
        frame = add_rect(
            slide,
            x,
            y,
            w,
            h,
            fill=None,
            border=border_color,
            border_pt=border_pt,
            border_alpha=border_alpha,
        )
        return pic, frame
    return pic, None


def add_header_and_footer(
    slide,
    page_num: int,
    kicker: str,
    title: str,
    title_size: float = 28.0,
    speaker_badge: str | None = None,
) -> None:
    """Apply consistent high-contrast header, brass accent bar, hairline, and subtle page footer."""
    set_slide_bg(slide, C_BG)
    add_fade_transition(slide, 350)

    # Left brass vertical accent bar
    add_rect(slide, 0.65, 0.36, 0.065, 0.80, fill=C_GOLD, border=None)

    # Module kicker
    add_textbox(
        slide,
        0.84,
        0.31,
        9.4,
        0.32,
        kicker,
        size_pt=13.5,
        color=C_GOLD,
        bold=True,
        ea_font=FONT_SANS,
        latin_font=FONT_NUM,
        letter_spacing_pt=0.6,
    )

    # Single-line conclusion headline
    add_textbox(
        slide,
        0.84,
        0.60,
        11.8,
        0.58,
        title,
        size_pt=title_size,
        color=C_TITLE,
        bold=True,
        ea_font=FONT_SERIF,
        latin_font=FONT_SERIF,
    )

    # Optional subtle speaker indicator pill at top right
    if speaker_badge:
        add_pill(
            slide,
            11.18,
            0.34,
            1.50,
            0.30,
            speaker_badge,
            fill=C_CARD,
            border=C_BORDER_SOFT,
            text_color=C_MUTED,
            size_pt=11.0,
            bold=False,
            border_alpha=70,
        )

    # Subtle full-width header rule
    add_rect(slide, 0.65, 1.24, 12.03, 0.015, fill=C_BORDER_SOFT, border=None)

    # Footer left & right
    add_textbox(
        slide,
        0.65,
        7.10,
        8.5,
        0.26,
        "《澳诡实录》 · 菜農子弟 · 第十届 MAKERS 游戏开发大赛终期答辩",
        size_pt=10.5,
        color=C_MUTED,
        ea_font=FONT_SANS,
        latin_font=FONT_NUM,
    )
    add_textbox(
        slide,
        11.68,
        7.09,
        1.00,
        0.28,
        f"{page_num:02d} / 11",
        size_pt=11.5,
        color=C_MUTED,
        bold=True,
        ea_font=FONT_NUM,
        latin_font=FONT_NUM,
        align=PP_ALIGN.RIGHT,
    )


# ---------------------------------------------------------------------------
# Slide Builders (P1 - P11)
# ---------------------------------------------------------------------------

def build_p1(prs: Presentation, azulejo: Path, scrim: Path) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_BG)
    add_fade_transition(slide, 350)

    # Clean full-bleed St. Paul's rainy night hero artwork (NO game menu buttons!)
    hero_bg = fit_image(ROOT / "assets" / "ui" / "menu_macau_026.png", 13.333333, 7.5, "p1_bg", dpi=150)
    slide.shapes.add_picture(str(hero_bg), Inches(0), Inches(0), SLIDE_W, SLIDE_H)

    # Smooth directional dark scrim for high-contrast left text
    slide.shapes.add_picture(str(scrim), Inches(0), Inches(0), SLIDE_W, SLIDE_H)

    # Subtle Portuguese Azulejo corner watermark (top-right)
    slide.shapes.add_picture(str(azulejo), Inches(10.05), Inches(0.0), Inches(3.28), Inches(3.28))

    # Left hero editorial stack
    add_rect(slide, 0.85, 1.15, 0.07, 0.34, fill=C_GOLD, border=None)
    add_textbox(
        slide,
        1.04,
        1.13,
        5.8,
        0.38,
        "第十届 MAKERS 游戏开发大赛 · 决赛 12 强",
        size_pt=14.5,
        color=C_GOLD,
        bold=True,
        ea_font=FONT_SANS,
        latin_font=FONT_NUM,
        letter_spacing_pt=0.8,
    )

    # Official calligraphic title artwork (assets/ui/title_mark.png)
    title_art = ROOT / "assets" / "ui" / "title_mark.png"
    im_t = Image.open(title_art)
    t_w = 4.95
    t_h = t_w * (im_t.height / im_t.width)
    pic_title = slide.shapes.add_picture(str(title_art), Inches(0.80), Inches(1.74), Inches(t_w), Inches(t_h))
    set_shape_shadow(pic_title, blur_pt=10.0, dist_pt=3.0, alpha_pct=65)

    # English subtitle
    add_textbox(
        slide,
        0.88,
        3.50,
        5.6,
        0.34,
        "A O M E N   P A R A N O R M A L   R E C O R D S",
        size_pt=12.5,
        color=RGBColor(0xC9, 0xB9, 0x91),
        bold=True,
        ea_font=FONT_NUM,
        latin_font=FONT_NUM,
        letter_spacing_pt=1.2,
    )

    # 3 refined pills
    pills = ["澳门实景", "纯正粤语", "2D 微恐解谜"]
    px = 0.86
    for idx, label in enumerate(pills):
        pw = 1.48 if idx < 2 else 1.84
        add_pill(
            slide,
            px,
            4.06,
            pw,
            0.44,
            label,
            fill=C_CARD,
            border=C_BORDER,
            text_color=C_TITLE,
            size_pt=15.0,
            bold=True,
            border_alpha=80,
        )
        px += pw + 0.16

    # Brass divider hairline
    add_rect(slide, 0.86, 4.86, 4.95, 0.018, fill=C_GOLD, border=None)

    # Hero hook quote
    add_textbox(
        slide,
        0.86,
        5.08,
        6.2,
        0.56,
        "光鲜亮丽的赌城背后，真正的澳门",
        size_pt=22.0,
        color=C_TITLE,
        bold=True,
        ea_font=FONT_SERIF,
        latin_font=FONT_SERIF,
    )

    # Team credit block
    add_textbox(
        slide,
        0.86,
        5.82,
        6.0,
        0.72,
        "参赛队伍：菜農子弟（澳门菜农子弟学校五位同窗）\n终期答辩主讲：李丞渊 · 洪鈿琰   ｜   2026.12.07 · 南京大学",
        size_pt=14.0,
        color=C_BODY,
        ea_font=FONT_SANS,
        latin_font=FONT_NUM,
        line_spacing=1.42,
    )

    # Subtle bottom-right page number
    add_textbox(
        slide,
        11.68,
        7.09,
        1.00,
        0.28,
        "01 / 11",
        size_pt=11.5,
        color=C_MUTED,
        bold=True,
        ea_font=FONT_NUM,
        latin_font=FONT_NUM,
        align=PP_ALIGN.RIGHT,
    )

    set_notes(
        slide,
        """【P1｜开场破冰】主讲：李丞渊 ｜ 时长：15 秒（累计 0:15）｜ [翻页笔第 1 次]
------------------------------------------------------------
▶ 舞台提示：
  • 单麦主方案：李丞渊站定微笑，用纯正粤语念第一句。
  • 双麦备用：开场第一句「各位老师大家好」两人齐声粤语问好，随后洪鈿琰收麦，李丞渊接「请紧握扶手」。

▶ 大字提词：
  1) 【粤语】「各位老师大家好——请紧握扶手。」
  2) 转折金句：光鲜亮丽的赌城背后，真正的澳门
  3) 直接 [按翻页] 进入 P2 播 50 秒原声预告片

▶ 完整口播：
  【粤语】「各位老师大家好——请紧握扶手。」（停 0.5s，切普通话）
  刚刚这句，每个澳门人每天坐巴士都在听。一提到澳门，大家脑海里第一个跳出来的，往往是光鲜亮丽的赌城；接下来 50 秒，先带各位看一看、听一听——光鲜亮丽的赌城背后，真正的澳门。
  [按翻页 → 进入 P2，视频自动全屏开播]""",
    )


def build_p2(prs: Presentation, poster_path: Path, embed_media: bool) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_CINEMA)
    add_fade_transition(slide, 350)

    mp4_path = MEDIA_DIR / "《澳诡实录》50秒终期答辩预告片_电影终版.mp4"

    if embed_media and mp4_path.exists():
        movie = slide.shapes.add_movie(
            str(mp4_path),
            Inches(0),
            Inches(0),
            SLIDE_W,
            SLIDE_H,
            poster_frame_image=str(poster_path),
            mime_type="video/mp4",
        )
        configure_video_autoplay(slide, movie)
    else:
        # Elegant cinema placeholder frame (zero clutter, ready for 1-click MP4 embed)
        add_framed_picture(slide, poster_path, 0.56, 0.36, 12.21, 6.78, border_color=C_BORDER, border_pt=1.4, border_alpha=75)

        # Centered play medallion
        cx, cy = 6.666, 2.95
        ring = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - 0.64), Inches(cy - 0.64), Inches(1.28), Inches(1.28))
        ring.fill.solid()
        ring.fill.fore_color.rgb = C_CARD
        set_fill_alpha(ring, 88)
        ring.line.color.rgb = C_GOLD
        ring.line.width = Pt(2.2)
        set_shape_shadow(ring, blur_pt=14.0, dist_pt=3.0, alpha_pct=65)

        tri = slide.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, Inches(cx - 0.22), Inches(cy - 0.28), Inches(0.52), Inches(0.56))
        tri.rotation = 90.0
        tri.fill.solid()
        tri.fill.fore_color.rgb = C_GOLD
        tri.line.fill.background()

        add_textbox(
            slide,
            1.6,
            3.86,
            10.13,
            0.58,
            "50 秒实机原声预告片 · 《先暖后冷》",
            size_pt=30.0,
            color=C_TITLE,
            bold=True,
            ea_font=FONT_SERIF,
            latin_font=FONT_SERIF,
            align=PP_ALIGN.CENTER,
        )
        add_pill(
            slide,
            3.86,
            4.58,
            5.60,
            0.44,
            "视频占位预览 · 审片确认后一键命令自动嵌入全屏自动播放 MP4",
            fill=C_CARD_HI,
            border=C_GOLD,
            text_color=C_GOLD,
            size_pt=13.5,
            bold=True,
            border_alpha=85,
        )

        # 4-Act visual timeline bar at bottom
        bar_y = 5.44
        acts = [
            ("00:00 – 00:11", "第一幕 · 真澳门烟火", "四语投币 · 大三巴合影"),
            ("00:11 – 00:25", "第二幕 · 骤然失控", "阿豪遇袭 · 实拍闪切 99 级"),
            ("00:25 – 00:41", "第三幕 · 实物与红铃", "粤剧杆秤 · 调压台 · 33 路"),
            ("00:41 – 00:50", "第四幕 · 破晓余韵", "两短一长破门 · 「阿豪呢？」"),
        ]
        aw = 2.74
        gap = 0.17
        ax = 0.86
        for tcode, atitle, adesc in acts:
            add_rect(slide, ax, bar_y, aw, 1.26, fill=C_CARD_DARK, border=C_BORDER, border_pt=0.9, border_alpha=65, rounded=True, radius=0.06)
            add_textbox(slide, ax + 0.14, bar_y + 0.12, aw - 0.28, 0.26, tcode, size_pt=12.0, color=C_GOLD, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
            add_textbox(slide, ax + 0.14, bar_y + 0.42, aw - 0.28, 0.34, atitle, size_pt=15.0, color=C_TITLE, bold=True, ea_font=FONT_SERIF)
            add_textbox(slide, ax + 0.14, bar_y + 0.82, aw - 0.28, 0.32, adesc, size_pt=12.0, color=C_BODY, ea_font=FONT_SANS)
            ax += aw + gap

    set_notes(
        slide,
        """【P2｜50 秒实机原声预告片】静音放片 ｜ 时长：50 秒（累计 1:05）｜ [翻页笔第 2 次]
------------------------------------------------------------
▶ 舞台铁律：
  • 切入本页后视频全屏自动播放——全程闭麦、不插话！
  • 静听四语巴士广播、阿豪合影/遇袭、实拍防空洞闪切 99 级、78 转粤剧杆秤、33 路红铃与嘉敏「阿豪呢？」。
  • 等结尾片名定格、破晓和弦彻底收尾后，停 0.5 秒留余韵，再从容 [按翻页] 进入 P3！""",
    )


def build_p3(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(
        slide,
        page_num=3,
        kicker="03 · 双核定位与核心玩法循环",
        title="真实澳门全粤语氛围 × 经典「探索 · 追逐 · 解谜」循环",
        title_size=26.5,
        speaker_badge="主讲 · 李丞渊",
    )

    # Top loop bar card (y=1.42 .. 2.74)
    add_rect(slide, 0.65, 1.42, 12.03, 1.32, fill=C_CARD, border=C_BORDER, border_pt=1.0, border_alpha=68, rounded=True, radius=0.05, shadow=True)

    nodes = [
        ("01", "手电探索寻证", "360° 实时遮挡手电探路"),
        ("02", "实物机关解谜", "杆秤 · 调压台 · 33 路实操"),
        ("03", "智取躲避追逐", "手电定身 · 地形智取脱险"),
    ]
    nx = 0.86
    nw = 3.56
    for idx, (num, ntitle, ndesc) in enumerate(nodes):
        add_rect(slide, nx, 1.54, nw, 0.74, fill=C_CARD_HI, border=C_BORDER, border_pt=0.9, border_alpha=72, rounded=True, radius=0.08)
        add_textbox(slide, nx + 0.14, 1.60, 0.56, 0.60, num, size_pt=24.0, color=C_GOLD, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(slide, nx + 0.70, 1.58, nw - 0.80, 0.34, ntitle, size_pt=17.0, color=C_TITLE, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, nx + 0.70, 1.94, nw - 0.80, 0.30, ndesc, size_pt=13.0, color=C_BODY, ea_font=FONT_SANS)
        if idx < 2:
            add_textbox(slide, nx + nw + 0.03, 1.66, 0.42, 0.50, "→", size_pt=24.0, color=C_GOLD, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        nx += nw + 0.48

    # 7-chapter landmark route strip inside bottom of top card
    tb_route = slide.shapes.add_textbox(Inches(0.86), Inches(2.36), Inches(11.62), Inches(0.32))
    tf = tb_route.text_frame
    tf.word_wrap = False
    add_rich_paragraph(
        tf,
        [
            ("7 章澳门实景脉络  ｜  ", 13.5, C_GOLD, True, FONT_SANS, FONT_NUM),
            ("大三巴旧街  →  牌坊地宫  →  松山防空洞  →  大关斜巷旧肉铺  →  33 路跨海末班车  →  黑沙海滩  →  百利新邨破晓", 13.5, C_BODY, False, FONT_SANS, FONT_NUM),
        ],
        align=PP_ALIGN.CENTER,
        first=True,
    )

    # Bottom dual showcase cards (exact symmetric 16:9 image slots -> zero cropping!)
    cw_p3 = 5.88
    ch_p3 = 3.96
    img_w_p3 = cw_p3 - 0.24   # 5.64 in
    img_h_p3 = 3.17           # exact 16:9 (5.64 / 1.7778)

    lx, ly = 0.65, 2.94
    add_rect(slide, lx, ly, cw_p3, ch_p3, fill=C_CARD, border=C_BORDER, border_pt=1.0, border_alpha=68, rounded=True, radius=0.03, shadow=True)
    img_left = fit_image(IMG_ROOT / "01_官方宣传图" / "02_大三巴旧街与粤语实景互动.png", img_w_p3, img_h_p3, "p3_street", mode="contain")
    add_framed_picture(slide, img_left, lx + 0.12, ly + 0.13, img_w_p3, img_h_p3, border_pt=0.9, shadow=False)
    tb_l = slide.shapes.add_textbox(Inches(lx + 0.16), Inches(ly + 3.42), Inches(cw_p3 - 0.32), Inches(0.42))
    add_rich_paragraph(
        tb_l.text_frame,
        [
            ("王牌 ①  ", 15.0, C_GOLD, True, FONT_SANS, FONT_NUM),
            ("全粤语市井实景 · 菜农子弟五位澳门同窗打造", 15.5, C_TITLE, True, FONT_SANS, FONT_NUM),
        ],
        first=True,
    )

    rx, ry = 6.80, 2.94
    add_rect(slide, rx, ry, cw_p3, ch_p3, fill=C_CARD, border=C_BORDER, border_pt=1.0, border_alpha=68, rounded=True, radius=0.03, shadow=True)
    img_right = fit_image(IMG_ROOT / "01_官方宣传图" / "03_拟真手机与16枚澳门见闻图鉴.png", img_w_p3, img_h_p3, "p3_almanac", mode="contain")
    add_framed_picture(slide, img_right, rx + 0.12, ry + 0.13, img_w_p3, img_h_p3, border_pt=0.9, shadow=False)
    tb_r = slide.shapes.add_textbox(Inches(rx + 0.16), Inches(ry + 3.42), Inches(cw_p3 - 0.32), Inches(0.42))
    add_rich_paragraph(
        tb_r.text_frame,
        [
            ("王牌 ②  ", 15.0, C_GOLD, True, FONT_SANS, FONT_NUM),
            ("16 枚澳门见闻图鉴 · 摸得着的实物交互", 15.5, C_TITLE, True, FONT_SANS, FONT_NUM),
        ],
        first=True,
    )

    set_notes(
        slide,
        """【P3｜双核定位与核心循环】主讲：李丞渊 ｜ 时长：25 秒（累计 1:30）｜ [翻页笔第 3 次]
------------------------------------------------------------
▶ 大字提词：
  • 菜农子弟 5 位澳门高中老友 · 7 个实景章节 ＋ 16 枚见闻图鉴
  • 参考《港诡实录》经典「探索 · 追逐 · 解谜」核心循环（360° 手电探路 / 定身与铁桶诱敌 / 实物机关）
  • 死磕两张王牌：真实澳门全粤语氛围 ＋ 高完成度实物交互 → 引入下面三段核心体验

▶ 完整口播：
  我们是「菜农子弟」，五个来自澳门同一所高中——菜农子弟学校的老同学。刚才片子里的大三巴、松山防空洞、33 路和黑沙海滩，全都做进了这 7 个实景章节和 16 枚澳门见闻图鉴里。
  整体玩法参考《港诡实录》，跑的是经典的「探索、追逐、解谜」核心循环：平时靠 360 度实时遮挡手电探路搜证，遇怪就靠手电定身或拉地形机关脱险，再解开实物机关推进主线。
  整部作品我们死磕两张王牌：真实澳门的全粤语氛围，和摸得着的实物交互。下面直接拆最核心的三段体验。
  [按翻页 → 进入 P4]""",
    )


def build_p4(prs: Presentation, embed_media: bool) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(
        slide,
        page_num=4,
        kicker="04 · 核心体验 ① · 33 路跨海末班车",
        title="33 路末班车：用耳朵判异象，拉红铃退后门",
        speaker_badge="主讲 · 李丞渊",
    )

    # Left large GIF/Screenshot card (x=0.65, y=1.44, w=6.58, h=4.42)
    lx, ly, lw, lh = 0.65, 1.44, 6.58, 4.42
    add_rect(slide, lx, ly, lw, lh, fill=C_CARD, border=C_BORDER, border_pt=1.2, border_alpha=78, rounded=True, radius=0.03, shadow=True)
    mx, my, mw, mh = lx + 0.14, ly + 0.14, lw - 0.28, 3.55  # exact 16:9!

    gif1 = MEDIA_DIR / "P4_GIF1_33路末班车_枉死坡拉红铃.gif"
    if embed_media and gif1.exists():
        add_framed_picture(slide, gif1, mx, my, mw, mh, border_pt=1.0, shadow=False)
        cap_badge = "实机 4.5s 循环动图 · 站牌红字「枉死坡」→ 拉红铜铃退后门"
    else:
        ph1 = fit_image(IMG_ROOT / "03_七章核心场景与机关" / "09_第四章_33路异象3_报站屏枉死坡.png", mw, mh, "p4_main", mode="contain")
        add_framed_picture(slide, ph1, mx, my, mw, mh, border_pt=1.0, shadow=False)
        add_pill(
            slide,
            mx + mw - 3.12,
            my + mh - 0.42,
            2.98,
            0.34,
            "↻ 占位图 · 审片后一键嵌 GIF-1",
            fill=C_CARD_DARK,
            border=C_GOLD,
            text_color=C_GOLD,
            size_pt=11.5,
            bold=True,
            border_alpha=90,
        )
        cap_badge = "听觉判伪核心：站牌变红「枉死坡」＋ 广播切降调阴森纯粤语"

    # Crimson highlight pill on top-left of main card
    add_pill(
        slide,
        mx + 0.14,
        my + 0.14,
        2.10,
        0.34,
        "异象警报 · 枉死坡",
        fill=C_RED,
        border=None,
        text_color=C_TITLE,
        size_pt=12.5,
        bold=True,
    )

    add_textbox(slide, lx + 0.18, ly + 3.84, lw - 0.36, 0.44, cap_badge, size_pt=15.0, color=C_TITLE, bold=True, ea_font=FONT_SANS, valign=MSO_ANCHOR.MIDDLE)

    # Right stacked editorial evidence cards (x=7.46, w=5.22) — Left exact 16:9 uncropped shot + Right concise callout
    rx, rw = 7.46, 5.22
    right_items = [
        (
            1.44,
            "03_七章核心场景与机关/10_第四章_33路异象4_车窗苍白手印.png",
            "p4_hand",
            "视觉异象",
            "车窗苍白手印",
            "夜雾车窗突然拍出\n湿冷掌印，配合五\n类随机异象巡检",
        ),
        (
            3.74,
            "03_七章核心场景与机关/11_第四章_33路红色铜铃拉铃退后门操作.png",
            "p4_bell",
            "真实仪式",
            "先拉红色铜铃",
            "还原老巴士下车仪\n式：拉铃登记异象\n后再退向后门脱险",
        ),
    ]
    for ry, rel_img, tag, badge, ctitle, cdesc in right_items:
        rh = 2.12
        add_rect(slide, rx, ry, rw, rh, fill=C_CARD, border=C_BORDER, border_pt=1.0, border_alpha=68, rounded=True, radius=0.04, shadow=True)
        iw, ih = 3.20, 1.80  # exact 16:9 uncropped!
        p_img = fit_image(IMG_ROOT / rel_img, iw, ih, tag, mode="contain")
        add_framed_picture(slide, p_img, rx + 0.14, ry + 0.16, iw, ih, border_pt=0.9, shadow=False)
        tx = rx + iw + 0.28
        tw = rw - iw - 0.40
        add_pill(slide, tx, ry + 0.18, 1.18, 0.30, badge, fill=C_CARD_HI, border=C_GOLD, text_color=C_GOLD, size_pt=11.5, bold=True)
        add_textbox(slide, tx, ry + 0.56, tw, 0.36, ctitle, size_pt=16.5, color=C_TITLE, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, tx, ry + 0.96, tw, 1.02, cdesc, size_pt=13.5, color=C_BODY, ea_font=FONT_SANS, line_spacing=1.34)

    # Bottom rule gold bar (y=6.04 .. 6.90)
    add_rect(slide, 0.65, 6.04, 12.03, 0.86, fill=C_CARD_HI, border=C_GOLD, border_pt=1.3, border_alpha=88, rounded=True, radius=0.08, shadow=True)
    tb_rule = slide.shapes.add_textbox(Inches(0.85), Inches(6.14), Inches(11.63), Inches(0.66))
    tf = tb_rule.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    add_rich_paragraph(
        tf,
        [
            ("① 先记正常四语广播", 16.5, C_TITLE, True, FONT_SANS, FONT_NUM),
            ("    →    ", 18.0, C_GOLD, True, FONT_SANS, FONT_NUM),
            ("② 有异象：", 16.5, C_BODY, True, FONT_SANS, FONT_NUM),
            ("拉红铜铃退后门", 17.5, C_GOLD, True, FONT_SERIF, FONT_SERIF),
            (" ｜ 无异象：走前门", 16.5, C_BODY, True, FONT_SANS, FONT_NUM),
            ("    →    ", 18.0, C_GOLD, True, FONT_SANS, FONT_NUM),
            ("③ 连对 5 次翻车进黑沙", 16.5, C_TITLE, True, FONT_SANS, FONT_NUM),
        ],
        align=PP_ALIGN.CENTER,
        first=True,
    )

    set_notes(
        slide,
        """【P4｜核心体验 ①：33 路末班车】主讲：李丞渊 ｜ 时长：50 秒（累计 2:20）｜ [翻页笔第 4 次]
------------------------------------------------------------
▶ 大字提词（甩开普通车厢推理的三层澳门设计）：
  ① 耳朵判伪：首趟正常记真人粤/葡/普/英四语广播 → 异象变红「枉死坡」＋降调阴森粤语
  ② 真实仪式感：发现不对先拉老巴士红色铜铃、再退后门；正常直走前门
  ③ 嵌在主线里：拿第三章女友留下的 33 路时刻表上车，连对 5 次冲破迷雾翻车跌入黑沙海滩

▶ 完整口播：
  第一段体验，是大家试玩完最上头的 5 分钟循环——第四章 33 路跨海末班车。上手门槛很低，但我们做了三层只有澳门才成立的本土设计：
  第一，耳朵本身就是线索。进车先跑一趟完全正常的车厢，让玩家记住真实的粤、葡、普、英四语扶手广播；一旦出现异象，不仅车窗会拍出湿手印、投币箱异变，电子站牌更会直接变红成「枉死坡」，广播也切成了降调阴森的纯粤语；
  第二，还原老巴士真实的下车仪式感。发现不对不能直接往外跑——必须先拉响车厢里标志性的红色铜铃，再退向后门；确认没问题，才从前门直走；
  第三，它不是独立小游戏，而是严丝合缝嵌在主线里。玩家是拿着第三章女友留下的 33 路时刻表上的车，连续判断对 5 次，整辆巴士冲破迷雾翻车跌入黑沙海滩，一口气把情绪推向下一章。
  [按翻页 → 进入 P5]""",
    )


def build_p5(prs: Presentation, embed_media: bool) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(
        slide,
        page_num=5,
        kicker="05 · 核心体验 ② · 高完成度实物机关",
        title="把逻辑推理做进真实的物理手感里",
        speaker_badge="主讲 · 李丞渊",
    )

    cards = [
        (
            0.65,
            MEDIA_DIR / "P5_GIF2_第三章_十六两杆秤弹锁屠夫.gif",
            IMG_ROOT / "03_七章核心场景与机关" / "06_第三章_大关斜巷旧肉铺椭圆抠图血盆柜台.png",
            "p5_scale",
            "↻ 占位图 · 审片后一键嵌 GIF-2（杆秤倾斜+屠夫）",
            "第三章 · 十六两旧杆秤",
            "翻账单推导「饥＋寒＋贪＝8 两」 · 放错真会物理倾斜",
            "弹锁瞬间刷出拎刀屠夫狂追，把解谜与追逐无缝拧成一股张力",
        ),
        (
            6.86,
            MEDIA_DIR / "P5_GIF3_第五章_防洪调压台归零退水.gif",
            IMG_ROOT / "02_核心UI与系统展示" / "06_机械调压台归零泄压通关态.png",
            "p5_valve",
            "↻ 占位图 · 审片后一键嵌 GIF-3（三阀归零退水）",
            "第五章 · 沿海防洪调压台",
            "按真实水工顺序「停进水 → 开旁通 → 泄压」逐级操作",
            "亲眼看着 kPa 指针三段跳回 0、侧沟积水退去，闸锁弹开",
        ),
    ]

    cw = 5.82
    ch = 4.46
    for cx, gif_p, fb_p, tag, badge_txt, ctitle, sub1, sub2 in cards:
        add_rect(slide, cx, 1.44, cw, ch, fill=C_CARD, border=C_BORDER, border_pt=1.1, border_alpha=72, rounded=True, radius=0.03, shadow=True)
        mx, my, mw, mh = cx + 0.14, 1.58, cw - 0.28, 3.12
        if embed_media and gif_p.exists():
            add_framed_picture(slide, gif_p, mx, my, mw, mh, border_pt=0.9, shadow=False)
        else:
            ph = fit_image(fb_p, mw, mh, tag)
            add_framed_picture(slide, ph, mx, my, mw, mh, border_pt=0.9, shadow=False)
            add_pill(
                slide,
                mx + mw - 3.92,
                my + mh - 0.42,
                3.78,
                0.32,
                badge_txt,
                fill=C_CARD_DARK,
                border=C_GOLD,
                text_color=C_GOLD,
                size_pt=11.0,
                bold=True,
                border_alpha=90,
            )

        add_textbox(slide, cx + 0.18, 4.80, cw - 0.36, 0.38, ctitle, size_pt=19.0, color=C_GOLD, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, cx + 0.18, 5.18, cw - 0.36, 0.30, sub1, size_pt=15.0, color=C_TITLE, bold=True, ea_font=FONT_SANS)
        add_textbox(slide, cx + 0.18, 5.49, cw - 0.36, 0.32, sub2, size_pt=13.5, color=C_BODY, ea_font=FONT_SANS)

    # Bottom fairness strip (y=6.08 .. 6.90)
    add_rect(slide, 0.65, 6.08, 12.03, 0.82, fill=C_CARD_HI, border=C_BORDER, border_pt=1.0, border_alpha=75, rounded=True, radius=0.08, shadow=True)
    tb_fair = slide.shapes.add_textbox(Inches(0.85), Inches(6.18), Inches(11.63), Inches(0.60))
    tf = tb_fair.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    add_rich_paragraph(
        tf,
        [
            ("公平手感护航   ｜   ", 16.0, C_GOLD, True, FONT_SANS, FONT_NUM),
            ("现场物证全可推导", 16.0, C_TITLE, True, FONT_SANS, FONT_NUM),
            ("   ·   ", 16.0, C_GOLD, True, FONT_SANS, FONT_NUM),
            ("无强闪也能靠地形走位破局", 16.0, C_TITLE, True, FONT_SANS, FONT_NUM),
            ("   ·   ", 16.0, C_GOLD, True, FONT_SANS, FONT_NUM),
            ("手电微光保底 · H 键三段渐进提示", 16.0, C_TITLE, True, FONT_SANS, FONT_NUM),
        ],
        align=PP_ALIGN.CENTER,
        first=True,
    )

    set_notes(
        slide,
        """【P5｜核心体验 ②：物理手感机关】主讲：李丞渊 ｜ 时长：45 秒（累计 3:05）｜ [翻页笔第 5 次]
------------------------------------------------------------
▶ 大字提词：
  • 左：第三章十六两杆秤（账单推「饥+寒+贪＝8 两」，放错真实倾斜，弹锁立刻刷屠夫狂追）
  • 右：第五章防洪调压台（真实水工顺序「停进水→开旁通→泄压」，kPa 表针跳回 0 退水）
  • 底：公平容错（不用强闪凭地形也能甩怪、手电留保底微光、随时按 H 三段渐进提示）

▶ 完整口播：
  第二段体验，是我们拒绝枯燥的输密码，把解谜做成了摸得着的物理手感。
  看左边第三章的老肉铺：四枚固定砝码，玩家翻完现场账单，推导出「饥加寒加贪等于八两」。放错重量，秤杆真的会物理偏斜；一旦回正弹锁，拎刀屠夫立刻破影而出狂追；
  再看右边第五章的沿海防洪调压台：必须按真实水工顺序，依次拧动「停进水、开旁通、泄压」三枚铸铁手轮，亲眼看着 kPa 表针跳回零、侧沟退水，闸门才解锁。
  同时我们特别在意普通玩家的流畅度：所有追逐不靠手机强闪，凭地形走位也能过关；手电耗尽会留一圈保底微光，卡关了随时按 H 键就能看三段渐进提示。
  [按翻页 → 进入 P6]""",
    )


def build_p6(prs: Presentation) -> None:
    """P6: User-locked 4-beat emotional Polaroid arc (大三巴约定 -> 阿豪遇袭 -> 嘉敏敲管 -> 破晓搀扶)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(
        slide,
        page_num=6,
        kicker="06 · 叙事核心 · 亲情与因果闭环",
        title="一枚细银尾戒，串起全篇的道具因果与亲情分量",
        speaker_badge="主讲 · 李丞渊",
    )

    beats = [
        (
            "01 · 序章大三巴",
            "01_官方宣传图/02_大三巴旧街与粤语实景互动.png",
            "p6_b1",
            (0.75, 0.52),
            "晴日买葡挞伏笔",
            "露出小指细银尾戒\n约定「两短一长」暗号",
            False,
        ),
        (
            "02 · 2.5F 楼梯口",
            "03_七章核心场景与机关/02_序章_阿豪二楼半后廊遇袭转折.png",
            "p6_b2",
            (0.93, 0.54),
            "亲控弟弟阿豪遇袭",
            "上楼合闸触发剧变\n挡住铁门护姐夫倒下",
            False,
        ),
        (
            "03 · 终章隔离舱",
            "03_七章核心场景与机关/14_终章_嘉敏双视角切换敲管求救.png",
            "p6_b3",
            (0.50, 0.54),
            "切换嘉敏双视角",
            "被困隔舱握紧钢管\n亲手敲出「两短一长」",
            False,
        ),
        (
            "04 · 破晓归途",
            "03_七章核心场景与机关/17_终章_破晓拱门丝滑搀扶撤离.png",
            "p6_b4",
            (0.70, 0.54),
            "破门搀扶情感兑现",
            "电击破门并肩走出\n抬头问出「阿豪呢？」",
            True,
        ),
    ]

    cw = 2.77
    ch = 4.30
    gap = 0.315
    cx = 0.65
    cy = 1.50

    for idx, (step_tag, rel_img, tag, anc, btitle, bdesc, is_climax) in enumerate(beats):
        border_col = C_GOLD if is_climax else C_BORDER
        b_pt = 1.5 if is_climax else 1.0
        add_rect(slide, cx, cy, cw, ch, fill=C_CARD, border=border_col, border_pt=b_pt, border_alpha=85 if is_climax else 68, rounded=True, radius=0.03, shadow=True)

        # Vintage Polaroid cream photo mat
        mat_x, mat_y, mat_w, mat_h = cx + 0.13, cy + 0.14, cw - 0.26, 2.38
        add_rect(slide, mat_x, mat_y, mat_w, mat_h, fill=C_CREAM, border=None, shadow=True)
        p_img = fit_image(IMG_ROOT / rel_img, mat_w - 0.16, 1.90, tag, anchor=anc)
        slide.shapes.add_picture(str(p_img), Inches(mat_x + 0.08), Inches(mat_y + 0.08), Inches(mat_w - 0.16), Inches(1.90))
        add_textbox(
            slide,
            mat_x + 0.08,
            mat_y + 2.02,
            mat_w - 0.16,
            0.30,
            step_tag,
            size_pt=12.0,
            color=C_INK_DARK,
            bold=True,
            ea_font=FONT_SANS,
            latin_font=FONT_NUM,
            align=PP_ALIGN.CENTER,
        )

        # Card caption below Polaroid
        add_textbox(
            slide,
            cx + 0.14,
            cy + 2.68,
            cw - 0.28,
            0.38,
            btitle,
            size_pt=17.5,
            color=C_GOLD if is_climax else C_TITLE,
            bold=True,
            ea_font=FONT_SERIF,
            align=PP_ALIGN.CENTER,
        )
        add_textbox(
            slide,
            cx + 0.14,
            cy + 3.12,
            cw - 0.28,
            1.02,
            bdesc,
            size_pt=15.0,
            color=C_TITLE if is_climax else C_BODY,
            bold=is_climax,
            ea_font=FONT_SANS,
            align=PP_ALIGN.CENTER,
            line_spacing=1.42,
        )

        if idx < 3:
            add_textbox(slide, cx + cw + 0.01, cy + 1.12, gap - 0.02, 0.50, "→", size_pt=22.0, color=C_GOLD, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

        cx += cw + gap

    # Bottom causality & 3-ending lock bar (y=6.00 .. 6.90)
    add_rect(slide, 0.65, 6.00, 12.03, 0.88, fill=C_CARD_HI, border=C_BORDER, border_pt=1.0, border_alpha=75, rounded=True, radius=0.07, shadow=True)
    tb_c = slide.shapes.add_textbox(Inches(0.86), Inches(6.08), Inches(8.62), Inches(0.72))
    tf = tb_c.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    add_rich_paragraph(
        tf,
        [
            ("道具严守因果：", 15.5, C_GOLD, True, FONT_SANS, FONT_NUM),
            ("嘉敏手机落 304 后彻底失联，凭粉笔 / 录音机 / 时刻表留痕；\n", 15.0, C_TITLE, False, FONT_SANS, FONT_NUM),
            ("终极反转铁证：", 15.5, C_GOLD, True, FONT_SANS, FONT_NUM),
            ("肉铺血盆带细银尾戒断指 → 识破终章假门「十指完好」幻影", 15.0, C_BODY, False, FONT_SANS, FONT_NUM),
        ],
        line_spacing=1.30,
        first=True,
    )

    add_pill(
        slide,
        9.60,
        6.16,
        2.88,
        0.56,
        "3 结局：迷失 / 残缺 / 破晓真章",
        fill=C_CARD_DARK,
        border=C_GOLD,
        text_color=C_GOLD,
        size_pt=13.5,
        bold=True,
        border_alpha=88,
    )

    set_notes(
        slide,
        """【P6｜叙事核心：亲情因果闭环】主讲：李丞渊 ｜ 时长：35 秒（累计 3:40）｜ [翻页笔第 6 次]
------------------------------------------------------------
▶ 大字提词：
  • 伏笔：序章吃葡挞埋「细银尾戒 ＋ 两短一长」
  • 控阿豪合闸遇害；嘉敏手机落 304 后彻底失联（全靠粉笔/录音机/时刻表留痕）
  • 终章：切嘉敏敲响「两短一长」＋ 肉铺带银尾戒断指识破假门 → 破门后问出「阿豪呢？」

▶ 完整口播：
  撑住整场恐怖体验的，是一条讲逻辑、有温度的亲情线。
  序章白天在大三巴买葡挞时，我们悄悄埋下两颗伏笔：女友嘉敏左手小指的一枚细银尾戒，和三人随口约定的「两短一长」敲门暗号。入夜失控后，玩家要亲自操控弟弟阿豪上楼合闸，亲眼看着他为挡门护住主角倒在楼梯口；
  而我们给道具立了死规矩——嘉敏手机落在 304 房后就彻底失联，后面六章她再也没发过消息，全靠粉笔、子弹房的录音机和撕下的时刻表沿途留痕。
  到了终章，一边是切到嘉敏视角亲手敲响「两短一长」，另一边是凭肉铺血盆里带银尾戒的断指识破假门幻影。电击破门把她扶出来后，她抬头第一句问出——「阿豪呢？」（停 0.5s）前面所有的惊吓，在这一刻全落回亲人的分量上。
  [按翻页 → 进入 P7]""",
    )


def build_p7(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(
        slide,
        page_num=7,
        kicker="07 · 视听艺术 · 实地采风与地道粤语",
        title="实地采风还原像素质感，配 29 条地道港澳粤语",
        speaker_badge="主讲 · 李丞渊",
    )

    # LEFT COLUMN (x=0.65, w=6.42): Top = Real Bunker Field Photo vs 1:1 Pixel Gate; Bottom = High-res UI Contrast
    # Top comparison card (y=1.44, h=2.66)
    add_rect(slide, 0.65, 1.44, 6.42, 2.66, fill=C_CARD, border=C_BORDER, border_pt=1.0, border_alpha=70, rounded=True, radius=0.04, shadow=True)
    add_textbox(slide, 0.82, 1.52, 6.10, 0.32, "实拍采风 1:1 还原  ·  绝非凭空抽卡", size_pt=14.5, color=C_GOLD, bold=True, ea_font=FONT_SANS)

    p_real = fit_image(ROOT / "docs" / "user_references" / "2026-11-09_bunker" / "user_field_photo_group_at_entrance.jpg", 2.86, 1.78, "p7_bunker_real", anchor=(0.5, 0.55))
    p_pix = fit_image(ROOT / "assets" / "tilesets" / "bunker_entrance_2d_019.png", 2.86, 1.78, "p7_bunker_pix")
    add_framed_picture(slide, p_real, 0.80, 1.88, 2.86, 1.78, border_pt=0.9, shadow=False)
    add_textbox(slide, 3.66, 2.52, 0.40, 0.44, "→", size_pt=20.0, color=C_GOLD, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_framed_picture(slide, p_pix, 4.06, 1.88, 2.86, 1.78, border_pt=0.9, shadow=False)

    add_textbox(slide, 0.80, 3.72, 2.86, 0.30, "团队实拍 · 夜探松山防空洞铁门", size_pt=13.0, color=C_BODY, bold=True, align=PP_ALIGN.CENTER)
    add_textbox(slide, 4.06, 3.72, 2.86, 0.30, "游戏内 · 640×360 像素实景还原", size_pt=13.0, color=C_TITLE, bold=True, align=PP_ALIGN.CENTER)

    # Bottom UI contrast card (y=4.26, h=2.64)
    add_rect(slide, 0.65, 4.26, 6.42, 2.64, fill=C_CARD, border=C_BORDER, border_pt=1.0, border_alpha=70, rounded=True, radius=0.04, shadow=True)
    add_textbox(slide, 0.82, 4.34, 6.10, 0.32, "记忆反差  ·  成年 7 头身像素 × 高精拟真终端", size_pt=14.5, color=C_GOLD, bold=True, ea_font=FONT_SANS)

    p_ctm = fit_image(IMG_ROOT / "02_核心UI与系统展示" / "07_CTM投币公用电话拨号盘.png", 2.94, 1.76, "p7_ctm", mode="contain")
    p_hud = fit_image(IMG_ROOT / "02_核心UI与系统展示" / "01_极简烟熏玻璃HUD与PCB折线键位图.png", 2.94, 1.76, "p7_hud", mode="contain")
    add_framed_picture(slide, p_ctm, 0.80, 4.70, 2.94, 1.76, border_pt=0.9, shadow=False)
    add_framed_picture(slide, p_hud, 3.98, 4.70, 2.94, 1.76, border_pt=0.9, shadow=False)

    add_textbox(slide, 0.80, 6.52, 2.94, 0.30, "澳门 CTM 投币 999 拨号盘", size_pt=13.0, color=C_TITLE, bold=True, align=PP_ALIGN.CENTER)
    add_textbox(slide, 3.98, 6.52, 2.94, 0.30, "极简烟熏玻璃 HUD · 零压字键位图", size_pt=13.0, color=C_BODY, bold=True, align=PP_ALIGN.CENTER)

    # RIGHT COLUMN (x=7.34, w=5.34): 3-Layer Lingnan Soundscape Matrix
    rx, rw = 7.34, 5.34
    sound_cards = [
        (
            "01",
            "真人四语巴士原声",
            "完整保留澳门新福利巴士粤 / 葡 / 普 / 英四语扶手广播，一秒拉进澳门街头日常。",
            False,
        ),
        (
            "02",
            "29 条港澳粤语死磕攻关",
            "踩过普通话串音与电音坑，经粤语母语队友逐句听审打回，男声切原生粤语克隆模型＋人声自动闪避。",
            True,
        ),
        (
            "03",
            "百年 78 转真粤剧《蝴蝶梦》",
            "大关斜巷肉铺收音机流淌老唱片唱腔，以岭南暖旧曲调放大微恐氛围反差。",
            False,
        ),
    ]

    sy = 1.44
    sh = 1.68
    sgap = 0.21
    for num, stitle, sdesc, is_hi in sound_cards:
        add_rect(
            slide,
            rx,
            sy,
            rw,
            sh,
            fill=C_CARD_HI if is_hi else C_CARD,
            border=C_GOLD if is_hi else C_BORDER,
            border_pt=1.3 if is_hi else 1.0,
            border_alpha=88 if is_hi else 68,
            rounded=True,
            radius=0.05,
            shadow=True,
        )
        add_textbox(slide, rx + 0.18, sy + 0.18, 0.72, 0.62, num, size_pt=30.0, color=C_GOLD, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
        add_textbox(slide, rx + 0.96, sy + 0.20, rw - 1.14, 0.40, stitle, size_pt=18.5, color=C_TITLE, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, rx + 0.96, sy + 0.66, rw - 1.14, 0.90, sdesc, size_pt=15.0, color=C_BODY, ea_font=FONT_SANS, line_spacing=1.35)
        sy += sh + sgap

    set_notes(
        slide,
        """【P7｜视听艺术：采风像素 × 29 条粤语】主讲：李丞渊 ｜ 时长：35 秒（累计 4:15）｜ [翻页笔第 7 次]
------------------------------------------------------------
▶ 大字提词：
  • 左上：真去夜探松山防空洞实拍，1:1 还原像素铁门；成年 7 头身撑住阿豪牺牲重量
  • 左下：大场景 640×360 复古像素 × CTM 电话盘/调压台高精拟真反差
  • 右侧：真人四语广播 ＋ 78 转《蝴蝶梦》 ＋ 粤语队友逐句听审，男声切原生粤语克隆模型磨出 29 条港澳粤语

▶ 完整口播：
  视听上，我们刻意做了一层记忆反差。大场景坚持 640×360 经典日恐像素，但绝不是凭空想象——左上角就是我们团队真去夜探松山防空洞的实拍照片，对照着还原进右侧的像素铁门；角色也专门定了成年 7 头身，因为 Q 版小人撑不起阿豪牺牲的重量；而一点开 CTM 投币电话盘和调压台，立刻切换高精拟真界面。
  声音更是这部作品的灵魂。除了真人四语巴士广播和百年 78 转真粤剧《蝴蝶梦》，我们花最大力气磨了这 29 条粤语配音。早期用通用模型频频出现普通话串音和电音，经粤语母语队友逐句打回，最后把男声全线切到原生粤语克隆模型、加上人声自动闪避，才做出各位刚才听到的地道港澳腔。
  [按翻页 → 进入 P8]""",
    )


def build_p8(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(
        slide,
        page_num=8,
        kicker="08 · AI 管线与工程实干",
        title="用工程架构管住 AI 产能：省 2/3 作图量，手机扫码直玩",
        title_size=26.5,
        speaker_badge="主讲 · 李丞渊",
    )

    # LEFT COLUMN (x=0.65, w=5.26, y=1.44 .. 6.90): Raw Base Plate -> Zero-Shader Dynamic Shadow
    lx, lw = 0.65, 5.26
    add_rect(slide, lx, 1.44, lw, 5.46, fill=C_CARD, border=C_BORDER, border_pt=1.0, border_alpha=70, rounded=True, radius=0.04, shadow=True)
    add_textbox(slide, lx + 0.18, 1.54, lw - 0.36, 0.34, "人定 32px 坐标规格 · AI 只出 1 张素颜无光底片", size_pt=15.0, color=C_GOLD, bold=True)

    p_raw = fit_image(ROOT / "assets" / "tilesets" / "room304_011.png", lw - 0.34, 1.94, "p8_raw304", mode="contain")
    add_framed_picture(slide, p_raw, lx + 0.17, 1.92, lw - 0.34, 1.94, border_pt=0.9, shadow=False)

    # Center arrow badge
    add_pill(
        slide,
        lx + 0.38,
        3.98,
        lw - 0.76,
        0.42,
        "▼  Godot 内置灯光零 Shader 实时算三态与阴影  ▼",
        fill=C_CARD_HI,
        border=C_GOLD,
        text_color=C_GOLD,
        size_pt=13.5,
        bold=True,
        border_alpha=85,
    )

    p_lit = fit_image(IMG_ROOT / "03_七章核心场景与机关" / "01_序章_福荣旧酒店304室与铁床光影.png", lw - 0.34, 1.94, "p8_lit304", mode="contain")
    add_framed_picture(slide, p_lit, lx + 0.17, 4.52, lw - 0.34, 1.94, border_pt=0.9, shadow=False)
    add_textbox(slide, lx + 0.18, 6.54, lw - 0.36, 0.28, "省约 2/3 作图量 · 挪床开门实时同步碰撞与物理遮挡", size_pt=13.0, color=C_BODY, bold=True, align=PP_ALIGN.CENTER)

    # RIGHT COLUMN (x=6.16, w=6.52): Multi-device WebGL2 Showcase + 3 Hard Metrics
    rx, rw = 6.16, 6.52
    add_rect(slide, rx, 1.44, rw, 4.30, fill=C_CARD, border=C_BORDER, border_pt=1.0, border_alpha=70, rounded=True, radius=0.04, shadow=True)
    add_textbox(slide, rx + 0.18, 1.54, rw - 0.36, 0.34, "免配置单线程 WebGL2 · 四端真机实测零报错秒开", size_pt=15.0, color=C_GOLD, bold=True)

    # Editorial multi-device mosaic (contain mode -> 100% uncropped virtual touch controls!)
    p_mob = fit_image(IMG_ROOT / "04_跨端WebGL2与演进对比" / "03_WebGL2_手机竖屏触控自适应.png", 1.62, 3.44, "p8_mob", mode="contain")
    add_framed_picture(slide, p_mob, rx + 0.18, 1.94, 1.62, 3.44, border_color=C_GOLD, border_pt=1.0, shadow=False)
    add_textbox(slide, rx + 0.14, 5.42, 1.72, 0.26, "手机竖屏触控", size_pt=12.0, color=C_TITLE, bold=True, align=PP_ALIGN.CENTER)

    # Top-right wide desktop (x=8.16, y=1.94, w=4.34, h=1.80)
    p_desk = fit_image(IMG_ROOT / "04_跨端WebGL2与演进对比" / "01_WebGL2_桌面浏览器首屏实测.png", 4.34, 1.80, "p8_desk", mode="contain")
    add_framed_picture(slide, p_desk, rx + 2.00, 1.94, 4.34, 1.80, border_pt=0.9, shadow=False)
    add_textbox(slide, rx + 2.00, 3.76, 4.34, 0.24, "桌面浏览器（684 KB 思源宋体中文零空白）", size_pt=12.0, color=C_BODY, bold=True, align=PP_ALIGN.CENTER)

    # Bottom-right twin: iPad 4:3 + Foldable
    p_ipad = fit_image(IMG_ROOT / "04_跨端WebGL2与演进对比" / "05_WebGL2_iPad平板4比3自适应.png", 2.09, 1.34, "p8_ipad", mode="contain")
    p_fold = fit_image(IMG_ROOT / "04_跨端WebGL2与演进对比" / "06_WebGL2_折叠屏方屏自适应.png", 2.09, 1.34, "p8_fold", mode="contain")
    add_framed_picture(slide, p_ipad, rx + 2.00, 4.06, 2.09, 1.34, border_pt=0.9, shadow=False)
    add_framed_picture(slide, p_fold, rx + 4.25, 4.06, 2.09, 1.34, border_pt=0.9, shadow=False)
    add_textbox(slide, rx + 2.00, 5.42, 2.09, 0.26, "iPad 4:3 自适应", size_pt=12.0, color=C_BODY, bold=True, align=PP_ALIGN.CENTER)
    add_textbox(slide, rx + 4.25, 5.42, 2.09, 0.26, "折叠屏方屏自适应", size_pt=12.0, color=C_BODY, bold=True, align=PP_ALIGN.CENTER)

    # Bottom 3 engineering metric cards (y=5.90 .. 6.90)
    metrics = [
        ("684 KB", "思源宋体中文子集"),
        ("单线程 Web", "免配置网页扫码秒玩"),
        ("76 份脚本", "无头回归守不卡死底线"),
    ]
    mw = 2.06
    mgap = 0.17
    mx = rx
    for big, small in metrics:
        add_rect(slide, mx, 5.90, mw, 1.00, fill=C_CARD_HI, border=C_GOLD, border_pt=1.0, border_alpha=78, rounded=True, radius=0.08, shadow=True)
        add_textbox(slide, mx + 0.08, 5.98, mw - 0.16, 0.44, big, size_pt=22.0, color=C_GOLD, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM, align=PP_ALIGN.CENTER)
        add_textbox(slide, mx + 0.08, 6.46, mw - 0.16, 0.36, small, size_pt=13.0, color=C_TITLE, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)
        mx += mw + mgap

    set_notes(
        slide,
        """【P8｜AI 管线与工程实干】主讲：李丞渊 ｜ 时长：45 秒（累计 5:00）｜ [翻页笔第 8 次]
------------------------------------------------------------
▶ 大字提词：
  • 原则：人定架构、坐标规格与审美，AI 做高效执行
  • 左：1 张 32px 素颜无光底片 ＋ Godot 零 Shader 算三态滤镜与手电阴影（省 2/3 出图量、碰撞同步）
  • 右：开源思源宋体压成 684 KB 子集，单线程免配置网页版四端零报错秒开 ＋ 76 份无头脚本几秒回归

▶ 完整口播：
  工程上聊聊我们怎么用 20 天跑完七章全流程。开发里我们广泛用 AI 协助出图、写样板代码和自动化测试，原则很明确：人控架构、坐标规格和最终审美，AI 做高效执行。
  看左边：我们让 AI 按 32 像素网格规格，只出一张完全不带光的素颜底片，正常、停电、危险三种氛围和手电实时阴影，全交由 Godot 内置灯光零 Shader 算出来。这一招省下约三分之二的作图量，而且挪动铁床或开门时，碰撞和阴影能实时对齐。
  看右边：为了让评委和同学掏出手机就能玩，我们把开源思源宋体压缩提取成 684 KB 字体子集攻克浏览器中文空白，导出单线程免配置网页版，已在电脑、竖屏手机、iPad 和折叠屏实测零报错秒开；后台还搭了 76 份无头脚本，几秒自动查完不穿墙、不卡死。
  [按翻页 → 进入 P9]""",
    )


def build_p9(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(
        slide,
        page_num=9,
        kicker="09 · 项目管理与真实迭代",
        title="20 天极限冲刺：不恋战，发现不对立刻推翻重做",
        speaker_badge="主讲 · 李丞渊",
    )

    # Column header labels (y=1.34)
    add_textbox(slide, 0.72, 1.34, 3.10, 0.28, "BEFORE · 实测痛点", size_pt=12.5, color=C_MUTED, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM)
    add_textbox(slide, 4.42, 1.34, 3.90, 0.28, "AFTER · 果断推翻重做", size_pt=12.5, color=C_GOLD, bold=True, ea_font=FONT_SANS, latin_font=FONT_NUM)
    add_textbox(slide, 8.64, 1.34, 4.00, 0.28, "终版实机演进铁证", size_pt=12.5, color=C_GOLD, bold=True, ea_font=FONT_SANS)

    rows = [
        (
            "11.8 关键止损",
            "3D 原型精度失控",
            "试跑 8 天发现 3D 场景与光影难以控稳，果断不恋战",
            "11.9 凌晨重开 2D · 先立 005 样板",
            "锁死画风、7 头身与像素密度规范，用 20 天跑通全部七章",
            "pair",
        ),
        (
            "玩法体验返工",
            "第五章原鞋印谜题枯燥",
            "试玩反馈节奏拖沓、压迫感不足，不修修补补",
            "整章推翻重做黑沙潮线 ＋ 拎刀屠夫",
            "改做远光灯潮线三证物搜证与屠夫夜战，一举拉回高潮张力",
            "beach",
        ),
        (
            "视听细节打磨",
            "抠图黑框与粤语串音",
            "母语队友与盲测持续挑刺：血盆带黑边、语音有电音",
            "椭圆抠图 · 相机取景框 · 换粤语模型",
            "肉铺血盆独立椭圆精修、拍照加取景框、男声全线切原生粤语克隆",
            "butcher",
        ),
    ]

    ry = 1.68
    rh = 1.62
    rgap = 0.16

    for tag, b_title, b_desc, a_title, a_desc, kind in rows:
        # Row wrapper subtle card
        add_rect(slide, 0.65, ry, 12.03, rh, fill=C_CARD, border=C_BORDER, border_pt=0.95, border_alpha=68, rounded=True, radius=0.05, shadow=True)

        # Col A: Before (x=0.80, w=3.02)
        add_pill(slide, 0.82, ry + 0.16, 1.54, 0.30, tag, fill=C_RED_DARK, border=C_RED, text_color=C_TITLE, size_pt=11.5, bold=True, border_alpha=85)
        add_textbox(slide, 0.82, ry + 0.54, 3.04, 0.38, b_title, size_pt=17.5, color=C_TITLE, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, 0.82, ry + 0.96, 3.04, 0.56, b_desc, size_pt=14.0, color=C_MUTED, ea_font=FONT_SANS, line_spacing=1.28)

        # Col B: Brass Arrow (x=3.88, w=0.50)
        add_textbox(slide, 3.88, ry + 0.52, 0.50, 0.54, "→", size_pt=26.0, color=C_GOLD, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

        # Col C: After (x=4.42, w=4.02)
        add_textbox(slide, 4.44, ry + 0.24, 4.02, 0.42, a_title, size_pt=18.0, color=C_GOLD, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, 4.44, ry + 0.72, 4.02, 0.76, a_desc, size_pt=15.0, color=C_BODY, ea_font=FONT_SANS, line_spacing=1.32)

        # Col D: Proof visual (x=8.64, w=3.88, h=1.36)
        vx, vy, vw, vh = 8.64, ry + 0.13, 3.88, 1.36
        if kind == "pair":
            p_old = fit_image(IMG_ROOT / "04_跨端WebGL2与演进对比" / "00_演进对比_早期原型_20261109_松山山道.png", 1.78, vh, "p9_old")
            p_new = fit_image(IMG_ROOT / "01_官方宣传图" / "02_大三巴旧街与粤语实景互动.png", 1.78, vh, "p9_new")
            add_framed_picture(slide, p_old, vx, vy, 1.78, vh, border_pt=0.8, shadow=False)
            add_textbox(slide, vx + 1.78, vy + 0.44, 0.32, 0.46, "→", size_pt=16.0, color=C_GOLD, bold=True, align=PP_ALIGN.CENTER)
            add_framed_picture(slide, p_new, vx + 2.10, vy, 1.78, vh, border_color=C_GOLD, border_pt=1.0, shadow=False)
            add_pill(slide, vx + 0.08, vy + 0.08, 0.78, 0.24, "11.9 早期", fill=C_CARD_DARK, border=None, text_color=C_MUTED, size_pt=10.0)
            add_pill(slide, vx + 2.18, vy + 0.08, 0.78, 0.24, "终版实景", fill=C_CARD_HI, border=C_GOLD, text_color=C_GOLD, size_pt=10.0)
        elif kind == "beach":
            p_b = fit_image(IMG_ROOT / "03_七章核心场景与机关" / "13_第五章_黑沙海滩潮线三证物与拎刀屠夫追逐.png", vw, vh, "p9_beach")
            add_framed_picture(slide, p_b, vx, vy, vw, vh, border_color=C_GOLD, border_pt=1.0, shadow=False)
        else:
            p_c = fit_image(IMG_ROOT / "03_七章核心场景与机关" / "06_第三章_大关斜巷旧肉铺椭圆抠图血盆柜台.png", vw, vh, "p9_butcher", anchor=(0.55, 0.30))
            add_framed_picture(slide, p_c, vx, vy, vw, vh, border_color=C_GOLD, border_pt=1.0, shadow=False)

        ry += rh + rgap

    set_notes(
        slide,
        """【P9｜项目管理与真实迭代】主讲：李丞渊 ｜ 时长：30 秒（累计 5:30）｜ [翻页笔第 9 次 · 唯一交棒！]
------------------------------------------------------------
▶ 大字提词：
  • 关键止损：11.8 砍掉失控 3D 原型 → 11.9 凌晨重开 2D、先立 005 视觉样板跑通七章
  • 体验重做：第五章原鞋印太枯燥，整章重做黑沙潮线三证物 ＋ 拎刀屠夫夜战
  • 细节返工：血盆椭圆抠图 · 相机加取景框 · 粤语全线换原生克隆模型
  • ★ 唯一交棒：讲完立刻自然侧身递麦给洪鈿琰，同时 [按翻页] 进入 P10！

▶ 完整口播：
  项目管理上，我们最值的一次决定就是不恋战、敢止损。11 月初我们试过 3D 原型，8 号晚实测精度实在控不住，9 号凌晨果断砍掉从零重开 2D——先立一套 005 视觉样板定死标准，再用剩下不到 20 天把七章完整跑通。
  推进里只要玩着不对，就立刻推翻重改：第五章初版鞋印谜题太枯燥，整章推翻重做成黑沙潮线三证物和拎刀屠夫夜战；肉铺血盆黑框改椭圆抠图、相机加取景框、粤语全线换原生模型。
  20 天能承受这么多推翻重改，全靠我们很务实的团队分工。下面把话筒交给和我一起来的澳门同窗——洪鈿琰，聊聊我们的真实分工和这款游戏的未来。
  [按翻页 → 进入 P10，侧身递麦交棒给洪鈿琰]""",
    )


def build_p10(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(
        slide,
        page_num=10,
        kicker="10 · 团队真实分工 · 菜農子弟",
        title="务实分工：单人全栈省内耗，四位澳门老友守体验",
        speaker_badge="主讲 · 洪鈿琰",
    )

    # Left Hero Pillar (x=0.65, y=1.48, w=4.34, h=5.06)
    add_rect(slide, 0.65, 1.48, 4.34, 5.06, fill=C_CARD_HI, border=C_GOLD, border_pt=1.6, border_alpha=90, rounded=True, radius=0.04, shadow=True)
    add_pill(slide, 0.90, 1.72, 1.80, 0.34, "核心落地引擎", fill=C_CARD_DARK, border=C_GOLD, text_color=C_GOLD, size_pt=12.5, bold=True)
    add_textbox(slide, 0.90, 2.22, 3.84, 0.56, "李丞渊", size_pt=30.0, color=C_TITLE, bold=True, ea_font=FONT_SERIF)
    add_textbox(slide, 0.90, 2.80, 3.84, 0.36, "单人全栈主程 · 制作人", size_pt=16.5, color=C_GOLD, bold=True, ea_font=FONT_SANS)
    add_rect(slide, 0.90, 3.26, 3.84, 0.014, fill=C_BORDER_SOFT, border=None)

    tb_lee = slide.shapes.add_textbox(Inches(0.90), Inches(3.40), Inches(3.84), Inches(2.28))
    tf_l = tb_lee.text_frame
    tf_l.word_wrap = True
    lee_pts = [
        ("程序与关卡：", "统筹七章架构与物理手感"),
        ("AI 与测试：", "搭建美术/粤语管线与 76 份回归"),
        ("跨端交付：", "独立打包 Windows & Web 双端"),
    ]
    for i, (k, v) in enumerate(lee_pts):
        add_rich_paragraph(
            tf_l,
            [
                ("•  ", 15.0, C_GOLD, True, FONT_SANS, FONT_NUM),
                (k, 15.0, C_TITLE, True, FONT_SANS, FONT_NUM),
                (v, 14.8, C_BODY, False, FONT_SANS, FONT_NUM),
            ],
            line_spacing=1.32,
            space_after_pt=10,
            first=(i == 0),
        )

    add_pill(slide, 0.90, 5.88, 3.84, 0.48, "20 天极限冲刺 · 零代码合并内耗", fill=C_CARD_DARK, border=C_GOLD, text_color=C_GOLD, size_pt=14.5, bold=True)

    # Center collaboration glyph
    add_textbox(slide, 5.00, 3.68, 0.44, 0.56, "×", size_pt=28.0, color=C_GOLD, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # Right Collaboration Stack (x=5.46, w=7.22)
    # Top Card: 洪鈿琰 (现场主讲)
    add_rect(slide, 5.46, 1.48, 7.22, 2.46, fill=C_CARD, border=C_GOLD, border_pt=1.2, border_alpha=78, rounded=True, radius=0.04, shadow=True)
    add_pill(slide, 5.72, 1.68, 2.18, 0.32, "现场主讲 · 体验与文化参谋", fill=C_CARD_HI, border=C_GOLD, text_color=C_GOLD, size_pt=12.0, bold=True)
    add_textbox(slide, 8.06, 1.66, 4.40, 0.36, "澳门菜农子弟学校同窗", size_pt=13.0, color=C_MUTED, align=PP_ALIGN.RIGHT)
    add_textbox(slide, 5.72, 2.10, 6.70, 0.48, "洪鈿琰", size_pt=25.0, color=C_TITLE, bold=True, ea_font=FONT_SERIF)

    tb_hong = slide.shapes.add_textbox(Inches(5.72), Inches(2.64), Inches(6.72), Inches(1.20))
    tf_h = tb_hong.text_frame
    tf_h.word_wrap = True
    hong_pts = [
        ("实机细节打磨：", "跑 Demo 试玩提操作优化，推动拍照界面加入取景框"),
        ("早期试音参与：", "亲自录制早期粤语试音干声，全程参与声线方案打磨"),
        ("本土与前景共创：", "聚焦澳门旧城生活质感与后续文旅 / 续作延展方向"),
    ]
    for i, (k, v) in enumerate(hong_pts):
        add_rich_paragraph(
            tf_h,
            [
                ("•  ", 15.0, C_GOLD, True, FONT_SANS, FONT_NUM),
                (k, 15.0, C_TITLE, True, FONT_SANS, FONT_NUM),
                (v, 15.0, C_BODY, False, FONT_SANS, FONT_NUM),
            ],
            line_spacing=1.28,
            space_after_pt=4,
            first=(i == 0),
        )

    # Bottom Card: 胡允贤 · 梁怀智 · 黄俊斌
    add_rect(slide, 5.46, 4.12, 7.22, 2.42, fill=C_CARD, border=C_BORDER, border_pt=1.0, border_alpha=70, rounded=True, radius=0.04, shadow=True)
    add_pill(slide, 5.72, 4.32, 2.66, 0.32, "最挑剔的第一批玩家 · 质量把关", fill=C_CARD_HI, border=C_BORDER, text_color=C_BODY, size_pt=12.0, bold=True)
    add_textbox(slide, 5.72, 4.72, 6.70, 0.46, "胡允贤  ·  梁怀智  ·  黄俊斌", size_pt=23.0, color=C_TITLE, bold=True, ea_font=FONT_SERIF)

    # 3 crisp sub-cards inside bottom card
    sub_roles = [
        ("粤语听感把关", "逐句排查普通话串音\n与电音瑕疵"),
        ("画面细节挑刺", "玩家视角盯紧抠图\n光影与 UI 可读性"),
        ("零攻略实机盲测", "从头盲打暴露卡点\n推动节奏与提示优化"),
    ]
    sx = 5.72
    sw = 2.12
    for rtitle, rdesc in sub_roles:
        add_rect(slide, sx, 5.30, sw, 1.08, fill=C_CARD_DARK, border=C_BORDER_SOFT, border_pt=0.9, border_alpha=85, rounded=True, radius=0.06)
        add_textbox(slide, sx + 0.12, 5.38, sw - 0.24, 0.32, rtitle, size_pt=14.5, color=C_GOLD, bold=True, ea_font=FONT_SANS, align=PP_ALIGN.CENTER)
        add_textbox(slide, sx + 0.10, 5.72, sw - 0.20, 0.60, rdesc, size_pt=13.0, color=C_BODY, ea_font=FONT_SANS, align=PP_ALIGN.CENTER, line_spacing=1.24)
        sx += sw + 0.18

    # Subtle bottom origin line
    add_textbox(
        slide,
        0.65,
        6.68,
        12.03,
        0.30,
        "五位来自澳门「菜农子弟学校」的老同学 — 务实协作，用最省内耗的方式把家乡故事完整落地",
        size_pt=14.0,
        color=C_MUTED,
        align=PP_ALIGN.CENTER,
    )

    set_notes(
        slide,
        """【P10｜团队真实分工】主讲：洪鈿琰 ｜ 时长：25 秒（累计 5:55）｜ [翻页笔第 10 次]
------------------------------------------------------------
▶ 大字提词：
  • 微笑接麦：20 天冲刺，李丞渊单人全栈消灭合代码冲突内耗；四位澳门老友当最挑剔玩家/粤语把关/创意参谋
  • 亲身经历：跑 Demo 提过相机加取景框等细节；早期亲自录过粤语试音干声（后为声线统一切原生粤语克隆模型）

▶ 完整口播：
  各位老师好，我是洪鈿琰。我们五个澳门同窗的分工非常务实：20 天冲刺期里，李丞渊负责单人全栈写代码，彻底省掉了多人合并代码的冲突内耗；我们另外四位老友，就充当最挑剔的第一批真玩家、粤语把关和创意参谋——有负责逐句听审粤语串音的，有盯着画面抠图细节的，也有零攻略从头盲测卡点的。
  我自己跑 Demo 试玩时，就提过像相机拍照界面加上取景框这类手感细节，早期也亲自录过粤语试音干声——虽然后来为了全剧声线统一换了原生粤语克隆模型，但大家一起把家乡的故事一点点磨出来的感觉，特别踏实。
  [按翻页 → 进入 P11]""",
    )


def build_p11(prs: Presentation, azulejo: Path, qr_path: Path) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(
        slide,
        page_num=11,
        kicker="11 · 澳门前景与现场扫码试玩",
        title="从 15 分钟新品节 Demo，走向澳门「1+4」实景联动",
        title_size=26.5,
        speaker_badge="主讲 · 洪鈿琰",
    )

    # Subtle Azulejo watermark at top-right (above header/bg layer — place gently at right margin)
    wm = slide.shapes.add_picture(str(azulejo), Inches(10.25), Inches(0.05), Inches(3.05), Inches(3.05))
    # Move watermark behind content shapes (right after background)
    spTree = slide.shapes._spTree
    spTree.remove(wm._element)
    spTree.insert(2, wm._element)

    # LEFT COLUMN (x=0.65, w=6.28): 3-Step Macau Roadmap
    lx, lw = 0.65, 6.28
    roadmap = [
        (
            "01",
            "15 分钟免费 Demo 冲 Steam 新品节",
            "切出「猫眼 ＋ 33 路红铃」精华段联动大湾区主播；全员澳门人拍「实景对比像素」短视频冷启动。",
        ),
        (
            "02",
            "16 枚图鉴对接澳门「1+4」多元文旅",
            "承接大湾区都市传说快闪受众，延展大三巴、松山防空洞、黑沙海滩实景打卡与文创快闪。",
        ),
        (
            "03",
            "续作深挖澳门独特中葡历史与葡韵",
            "本作先讲透澳门华人旧街烟火，下一程展开澳门独一无二的中葡交融历史与葡韵题材。",
        ),
    ]

    ry = 1.46
    rh = 1.68
    rgap = 0.20
    for num, rtitle, rdesc in roadmap:
        add_rect(slide, lx, ry, lw, rh, fill=C_CARD, border=C_BORDER, border_pt=1.0, border_alpha=72, rounded=True, radius=0.05, shadow=True)
        add_textbox(slide, lx + 0.18, ry + 0.22, 0.72, 0.62, num, size_pt=30.0, color=C_GOLD, bold=True, ea_font=FONT_NUM, latin_font=FONT_NUM)
        add_textbox(slide, lx + 0.94, ry + 0.22, lw - 1.12, 0.40, rtitle, size_pt=18.5, color=C_TITLE, bold=True, ea_font=FONT_SERIF)
        add_textbox(slide, lx + 0.94, ry + 0.72, lw - 1.12, 0.82, rdesc, size_pt=15.0, color=C_BODY, ea_font=FONT_SANS, line_spacing=1.38)
        ry += rh + rgap

    # RIGHT COLUMN (x=7.22, w=5.46): Top Vintage Finale Photo + Bottom HUGE Direct No-VPN QR Card
    rx, rw = 7.22, 5.46

    # Top vintage Polaroid ending frame (y=1.46, h=2.48) — crop strictly to golden dawn jeep + Polaroid (exclude UI buttons & dialogue box!)
    add_rect(slide, rx, 1.46, rw, 2.48, fill=C_CARD, border=C_BORDER, border_pt=1.0, border_alpha=72, rounded=True, radius=0.04, shadow=True)
    add_rect(slide, rx + 0.14, 1.58, rw - 0.28, 1.94, fill=C_CREAM, border=None, shadow=True)
    p_end = fit_image(
        IMG_ROOT / "03_七章核心场景与机关" / "18_结局三_破晓真章三人合照.png",
        rw - 0.44,
        1.78,
        "p11_end",
        crop_box=(0.15, 0.03, 0.99, 0.61),
    )
    slide.shapes.add_picture(str(p_end), Inches(rx + 0.22), Inches(1.66), Inches(rw - 0.44), Inches(1.78))
    add_textbox(
        slide,
        rx + 0.14,
        3.57,
        rw - 0.28,
        0.32,
        "破晓真章 · 承接母校菜农子弟原创 IP「何小涌」的澳门青年表达",
        size_pt=12.5,
        color=C_GOLD,
        bold=True,
        ea_font=FONT_SANS,
        align=PP_ALIGN.CENTER,
    )

    # Bottom HERO QR CARD (y=4.12, h=2.78) — Unmissable from row 15!
    add_rect(slide, rx, 4.12, rw, 2.78, fill=C_CARD_HI, border=C_GOLD, border_pt=2.0, border_alpha=95, rounded=True, radius=0.05, shadow=True)

    # Large white-backed crisp QR code (2.36" x 2.36")
    qr_size = 2.36
    qr_x = rx + 0.20
    qr_y = 4.33
    pic_qr = slide.shapes.add_picture(str(qr_path), Inches(qr_x), Inches(qr_y), Inches(qr_size), Inches(qr_size))
    set_shape_shadow(pic_qr, blur_pt=6.0, dist_pt=2.0, alpha_pct=40)

    # Right text stack next to QR code
    tx = qr_x + qr_size + 0.22
    tw = rw - qr_size - 0.56
    add_pill(
        slide,
        tx,
        4.36,
        tw,
        0.36,
        "国内直连 · 免科学上网",
        fill=C_RED,
        border=None,
        text_color=C_TITLE,
        size_pt=13.0,
        bold=True,
    )
    add_textbox(
        slide,
        tx,
        4.84,
        tw,
        0.78,
        "现在掏出手机扫码\n5 秒直接试玩！",
        size_pt=20.0,
        color=C_TITLE,
        bold=True,
        ea_font=FONT_SERIF,
        line_spacing=1.22,
    )
    add_textbox(
        slide,
        tx,
        5.72,
        tw,
        0.54,
        "触屏直玩大三巴与 33 路\n听真人粤/葡/普/英四语广播",
        size_pt=14.0,
        color=C_GOLD,
        bold=True,
        ea_font=FONT_SANS,
        line_spacing=1.28,
    )
    add_textbox(
        slide,
        tx,
        6.34,
        tw,
        0.38,
        "走进赌城背后，真正的澳门",
        size_pt=13.5,
        color=C_BODY,
        ea_font=FONT_SERIF,
    )

    set_notes(
        slide,
        """【P11｜强记忆点收尾与扫码试玩】主讲：洪鈿琰 ｜ 时长：45 秒（累计 6:40）｜ [停在此页致意鞠躬]
------------------------------------------------------------
▶ 大字提词：
  • 三步落地：① 切猫眼+33 路做 15 分钟免费 Demo 冲 Steam 新品节 ＋ 澳门实景对比短视频；
              ② 16 图鉴对接澳门「1+4」多元文旅（大湾区快闪受众、历史城区打卡）；
              ③ 续作展开澳门独有中葡历史与葡韵
  • 情怀收尾：母校菜农子弟走出原创 IP「何小涌」
  • ★ 动作：手势引向右下角超大二维码——「我们配了国内直连免梯链接，各位老师现在扫码 5 秒就能玩大三巴和 33 路，走进光鲜亮丽的赌城背后，真正的澳门！」

▶ 完整口播：
  作为土生土长的澳门人，开发里我跟大家聊得最多的，就是这款游戏往后怎么走得更远。我们规划了三条很落地的路线：
  第一，把序章猫眼和第四章 33 路红铃切成一个 15 分钟免费试玩 Demo 冲 Steam 新品节，天然适合大湾区主播弹幕互动；同时发挥我们全员澳门人的优势，直接去大三巴、33 路和黑沙拍「实景街区对比游戏像素」的短视频做冷启动；
  第二，近期日本都市传说游戏把海外首站快闪落在了香港，大湾区受众基础非常扎实。我们内置的 16 枚图鉴正好贴合澳门「1+4」多元文旅方向，未来可以联动历史城区做实景打卡和文创快闪；
  第三，这一部讲的是澳门华人老街，澳门最独特的中葡历史与葡韵文化还没展开，续作空间非常大。
  最后说一句心里话：我们的母校菜农子弟学校，曾经走出过全澳年轻人熟知的原创 IP「何小涌」，让我们相信澳门年轻人也能做出属于自己的文化作品。各位老师现在就可以掏出手机扫大屏右下角的二维码——我们专门配了国内直连免科学上网链接，5 秒点开就能试玩大三巴和 33 路，亲身走进光鲜亮丽的赌城背后，真正的澳门。
  谢谢大家，请各位评委老师点评！
  [保持停留在 P11 大码页，两人齐向评委致意鞠躬]""",
    )


# ---------------------------------------------------------------------------
# PowerPoint COM export helper (optional PNG previews & static backup PDF)
# ---------------------------------------------------------------------------

def export_via_powerpoint(pptx_path: Path, png_dir: Path | None = None, pdf_path: Path | None = None) -> None:
    """Use installed Microsoft PowerPoint COM via PowerShell to export crisp PNGs and/or PDF."""
    import subprocess

    pptx_abs = str(pptx_path.resolve())
    ps_lines = [
        "$ErrorActionPreference = 'Stop'",
        "$ppt = New-Object -ComObject PowerPoint.Application",
        "$pres = $ppt.Presentations.Open('" + pptx_abs.replace("'", "''") + "', $true, $false, $false)",
        "try {",
    ]
    if png_dir is not None:
        png_dir.mkdir(parents=True, exist_ok=True)
        ps_lines.append(
            f"  $pres.Export('{str(png_dir.resolve()).replace(chr(39), chr(39)*2)}', 'PNG', 1920, 1080)"
        )
    if pdf_path is not None:
        pdf_path.parent.mkdir(parents=True, exist_ok=True)
        # 32 = ppSaveAsPDF
        ps_lines.append(
            f"  $pres.SaveAs('{str(pdf_path.resolve()).replace(chr(39), chr(39)*2)}', 32)"
        )
    ps_lines += [
        "} finally {",
        "  $pres.Close()",
        "  $ppt.Quit()",
        "  [System.Runtime.Interopservices.Marshal]::ReleaseComObject($pres) | Out-Null",
        "  [System.Runtime.Interopservices.Marshal]::ReleaseComObject($ppt) | Out-Null",
        "}",
    ]
    script = "\n".join(ps_lines)
    res = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"PowerPoint COM export failed:\n{res.stderr}\n{res.stdout}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build 《澳诡实录》 11-slide MAKERS Finals PPTX.")
    parser.add_argument("--embed-media", action="store_true", help="Embed finished 50s MP4 (auto-play) + 3 GIFs")
    parser.add_argument("--export-png", action="store_true", help="Export 1920x1080 PNG of each slide via PowerPoint")
    parser.add_argument("--export-pdf", action="store_true", help="Export static backup PDF via PowerPoint")
    args = parser.parse_args()

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    qr_path = ensure_qr_image()
    azulejo_path = ensure_azulejo_watermark()
    scrim_path = ensure_cover_scrim()
    poster_path = ensure_p2_cinema_poster()

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    build_p1(prs, azulejo_path, scrim_path)
    build_p2(prs, poster_path, embed_media=args.embed_media)
    build_p3(prs)
    build_p4(prs, embed_media=args.embed_media)
    build_p5(prs, embed_media=args.embed_media)
    build_p6(prs)
    build_p7(prs)
    build_p8(prs)
    build_p9(prs)
    build_p10(prs)
    build_p11(prs, azulejo_path, qr_path)

    if args.embed_media:
        out_pptx = OUT_DIR / "《澳诡实录》终期答辩PPT_终版含视频GIF_菜農子弟.pptx"
        out_pdf = OUT_DIR / "《澳诡实录》终期答辩PPT_无动画备份_菜農子弟.pdf"
        png_dir = CACHE_DIR / "preview_embedded"
    else:
        out_pptx = OUT_DIR / "《澳诡实录》终期答辩PPT_占位预览版_菜農子弟.pptx"
        out_pdf = OUT_DIR / "《澳诡实录》终期答辩PPT_占位预览版_静态PDF.pdf"
        png_dir = CACHE_DIR / "preview_placeholder"

    prs.save(str(out_pptx))
    size_mb = out_pptx.stat().st_size / (1024 * 1024)
    print(f"OK  Saved PPTX ({size_mb:.2f} MB): {out_pptx}")

    if args.export_png or args.export_pdf:
        export_via_powerpoint(
            out_pptx,
            png_dir=png_dir if args.export_png else None,
            pdf_path=out_pdf if args.export_pdf else None,
        )
        if args.export_png:
            print(f"OK  Exported 11 PNG previews to: {png_dir}")
        if args.export_pdf:
            print(f"OK  Exported static PDF backup to: {out_pdf}")


if __name__ == "__main__":
    main()
