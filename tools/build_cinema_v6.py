"""Cinema V6 Theatrical Master (59.50s STRICT < 60s, 1920x1080 @ 60fps, Zero-B-Frame ConstQP-17):
- 100% REAL Human-Composed Film Score by Scott Buckley (CC-BY 4.0: With These Hands / Moonlight / Simulacra)
  + Mixkit Free License Hollywood Trailer SFX (risers, sub-drop booms, whoosh impacts, horror drum heartbeats, terror radio)
  + ZERO AI/synthetic BGM anywhere!
- Two True Sub-Pixel 2K->1080p60 Cursor-Tracking Smart Auto-Zoom Shots:
  1. Room 304 Peephole: tracks mouse clicking '凑近猫眼往外看' (1.00x->2.18x) -> instant click snap to 2K Bloodshot Eyeball!
  2. Butcher Shop Radio: zooms onto '[E] 调听桌角旧收音机（粤剧）' (1.00x->2.30x) + '非遗粤剧 ·《蝴蝶梦》' callout -> real human 16-liang scale & Butcher!
- NEW 99-Step Ghost Ah Hao Chase (3.60s) powered by REAL teammate ghost voice (zhihao_03_ghost_reverb.wav) + Simulacra Taiko drums!
- REAL teammate dying voice for Ah Hao (zhihao_04_dying.wav) + unhurried Transmac MOP $6 & Bus 33 Cantonese PA!
- Updated Opening Banner ('港珠澳大桥' only), +0.2s '所有地标 · 高度还原' (1.05s), St. Paul's '游戏场景还原', full-map zero-UI Hac Sa,
  direct '阿豪呢？' -> Dawn '澳诡实录' -> HKZM Bridge Bookend Credits (bottom school line removed)."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import shutil
import subprocess
import time

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC_2K = ROOT / "配音试玩.mp4"
V6_WORK = ROOT / "docs" / "build_reports" / "trailer_v6_work"
CARDS_DIR = V6_WORK / "cards_1080p"
SEQS_DIR = V6_WORK / "seqs_60fps"
REAL_AUD = V6_WORK / "real_audio"
MIXKIT = REAL_AUD / "mixkit_sfx"

STILLS_DIR = ROOT / "docs" / "build_reports" / "trailer_v3_work" / "game_stills"
HANDPRINT_CACHED = ROOT / "docs" / "build_reports" / "trailer_v2_work" / "handprint_1080p" / "clean"

OUT_DIR = ROOT / "finals_pack" / "05_本地试玩成品包_不入Git" / "答辩视频与GIF"
FINAL_MP4 = OUT_DIR / "《澳诡实录》50秒终期答辩预告片_电影终版.mp4"

FFMPEG = Path(r"C:\Users\29613\AppData\Local\JianyingPro\Apps\9.2.0.13524\ffmpeg.exe")
GODOT = ROOT / "tools" / "engine" / "Godot_v4.7.2-stable_win64_console.exe"

REAL_STPAUL = ROOT / "docs" / "user_references" / "macau_landmarks" / "stpaul_night_cc.jpg"
REAL_BUNKER = ROOT / "docs" / "user_references" / "2026-11-09_bunker" / "user_field_photo_group_at_entrance.jpg"
REAL_HACSA_NIGHT = ROOT / "docs" / "user_references" / "macau_landmarks" / "hacsa_night_cc.jpg"
GAME_STPAUL = ROOT / "assets" / "ui" / "menu_macau_026.png"
GAME_HACSA_FULLMAP = ROOT / "assets" / "tilesets" / "hacsa_beach_038.png"

TEAMMATE_DYING_WAV = ROOT / "docs" / "overhaul_v6" / "voice_audition" / "mastered" / "zhihao_04_dying.wav"
TEAMMATE_GHOST_WAV = ROOT / "docs" / "overhaul_v6" / "voice_audition" / "mastered" / "zhihao_03_ghost_reverb.wav"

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


def run_godot_hidden(scene_res: str, user_args: list[str], log_path: Path, tag: str) -> str:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.CreateDesktopW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p,
        wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
    ]
    user32.CreateDesktopW.restype = wintypes.HANDLE
    user32.CloseDesktop.argtypes = [wintypes.HANDLE]
    user32.CloseDesktop.restype = wintypes.BOOL

    desktop_name = f"AomenV6_{os.getpid()}_{tag}"
    desktop = user32.CreateDesktopW(desktop_name, None, None, 0, 0x01FF, None)
    startup = subprocess.STARTUPINFO()
    if desktop:
        startup.lpDesktop = desktop_name
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0

    cmd = [
        str(GODOT),
        "--path", str(ROOT),
        "--audio-driver", "Dummy",
        "--rendering-method", "gl_compatibility",
        "--fixed-fps", "60",
        "--windowed",
        "--resolution", "1920x1080",
        "--position", "-32000,-32000",
        "--single-window",
        scene_res,
        "--",
        *user_args,
    ]
    env = os.environ.copy()
    appdata = ROOT / "tools" / "recovery" / "qa_appdata"
    appdata.mkdir(parents=True, exist_ok=True)
    for var in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP"):
        env[var] = str(appdata)

    try:
        with log_path.open("w", encoding="utf-8") as out:
            proc = subprocess.Popen(
                cmd,
                cwd=ROOT,
                startupinfo=startup,
                stdout=out,
                stderr=subprocess.STDOUT,
                env=env,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            deadline = time.monotonic() + 120
            while proc.poll() is None:
                if time.monotonic() > deadline:
                    proc.kill()
                    proc.wait()
                    raise RuntimeError(f"Timeout capturing {tag}")
                time.sleep(0.05)
            if proc.returncode != 0:
                raise RuntimeError(f"Godot exited {proc.returncode} on {tag}; see {log_path}")
    finally:
        if desktop:
            user32.CloseDesktop(desktop)
    return log_path.read_text(encoding="utf-8", errors="replace")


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


def _subpixel_zoom_frame(img: Image.Image, zoom: float, fx: float, fy: float, out_w: int = 1920, out_h: int = 1080) -> Image.Image:
    """True floating-point sub-pixel bicubic zoom directly from native 2K (2516x1416) -> 1920x1080.
    Zero integer-pixel snapping, Screen Studio / Apple Keynote smooth Cursor-Tracking quality!"""
    sw, sh = img.size
    crop_w = sw / zoom
    crop_h = sh / zoom
    cx = fx * sw
    cy = fy * sh
    # Smoothly interpolate center from full-frame center (sw/2, sh/2) toward target (cx, cy) as zoom rises from 1.0
    x0 = max(0.0, min(sw - crop_w, cx - crop_w * 0.5))
    y0 = max(0.0, min(sh - crop_h, cy - crop_h * 0.5))
    sx = crop_w / out_w
    sy = crop_h / out_h
    return img.transform(
        (out_w, out_h),
        Image.Transform.AFFINE,
        (sx, 0.0, x0, 0.0, sy, y0),
        resample=Image.Resampling.BICUBIC,
    )


def render_auto_zoom_sequences() -> None:
    """Render both 60fps Sub-Pixel Cursor-Tracking Smart Auto-Zoom sequences directly from 2K source."""
    SEQS_DIR.mkdir(parents=True, exist_ok=True)

    # --- AUTO-ZOOM 1: Room 304 Peephole '凑近猫眼往外看' (525.25s..526.06s -> 1.15s = 69 frames, instant snap to eyeball!) ---
    # Measured from coord_peephole_526.jpg: highlighted choice '凑近猫眼往外看' + white cursor sits at fx=0.315, fy=0.472!
    # Stops at 526.06s (EXACT click frame while highlighted choice is still 100% visible!), skipping the 0.34s empty dark gap
    # so clicking '凑近猫眼往外看' SNAPS IMMEDIATELY onto the 2K Bloodshot Eyeball on the very next frame!
    z1_dir = SEQS_DIR / "v6_zoom_peephole"
    z1_frames = 69
    if not _ppm_ok(z1_dir, z1_frames):
        raw_dir = V6_WORK / "raw_zoom_peephole"
        if raw_dir.exists():
            shutil.rmtree(raw_dir)
        raw_dir.mkdir(parents=True)
        run_cmd(
            [
                str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
                "-ss", "525.25", "-t", "0.82", "-i", str(SRC_2K),
                "-vf", "crop=2516:1416:22:24,setpts=1.42*(PTS-STARTPTS),fps=60",
                "-vframes", str(z1_frames),
                str(raw_dir / "r_%04d.png"),
            ],
            "extract 2K 60fps frames for Room 304 peephole cursor auto-zoom (locked on click)",
        )
        if z1_dir.exists():
            shutil.rmtree(z1_dir)
        z1_dir.mkdir(parents=True)
        raws = sorted(raw_dir.glob("r_*.png"))
        for i in range(z1_frames):
            src_img = Image.open(raws[min(i, len(raws) - 1)]).convert("RGB")
            u = i / max(1, z1_frames - 1)
            # Smooth cubic punch-in 1.00x -> 2.25x over u=0.06..0.84, locked tight on '凑近猫眼往外看' + cursor click!
            p = _smoothstep((u - 0.06) / 0.78)
            zoom = 1.0 + 1.25 * p
            fx = 0.50 + (0.315 - 0.50) * p
            fy = 0.50 + (0.472 - 0.50) * p
            out_img = _subpixel_zoom_frame(src_img, zoom, fx, fy)
            out_img.save(z1_dir / f"f_{i:04d}.ppm", format="PPM")
        shutil.rmtree(raw_dir)
        print(f"OK   2K Sub-Pixel Cursor Auto-Zoom v6_zoom_peephole ({z1_frames} frames)")
    else:
        print(f"SKIP 2K Sub-Pixel Cursor Auto-Zoom v6_zoom_peephole ({z1_frames} cached)")

    # --- AUTO-ZOOM 2: Butcher Shop Radio '[E] 调听桌角旧收音机（粤剧）' (1059.75s..1061.60s = 1.85s = 111 frames) ---
    # Measured from coord_radio_1060.jpg: '[E] 调听桌角旧收音机（粤剧）' centered at fx=0.427, fy=0.569!
    z2_dir = SEQS_DIR / "v6_zoom_radio"
    z2_frames = 111
    if not _ppm_ok(z2_dir, z2_frames):
        raw_dir = V6_WORK / "raw_zoom_radio"
        if raw_dir.exists():
            shutil.rmtree(raw_dir)
        raw_dir.mkdir(parents=True)
        run_cmd(
            [
                str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
                "-ss", "1059.75", "-t", "2.00", "-i", str(SRC_2K),
                "-vf", "crop=2516:1416:22:24,fps=60",
                "-vframes", str(z2_frames),
                str(raw_dir / "r_%04d.png"),
            ],
            "extract 2K 60fps frames for Butcher radio opera auto-zoom",
        )
        badge_rgba = Image.open(CARDS_DIR / "ov_opera_callout.png").convert("RGBA")
        if z2_dir.exists():
            shutil.rmtree(z2_dir)
        z2_dir.mkdir(parents=True)
        raws = sorted(raw_dir.glob("r_*.png"))
        for i in range(z2_frames):
            src_img = Image.open(raws[min(i, len(raws) - 1)]).convert("RGB")
            t_s = i / 60.0
            # 0.00..0.85s: smooth zoom 1.00x -> 2.30x straight onto '[E] 调听桌角旧收音机（粤剧）'
            # 0.85..1.25s: crisp hold at 2.30x highlighting '粤剧' + badge '非遗粤剧 ·《蝴蝶梦》'
            # 1.25..1.65s: smooth glide back 2.30x -> 1.00x as green radio dialogue box opens!
            if t_s <= 0.85:
                p = _smoothstep((t_s - 0.06) / 0.79)
            elif t_s <= 1.25:
                p = 1.0
            else:
                p = 1.0 - _smoothstep((t_s - 1.25) / 0.40)
            zoom = 1.0 + 1.30 * p
            fx = 0.50 + (0.427 - 0.50) * p
            fy = 0.50 + (0.569 - 0.50) * p
            out_img = _subpixel_zoom_frame(src_img, zoom, fx, fy)

            # Smoothly fade in golden '非遗粤剧 ·《蝴蝶梦》' callout plaque (0.40s..1.72s)
            if 0.40 <= t_s <= 1.75:
                if t_s < 0.65:
                    a = _smoothstep((t_s - 0.40) / 0.25)
                elif t_s > 1.55:
                    a = 1.0 - _smoothstep((t_s - 1.55) / 0.20)
                else:
                    a = 1.0
                if a > 0.01:
                    layer = badge_rgba.copy()
                    if a < 0.999:
                        r, g, b, al = layer.split()
                        al = al.point(lambda v: int(v * a))
                        layer = Image.merge("RGBA", (r, g, b, al))
                    out_img = Image.alpha_composite(out_img.convert("RGBA"), layer).convert("RGB")
            out_img.save(z2_dir / f"f_{i:04d}.ppm", format="PPM")
        shutil.rmtree(raw_dir)
        print(f"OK   2K Sub-Pixel Radio Opera Auto-Zoom v6_zoom_radio ({z2_frames} frames)")
    else:
        print(f"SKIP 2K Sub-Pixel Radio Opera Auto-Zoom v6_zoom_radio ({z2_frames} cached)")


def render_gpu_cards() -> None:
    SEQS_DIR.mkdir(parents=True, exist_ok=True)
    jobs = [
        # NOTE: '所有地标 · 高度还原' extended +0.20s -> 1.05s per user request!
        ("v6_card_opening", CARDS_DIR / "v6_card_opening.png", 1.15, 1.00, 1.030, 0.50, 0.50, 0.26, 0.00, 0.18),
        ("v6_card_night", CARDS_DIR / "v6_card_night.png", 0.75, 1.00, 1.036, 0.50, 0.50, 0.12, 0.00, 0.12),
        ("v6_card_landmarks", CARDS_DIR / "v6_card_landmarks.png", 1.05, 1.00, 1.040, 0.50, 0.50, 0.14, 0.00, 0.14),
        ("v6_card_baxian", CARDS_DIR / "v6_card_baxian.png", 0.75, 1.00, 1.036, 0.50, 0.50, 0.12, 0.00, 0.12),
        ("v6_card_bus33", CARDS_DIR / "v6_card_bus33.png", 0.70, 1.00, 1.034, 0.50, 0.50, 0.12, 0.00, 0.12),
        ("v6_end_title", CARDS_DIR / "v6_end_title.png", 2.00, 1.00, 1.032, 0.52, 0.48, 0.36, 0.00, 0.28),
        ("v6_end_credits", CARDS_DIR / "v6_end_credits.png", 2.28, 1.00, 1.026, 0.50, 0.50, 0.34, 0.00, 0.48),
    ]
    for name, src, dur, z0, z1, fx, fy, fib, fow, fob in jobs:
        out_seq = SEQS_DIR / name
        want = int(round(dur * 60))
        if _ppm_ok(out_seq, want):
            print(f"SKIP GPU 1080p60 {name} ({want} cached)")
            continue
        if out_seq.exists():
            shutil.rmtree(out_seq)
        out_seq.mkdir(parents=True, exist_ok=True)
        log = run_godot_hidden(
            "res://tools/kenburns_gpu.tscn",
            [
                f"--img={src.resolve()}",
                f"--out={out_seq.resolve()}",
                f"--dur={dur:.2f}",
                f"--z0={z0:.4f}", f"--z1={z1:.4f}",
                f"--fx={fx:.2f}", f"--fy={fy:.2f}",
                f"--fib={fib:.2f}", f"--fow={fow:.2f}", f"--fob={fob:.2f}",
            ],
            SEQS_DIR / f"{name}.log",
            name,
        )
        if "KENBURNS_DONE" not in log:
            raise RuntimeError(f"KenBurns failed on {name}: {log}")
        print(f"OK   GPU 1080p60 {name} ({want} lossless PPM frames)")


def render_landmark_wipes() -> None:
    bunker_still = STILLS_DIR / "game_bunker_gate.png"
    # Crisp 2.30s per landmark wipe: 0.68s Real hold -> 0.78s Gold-Line Glide -> 0.84s Game hold!
    wipes = [
        ("v6_wipe_stpaul", REAL_STPAUL, GAME_STPAUL, CARDS_DIR / "badge_stpaul_real.png", CARDS_DIR / "badge_stpaul_game.png", 2.30, 0.68, 1.46, False),
        ("v6_wipe_bunker", REAL_BUNKER, bunker_still, CARDS_DIR / "badge_bunker_real.png", CARDS_DIR / "badge_bunker_game.png", 2.30, 0.68, 1.46, False),
        ("v6_wipe_hacsa", REAL_HACSA_NIGHT, GAME_HACSA_FULLMAP, CARDS_DIR / "badge_hacsa_real.png", CARDS_DIR / "badge_hacsa_game.png", 2.30, 0.68, 1.46, True),
    ]
    for name, real_p, game_p, lr_p, lg_p, dur, wstart, wend, dark_sand in wipes:
        out_seq = SEQS_DIR / name
        want = int(round(dur * 60))
        if _ppm_ok(out_seq, want):
            print(f"SKIP GPU 1080p60 wipe {name} ({want} cached)")
            continue
        if out_seq.exists():
            shutil.rmtree(out_seq)
        out_seq.mkdir(parents=True, exist_ok=True)
        args = [
            f"--real={real_p.resolve()}",
            f"--game={game_p.resolve()}",
            f"--lreal={lr_p.resolve()}",
            f"--lgame={lg_p.resolve()}",
            f"--out={out_seq.resolve()}",
            f"--dur={dur:.2f}",
            f"--wstart={wstart:.2f}",
            f"--wend={wend:.2f}",
        ]
        if dark_sand:
            args.append("--darksand")
        log = run_godot_hidden("res://tools/landmark_wipe_gpu.tscn", args, SEQS_DIR / f"{name}.log", name)
        if "WIPE_DONE" not in log:
            raise RuntimeError(f"Wipe failed on {name}: {log}")
        print(f"OK   GPU 1080p60 wipe {name} ({want} lossless PPM frames)")


def build_voice_stems() -> tuple[Path, Path, Path]:
    V6_WORK.mkdir(parents=True, exist_ok=True)

    # 1. Jiamin knock-code promise (4.55s)
    jiamin_src = ROOT / "assets" / "audio" / "v6" / "voice" / "jiamin_knock_v6.wav"
    jiamin_out = V6_WORK / "jiamin_promise_455.wav"
    fc_j = (
        "[0:a]atrim=start=2.45:end=5.25,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.05,afade=t=out:st=2.72:d=0.08[p1];"
        "[0:a]atrim=start=7.42:end=10.52,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.05,afade=t=out:st=3.00:d=0.10[p2];"
        "[p1][p2]concat=n=2:v=0:a=1,atempo=1.25,atrim=0:4.55[out]"
    )
    run_cmd(
        [str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error", "-i", str(jiamin_src), "-filter_complex", fc_j, "-map", "[out]", "-ar", "48000", "-ac", "2", str(jiamin_out)],
        "stitch Jiamin knock promise (4.55s)",
    )

    # 2. REAL Teammate Ah Hao Dying voice (zhihao_04_dying.wav, 1.00x untouched natural pitch/gasps -> 5.40s!)
    dying_out = V6_WORK / "teammate_ahhao_dying_540.wav"
    fc_d = (
        "[0:a]atrim=start=0.00:end=1.62,asetpts=PTS-STARTPTS,afade=t=out:st=1.57:d=0.05[s1];"
        "[0:a]atrim=start=2.22:end=3.78,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.04,afade=t=out:st=1.51:d=0.05[s2];"
        "[0:a]atrim=start=4.14:end=5.96,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.04,afade=t=out:st=1.77:d=0.05[s3];"
        "[0:a]atrim=start=6.40:end=6.88,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.04,afade=t=out:st=0.34:d=0.14[s4];"
        "[s1][s2][s3][s4]concat=n=4:v=0:a=1,highpass=f=80,acompressor=threshold=-20dB:ratio=2.4:attack=12:release=140,atrim=0:5.40[out]"
    )
    run_cmd(
        [str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error", "-i", str(TEAMMATE_DYING_WAV), "-filter_complex", fc_d, "-map", "[out]", "-ar", "48000", "-ac", "2", str(dying_out)],
        "prepare REAL teammate Ah Hao dying voice (5.40s, 1.0x pitch)",
    )

    # 3. REAL Teammate Ghost Ah Hao voice for 99-Step Chase (zhihao_03_ghost_reverb.wav, 1.00x natural echo -> 3.55s!)
    # '姐夫……我好凍呀……唔好掉低我一個人……'
    ghost_out = V6_WORK / "teammate_ahhao_ghost_355.wav"
    fc_g = (
        "[0:a]atrim=start=0.00:end=0.78,asetpts=PTS-STARTPTS,afade=t=out:st=0.73:d=0.05[g1];"
        "[0:a]atrim=start=1.98:end=3.35,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.04,afade=t=out:st=1.32:d=0.05[g2];"
        "[0:a]atrim=start=17.82:end=19.32,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.04,afade=t=out:st=1.35:d=0.15[g3];"
        "[g1][g2][g3]concat=n=3:v=0:a=1,highpass=f=90,acompressor=threshold=-20dB:ratio=2.2:attack=10:release=140,atrim=0:3.55[out]"
    )
    run_cmd(
        [str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error", "-i", str(TEAMMATE_GHOST_WAV), "-filter_complex", fc_g, "-map", "[out]", "-ar", "48000", "-ac", "2", str(ghost_out)],
        "prepare REAL teammate Ghost Ah Hao 99-step voice (3.55s, 1.0x echo)",
    )
    return jiamin_out, dying_out, ghost_out


def build_cinema_v6_audio(jiamin_wav: Path, dying_wav: Path, ghost_wav: Path) -> Path:
    """100% REAL Human-Composed Scott Buckley CC-BY 4.0 Score + Mixkit Hollywood Trailer SFX + Real Teammate & Game Voices!"""
    v6v = ROOT / "assets" / "audio" / "v6" / "voice"
    v6 = ROOT / "assets" / "audio" / "v6"
    demo = ROOT / "assets" / "audio" / "demo"
    rec = ROOT / "assets" / "audio" / "recorded"

    sb_warm = REAL_AUD / "sb_with_these_hands.mp3"
    sb_moon = REAL_AUD / "sb_moonlight.mp3"
    sb_sim = REAL_AUD / "sb_simulacra.mp3"

    audio_tracks = [
        # === ACT I (00.00 - 12.40): Scott Buckley 'With These Hands' (REAL Acoustic Piano & Strings — ZERO AI!) ===
        (sb_warm, 0, 0.36, "atrim=start=50.00:duration=12.35,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.55,afade=t=out:st=11.65:d=0.70"),
        # Unhurried Transmac Bus MOP $6 (03.00 - 06.35): complete Cantonese+Portuguese broadcast + brass coin clink!
        (v6v / "bus_handrail_4lang_v6.wav", 3080, 1.32, "atrim=0:2.55,afade=t=in:st=0:d=0.05,afade=t=out:st=2.37:d=0.18"),
        (demo / "pickup_coin.wav", 3800, 0.96, ""),
        # St. Paul's camera viewfinder shutter at 07.60s
        (rec / "camera_shutter.wav", 7600, 1.12, ""),
        # Jiamin setup knock promise (07.82 - 12.37)
        (jiamin_wav, 7820, 1.48, "atrim=0:4.55"),

        # === ACT II-a (12.40 - 22.10): Hollywood Boom + Teammate Dying Voice over 'Moonlight' + Peephole Auto-Zoom Riser->BOOM! ===
        (MIXKIT / "impact_big_1486.mp3", 12400, 0.92, "atrim=0:2.10,afade=t=out:st=1.40:d=0.70"),
        (demo / "scare_bulb_pop.wav", 12420, 0.85, ""),
        (demo / "power_failure_026.wav", 13150, 0.60, "atrim=0:1.20,afade=t=out:st=0.92:d=0.28"),
        (demo / "jumpscare_shriek_122.wav", 13720, 0.78, "atrim=0:0.68,afade=t=out:st=0.44:d=0.24"),
        # Scott Buckley 'Moonlight' (REAL Grand Piano — tender weeping bed under Teammate Ah Hao Dying!)
        (sb_moon, 14400, 0.34, "atrim=start=16.00:duration=6.45,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.65,afade=t=out:st=5.95:d=0.50"),
        # REAL TEAMMATE DYING VOICE (14.45 - 19.85)
        (dying_wav, 14450, 1.54, "atrim=0:5.40"),
        # Room 304 Cursor-Tracking Auto-Zoom (19.85 - 21.00): Double Heartbeat Drum + Shrill Hollywood Trailer Riser!
        (MIXKIT / "horror_drum_hit_490.mp3", 19850, 1.05, "atrim=0:1.10"),
        (MIXKIT / "riser_trailer_2350.mp3", 19880, 0.78, "atrim=start=2.20:duration=1.12,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.18"),
        # 21.00s EXACT CLICK SNAP -> 2K BLOODSHOT EYEBALL: Massive Sub-Drop Boom + Grudge Croak!
        (MIXKIT / "impact_big_1486.mp3", 21000, 1.05, "atrim=0:1.10,afade=t=out:st=0.80:d=0.30"),
        (v6 / "peephole_grudge_croak_v6.wav", 21000, 1.38, "atrim=0:1.08,afade=t=out:st=0.90:d=0.18"),

        # === ACT II-b (22.10 - 33.65): '所有地标·高度还原'(+0.2s!) + 3 Wipes + 99-STEP GHOST AH HAO CHASE! ===
        (MIXKIT / "whoosh_impact_488.mp3", 22080, 0.72, "atrim=0:1.45,afade=t=out:st=1.05:d=0.40"),
        # Scott Buckley 'Simulacra' Part 1 (12s..20s): Dark rhythmic cinematic thriller percussion across all 3 Wipes!
        (sb_sim, 22150, 0.48, "atrim=start=12.00:duration=7.90,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.35,afade=t=out:st=7.55:d=0.35"),
        # Crisp cinematic whoosh accent on each Gold-Line Wipe glide!
        (MIXKIT / "whoosh_impact_488.mp3", 23800, 0.30, "lowpass=f=1800,atrim=0:1.10,afade=t=out:st=0.75:d=0.35"),
        (MIXKIT / "whoosh_impact_488.mp3", 26100, 0.30, "lowpass=f=1800,atrim=0:1.10,afade=t=out:st=0.75:d=0.35"),
        (demo / "beach_waves_ambience.wav", 27850, 0.36, "atrim=0:2.15,afade=t=in:st=0:d=0.22,afade=t=out:st=1.80:d=0.35"),
        # 30.05s: BOOM!! 99-STEP GHOST AH HAO CHASE EXPLOSION! (Simulacra 75s Thunderous Taiko Drums + REAL Teammate Ghost Voice!)
        (MIXKIT / "impact_big_1486.mp3", 30050, 0.96, "atrim=0:1.60,afade=t=out:st=1.10:d=0.50"),
        (sb_sim, 30050, 0.34, "atrim=start=75.00:duration=3.60,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.18,afade=t=out:st=3.30:d=0.30"),
        (MIXKIT / "horror_drum_hit_490.mp3", 31650, 0.62, "atrim=0:1.10"),
        (ghost_wav, 30100, 1.56, "atrim=0:3.55"),

        # === ACT III (33.65 - 39.70): '八仙饭店' -> Radio Auto-Zoom('粤剧·《蝴蝶梦》') -> REAL HUMAN Scale & Butcher! ===
        (MIXKIT / "whoosh_impact_488.mp3", 33650, 0.72, "atrim=0:1.25,afade=t=out:st=0.90:d=0.35"),
        # Creepy AM transistor radio static right as camera zooms onto '[E] 调听桌角旧收音机（粤剧）'!
        (MIXKIT / "terror_radio_1157.mp3", 34250, 0.42, "atrim=0:1.45,afade=t=in:st=0:d=0.12,afade=t=out:st=1.10:d=0.35"),
        # Authentic 1930s 78rpm Cantonese Opera《蝴蝶梦》isolated STRICTLY inside 八仙饭店!
        (v6 / "cantonese_opera_butterfly_v6.wav", 34550, 0.88, "atrim=0:5.12,afade=t=in:st=0:d=0.25,afade=t=out:st=4.72:d=0.40"),
        # Real brass scale & lock SFX on REAL HUMAN 2K 16-liang scale (36.25 - 37.90)
        (rec / "ch3_balance_weight.wav", 36550, 0.92, ""),
        (rec / "ch3_balance_settle.wav", 37150, 0.95, ""),
        (rec / "lock_mechanism.wav", 37480, 0.88, "atrim=0:0.42,afade=t=out:st=0.30:d=0.12"),
        # REAL HUMAN 2K Butcher cleaver burst (37.90 - 39.70)
        (MIXKIT / "horror_drum_hit_490.mp3", 37900, 0.86, "atrim=0:1.10"),
        (v6 / "jumpscare_butcher_v6.wav", 37920, 0.88, "atrim=0:1.76,afade=t=out:st=1.46:d=0.30"),

        # === ACT IV (39.70 - 51.00): Unhurried Bus 33 Cantonese PA -> Pipe Knock -> Simulacra Climax Riser + BOOM! ===
        (MIXKIT / "impact_big_1486.mp3", 39700, 0.92, "atrim=0:1.50,afade=t=out:st=1.05:d=0.45"),
        # Scott Buckley 'Simulacra' Climax (114s..125.25s): stealthy pulse (0.18) under Bus 33 Cantonese PA,
        # then EXPLODES (0.48 -> 0.72) through Handprints -> Red Bell -> Pipe Knock -> High-Voltage Kill!
        (
            sb_sim,
            39750,
            1.00,
            "atrim=start=114.00:duration=11.25,asetpts=PTS-STARTPTS,"
            "volume='if(lt(t,4.75),0.18,if(lt(t,5.30),0.18+(t-4.75)*0.58,min(0.72,0.50+(t-5.30)*0.04)))':eval=frame,"
            "afade=t=in:st=0:d=0.30,afade=t=out:st=11.12:d=0.13",
        ),
        # UNHURRIED FULL Bus 33 Cantonese PA ('下一站……枉死坡……千祈唔好落车……', 40.42..44.55, ZERO rush!)
        (v6v / "bus_anomaly_pa_v6.wav", 40420, 1.50, "atrim=0:4.15,afade=t=out:st=3.92:d=0.23"),
        # SLAP! 1080p wet window handprints + horror drum punch (44.60)
        (demo / "window_slap.wav", 44620, 1.24, ""),
        (MIXKIT / "horror_drum_hit_490.mp3", 44640, 0.85, "atrim=0:1.10"),
        # DING! Pull red brass bell (46.20)
        (demo / "bus_bell_chime.wav", 46200, 1.32, ""),
        # PAYOFF: Two short, one long pipe knock echoing 07.82s promise!
        (demo / "step_metal_0.wav", 47850, 1.30, ""),
        (demo / "step_metal_0.wav", 48220, 1.30, ""),
        (demo / "step_metal_1.wav", 48720, 1.38, ""),
        # CLIMAX RISER (49.10..50.05) -> HIGH-VOLTAGE CYAN ARC BLAST + HOLLYWOOD BOOM -> HARD CUT TO -91 dB DEAD SILENCE AT 51.00!
        (MIXKIT / "riser_trailer_2350.mp3", 49100, 0.72, "atrim=start=2.30:duration=0.98,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.15"),
        (demo / "electric_arc_blast.wav", 50060, 1.12, "atrim=0:0.93,afade=t=out:st=0.79:d=0.14"),
        (MIXKIT / "impact_big_1486.mp3", 50080, 1.02, "atrim=0:0.91,afade=t=out:st=0.77:d=0.14"),

        # === [51.00 - 51.62: 0.62s ABSOLUTE -91 dB DEAD SILENCE BREATH!] ===
        # === ACT V (51.62 - 59.50):「阿豪呢？」-> DIRECT Dawn「澳诡实录」-> Bookend Credits over REAL 'Moonlight' Piano! ===
        (v6v / "jiamin_ch6_where_ahhao_v6.wav", 51620, 1.54, "atrim=0:3.77,afade=t=out:st=3.62:d=0.15"),
        # Scott Buckley 'Moonlight' (REAL weeping grand piano & tender strings — 52.20..59.50!)
        (sb_moon, 52200, 0.56, "atrim=start=16.50:duration=7.30,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.95,afade=t=out:st=6.05:d=1.25"),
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

    mixed_wav = V6_WORK / "trailer_v6_audio_59s.wav"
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
        f"mix {len(audio_tracks)}-track 100% REAL Scott Buckley + Mixkit SFX + Teammate Voices ({TOTAL_DUR:.2f}s)",
    )
    return mixed_wav


def render_v6_single_pass_master(mixed_wav: Path) -> None:
    """Single-pass Zero-B-Frame ConstQP-17 1920x1080 @ 60fps V6 Theatrical Master (59.50s STRICT < 60s!)."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not _ppm_ok(HANDPRINT_CACHED, 108):
        raise RuntimeError(f"Missing cached 1080p Bus 33 handprints at {HANDPRINT_CACHED}")

    # EXACT 59.50s V6 THEATRICAL TIMELINE (29 segments — ZERO AI gameplay, ZERO AI BGM!):
    timeline = [
        # ACT I: Bookend Opening + '港珠澳大桥' + Unhurried Transmac MOP $6 + Camera + Jiamin Promise (00.00 - 12.40)
        ("seq_card", SEQS_DIR / "v6_card_opening", 1.15),                                                           # 00.00-01.15 原本，只是周末两日游
        ("src_ov", 172.90, 1.85, 1.85, "fade=t=in:st=0:d=0.20:color=black", CARDS_DIR / "ov_hkzm_bus.png"),        # 01.15-03.00 港珠澳大桥 (NO 金巴跨海!)
        ("src_ov", 184.70, 3.35, 3.35, "", CARDS_DIR / "ov_transmac_bus.png"),                                      # 03.00-06.35 澳门口岸 · 新福利巴士 MOP $6
        ("src", 212.60, 1.45, 1.45, "fade=t=out:st=1.29:d=0.16:color=white"),                                       # 06.35-07.80 Green viewfinder + flash
        ("src", 294.20, 4.60, 4.60, "fade=t=in:st=0:d=0.14:color=white,fade=t=out:st=4.42:d=0.18:color=black"),     # 07.80-12.40 Jiamin knock promise!

        # ACT II-a: Nightfall + REAL Teammate Ah Hao Dying + CURSOR AUTO-ZOOM Peephole -> Instant Eyeball! (12.40 - 22.10)
        ("seq_card", SEQS_DIR / "v6_card_night", 0.75),                                                             # 12.40-13.15 入夜，一切都变了
        ("src", 380.50, 1.25, 1.25, "fade=t=in:st=0:d=0.08:color=black"),                                           # 13.15-14.40 Blackout -> screaming ghost
        ("src", 398.35, 5.15, 5.45, "fade=t=out:st=5.25:d=0.20:color=black"),                                       # 14.40-19.85 Ah Hao dying (REAL TEAMMATE!)
        ("seq_grade", SEQS_DIR / "v6_zoom_peephole", 1.15, "fade=t=in:st=0:d=0.10:color=black"),                    # 19.85-21.00 CURSOR AUTO-ZOOM '凑近猫眼往外看'!
        ("src", 526.40, 1.10, 1.10, "fade=t=out:st=0.94:d=0.16:color=black"),                                       # 21.00-22.10 INSTANT SNAP 2K Bloodshot Eyeball!

        # ACT II-b: '所有地标 · 高度还原'(+0.2s!) + 3 Wipes + NEW 99-STEP GHOST AH HAO CHASE! (22.10 - 33.65)
        ("seq_card", SEQS_DIR / "v6_card_landmarks", 1.05),                                                         # 22.10-23.15 所有地标 · 高度还原 (1.05s!)
        ("seq", SEQS_DIR / "v6_wipe_stpaul", 2.30),                                                                 # 23.15-25.45 WIPE 1 大三巴实景 <-> 游戏场景还原
        ("seq", SEQS_DIR / "v6_wipe_bunker", 2.30),                                                                 # 25.45-27.75 WIPE 2 作者实地夜探 <-> 游戏 1:1 还原
        ("seq", SEQS_DIR / "v6_wipe_hacsa", 2.30),                                                                  # 27.75-30.05 WIPE 3 黑沙夜拍 <-> 全地图无UI黑沙
        ("src", 965.00, 3.60, 3.60, "fade=t=in:st=0:d=0.08:color=black,fade=t=out:st=3.42:d=0.18:color=black"),     # 30.05-33.65 NEW! 99-Step Ghost Ah Hao Chase!

        # ACT III: '八仙饭店' -> RADIO AUTO-ZOOM ('粤剧·《蝴蝶梦》') -> REAL HUMAN Scale & Butcher! (33.65 - 39.70)
        ("seq_card", SEQS_DIR / "v6_card_baxian", 0.75),                                                            # 33.65-34.40 八仙饭店
        ("seq_grade", SEQS_DIR / "v6_zoom_radio", 1.85, "fade=t=in:st=0:d=0.08:color=black"),                       # 34.40-36.25 SMART AUTO-ZOOM Radio ('粤剧·《蝴蝶梦》')!
        ("src", 1204.45, 1.65, 1.65, ""),                                                                           # 36.25-37.90 REAL HUMAN 2K 16-liang scale unlock!
        ("src", 1206.75, 1.80, 1.80, "fade=t=out:st=1.64:d=0.16:color=black"),                                      # 37.90-39.70 REAL HUMAN 2K Butcher cleaver burst!

        # ACT IV: Unhurried Bus 33 Cantonese PA + Handprints + Red Bell + Pipe Knock + Climax Arc! (39.70 - 51.00)
        ("seq_card", SEQS_DIR / "v6_card_bus33", 0.70),                                                             # 39.70-40.40 33 路末班车
        ("src", 1278.70, 4.20, 4.20, "fade=t=in:st=0:d=0.10:color=black"),                                          # 40.40-44.60 Bus 33 枉死坡 LED (UNHURRIED PA!)
        ("seq", HANDPRINT_CACHED, 1.35),                                                                            # 44.60-45.95 Native 1080p wet window handprints
        ("src", 1284.65, 1.65, 1.65, ""),                                                                           # 45.95-47.60 Pull red brass bell & rear exit
        ("src", 1560.35, 1.50, 1.50, ""),                                                                           # 47.60-49.10 PAYOFF: Jiamin pipe knock 2-1!
        ("src", 1603.45, 1.80, 1.90, ""),                                                                           # 49.10-51.00 2K High-Voltage Cyan Arc Boss Kill!

        # ACT V: 0.62s Dead Silence ->「阿豪呢？」-> DIRECT Dawn「澳诡实录」-> Bookend Credits! (51.00 - 59.50)
        ("blk", 0.26),                                                                                              # 51.00-51.26 Pure black -91 dB dead silence
        ("src", 1618.25, 0.36, 0.36, "fade=t=in:st=0:d=0.08:color=black"),                                          # 51.26-51.62 Silent blast door opening
        ("src", 1618.70, 2.95, 3.60, "fade=t=out:st=3.34:d=0.26:color=black"),                                      # 51.62-55.22 Jiamin tearful「阿豪呢？」
        ("seq_card", SEQS_DIR / "v6_end_title", 2.00),                                                              # 55.22-57.22 DIRECT Dawn「澳诡实录」
        ("seq_card", SEQS_DIR / "v6_end_credits", 2.28),                                                            # 57.22-59.50 HKZM Bookend「菜農子弟」(No school line!)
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
    assert abs(total - TOTAL_DUR) < 0.001, f"Timeline mismatch: {total:.3f}s vs {TOTAL_DUR:.3f}s"
    assert total < 60.0, f"MUST BE UNDER 60 SECONDS, got {total:.3f}s!"
    print(f"Verified exact V6 Theatrical timeline: {len(timeline)} segments = {total:.2f}s (STRICT < 60s!)")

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

    fc_file = V6_WORK / "filter_complex_v6.txt"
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
        f"SINGLE-PASS ZERO-B-FRAME CONSTQP-17 1080p60 V6 MASTER -> {FINAL_MP4.name}",
    )


def main() -> None:
    if not SRC_2K.exists():
        raise FileNotFoundError(f"Missing 2K gameplay video: {SRC_2K}")
    render_auto_zoom_sequences()
    render_gpu_cards()
    render_landmark_wipes()
    jiamin_wav, dying_wav, ghost_wav = build_voice_stems()
    mixed_wav = build_cinema_v6_audio(jiamin_wav, dying_wav, ghost_wav)
    render_v6_single_pass_master(mixed_wav)
    size_mb = FINAL_MP4.stat().st_size / (1024 * 1024)
    print(f"\n=== CINEMA V6 THEATRICAL MASTER COMPLETE: {FINAL_MP4.name} ({size_mb:.2f} MB, {TOTAL_DUR:.2f}s) ===")


if __name__ == "__main__":
    main()
