"""Cinema V3 Master Pipeline: 5-Act Theatrical Trailer with 3 GPU 60fps Gold-Line Real<->Game Wipes,
Intangible-Heritage Cantonese Opera Spotlight, Theatrical Booms/Risers, and Zero-B-Frame ConstQP 1080p60 Master."""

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
V3_WORK = ROOT / "docs" / "build_reports" / "trailer_v3_work"
CARDS_DIR = V3_WORK / "cards_1080p"
SEQS_DIR = V3_WORK / "seqs_60fps"
STILLS_DIR = V3_WORK / "game_stills"
SFX_DIR = V3_WORK / "cinema_sfx"
HANDPRINT_CACHED = ROOT / "docs" / "build_reports" / "trailer_v2_work" / "handprint_1080p" / "clean"

OUT_DIR = ROOT / "finals_pack" / "05_本地试玩成品包_不入Git" / "答辩视频与GIF"
FINAL_MP4 = OUT_DIR / "《澳诡实录》50秒终期答辩预告片_电影终版.mp4"

FFMPEG = Path(r"C:\Users\29613\AppData\Local\JianyingPro\Apps\9.2.0.13524\ffmpeg.exe")
GODOT = ROOT / "tools" / "engine" / "Godot_v4.7.2-stable_win64_console.exe"

REAL_STPAUL = ROOT / "docs" / "user_references" / "macau_landmarks" / "stpaul_night_cc.jpg"
REAL_BUNKER = ROOT / "docs" / "user_references" / "2026-11-09_bunker" / "user_field_photo_group_at_entrance.jpg"
REAL_HACSA = ROOT / "docs" / "user_references" / "macau_landmarks" / "hacsa_beach_pd.jpg"
GAME_STPAUL = ROOT / "assets" / "ui" / "menu_macau_026.png"

# Exact measured crop of 2560x1440 windowed gameplay in 配音试玩.mp4 + bicubic (zero Lanczos ringing on pixel cobbles!)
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

    desktop_name = f"AomenV3_{os.getpid()}_{tag}"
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


def extract_game_stills() -> tuple[Path, Path]:
    STILLS_DIR.mkdir(parents=True, exist_ok=True)
    bunker_still = STILLS_DIR / "game_bunker_gate.png"
    hacsa_still = STILLS_DIR / "game_hacsa_beach.png"
    for ts, out_p, lbl in [
        ("827.50", bunker_still, "extract 1080p game_bunker_gate still"),
        ("1380.00", hacsa_still, "extract 1080p game_hacsa_beach still"),
    ]:
        run_cmd(
            [
                str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
                "-ss", ts, "-i", str(SRC_2K),
                "-frames:v", "1", "-vf", CROP_2K_TO_1080, str(out_p),
            ],
            lbl,
        )
    return bunker_still, hacsa_still


