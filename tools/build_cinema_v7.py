"""Cinema V7 Final Master (59.50s STRICT < 60s, 1920x1080 @ 60fps, Zero-B-Frame ConstQP-17):
- User-Selected 100% REAL Human-Composed BGM Architecture (ZERO AI Music, ZERO abrupt genre whiplash!):
  1. Act I (00.00-12.40): A3 Kevin MacLeod 'Bossa Antigua' (breezy Macau weekend holiday jazz) -> cinema power-cut dip on bar line!
  2. Act II & IV (14.20-33.65 & 39.70-51.00): B4 Kevin MacLeod 'Darkest Child' CLIMAX sections (58s..77.5s continuous arc across
     Ah Hao dying -> Room 304 Peephole Auto-Zoom -> 3 Landmark Wipes -> 99-Step Ghost Ah Hao Chase; then returning at PEAK CLIMAX
     184s..195.3s across Bus 33 -> Handprints -> Red Bell -> Pipe Knock -> High-Voltage Kill!).
  3. Act III (33.65-39.70): Diegetic AM transistor radio static smoothly dialing into 1930s 78rpm Cantonese Opera《蝴蝶梦》!
  4. Act V (51.65-59.50): C5 Mixkit 'Silent Descent' NATURAL ENDING CADENCE (146.58s..154.43s) aligned to the millisecond so
     its final resolving piano chord strikes right on Dawn St. Paul's「澳诡实录」(55.45s) and decays organically to silence at 59.50s!
- Visual Update: Removed Butcher radio zoom -> replaced with normal wide Butcher Shop + vintage antique-gold Picture-in-Picture (图中图)
  playing real Hong Kong Cantonese Opera stage performance (CC BY 3.0) in the clear lower-right area (zero dialog/prompt overlap!)."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SRC_2K = ROOT / "配音试玩.mp4"
V6_WORK = ROOT / "docs" / "build_reports" / "trailer_v6_work"
V7_WORK = ROOT / "docs" / "build_reports" / "trailer_v7_work"
CARDS_DIR = V6_WORK / "cards_1080p"
SEQS_V6 = V6_WORK / "seqs_60fps"
SEQS_V7 = V7_WORK / "seqs_60fps"
MIXKIT = V6_WORK / "real_audio" / "mixkit_sfx"
BGM_PACK = ROOT / "finals_pack" / "05_本地试玩成品包_不入Git" / "答辩视频与GIF" / "BGM候选试听包"
OPERA_STAGE_WEBM = V6_WORK / "opera_pip" / "cantonese_opera_stage_ccby.webm"
HANDPRINT_CACHED = ROOT / "docs" / "build_reports" / "trailer_v2_work" / "handprint_1080p" / "clean"

OUT_DIR = ROOT / "finals_pack" / "05_本地试玩成品包_不入Git" / "答辩视频与GIF"
FINAL_MP4 = OUT_DIR / "《澳诡实录》50秒终期答辩预告片_电影终版.mp4"
FFMPEG = Path(r"C:\Users\29613\AppData\Local\JianyingPro\Apps\9.2.0.13524\ffmpeg.exe")

BGM_A3 = BGM_PACK / "A3_轻快港澳假日爵士_KevinMacLeod_BossaAntigua.mp3"
BGM_B4 = BGM_PACK / "B4_诡异八音盒与大提琴_KevinMacLeod_DarkestChild.mp3"
BGM_C5 = BGM_PACK / "C5_哀伤缓拍钢琴余韵_Mixkit_SilentDescent.mp3"

TOTAL_DUR = 59.50

CINEMA_GRADE = (
    "curves=master='0/0 0.22/0.20 0.78/0.80 1/1',"
    "colorbalance=rs=-0.018:gs=0.008:bs=0.014:rh=0.024:gh=0.010:bh=-0.014,"
    "vignette=PI/6.5:eval=init"
)
CROP_2K_CINEMA = (
    "crop=2516:1416:22:24,"
    "scale=1920:1080:flags=bicubic,"
    f"{CINEMA_GRADE}"
)
LOCK_CINEMA_BARS = (
    "drawbox=0:0:1920:108:black:t=fill,"
    "drawbox=0:972:1920:108:black:t=fill"
)


def run_cmd(cmd: list[str], label: str) -> None:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"FAIL [{label}]:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
        raise RuntimeError(f"Command failed: {label}")
    print(f"OK   {label}")


def _ppm_ok(seq_dir: Path, want: int) -> bool:
    if not seq_dir.exists():
        return False
    files = sorted(seq_dir.glob("f_*.ppm"))
    if len(files) != want:
        return False
    return files[0].read_bytes()[:20].startswith(b"P6\n1920 1080\n255\n")


def _smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def build_opera_pip_frame_overlay() -> Path:
    """Render a crisp 1920x1080 transparent antique-gold PiP frame + caption plaque via headless Edge,
    placed cleanly at x=1220..1860, y=542..902 (zero overlap with prompt x=480..1110 or upper dialog y=20..540!)."""
    out = V7_WORK / "pip_frame_overlay.png"
    V7_WORK.mkdir(parents=True, exist_ok=True)
    if out.exists():
        return out

    edge_candidates = [
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    ]
    browser = next((p for p in edge_candidates if p.exists()), None)
    if browser is None:
        raise RuntimeError("Edge/Chrome not found")

    html = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html, body {
  margin: 0; padding: 0; width: 1920px; height: 1080px; overflow: hidden; background: transparent;
}
/* Outer shadow + antique gold bezel cleanly between upper dialog (y=540) and bottom checklist (y=918)!
   Video sits at x=1278, y=551, w=560, h=315; caption bar y=866..908 -> total y=548..911 (ZERO overlap anywhere!) */
.bezel {
  position: absolute; left: 1275px; top: 548px; width: 566px; height: 364px;
  border: 3px solid rgba(242, 202, 112, 0.92);
  border-radius: 6px;
  box-shadow: 0 16px 40px rgba(0, 0, 0, 0.90), 0 0 22px rgba(226, 178, 84, 0.32);
  box-sizing: border-box;
  pointer-events: none;
}
.caption-bar {
  position: absolute; left: 1278px; top: 864px; width: 560px; height: 45px;
  background: linear-gradient(90deg, rgba(8, 17, 13, 0.95) 0%, rgba(14, 24, 18, 0.94) 100%);
  border-top: 2px solid rgba(242, 202, 112, 0.72);
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 18px; box-sizing: border-box;
}
.cap-main {
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 27px; font-weight: 700; letter-spacing: 3px;
  color: #FCE9AE;
  text-shadow: 0 2px 10px rgba(0,0,0,0.95);
}
.cap-sub {
  font-family: 'STZhongsong', 'FangSong', 'SimSun', serif;
  font-size: 18px; letter-spacing: 2px;
  color: rgba(232, 214, 178, 0.86);
}
</style></head><body>
<div class="bezel"></div>
<div class="caption-bar">
  <div class="cap-main">非遗粤剧 ·《蝴蝶梦》</div>
  <div class="cap-sub">78转古唱片实录</div>
</div>
</body></html>"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        hp = Path(td) / "pip.html"
        hp.write_text(html, encoding="utf-8")
        subprocess.run(
            [
                str(browser), "--headless=new", "--disable-gpu", "--no-sandbox",
                "--hide-scrollbars", "--force-device-scale-factor=1",
                "--window-size=1920,1080", "--default-background-color=00000000",
                f"--screenshot={out.resolve()}", hp.resolve().as_uri(),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30,
        )
    print(f"OK   rendered antique-gold opera PiP bezel -> {out.name}")
    return out


def render_butcher_opera_pip_sequence() -> Path:
    """Normal wide Butcher Shop (NO ZOOM!) 1059.75s..1061.60s (1.85s = 111 frames)
    with vintage-graded real Cantonese Opera stage Picture-in-Picture cleanly framed in lower-right."""
    SEQS_V7.mkdir(parents=True, exist_ok=True)
    out_dir = SEQS_V7 / "v7_butcher_opera_pip"
    want = 111
    if _ppm_ok(out_dir, want):
        print(f"SKIP 1080p60 Butcher Opera PiP ({want} cached)")
        return out_dir

    bezel_png = build_opera_pip_frame_overlay()
    raw_bg = V7_WORK / "raw_butcher_bg"
    raw_pip = V7_WORK / "raw_opera_pip"
    for d in (raw_bg, raw_pip):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)

    # 1. Extract normal 1.0x wide Butcher Shop 1080p60 frames (1059.75s..1061.60s)
    run_cmd(
        [
            str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
            "-ss", "1059.75", "-t", "2.00", "-i", str(SRC_2K),
            "-vf", "crop=2516:1416:22:24,scale=1920:1080:flags=bicubic,fps=60",
            "-vframes", str(want),
            str(raw_bg / "b_%04d.png"),
        ],
        "extract normal 1.0x wide Butcher Shop frames (no zoom)",
    )

    # 2. Extract 560x315 real Cantonese Opera stage video frames (t=28.5s..30.5s, warm vintage film grade!)
    run_cmd(
        [
            str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
            "-ss", "28.50", "-t", "2.10", "-i", str(OPERA_STAGE_WEBM),
            "-vf", "scale=560:315:force_original_aspect_ratio=increase,crop=560:315,"
                   "colorbalance=rs=0.05:gs=0.01:bs=-0.05:rm=0.04:bm=-0.04,vignette=PI/4.5:eval=init,fps=60",
            "-vframes", str(want),
            str(raw_pip / "p_%04d.png"),
        ],
        "extract vintage-graded real Cantonese Opera PiP frames (560x315 @ 60fps)",
    )

    bezel_rgba = Image.open(bezel_png).convert("RGBA")
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    bgs = sorted(raw_bg.glob("b_*.png"))
    pips = sorted(raw_pip.glob("p_*.png"))

    for i in range(want):
        bg = Image.open(bgs[min(i, len(bgs) - 1)]).convert("RGBA")
        t_s = i / 60.0
        # Smooth PiP entrance 0.12s..0.34s, clean hold through 1.65s, smooth exit 1.65s..1.83s
        if t_s < 0.12:
            alpha = 0.0
        elif t_s < 0.34:
            alpha = _smoothstep((t_s - 0.12) / 0.22)
        elif t_s <= 1.65:
            alpha = 1.0
        else:
            alpha = 1.0 - _smoothstep((t_s - 1.65) / 0.18)

        if alpha > 0.01:
            pip_img = Image.open(pips[min(i, len(pips) - 1)]).convert("RGBA")
            canvas = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
            canvas.paste(pip_img, (1278, 551))
            canvas = Image.alpha_composite(canvas, bezel_rgba)
            if alpha < 0.999:
                r, g, b, al = canvas.split()
                al = al.point(lambda v: int(v * alpha))
                canvas = Image.merge("RGBA", (r, g, b, al))
            bg = Image.alpha_composite(bg, canvas)

        bg.convert("RGB").save(out_dir / f"f_{i:04d}.ppm", format="PPM")

    shutil.rmtree(raw_bg)
    shutil.rmtree(raw_pip)
    print(f"OK   1080p60 Butcher Opera PiP sequence ({want} frames, ZERO zoom)")
    return out_dir


def build_cinema_v7_audio() -> Path:
    """User-Selected A3 (Bossa Antigua) + B4 (Darkest Child CLIMAX) + C5 (Silent Descent NATURAL ENDING)
    with surgical musical transitions, ZERO abrupt genre jumps, ZERO AI music!"""
    v6v = ROOT / "assets" / "audio" / "v6" / "voice"
    v6 = ROOT / "assets" / "audio" / "v6"
    demo = ROOT / "assets" / "audio" / "demo"
    rec = ROOT / "assets" / "audio" / "recorded"

    jiamin_wav = V6_WORK / "jiamin_promise_455.wav"
    dying_wav = V6_WORK / "teammate_ahhao_dying_540.wav"
    ghost_wav = V6_WORK / "teammate_ahhao_ghost_355.wav"
    for p in (jiamin_wav, dying_wav, ghost_wav, BGM_A3, BGM_B4, BGM_C5):
        if not p.exists():
            raise FileNotFoundError(f"Missing audio stem: {p}")

    audio_tracks = [
        # === ACT I (00.00 - 12.40): A3 'Bossa Antigua' (Sunny Macau Weekend Jazz!) ===
        # Natural gentle power-down taper right on the 12.40s nightfall bulb-pop + sub-drop!
        (
            BGM_A3,
            0,
            0.34,
            "atrim=start=0.00:duration=12.42,asetpts=PTS-STARTPTS,"
            "afade=t=in:st=0:d=0.45,afade=t=out:st=11.90:d=0.52",
        ),
        (v6v / "bus_handrail_4lang_v6.wav", 3080, 1.34, "atrim=0:2.55,afade=t=in:st=0:d=0.05,afade=t=out:st=2.37:d=0.18"),
        (demo / "pickup_coin.wav", 3800, 0.96, ""),
        (rec / "camera_shutter.wav", 7600, 1.12, ""),
        (jiamin_wav, 7820, 1.48, "atrim=0:4.55"),

        # === NIGHTFALL TRANSITION (12.40 - 14.40): Clean Cinema Power-Cut + Boom Bridging A3 -> B4! ===
        (MIXKIT / "impact_big_1486.mp3", 12400, 0.90, "atrim=0:2.10,afade=t=out:st=1.35:d=0.75"),
        (demo / "scare_bulb_pop.wav", 12420, 0.86, ""),
        (demo / "power_failure_026.wav", 13150, 0.58, "atrim=0:1.25,afade=t=out:st=0.95:d=0.30"),
        (demo / "jumpscare_shriek_122.wav", 13720, 0.76, "atrim=0:0.68,afade=t=out:st=0.44:d=0.24"),

        # === ACT II (14.20 - 33.90): B4 'Darkest Child' CLIMAX ARC #1 (58.0s..77.7s — ONE UNBROKEN CONTINUOUS SCORE!) ===
        # Gently rises out of nightfall -> tenderly eerie celesta/cello under Teammate Ah Hao Dying ->
        # swells darkly across Room 304 Auto-Zoom & 3 Landmark Wipes -> hits full orchestral dread on 99-Step Ghost Chase!
        # Dynamically ducked under voices (Ah Hao dying 0..5.6s, 99-step ghost 15.8..19.5s) and fuller during Wipes (8.0..15.8s)!
        (
            BGM_B4,
            14200,
            1.00,
            "atrim=start=58.00:duration=19.75,asetpts=PTS-STARTPTS,"
            "volume='if(lt(t,5.65),0.34,if(lt(t,8.00),0.44,if(lt(t,15.85),0.64,0.46)))':eval=frame,"
            "afade=t=in:st=0:d=0.85,afade=t=out:st=18.85:d=0.90",
        ),
        # REAL Teammate Ah Hao Dying voice (14.45 - 19.85)
        (dying_wav, 14450, 1.54, "atrim=0:5.40"),
        # Room 304 Cursor Auto-Zoom (19.85 - 21.00): Heartbeat Drum + Shrill Riser -> Instant Click Boom + Grudge Croak!
        (MIXKIT / "horror_drum_hit_490.mp3", 19850, 1.00, "atrim=0:1.10"),
        (MIXKIT / "riser_trailer_2350.mp3", 19880, 0.72, "atrim=start=2.20:duration=1.12,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.18"),
        (MIXKIT / "impact_big_1486.mp3", 21000, 1.02, "atrim=0:1.10,afade=t=out:st=0.80:d=0.30"),
        (v6 / "peephole_grudge_croak_v6.wav", 21000, 1.38, "atrim=0:1.08,afade=t=out:st=0.90:d=0.18"),

        # 3 Landmark Wipes subtle whoosh accents + Hac Sa waves (same B4 unbroken underneath!)
        (MIXKIT / "whoosh_impact_488.mp3", 22080, 0.62, "atrim=0:1.40,afade=t=out:st=0.95:d=0.45"),
        (MIXKIT / "whoosh_impact_488.mp3", 23800, 0.28, "lowpass=f=1800,atrim=0:1.05,afade=t=out:st=0.70:d=0.35"),
        (MIXKIT / "whoosh_impact_488.mp3", 26100, 0.28, "lowpass=f=1800,atrim=0:1.05,afade=t=out:st=0.70:d=0.35"),
        (demo / "beach_waves_ambience.wav", 27850, 0.34, "atrim=0:2.15,afade=t=in:st=0:d=0.22,afade=t=out:st=1.80:d=0.35"),

        # 99-Step Ghost Ah Hao Chase (30.05 - 33.65): Heavy Boom + Heartbeat + REAL Teammate Ghost Voice over B4 swell!
        (MIXKIT / "impact_big_1486.mp3", 30050, 0.92, "atrim=0:1.50,afade=t=out:st=1.00:d=0.50"),
        (MIXKIT / "horror_drum_hit_490.mp3", 31650, 0.62, "atrim=0:1.10"),
        (ghost_wav, 30100, 1.56, "atrim=0:3.55"),

        # === ACT III (33.65 - 39.70): Diegetic AM Radio Crossfade into 78rpm Cantonese Opera《蝴蝶梦》! ===
        (MIXKIT / "whoosh_impact_488.mp3", 33650, 0.65, "atrim=0:1.20,afade=t=out:st=0.85:d=0.35"),
        (MIXKIT / "terror_radio_1157.mp3", 34050, 0.38, "atrim=0:1.45,afade=t=in:st=0:d=0.18,afade=t=out:st=1.00:d=0.45"),
        (v6 / "cantonese_opera_butterfly_v6.wav", 34400, 0.90, "atrim=0:5.35,afade=t=in:st=0:d=0.35,afade=t=out:st=4.85:d=0.50"),
        (rec / "ch3_balance_weight.wav", 36550, 0.92, ""),
        (rec / "ch3_balance_settle.wav", 37150, 0.95, ""),
        (rec / "lock_mechanism.wav", 37480, 0.88, "atrim=0:0.42,afade=t=out:st=0.30:d=0.12"),
        (MIXKIT / "horror_drum_hit_490.mp3", 37900, 0.84, "atrim=0:1.10"),
        (v6 / "jumpscare_butcher_v6.wav", 37920, 0.86, "atrim=0:1.78,afade=t=out:st=1.45:d=0.33"),

        # === ACT IV (39.55 - 51.00): B4 'Darkest Child' PEAK CLIMAX RETURN (184.0s..195.45s)! ===
        # Smooth 0.45s crossfade out of 78rpm opera -> stealthy eerie celesta under Bus 33 Cantonese PA (0.28),
        # then SWELLING FULL DARK ORCHESTRAL CLIMAX (0.70 -> 0.88) across Handprints -> Red Bell -> Pipe Knock -> Electric Arc!
        (MIXKIT / "impact_big_1486.mp3", 39700, 0.88, "atrim=0:1.45,afade=t=out:st=1.00:d=0.45"),
        (
            BGM_B4,
            39550,
            1.00,
            "atrim=start=184.00:duration=11.45,asetpts=PTS-STARTPTS,"
            "volume='if(lt(t,4.95),0.26,if(lt(t,5.60),0.26+(t-4.95)*0.68,min(0.88,0.70+(t-5.60)*0.035)))':eval=frame,"
            "afade=t=in:st=0:d=0.55,afade=t=out:st=11.30:d=0.15",
        ),
        # UNHURRIED FULL Bus 33 Cantonese PA ('下一站……枉死坡……千祈唔好落车……')
        (v6v / "bus_anomaly_pa_v6.wav", 40420, 1.50, "atrim=0:4.15,afade=t=out:st=3.92:d=0.23"),
        (demo / "window_slap.wav", 44620, 1.24, ""),
        (MIXKIT / "horror_drum_hit_490.mp3", 44640, 0.86, "atrim=0:1.10"),
        (demo / "bus_bell_chime.wav", 46200, 1.32, ""),
        (demo / "step_metal_0.wav", 47850, 1.30, ""),
        (demo / "step_metal_0.wav", 48220, 1.30, ""),
        (demo / "step_metal_1.wav", 48720, 1.38, ""),
        # Climax Riser -> High-Voltage Cyan Arc Blast + Hollywood Sub-Drop -> HARD CUT TO -91 dB DEAD SILENCE AT 51.00!
        (MIXKIT / "riser_trailer_2350.mp3", 49100, 0.72, "atrim=start=2.30:duration=0.98,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.15"),
        (demo / "electric_arc_blast.wav", 50060, 1.12, "atrim=0:0.93,afade=t=out:st=0.79:d=0.14"),
        (MIXKIT / "impact_big_1486.mp3", 50080, 1.00, "atrim=0:0.91,afade=t=out:st=0.77:d=0.14"),

        # === [51.00 - 51.62: 0.62s ABSOLUTE -91 dB DEAD SILENCE BREATH!] ===
        # === ACT V (51.62 - 59.50):「阿豪呢？」+ C5 'Silent Descent' EXACT NATURAL ENDING CADENCE! ===
        # C5 starts at 146.58s (at t=51.65s): descending tender notes under '阿豪呢？' ->
        # EXACT FINAL RESOLVING PIANO CHORD (150.38s) STRIKES AT 55.45s RIGHT AS「澳诡实录」APPEARS ->
        # NATURALLY RINGS OUT AND RESOLVES INTO ORGANIC SILENCE RIGHT AT 59.50s (154.43s)!
        (v6v / "jiamin_ch6_where_ahhao_v6.wav", 51620, 1.54, "atrim=0:3.77,afade=t=out:st=3.62:d=0.15"),
        (
            BGM_C5,
            51650,
            1.15,
            "atrim=start=146.58:duration=7.85,asetpts=PTS-STARTPTS,"
            "afade=t=in:st=0:d=0.65,afade=t=out:st=7.25:d=0.60",
        ),
    ]

    a_inputs: list[str] = []
    a_chains: list[str] = []
    a_labels: list[str] = []
    for i, (apath, delay_ms, vol, extra) in enumerate(audio_tracks):
        if not apath.exists():
            raise FileNotFoundError(f"Missing audio asset: {apath}")
        a_inputs += ["-i", str(apath)]
        parts = ["aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"]
        if extra:
            parts.append(extra)
        if abs(vol - 1.0) > 0.001:
            parts.append(f"volume={vol:.2f}")
        if delay_ms > 0:
            parts.append(f"adelay={delay_ms}|{delay_ms}")
        a_chains.append(f"[{i}:a]{','.join(parts)}[a{i}]")
        a_labels.append(f"[a{i}]")

    mix_filter = (
        ";".join(a_chains)
        + f";{''.join(a_labels)}amix=inputs={len(audio_tracks)}:duration=longest:dropout_transition=0:normalize=0,"
        + f"atrim=0:{TOTAL_DUR:.3f},loudnorm=I=-14:TP=-1.0:LRA=11[aout]"
    )

    V7_WORK.mkdir(parents=True, exist_ok=True)
    mixed_wav = V7_WORK / "trailer_v7_audio_59s.wav"
    run_cmd(
        [
            str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
            *a_inputs,
            "-filter_complex", mix_filter,
            "-map", "[aout]",
            "-t", f"{TOTAL_DUR:.3f}",
            "-ar", "48000",
            "-ac", "2",
            str(mixed_wav),
        ],
        f"mix {len(audio_tracks)}-track seamless A3+B4(Climax)+C5(Natural Ending) V7 audio ({TOTAL_DUR:.2f}s)",
    )
    return mixed_wav


def render_v7_single_pass_master(pip_seq_dir: Path, mixed_wav: Path) -> None:
    """Single-pass Zero-B-Frame ConstQP-17 1920x1080 @ 60fps V7 Master (59.50s STRICT < 60s!)."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not _ppm_ok(HANDPRINT_CACHED, 108):
        raise RuntimeError(f"Missing cached 1080p Bus 33 handprints at {HANDPRINT_CACHED}")

    timeline = [
        # ACT I (00.00 - 12.40): A3 Sunny Macau Holiday Jazz
        ("seq_card", SEQS_V6 / "v6_card_opening", 1.15),                                                            # 00.00-01.15 原本，只是周末两日游
        ("src_ov", 172.90, 1.85, 1.85, "fade=t=in:st=0:d=0.20:color=black", CARDS_DIR / "ov_hkzm_bus.png"),        # 01.15-03.00 港珠澳大桥
        ("src_ov", 184.70, 3.35, 3.35, "", CARDS_DIR / "ov_transmac_bus.png"),                                      # 03.00-06.35 澳门口岸 · 新福利巴士 MOP $6
        ("src", 212.60, 1.45, 1.45, "fade=t=out:st=1.29:d=0.16:color=white"),                                       # 06.35-07.80 Green viewfinder + flash
        ("src", 294.20, 4.60, 4.60, "fade=t=in:st=0:d=0.14:color=white,fade=t=out:st=4.42:d=0.18:color=black"),     # 07.80-12.40 Jiamin knock promise!

        # ACT II-a (12.40 - 22.10): Power-Cut Boom -> B4 Darkest Child Climax Arc #1!
        ("seq_card", SEQS_V6 / "v6_card_night", 0.75),                                                              # 12.40-13.15 入夜，一切都变了
        ("src", 380.50, 1.25, 1.25, "fade=t=in:st=0:d=0.08:color=black"),                                           # 13.15-14.40 Blackout -> screaming ghost
        ("src", 398.35, 5.15, 5.45, "fade=t=out:st=5.25:d=0.20:color=black"),                                       # 14.40-19.85 Ah Hao dying (REAL TEAMMATE!)
        ("seq_grade", SEQS_V6 / "v6_zoom_peephole", 1.15, "fade=t=in:st=0:d=0.10:color=black"),                     # 19.85-21.00 CURSOR AUTO-ZOOM '凑近猫眼往外看'!
        ("src", 526.40, 1.10, 1.10, "fade=t=out:st=0.94:d=0.16:color=black"),                                       # 21.00-22.10 INSTANT SNAP 2K Bloodshot Eyeball!

        # ACT II-b (22.10 - 33.65): Same Unbroken B4 Climax across 3 Wipes + 99-Step Ghost Ah Hao Chase!
        ("seq_card", SEQS_V6 / "v6_card_landmarks", 1.05),                                                          # 22.10-23.15 所有地标 · 高度还原 (1.05s!)
        ("seq", SEQS_V6 / "v6_wipe_stpaul", 2.30),                                                                  # 23.15-25.45 WIPE 1 大三巴实景 <-> 游戏场景还原
        ("seq", SEQS_V6 / "v6_wipe_bunker", 2.30),                                                                  # 25.45-27.75 WIPE 2 作者实地夜探 <-> 游戏 1:1 还原
        ("seq", SEQS_V6 / "v6_wipe_hacsa", 2.30),                                                                   # 27.75-30.05 WIPE 3 黑沙夜拍 <-> 全地图无UI黑沙
        ("src", 965.00, 3.60, 3.60, "fade=t=in:st=0:d=0.08:color=black,fade=t=out:st=3.42:d=0.18:color=black"),     # 30.05-33.65 99-Step Ghost Ah Hao Chase!

        # ACT III (33.65 - 39.70): '八仙饭店' -> NORMAL WIDE Butcher + Cantonese Opera PiP (NO ZOOM!) -> Real Human Scale & Butcher!
        ("seq_card", SEQS_V6 / "v6_card_baxian", 0.75),                                                             # 33.65-34.40 八仙饭店
        ("seq_grade", pip_seq_dir, 1.85, "fade=t=in:st=0:d=0.08:color=black"),                                      # 34.40-36.25 Wide Butcher + Cantonese Opera PiP!
        ("src", 1204.45, 1.65, 1.65, ""),                                                                           # 36.25-37.90 REAL HUMAN 2K 16-liang scale unlock
        ("src", 1206.75, 1.80, 1.80, "fade=t=out:st=1.64:d=0.16:color=black"),                                      # 37.90-39.70 REAL HUMAN 2K Butcher cleaver burst

        # ACT IV (39.70 - 51.00): B4 Peak Climax Return across Bus 33 -> Pipe Knock -> High-Voltage Kill!
        ("seq_card", SEQS_V6 / "v6_card_bus33", 0.70),                                                              # 39.70-40.40 33 路末班车
        ("src", 1278.70, 4.20, 4.20, "fade=t=in:st=0:d=0.10:color=black"),                                          # 40.40-44.60 Bus 33 枉死坡 LED (UNHURRIED PA!)
        ("seq", HANDPRINT_CACHED, 1.35),                                                                            # 44.60-45.95 1080p wet window handprints
        ("src", 1284.65, 1.65, 1.65, ""),                                                                           # 45.95-47.60 Pull red brass bell & rear exit
        ("src", 1560.35, 1.50, 1.50, ""),                                                                           # 47.60-49.10 PAYOFF: Jiamin pipe knock 2-1!
        ("src", 1603.45, 1.80, 1.90, ""),                                                                           # 49.10-51.00 2K High-Voltage Cyan Arc Boss Kill!

        # ACT V (51.00 - 59.50): 0.62s Dead Silence ->「阿豪呢？」+ C5 Exact Natural Ending Cadence!
        ("blk", 0.26),                                                                                              # 51.00-51.26 -91 dB dead silence
        ("src", 1618.25, 0.36, 0.36, "fade=t=in:st=0:d=0.08:color=black"),                                          # 51.26-51.62 Silent blast door opening
        ("src", 1618.70, 2.95, 3.60, "fade=t=out:st=3.34:d=0.26:color=black"),                                      # 51.62-55.22 Jiamin tearful「阿豪呢？」
        ("seq_card", SEQS_V6 / "v6_end_title", 2.00),                                                               # 55.22-57.22 Dawn「澳诡实录」(C5 final chord!)
        ("seq_card", SEQS_V6 / "v6_end_credits", 2.28),                                                             # 57.22-59.50 HKZM Bookend「菜農子弟」(natural tail!)
    ]

    total = 0.0
    for item in timeline:
        kind = item[0]
        if kind == "blk":
            total += item[1]
        elif kind in ("seq", "seq_card", "seq_grade"):
            total += item[2]
        else:
            total += item[3]
    assert abs(total - TOTAL_DUR) < 0.001, f"Timeline mismatch: {total:.3f}s"
    assert total < 60.0
    print(f"Verified exact V7 timeline: {len(timeline)} segments = {total:.2f}s (STRICT < 60s!)")

    ff_inputs: list[str] = []
    fc_parts: list[str] = []
    v_labels: list[str] = []
    in_idx = 0

    for idx, item in enumerate(timeline):
        tag = f"[v{idx}]"
        kind = item[0]
        if kind == "blk":
            dur = item[1]
            fc_parts.append(f"color=c=black:s=1920x1080:r=60:d={dur:.3f},setsar=1,setpts=PTS-STARTPTS{tag}")
        elif kind == "seq_card":
            _, seq_dir, dur = item
            ff_inputs += ["-framerate", "60", "-i", str(seq_dir / "f_%04d.ppm")]
            fc_parts.append(
                f"[{in_idx}:v]scale=1920:1080:flags=bicubic,{LOCK_CINEMA_BARS},fps=60,setsar=1,trim=duration={dur:.3f},setpts=PTS-STARTPTS{tag}"
            )
            in_idx += 1
        elif kind == "seq_grade":
            _, seq_dir, dur, extra = item
            ff_inputs += ["-framerate", "60", "-i", str(seq_dir / "f_%04d.ppm")]
            chain = [CINEMA_GRADE, "fps=60", f"trim=duration={dur:.3f}", "setpts=PTS-STARTPTS"]
            if extra:
                chain.append(extra)
            chain.append("setsar=1")
            fc_parts.append(f"[{in_idx}:v]{','.join(chain)}{tag}")
            in_idx += 1
        elif kind == "seq":
            _, seq_dir, dur = item
            ff_inputs += ["-framerate", "60", "-i", str(seq_dir / "f_%04d.ppm")]
            fc_parts.append(
                f"[{in_idx}:v]scale=1920:1080:flags=bicubic,fps=60,setsar=1,trim=duration={dur:.3f},setpts=PTS-STARTPTS{tag}"
            )
            in_idx += 1
        elif kind == "src_ov":
            _, st, in_dur, out_dur, extra, ov_png = item
            src_i = in_idx
            ov_i = in_idx + 1
            ff_inputs += ["-ss", f"{st:.3f}", "-t", f"{in_dur + 0.14:.3f}", "-i", str(SRC_2K)]
            ff_inputs += ["-loop", "1", "-t", f"{out_dur:.3f}", "-i", str(ov_png)]
            chain = [CROP_2K_CINEMA, "setpts=PTS-STARTPTS", "fps=60", f"trim=duration={out_dur:.3f}", "setpts=PTS-STARTPTS"]
            if extra:
                chain.append(extra)
            chain.append("setsar=1")
            fc_parts.append(f"[{src_i}:v]{','.join(chain)}[base{idx}]")
            fc_parts.append(
                f"[{ov_i}:v]format=rgba,fade=t=in:st=0.08:d=0.18:alpha=1,fade=t=out:st={out_dur - 0.22:.2f}:d=0.18:alpha=1[ov{idx}]"
            )
            fc_parts.append(f"[base{idx}][ov{idx}]overlay=0:0:shortest=1,setsar=1{tag}")
            in_idx += 2
        else:
            _, st, in_dur, out_dur, extra = item
            ff_inputs += ["-ss", f"{st:.3f}", "-t", f"{in_dur + 0.14:.3f}", "-i", str(SRC_2K)]
            chain = [CROP_2K_CINEMA]
            if abs(out_dur - in_dur) > 0.01:
                factor = out_dur / in_dur
                chain.append(f"setpts={factor:.5f}*(PTS-STARTPTS)")
            else:
                chain.append("setpts=PTS-STARTPTS")
            chain.append("fps=60")
            chain.append(f"trim=duration={out_dur:.3f}")
            chain.append("setpts=PTS-STARTPTS")
            if extra:
                chain.append(extra)
            chain.append("setsar=1")
            fc_parts.append(f"[{in_idx}:v]{','.join(chain)}{tag}")
            in_idx += 1
        v_labels.append(tag)

    audio_idx = in_idx
    ff_inputs += ["-i", str(mixed_wav)]
    fc_parts.append(f"{''.join(v_labels)}concat=n={len(timeline)}:v=1:a=0[vout]")

    fc_file = V7_WORK / "filter_complex_v7.txt"
    fc_file.write_text(";\n".join(fc_parts), encoding="utf-8")

    run_cmd(
        [
            str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
            *ff_inputs,
            "-filter_complex_script", str(fc_file),
            "-map", "[vout]",
            "-map", f"{audio_idx}:a:0",
            "-t", f"{TOTAL_DUR:.3f}",
            "-r", "60",
            "-c:v", "h264_nvenc",
            "-preset", "p6",
            "-rc", "constqp",
            "-qp", "17",
            "-bf", "0",
            "-g", "60",
            "-profile:v", "high",
            "-level", "4.2",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "256k",
            "-ar", "48000",
            "-ac", "2",
            "-movflags", "+faststart",
            "-shortest",
            str(FINAL_MP4),
        ],
        f"SINGLE-PASS ZERO-B-FRAME CONSTQP-17 1080p60 V7 FINAL MASTER -> {FINAL_MP4.name}",
    )


def main() -> None:
    pip_seq_dir = render_butcher_opera_pip_sequence()
    mixed_wav = build_cinema_v7_audio()
    render_v7_single_pass_master(pip_seq_dir, mixed_wav)
    size_mb = FINAL_MP4.stat().st_size / (1024 * 1024)
    print(f"\n=== CINEMA V7 FINAL MASTER COMPLETE: {FINAL_MP4.name} ({size_mb:.2f} MB, {TOTAL_DUR:.2f}s) ===")


if __name__ == "__main__":
    main()
