"""Cinema V4 Championship Cut:
- Setup -> Payoff story arc (Opening Jiamin 'two short, one long' knock promise -> Climax pipe knock -> Dawn Escape -> St. Paul's cover!)
- Prominent opening HKZM Bridge & Macau Transmac MOP $6 badges
- 100% REAL studio game BGM & organic horror impacts (ZERO synthetic sine-wave beeps!)
- 78rpm Cantonese Opera《蝴蝶梦》plays STRICTLY during Ch3 Butcher Shop (NOT St. Paul's crypt!)
- 3 GPU 60fps Gold-Line Sliding Wipes including REAL nighttime dark-sand Hac Sa Beach & '作者实地夜探 · 真实经历'
- Minimalist HUGE Chinese-only titles + Zero-B-Frame ConstQP-17 1080p60 Master (zero 5s vibration!)."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parent.parent
SRC_2K = ROOT / "配音试玩.mp4"
V4_WORK = ROOT / "docs" / "build_reports" / "trailer_v4_work"
CARDS_DIR = V4_WORK / "cards_1080p"
SEQS_DIR = V4_WORK / "seqs_60fps"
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

CROP_2K_TO_1080 = "crop=2516:1416:22:24,scale=1920:1080:flags=bicubic"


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

    desktop_name = f"AomenV4_{os.getpid()}_{tag}"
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


def render_gpu_cards() -> None:
    SEQS_DIR.mkdir(parents=True, exist_ok=True)
    jobs = [
        ("v4_card_opening", CARDS_DIR / "v4_card_opening.png", 0.90, 1.00, 1.036, 0.50, 0.50, 0.22, 0.00, 0.18),
        ("v4_card_night", CARDS_DIR / "v4_card_night.png", 0.85, 1.00, 1.045, 0.50, 0.50, 0.12, 0.00, 0.14),
        ("v4_card_landmarks", CARDS_DIR / "v4_card_landmarks.png", 0.90, 1.00, 1.045, 0.50, 0.50, 0.14, 0.00, 0.16),
        ("v4_card_opera", CARDS_DIR / "v4_card_opera.png", 0.85, 1.00, 1.042, 0.50, 0.50, 0.14, 0.00, 0.16),
        ("v4_card_bus33", CARDS_DIR / "v4_card_bus33.png", 0.80, 1.00, 1.038, 0.50, 0.50, 0.14, 0.00, 0.14),
        ("v4_endcard_270", CARDS_DIR / "v4_endcard_1080p.png", 2.70, 1.00, 1.038, 0.62, 0.48, 0.42, 0.00, 0.25),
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
    hacsa_still = STILLS_DIR / "game_hacsa_beach.png"
    wipes = [
        ("v4_wipe_stpaul", REAL_STPAUL, GAME_STPAUL, CARDS_DIR / "badge_stpaul_real.png", CARDS_DIR / "badge_stpaul_game.png", 2.05, False),
        ("v4_wipe_bunker", REAL_BUNKER, bunker_still, CARDS_DIR / "badge_bunker_real.png", CARDS_DIR / "badge_bunker_game.png", 2.05, False),
        ("v4_wipe_hacsa", REAL_HACSA_NIGHT, hacsa_still, CARDS_DIR / "badge_hacsa_real.png", CARDS_DIR / "badge_hacsa_game.png", 2.05, True),
    ]
    for name, real_p, game_p, lr_p, lg_p, dur, dark_sand in wipes:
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
        ]
        if dark_sand:
            args.append("--darksand")
        log = run_godot_hidden("res://tools/landmark_wipe_gpu.tscn", args, SEQS_DIR / f"{name}.log", name)
        if "WIPE_DONE" not in log:
            raise RuntimeError(f"Wipe failed on {name}: {log}")
        print(f"OK   GPU 1080p60 wipe {name} ({want} lossless PPM frames)")


def build_jiamin_promise_wav() -> Path:
    """Stitch the exact core Cantonese knock promise from jiamin_knock_v6.wav (removing the 2.2s dead gap):
    '萬一走散咗就照舊規矩：敲兩下、停一停、再敲一下，記住喎。' -> crisp 4.75s!"""
    src = ROOT / "assets" / "audio" / "v6" / "voice" / "jiamin_knock_v6.wav"
    out = V4_WORK / "jiamin_promise_tight.wav"
    V4_WORK.mkdir(parents=True, exist_ok=True)
    # Part A: 2.45s..5.25s (2.80s) + Part B: 7.45s..10.50s (3.05s) = 5.85s -> smooth atempo=1.22 -> 4.79s!
    fc = (
        "[0:a]atrim=start=2.45:end=5.25,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.05,afade=t=out:st=2.72:d=0.08[p1];"
        "[0:a]atrim=start=7.42:end=10.52,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.05,afade=t=out:st=3.00:d=0.10[p2];"
        "[p1][p2]concat=n=2:v=0:a=1,atempo=1.22,atrim=0:4.75[out]"
    )
    run_cmd(
        [
            str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(src), "-filter_complex", fc, "-map", "[out]",
            "-ar", "48000", "-ac", "2", str(out),
        ],
        "stitch Jiamin's exact Cantonese knock-code promise (4.75s)",
    )
    return out


def build_real_organic_audio(jiamin_promise_wav: Path) -> Path:
    """100% REAL studio game BGM, voices & organic horror impacts (ZERO synthetic sine-wave beeps!)."""
    v6v = ROOT / "assets" / "audio" / "v6" / "voice"
    v6 = ROOT / "assets" / "audio" / "v6"
    demo = ROOT / "assets" / "audio" / "demo"

    # EXACT 50.00s V4 TIMELINE:
    # 00.00-02.10  HKZM Bridge Golden Bus (with prominent location badge)
    # 02.10-04.20  Macau Port Transmac Bus MOP $6 (with prominent location badge)
    # 04.20-06.00  St. Paul's street green camera viewfinder + 0.16s shutter white flash
    # 06.00-10.80  Jiamin REAL portrait dialog SETUP:「万一走散咗就照旧规矩：敲两下、停一停、再敲一下，记住喎！」
    # 10.80-11.65  Crimson Card: 入夜，一切都变了
    # 11.65-13.10  Tenement blackout chase -> FULL-SCREEN SCREAMING GHOST!
    # 13.10-17.50  Ah Hao bleeding on stairs -> REAL dying portrait dialog「别管我……快去救我姐……」
    # 17.50-18.40  Gold Card: 所有地标 · 高度还原
    # 18.40-20.45  WIPE 1: Real St. Paul's Night <-> Game Rainy St. Paul's
    # 20.45-22.50  WIPE 2: Team Real Field Photo「作者实地夜探 · 真实经历」<-> Pixel Bunker「游戏 1:1 还原」
    # 22.50-24.55  WIPE 3: Real Nighttime Hac Sa Black-Sand Beach <-> Game Hac Sa Night Battle
    # 24.55-26.45  St. Paul's Crypt flashlight freezing crimson skeleton priest (NO OPERA!)
    # 26.45-27.30  Gold Card: 非遗粤剧 · 肉铺追魂  [78RPM CANTONESE OPERA《蝴蝶梦》BEGINS HERE!]
    # 27.30-29.25  Ch3 Butcher Shop 16-liang brass scale unlock
    # 29.25-31.20  Ch3 Butcher cleaver burst & chase  [OPERA & BUTCHER CUT CLEAN AT 31.15!]
    # 31.20-32.00  Card: 33 路末班车
    # 32.00-34.40  Bus 33 centered crimson「枉死坡」LED
    # 34.40-35.95  Bus 33 native 1080p pale wet window handprints
    # 35.95-37.80  Bus 33 pulling red brass bell & rear exit
    # 37.80-39.30  PAYOFF: Jiamin knocking pipe two-short-one-long (echoing 06.00 promise!)
    # 39.30-41.30  Ch6 2K high-voltage cyan electric arc blasting boss -> HARD CUT TO SILENCE!
    # 41.30-41.90  [0.60s DEAD SILENCE BREATH: 0.25s pure black + 0.35s opening Jiamin's cell door]
    # 41.90-45.30  Jiamin tearful REAL portrait dialog「阿豪呢？」
    # 45.30-47.40  Dawn Escape「逃出生天」: Dawen supporting Jiamin walking out (1.05s) + Dawn archway「逃出生天」(1.05s)
    # 47.40-50.00  1080p St. Paul's Clean Endcard (60fps smooth)

    audio_tracks = [
        # --- ACT I: Opening Card + Warm Macau Crossing + Setup Promise (00.00 - 11.25, ZERO bleed into nightfall!) ---
        (demo / "bgm_crossing.wav", 0, 0.34, "atrim=0:11.22,afade=t=in:st=0:d=0.45,afade=t=out:st=10.72:d=0.50"),
        (v6v / "bus_handrail_4lang_v6.wav", 2900, 1.32, "atrim=0:1.85,afade=t=out:st=1.60:d=0.25"),
        (demo / "pickup_coin.wav", 3320, 0.96, ""),
        (demo / "pickup_camera.wav", 6280, 1.15, ""),
        (jiamin_promise_wav, 6520, 1.48, "atrim=0:4.74"),

        # --- ACT II-a: Night Falls & Tragedy (11.30 - 18.00) ---
        (demo / "scare_door_bang.wav", 11300, 1.15, ""),
        (demo / "scare_bulb_pop.wav", 11320, 0.92, ""),
        (demo / "power_failure_026.wav", 12150, 0.65, "atrim=0:1.40,afade=t=out:st=1.12:d=0.28"),
        (demo / "jumpscare_shriek_122.wav", 12820, 0.78, "atrim=0:0.75,afade=t=out:st=0.50:d=0.25"),
        (v6v / "ahhao_dying_v6.wav", 13620, 1.48, "atrim=0:4.38,afade=t=out:st=4.22:d=0.16"),

        # --- ACT II-b: Real Landmarks 3x Wipes + St. Paul's Crypt (18.00 - 26.90, REAL bgm_bunker_dread! NO OPERA!) ---
        (demo / "boss_roar_impact.wav", 18000, 0.72, "lowpass=f=240,atrim=0:1.25,afade=t=out:st=0.85:d=0.40"),
        (demo / "bgm_bunker_dread.wav", 18050, 0.56, "atrim=0:8.85,afade=t=in:st=0:d=0.35,afade=t=out:st=8.40:d=0.45"),
        (demo / "scare_pipe_scrape.wav", 19450, 0.28, "lowpass=f=1100,atrim=0:0.75,afade=t=in:st=0:d=0.18,afade=t=out:st=0.48:d=0.27"),
        (demo / "scare_pipe_scrape.wav", 21500, 0.28, "lowpass=f=1100,atrim=0:0.75,afade=t=in:st=0:d=0.18,afade=t=out:st=0.48:d=0.27"),
        (demo / "beach_waves_ambience.wav", 23050, 0.40, "atrim=0:2.00,afade=t=in:st=0:d=0.25,afade=t=out:st=1.65:d=0.35"),
        (demo / "jumpscare_priest_v10.wav", 25550, 0.58, "atrim=0:1.30,afade=t=in:st=0:d=0.12,afade=t=out:st=0.95:d=0.35"),

        # --- ACT III: Ch3 Butcher Shop ONLY -> 78rpm Cantonese Opera《蝴蝶梦》! (26.95 - 31.65) ---
        (demo / "scare_door_bang.wav", 26950, 0.88, "lowpass=f=380"),
        (v6 / "cantonese_opera_butterfly_v6.wav", 26980, 0.84, "atrim=0:4.68,afade=t=in:st=0:d=0.20,afade=t=out:st=4.32:d=0.36"),
        (v6 / "jumpscare_butcher_v6.wav", 29750, 0.88, "atrim=0:1.90,afade=t=out:st=1.60:d=0.30"),

        # --- ACT IV: Bus 33 Triple Beat + Pipe Payoff + High-Voltage Climax (31.70 - 41.70, REAL chase_urgent_122!) ---
        (demo / "scare_door_bang.wav", 31700, 0.95, ""),
        (demo / "chase_urgent_122.wav", 31800, 0.46, "atrim=0:9.88,afade=t=in:st=0:d=0.25,afade=t=out:st=9.72:d=0.16"),
        (v6v / "bus_anomaly_pa_v6.wav", 32550, 1.46, "atrim=0:3.70,afade=t=out:st=3.45:d=0.25"),
        (demo / "window_slap.wav", 35100, 1.22, ""),
        (demo / "bus_bell_chime.wav", 36600, 1.32, ""),
        # PAYOFF: Two short, one long pipe knock echoing 06.50 promise!
        (demo / "step_metal_0.wav", 38350, 1.28, ""),
        (demo / "step_metal_0.wav", 38730, 1.28, ""),
        (demo / "step_metal_1.wav", 39280, 1.36, ""),
        # Electric arc + real organic boss roar impact -> HARD CUT TO DEAD SILENCE AT 41.70!
        (demo / "electric_arc_blast.wav", 40750, 1.10, "atrim=0:0.94,afade=t=out:st=0.78:d=0.16"),
        (demo / "boss_roar_impact.wav", 40780, 0.85, "lowpass=f=320,atrim=0:0.91,afade=t=out:st=0.75:d=0.16"),

        # --- [41.70 - 42.30: 0.60s ABSOLUTE DEAD SILENCE BREATH!] ---
        # --- ACT V:「阿豪呢？」-> Assisted Walk Out -> St. Paul's Clean Cover (42.30 - 50.00) ---
        (v6v / "jiamin_ch6_where_ahhao_v6.wav", 42300, 1.52, "atrim=0:3.40,afade=t=out:st=3.22:d=0.18"),
        (demo / "bgm_after_the_tide.wav", 44500, 0.78, "atrim=0:5.50,afade=t=in:st=0:d=0.95,afade=t=out:st=4.85:d=0.65"),
    ]

    a_inputs: list[str] = []
    a_chains: list[str] = []
    a_labels: list[str] = []
    for i, (apath, delay_ms, vol, extra) in enumerate(audio_tracks):
        a_inputs += ["-i", str(apath)]
        parts = ["aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"]
        if extra:
            parts.append(extra)
        parts.append(f"volume={vol:.2f}")
        if delay_ms > 0:
            parts.append(f"adelay={delay_ms}|{delay_ms}")
        a_chains.append(f"[{i}:a]{','.join(parts)}[a{i}]")
        a_labels.append(f"[a{i}]")

    mix_filter = (
        ";".join(a_chains)
        + f";{''.join(a_labels)}amix=inputs={len(audio_tracks)}:duration=longest:dropout_transition=0:normalize=0,"
        + "atrim=0:50.000,loudnorm=I=-14:TP=-1.0:LRA=10[aout]"
    )

    mixed_wav = V4_WORK / "trailer_v4_audio_50s.wav"
    run_cmd(
        [
            str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
            *a_inputs,
            "-filter_complex", mix_filter,
            "-map", "[aout]",
            "-t", "50.000",
            "-ar", "48000",
            "-ac", "2",
            str(mixed_wav),
        ],
        f"mix {len(audio_tracks)}-track 100% real studio audio & EBU R128 loudnorm",
    )
    return mixed_wav


def render_v4_single_pass_master(mixed_wav: Path) -> None:
    """Single-pass Zero-B-Frame ConstQP-17 1920x1080 @ 60fps Championship Cut!"""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not _ppm_ok(HANDPRINT_CACHED, 108):
        raise RuntimeError(f"Missing cached 1080p Bus 33 handprints at {HANDPRINT_CACHED}")

    # EXACT 50.00s timeline (27 clean segments):
    # ("src_ov", start_s, in_dur, out_dur, extra_vf, overlay_png) | ("src", ...) | ("seq", dir, dur) | ("blk", dur)
    timeline = [
        # Act I: Opening Black Card + HKZM Bridge + Transmac MOP $6 + St. Paul's Photo + Jiamin Knock Promise Setup (00.00 - 11.30)
        ("seq", SEQS_DIR / "v4_card_opening", 0.90),                                                                # 00.00-00.90 原本，只是周末两日游
        ("src_ov", 173.00, 1.95, 1.95, "fade=t=in:st=0:d=0.16:color=black", CARDS_DIR / "ov_hkzm_bus.png"),       # 00.90-02.85 港珠澳大桥 · 金巴跨海 (68px!)
        ("src_ov", 185.00, 1.95, 1.95, "", CARDS_DIR / "ov_transmac_bus.png"),                                     # 02.85-04.80 澳门口岸 · 新福利巴士 MOP $6 (68px!)
        ("src", 212.45, 1.70, 1.70, "fade=t=out:st=1.54:d=0.16:color=white"),                                      # 04.80-06.50 Green viewfinder + flash
        ("src", 294.20, 4.80, 4.80, "fade=t=in:st=0:d=0.14:color=white,fade=t=out:st=4.62:d=0.18:color=black"),    # 06.50-11.30 Jiamin promise!

        # Act II-a: Night Falls & Tragedy (11.30 - 18.00)
        ("seq", SEQS_DIR / "v4_card_night", 0.85),                                                                  # 11.30-12.15 入夜，一切都变了
        ("src", 380.40, 1.45, 1.45, "fade=t=in:st=0:d=0.08:color=black"),                                          # 12.15-13.60 Full-screen ghost!
        ("src", 398.00, 4.40, 4.40, "fade=t=out:st=4.22:d=0.18:color=black"),                                      # 13.60-18.00 Ah Hao dying dialog

        # Act II-b: 3 Real Macau Landmarks Gold-Line Wipes + St. Paul's Crypt (18.00 - 26.95)
        ("seq", SEQS_DIR / "v4_card_landmarks", 0.90),                                                              # 18.00-18.90 所有地标 · 高度还原
        ("seq", SEQS_DIR / "v4_wipe_stpaul", 2.05),                                                                 # 18.90-20.95 WIPE 1 St. Paul's
        ("seq", SEQS_DIR / "v4_wipe_bunker", 2.05),                                                                 # 20.95-23.00 WIPE 2 Team Real Night Field Photo!
        ("seq", SEQS_DIR / "v4_wipe_hacsa", 2.05),                                                                  # 23.00-25.05 WIPE 3 Nighttime Black-Sand Hac Sa!
        ("src", 739.00, 1.90, 1.90, "fade=t=out:st=1.74:d=0.16:color=black"),                                      # 25.05-26.95 Crypt priest freeze (NO OPERA!)

        # Act III: Ch3 Intangible-Heritage Cantonese Opera x Butcher Shop ONLY! (26.95 - 31.70)
        ("seq", SEQS_DIR / "v4_card_opera", 0.85),                                                                  # 26.95-27.80 非遗粤剧 · 肉铺追魂
        ("src", 1204.25, 1.95, 1.95, "fade=t=in:st=0:d=0.10:color=black"),                                         # 27.80-29.75 16-liang balance scale unlock
        ("src", 1206.75, 1.95, 1.95, "fade=t=out:st=1.79:d=0.16:color=black"),                                     # 29.75-31.70 Cleaver Butcher burst!

        # Act IV: Bus 33 Triple Beat + Pipe Knock Payoff + High-Voltage Boss Kill (31.70 - 41.70)
        ("seq", SEQS_DIR / "v4_card_bus33", 0.80),                                                                  # 31.70-32.50 33 路末班车
        ("src", 1279.00, 2.30, 2.30, "fade=t=in:st=0:d=0.10:color=black"),                                         # 32.50-34.80 Bus 33「枉死坡」LED centered
        ("seq", HANDPRINT_CACHED, 1.55),                                                                            # 34.80-36.35 Native 1080p window handprints
        ("src", 1284.70, 1.85, 1.85, ""),                                                                           # 36.35-38.20 Pull red bell & rear exit
        ("src", 1560.35, 1.50, 1.50, ""),                                                                           # 38.20-39.70 PAYOFF: Jiamin pipe knock 2-short-1-long!
        ("src", 1603.45, 1.80, 2.00, ""),                                                                           # 39.70-41.70 2K high-voltage cyan electric arc boss kill!

        # Act V: 0.60s Dead Silence ->「阿豪呢？」-> Pure Assisted Walk Out -> St. Paul's Clean Cover (41.70 - 50.00)
        ("blk", 0.25),                                                                                              # 41.70-41.95 Pure black silence
        ("src", 1618.25, 0.35, 0.35, "fade=t=in:st=0:d=0.10:color=black"),                                         # 41.95-42.30 Opening blast door (silent)
        ("src", 1618.70, 2.80, 3.40, "fade=t=out:st=3.18:d=0.22:color=black"),                                     # 42.30-45.70 Jiamin tearful dialog「阿豪呢？」
        ("src", 1633.10, 1.60, 1.60, "fade=t=in:st=0:d=0.20:color=black,fade=t=out:st=1.22:d=0.38:color=black"),   # 45.70-47.30 Pure live assisted walk out!
        ("seq", SEQS_DIR / "v4_endcard_270", 2.70),                                                                 # 47.30-50.00 1080p St. Paul's clean cover!
    ]

    total = 0.0
    for item in timeline:
        if item[0] == "blk":
            total += item[1]
        elif item[0] == "seq":
            total += item[2]
        else:
            total += item[3]
    assert abs(total - 50.0) < 0.001, f"Timeline mismatch: {total:.3f}s"
    print(f"Verified exact V4 Championship timeline: {len(timeline)} segments = {total:.2f}s")

    ff_inputs: list[str] = []
    fc_parts: list[str] = []
    v_labels: list[str] = []
    in_idx = 0

    for idx, item in enumerate(timeline):
        tag = f"[v{idx}]"
        if item[0] == "blk":
            dur = item[1]
            fc_parts.append(f"color=c=black:s=1920x1080:r=60:d={dur:.3f},setsar=1,setpts=PTS-STARTPTS{tag}")
        elif item[0] == "seq":
            _, seq_dir, dur = item
            ff_inputs += ["-framerate", "60", "-i", str(seq_dir / "f_%04d.ppm")]
            fc_parts.append(
                f"[{in_idx}:v]scale=1920:1080:flags=bicubic,fps=60,setsar=1,trim=duration={dur:.3f},setpts=PTS-STARTPTS{tag}"
            )
            in_idx += 1
        elif item[0] == "src_ov":
            _, st, in_dur, out_dur, extra, ov_png = item
            src_i = in_idx
            ov_i = in_idx + 1
            ff_inputs += ["-ss", f"{st:.3f}", "-t", f"{in_dur + 0.12:.3f}", "-i", str(SRC_2K)]
            ff_inputs += ["-loop", "1", "-t", f"{out_dur:.3f}", "-i", str(ov_png)]
            chain = [CROP_2K_TO_1080, "setpts=PTS-STARTPTS", "fps=60", f"trim=duration={out_dur:.3f}", "setpts=PTS-STARTPTS"]
            if extra:
                chain.append(extra)
            chain.append("setsar=1")
            fc_parts.append(f"[{src_i}:v]{','.join(chain)}[base{idx}]")
            fc_parts.append(
                f"[{ov_i}:v]format=rgba,fade=t=in:st=0.06:d=0.16:alpha=1,fade=t=out:st={out_dur - 0.18:.2f}:d=0.16:alpha=1[ov{idx}]"
            )
            fc_parts.append(f"[base{idx}][ov{idx}]overlay=0:0:shortest=1,setsar=1{tag}")
            in_idx += 2
        else:
            _, st, in_dur, out_dur, extra = item
            ff_inputs += ["-ss", f"{st:.3f}", "-t", f"{in_dur + 0.12:.3f}", "-i", str(SRC_2K)]
            chain = [CROP_2K_TO_1080]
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

    fc_file = V4_WORK / "filter_complex_v4.txt"
    fc_file.write_text(";\n".join(fc_parts), encoding="utf-8")

    run_cmd(
        [
            str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
            *ff_inputs,
            "-filter_complex_script", str(fc_file),
            "-map", "[vout]",
            "-map", f"{audio_idx}:a:0",
            "-t", "50.000",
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
        f"SINGLE-PASS ZERO-B-FRAME CONSTQP-17 1080p60 V4 MASTER -> {FINAL_MP4.name}",
    )


def main() -> None:
    if not SRC_2K.exists():
        raise FileNotFoundError(f"Missing 2K gameplay video: {SRC_2K}")
    render_gpu_cards()
    render_landmark_wipes()
    jiamin_promise_wav = build_jiamin_promise_wav()
    mixed_wav = build_real_organic_audio(jiamin_promise_wav)
    render_v4_single_pass_master(mixed_wav)
    size_mb = FINAL_MP4.stat().st_size / (1024 * 1024)
    print(f"\n=== CINEMA V4 CHAMPIONSHIP MASTER COMPLETE: {FINAL_MP4.name} ({size_mb:.2f} MB) ===")


if __name__ == "__main__":
    main()