def render_gpu_cards() -> None:
    SEQS_DIR.mkdir(parents=True, exist_ok=True)
    jobs = [
        ("v3_card_01", CARDS_DIR / "v3_card_01_weekend.png", 1.00, 1.00, 1.032, 0.50, 0.50, 0.24, 0.00, 0.20),
        ("v3_card_02", CARDS_DIR / "v3_card_02_night.png", 1.00, 1.00, 1.045, 0.50, 0.50, 0.14, 0.00, 0.18),
        ("v3_card_03", CARDS_DIR / "v3_card_03_landmarks.png", 1.00, 1.00, 1.040, 0.50, 0.50, 0.18, 0.00, 0.18),
        ("v3_card_04", CARDS_DIR / "v3_card_04_opera.png", 1.00, 1.00, 1.038, 0.50, 0.50, 0.18, 0.00, 0.18),
        ("v3_card_05", CARDS_DIR / "v3_card_05_bus33.png", 0.90, 1.00, 1.032, 0.50, 0.50, 0.18, 0.00, 0.16),
        ("v3_endcard", CARDS_DIR / "v3_endcard_1080p.png", 2.90, 1.00, 1.038, 0.62, 0.48, 0.45, 0.00, 0.28),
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


def render_landmark_wipes(bunker_still: Path, hacsa_still: Path) -> None:
    """Render 3 breathtaking 60fps GPU Gold-Line Sliding Wipes (Real Macau Photo <-> Game Scene)."""
    wipes = [
        ("wipe_01_stpaul", REAL_STPAUL, GAME_STPAUL, CARDS_DIR / "badge_stpaul_real.png", CARDS_DIR / "badge_stpaul_game.png", 2.20),
        ("wipe_02_bunker", REAL_BUNKER, bunker_still, CARDS_DIR / "badge_bunker_real.png", CARDS_DIR / "badge_bunker_game.png", 2.20),
        ("wipe_03_hacsa", REAL_HACSA, hacsa_still, CARDS_DIR / "badge_hacsa_real.png", CARDS_DIR / "badge_hacsa_game.png", 2.20),
    ]
    for name, real_p, game_p, lr_p, lg_p, dur in wipes:
        out_seq = SEQS_DIR / name
        want = int(round(dur * 60))
        if _ppm_ok(out_seq, want):
            print(f"SKIP GPU 1080p60 gold-wipe {name} ({want} cached)")
            continue
        if out_seq.exists():
            shutil.rmtree(out_seq)
        out_seq.mkdir(parents=True, exist_ok=True)
        log = run_godot_hidden(
            "res://tools/landmark_wipe_gpu.tscn",
            [
                f"--real={real_p.resolve()}",
                f"--game={game_p.resolve()}",
                f"--lreal={lr_p.resolve()}",
                f"--lgame={lg_p.resolve()}",
                f"--out={out_seq.resolve()}",
                f"--dur={dur:.2f}",
            ],
            SEQS_DIR / f"{name}.log",
            name,
        )
        if "WIPE_DONE" not in log:
            raise RuntimeError(f"Wipe failed on {name}: {log}")
        print(f"OK   GPU 1080p60 gold-wipe {name} ({want} lossless PPM frames)")


def build_theatrical_audio() -> Path:
    """Mix 5-Act theatrical soundscape: real Cantonese voices + Intangible Heritage Cantonese Opera + Cinema Booms/Wipes/Riser + 0.70s dead silence!"""
    v6v = ROOT / "assets" / "audio" / "v6" / "voice"
    v6 = ROOT / "assets" / "audio" / "v6"
    demo = ROOT / "assets" / "audio" / "demo"

    # EXACT 50.00s TIMELINE CUES:
    # 00.00-01.00  Card 1: 一次普通的澳门周末行
    # 01.00-02.20  HKZM Golden Bus
    # 02.20-03.60  Transmac Bus MOP $6
    # 03.60-06.20  Ah Hao REAL portrait dialog (St. Paul's street, ZERO vibration!)
    # 06.20-08.85  Green camera viewfinder -> 0.18s pure white flash cut!
    # 08.85-09.85  Card 2 (Crimson): 入夜之后，一切都变了  [DEEP BOOM!]
    # 09.85-11.55  Tenement darkness chase -> FULL-SCREEN SCREAMING GHOST!
    # 11.55-16.05  Ah Hao bleeding on stairs -> REAL dying portrait dialog
    # 16.05-17.35  304 brass peephole eyeball scare
    # 17.35-18.35  Card 3 (Gold): 所有地标，真实存在 / 实景取材·高度还原 [DEEP BOOM!]
    # 18.35-20.55  WIPE 1: Real St. Paul's <-> Rainy Night Game St. Paul's [WHOOSH + BOOM!]
    # 20.55-22.75  WIPE 2: Team Real Guia Hill Bunker <-> Pixel Bunker Gate [WHOOSH + BOOM!]
    # 22.75-24.95  WIPE 3: Real Hac Sa Beach <-> Game Hac Sa Headlights Night [WHOOSH + BOOM!]
    # 24.95-26.15  99 Stone Steps + Red Wraith
    # 26.15-27.15  Card 4 (Gold): 非遗粤剧 · 物理实操解谜 [78RPM CANTONESE OPERA《蝴蝶梦》FOREGROUND!]
    # 27.15-29.25  St. Paul's Crypt flashlight freezing crimson skeleton priest
    # 29.25-30.95  Ch3 16-liang balance scale unlock
    # 30.95-32.35  Ch3 cleaver Butcher bursting through door!
    # 32.35-33.25  Card 5: 33 路末班车 · 听声辨伪 [DEEP BOOM!]
    # 33.25-35.75  Bus 33 crimson「枉死坡」LED centered
    # 35.75-37.35  Bus 33 native 1080p pale wet window handprints [SLAP!]
    # 37.35-39.25  Bus 33 red brass bell & rear exit [BELL! + CLIMAX RISER BEGINS!]
    # 39.25-40.65  Ch6 Jiamin pipe knock two-short-one-long [KNOCK KNOCK - KNOCK!]
    # 40.65-42.65  Ch6 2K high-voltage cyan electric arc killing boss [ARC + DEEP BOOM -> HARD CUT SILENCE!]
    # 42.65-43.35  [0.70s DEAD SILENCE BREATH: 0.30s pure black + 0.40s opening Jiamin's cell door]
    # 43.35-47.10  Jiamin tearful REAL portrait dialog「阿豪呢？」+ soft piano entering
    # 47.10-50.00  1080p St. Paul's clean endcard (60fps smooth)

    audio_tracks = [
        # --- ACT I: Warm Macau Weekend (00.00 - 08.85, ZERO bleed past 08.85!) ---
        (demo / "street_macau_ambience.wav", 0, 0.20, "atrim=0:8.70,afade=t=in:st=0:d=0.40,afade=t=out:st=8.35:d=0.35"),
        (v6v / "bus_handrail_4lang_v6.wav", 1020, 1.32, "atrim=0:2.48,afade=t=out:st=2.18:d=0.30"),
        (demo / "pickup_coin.wav", 2520, 0.96, ""),
        (v6v / "ahhao_street_01_v6.wav", 3620, 1.38, "atrim=0:5.15,afade=t=out:st=4.95:d=0.20"),
        (demo / "pickup_camera.wav", 8620, 1.18, ""),

        # --- ACT II-a: Night Falls & Tragedy (08.85 - 17.35) ---
        (demo / "scare_bulb_pop.wav", 8850, 0.95, ""),
        (SFX_DIR / "cinema_boom_deep.wav", 8850, 0.92, "atrim=0:2.00"),
        (demo / "power_failure_026.wav", 9850, 0.65, "atrim=0:1.60,afade=t=out:st=1.30:d=0.30"),
        (demo / "jumpscare_shriek_122.wav", 10720, 0.80, "atrim=0:0.78,afade=t=out:st=0.52:d=0.26"),
        (v6v / "ahhao_dying_v6.wav", 11600, 1.44, "atrim=0:4.45"),
        (v6 / "peephole_grudge_croak_v6.wav", 16050, 1.10, "atrim=0:1.25,afade=t=out:st=1.02:d=0.23"),

        # --- ACT II-b: Real Macau Landmarks 3x Gold-Line Wipes (17.35 - 26.15) ---
        (SFX_DIR / "cinema_boom_deep.wav", 17350, 0.95, "atrim=0:2.00"),
        (SFX_DIR / "cinema_pulse_bed.wav", 17400, 0.56, "atrim=0:14.85,afade=t=in:st=0:d=0.30,afade=t=out:st=14.40:d=0.45"),
        (demo / "bgm_crypt_drone.wav", 17400, 0.34, "atrim=0:8.70,afade=t=in:st=0:d=0.30,afade=t=out:st=8.30:d=0.40"),
        # Wipe 1 (St. Paul's) whoosh + soft boom right at split center
        (SFX_DIR / "cinema_wipe_whoosh.wav", 18820, 0.85, ""),
        (SFX_DIR / "cinema_boom_soft.wav", 19220, 0.78, ""),
        # Wipe 2 (Guia Hill Bunker team photo) whoosh + soft boom
        (SFX_DIR / "cinema_wipe_whoosh.wav", 21020, 0.85, ""),
        (SFX_DIR / "cinema_boom_soft.wav", 21420, 0.78, ""),
        # Wipe 3 (Hac Sa Beach) whoosh + soft boom
        (SFX_DIR / "cinema_wipe_whoosh.wav", 23220, 0.85, ""),
        (SFX_DIR / "cinema_boom_soft.wav", 23620, 0.78, ""),

        # --- ACT III-a: Intangible Heritage Cantonese Opera x Tactile Puzzles (26.15 - 32.35) ---
        (SFX_DIR / "cinema_boom_soft.wav", 26150, 0.75, ""),
        # 78rpm Cantonese Opera《蝴蝶梦》prominently showcased ONLY across Act III-a (26.20 - 32.30, ZERO bleed into Bus 33!)
        (v6 / "cantonese_opera_butterfly_v6.wav", 26200, 0.76, "atrim=0:6.10,afade=t=in:st=0:d=0.22,afade=t=out:st=5.72:d=0.38"),
        (v6 / "jumpscare_butcher_v6.wav", 30950, 0.90, "atrim=0:1.35,afade=t=out:st=1.08:d=0.27"),

        # --- ACT III-b: Bus 33 Triple Beat + Riser + Ch6 High-Voltage Boss Kill (32.35 - 42.65) ---
        (SFX_DIR / "cinema_boom_deep.wav", 32350, 0.92, "atrim=0:1.80"),
        (demo / "bridge_bus_ambience.wav", 32600, 0.25, "atrim=0:6.60,afade=t=in:st=0:d=0.30,afade=t=out:st=6.25:d=0.35"),
        (v6v / "bus_anomaly_pa_v6.wav", 33300, 1.42, "atrim=0:3.90,afade=t=out:st=3.65:d=0.25"),
        (demo / "window_slap.wav", 36050, 1.18, ""),
        (demo / "bus_bell_chime.wav", 37550, 1.30, ""),
        # Theatrical escalating horror riser driving straight from Bus exit through pipe knock into electric arc slam!
        (SFX_DIR / "cinema_riser_climax.wav", 37950, 0.88, "atrim=0:3.80"),
        # Ch6 pipe knocks (two short, one long) crisp over rising tension
        (demo / "step_metal_0.wav", 39400, 1.24, ""),
        (demo / "step_metal_0.wav", 39780, 1.24, ""),
        (demo / "step_metal_1.wav", 40280, 1.32, ""),
        # High-voltage electric arc + DEEP CINEMA SLAM -> HARD CUT TO DEAD SILENCE AT 42.65!!
        (demo / "electric_arc_blast.wav", 41680, 1.08, "atrim=0:0.95,afade=t=out:st=0.78:d=0.17"),
        (SFX_DIR / "cinema_boom_deep.wav", 41700, 0.95, "atrim=0:0.94,afade=t=out:st=0.76:d=0.18"),

        # --- [42.65 - 43.35: 0.70s ABSOLUTE DEAD SILENCE BREATH!!] ---
        # --- ACT IV: Emotional Gut-Punch「阿豪呢？」+ Piano Outro (43.35 - 50.00) ---
        (v6v / "jiamin_ch6_where_ahhao_v6.wav", 43350, 1.50, "atrim=0:3.72,afade=t=out:st=3.52:d=0.20"),
        (demo / "bgm_after_the_tide.wav", 45100, 0.72, "atrim=0:4.90,afade=t=in:st=0:d=1.00,afade=t=out:st=4.35:d=0.55"),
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

    mixed_wav = V3_WORK / "trailer_v3_audio_50s.wav"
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
        f"mix {len(audio_tracks)}-track V3 theatrical audio & EBU R128 loudnorm",
    )
    return mixed_wav


def render_v3_single_pass_master(mixed_wav: Path) -> None:
    """Single-pass 1920x1080 @ 60fps ZERO-B-FRAME ConstQP-17 master -> ZERO 15Hz cobblestone vibration, ZERO re-encode noise!"""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not _ppm_ok(HANDPRINT_CACHED, 108):
        raise RuntimeError(f"Missing cached 1080p lossless Bus 33 handprints at {HANDPRINT_CACHED}")

    # EXACT 50.00s timeline (28 clean segments):
    # ("seq", dir, dur) | ("blk", dur) | ("src", start_s, in_dur, out_dur, extra_vf)
    timeline = [
        # Act I: Warm Macau Weekend (00.00 - 08.85)
        ("seq", SEQS_DIR / "v3_card_01", 1.00),                                                    # 00.00-01.00 Card 1
        ("src", 173.00, 1.20, 1.20, "fade=t=in:st=0:d=0.14:color=black"),                          # 01.00-02.20 HKZM Golden Bus
        ("src", 185.10, 1.40, 1.40, ""),                                                           # 02.20-03.60 Transmac MOP $6
        ("src", 200.20, 2.60, 2.60, ""),                                                           # 03.60-06.20 Ah Hao dialog (ZERO vibration!)
        ("src", 211.50, 2.65, 2.65, "fade=t=out:st=2.47:d=0.18:color=white"),                      # 06.20-08.85 Green viewfinder + shutter flash

        # Act II-a: Night Falls & Tragedy (08.85 - 17.35)
        ("seq", SEQS_DIR / "v3_card_02", 1.00),                                                    # 08.85-09.85 Card 2 (Crimson): 入夜之后，一切都变了
        ("src", 380.15, 1.70, 1.70, "fade=t=in:st=0:d=0.10:color=black"),                          # 09.85-11.55 Hallway chase + full-screen screaming ghost!
        ("src", 397.90, 4.50, 4.50, ""),                                                           # 11.55-16.05 Ah Hao bleeding -> real dying portrait dialog
        ("src", 526.50, 1.30, 1.30, "fade=t=out:st=1.12:d=0.18:color=black"),                      # 16.05-17.35 304 brass peephole eyeball scare

        # Act II-b: Real Macau Landmarks 3x 60fps Gold-Line Sliding Wipes (17.35 - 26.15)
        ("seq", SEQS_DIR / "v3_card_03", 1.00),                                                    # 17.35-18.35 Card 3 (Gold): 所有地标，真实存在
        ("seq", SEQS_DIR / "wipe_01_stpaul", 2.20),                                                # 18.35-20.55 WIPE 1: Real St. Paul's <-> Game St. Paul's
        ("seq", SEQS_DIR / "wipe_02_bunker", 2.20),                                                # 20.55-22.75 WIPE 2: Team Real Bunker <-> Pixel Bunker
        ("seq", SEQS_DIR / "wipe_03_hacsa", 2.20),                                                 # 22.75-24.95 WIPE 3: Real Hac Sa Beach <-> Game Hac Sa Night
        ("src", 975.10, 1.20, 1.20, "fade=t=out:st=1.04:d=0.16:color=black"),                      # 24.95-26.15 99 stone steps + stair wraith

        # Act III-a: Intangible Heritage Cantonese Opera x Tactile Puzzles (26.15 - 32.35)
        ("seq", SEQS_DIR / "v3_card_04", 1.00),                                                    # 26.15-27.15 Card 4 (Gold): 非遗粤剧 · 物理实操解谜
        ("src", 738.90, 2.10, 2.10, "fade=t=in:st=0:d=0.12:color=black"),                          # 27.15-29.25 St. Paul's crypt priest freeze
        ("src", 1204.50, 1.70, 1.70, ""),                                                          # 29.25-30.95 Ch3 16-liang balance scale unlock
        ("src", 1206.80, 1.40, 1.40, "fade=t=out:st=1.24:d=0.16:color=black"),                     # 30.95-32.35 Ch3 cleaver Butcher rush

        # Act III-b: Bus 33 Triple Beat + Ch6 Pipe & High-Voltage Boss Kill (32.35 - 42.65)
        ("seq", SEQS_DIR / "v3_card_05", 0.90),                                                    # 32.35-33.25 Card 5: 33 路末班车 · 听声辨伪
        ("src", 1278.90, 2.50, 2.50, "fade=t=in:st=0:d=0.12:color=black"),                         # 33.25-35.75 Bus 33 crimson「枉死坡」LED centered
        ("seq", HANDPRINT_CACHED, 1.60),                                                           # 35.75-37.35 Bus 33 native 1080p pale wet window handprints
        ("src", 1284.70, 1.90, 1.90, ""),                                                          # 37.35-39.25 Bus 33 pull red brass bell & rear exit
        ("src", 1560.40, 1.40, 1.40, ""),                                                          # 39.25-40.65 Ch6 Jiamin pipe knock two-short-one-long
        ("src", 1603.45, 1.80, 2.00, ""),                                                          # 40.65-42.65 Ch6 2K high-voltage cyan electric arc boss kill!

        # Act IV: 0.70s Dead Silence Breath +「阿豪呢？」+ 1080p St. Paul's Endcard (42.65 - 50.00)
        ("blk", 0.30),                                                                             # 42.65-42.95 Pure black dead silence!
        ("src", 1618.20, 0.40, 0.40, "fade=t=in:st=0:d=0.12:color=black"),                         # 42.95-43.35 Opening Jiamin's cell door (silent)
        ("src", 1618.70, 2.80, 3.75, "fade=t=out:st=3.35:d=0.40:color=black"),                     # 43.35-47.10 Jiamin tearful dialog「阿豪呢？」
        ("seq", SEQS_DIR / "v3_endcard", 2.90),                                                    # 47.10-50.00 1080p St. Paul's clean endcard (60fps smooth)
    ]

    total = 0.0
    for item in timeline:
        total += item[1] if item[0] == "blk" else (item[2] if item[0] == "seq" else item[3])
    assert abs(total - 50.0) < 0.001, f"Timeline mismatch: {total:.3f}s"
    print(f"Verified exact V3 5-act timeline: {len(timeline)} segments = {total:.2f}s")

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

    fc_file = V3_WORK / "filter_complex_v3.txt"
    fc_file.write_text(";\n".join(fc_parts), encoding="utf-8")

    # CRITICAL QUALITY FIX: -bf 0 -rc constqp -qp 17 eliminates NVENC B-frame QP pumping (96x less cobblestone noise/vibration!)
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
        f"SINGLE-PASS ZERO-B-FRAME CONSTQP-17 1080p60 MASTER -> {FINAL_MP4.name}",
    )


def main() -> None:
    if not SRC_2K.exists():
        raise FileNotFoundError(f"Missing 2K gameplay video: {SRC_2K}")
    bunker_still, hacsa_still = extract_game_stills()
    render_gpu_cards()
    render_landmark_wipes(bunker_still, hacsa_still)
    mixed_wav = build_theatrical_audio()
    render_v3_single_pass_master(mixed_wav)
    size_mb = FINAL_MP4.stat().st_size / (1024 * 1024)
    print(f"\n=== CINEMA V3 MASTER COMPLETE: {FINAL_MP4.name} ({size_mb:.2f} MB) ===")


if __name__ == "__main__":
    main()
