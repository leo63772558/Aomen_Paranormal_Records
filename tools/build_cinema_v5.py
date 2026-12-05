"""Cinema V5 Theatrical Master (62.30s, 1920x1080 @ 60fps, Zero-B-Frame ConstQP-17):
- Opening <-> Ending HKZM Bridge 2.22:1 Cinema Bookend (00.00s '原本，只是周末两日游' <-> 59.40s '菜農子弟 出品 · 五位同校澳门高中老友')
- Unhurried emotional breathing room for Opening Transmac MOP $6 coin-drop (+1.80s!) & Bus 33 Cantonese PA ('下一站枉死坡，千祈唔好落车', ZERO chop!)
- Real Teammate Cantonese dying voice for Ah Hao (zhihao_04_dying.wav, untouched natural pitch/gasps over weeping solo piano)
- Room 304 Peephole 2.35s unbroken buildup ('凑近猫眼往外看' -> instant snap to 2K full-screen bloodshot ghost eyeball)
- Updated 3 GPU 60fps Landmark Wipes: St. Paul's '游戏场景还原', Team Real Field Photo '作者实地夜探 · 真实经历', Hac Sa full-map zero-UI hacsa_beach_038.png
- 4-char '八仙饭店' + richer AI-captured 16-liang scale & Butcher chase (10_s08_balance_butcher.mp4) with 78rpm Cantonese opera isolated strictly here
- Full studio orchestral film score weaving all 5 Acts (bgm_hong_kong_evening -> bgm_tenement_horror -> bgm_main_menu_v6 -> opera -> dynamic chase_butcher_v6 -> 0.65s dead silence -> mournful piano -> bgm_after_the_tide)
- ZERO extra AI narration voiceovers; subtle theatrical contrast/vignette polish across live gameplay."""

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
SRC_AI_SCALE = ROOT / "docs" / "build_reports" / "trailer_work" / "trimmed" / "10_s08_balance_butcher.mp4"
V5_WORK = ROOT / "docs" / "build_reports" / "trailer_v5_work"
CARDS_DIR = V5_WORK / "cards_1080p"
SEQS_DIR = V5_WORK / "seqs_60fps"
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
TEAMMATE_AHHAO_WAV = ROOT / "docs" / "overhaul_v6" / "voice_audition" / "mastered" / "zhihao_04_dying.wav"

TOTAL_DUR = 62.30

# Clean 2K crop + subtle HK theatrical filmic S-curve, warm-highlight/emerald-shadow split tone & cinema lens vignette!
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
SCALE_AI_CINEMA = (
    "scale=1920:1080:flags=lanczos,"
    f"{CINEMA_GRADE}"
)
# Pixel-locked 2.22:1 theatrical letterbox matte (108px top & bottom) so GPU zoom never shrinks cinema bars!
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

    desktop_name = f"AomenV5_{os.getpid()}_{tag}"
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
        # (name, src_png, dur, z0, z1, fx, fy, fade_in_blk, fade_out_wht, fade_out_blk)
        ("v5_card_opening", CARDS_DIR / "v5_card_opening.png", 1.35, 1.00, 1.032, 0.50, 0.50, 0.30, 0.00, 0.22),
        ("v5_card_night", CARDS_DIR / "v5_card_night.png", 0.85, 1.00, 1.036, 0.50, 0.50, 0.14, 0.00, 0.14),
        ("v5_card_landmarks", CARDS_DIR / "v5_card_landmarks.png", 0.85, 1.00, 1.036, 0.50, 0.50, 0.14, 0.00, 0.14),
        ("v5_card_baxian", CARDS_DIR / "v5_card_baxian.png", 0.85, 1.00, 1.038, 0.50, 0.50, 0.14, 0.00, 0.14),
        ("v5_card_bus33", CARDS_DIR / "v5_card_bus33.png", 0.80, 1.00, 1.034, 0.50, 0.50, 0.14, 0.00, 0.14),
        ("v5_end_title", CARDS_DIR / "v5_end_title.png", 2.50, 1.00, 1.034, 0.52, 0.48, 0.45, 0.00, 0.35),
        ("v5_end_credits", CARDS_DIR / "v5_end_credits.png", 2.90, 1.00, 1.028, 0.50, 0.50, 0.40, 0.00, 0.55),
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
    # Generous 2.65s per landmark wipe: 0.80s Real hold -> 0.85s Gold-Line Glide -> 1.00s Game hold!
    # WIPE 1: St. Paul's ('大三巴实景' <-> '游戏场景还原')
    # WIPE 2: Team Real Night Field Photo ('作者实地夜探 · 真实经历' <-> '游戏 1:1 还原')
    # WIPE 3: Real Dark-Sand Night Hac Sa <-> Full-Map ZERO-UI hacsa_beach_038.png ('游戏黑沙还原')
    wipes = [
        ("v5_wipe_stpaul", REAL_STPAUL, GAME_STPAUL, CARDS_DIR / "badge_stpaul_real.png", CARDS_DIR / "badge_stpaul_game.png", 2.65, 0.80, 1.65, False),
        ("v5_wipe_bunker", REAL_BUNKER, bunker_still, CARDS_DIR / "badge_bunker_real.png", CARDS_DIR / "badge_bunker_game.png", 2.65, 0.80, 1.65, False),
        ("v5_wipe_hacsa", REAL_HACSA_NIGHT, GAME_HACSA_FULLMAP, CARDS_DIR / "badge_hacsa_real.png", CARDS_DIR / "badge_hacsa_game.png", 2.65, 0.80, 1.65, True),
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


def build_jiamin_promise_wav() -> Path:
    """Stitch the exact core Cantonese knock promise from jiamin_knock_v6.wav (removing 2.2s dead gap):
    '萬一走散咗就照舊規矩：敲兩下、停一停、再敲一下，記住喎。' -> crisp 4.75s!"""
    src = ROOT / "assets" / "audio" / "v6" / "voice" / "jiamin_knock_v6.wav"
    out = V5_WORK / "jiamin_promise_tight.wav"
    V5_WORK.mkdir(parents=True, exist_ok=True)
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
        "stitch Jiamin Cantonese knock-code promise (4.75s)",
    )
    return out


def build_teammate_ahhao_dying_wav() -> Path:
    """Use the REAL teammate Cantonese dying voice recording (zhihao_04_dying.wav, 6.96s) at 1.00x untouched
    natural pitch & choking gasps, trimming ONLY excessive -65dB dead pauses to a taut, devastating 5.75s!"""
    out = V5_WORK / "zhihao_04_dying_tight.wav"
    V5_WORK.mkdir(parents=True, exist_ok=True)
    # Natural segments of zhihao_04_dying.wav (verified from amplitude envelope):
    #   Seg 1: 0.00..1.66s ('姐……姐夫……') -> 1.66s
    #   (trimmed 0.48s pure -64dB silence 1.66..2.14s)
    #   Seg 2: 2.14..3.82s ('唔好理我……') -> 1.68s
    #   (trimmed 0.28s pure -70dB silence 3.82..4.10s)
    #   Seg 3: 4.10..6.04s ('快啲去救……家……') -> 1.94s
    #   (trimmed 0.30s pure -71dB silence 6.04..6.34s)
    #   Seg 4: 6.34..6.92s ('……姐……') -> 0.58s
    # Total = 5.86s -> trimmed cleanly with 0.14s tail fade to 5.75s (ZERO tempo alteration!)
    fc = (
        "[0:a]atrim=start=0.00:end=1.66,asetpts=PTS-STARTPTS,afade=t=out:st=1.61:d=0.05[s1];"
        "[0:a]atrim=start=2.14:end=3.82,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.04,afade=t=out:st=1.63:d=0.05[s2];"
        "[0:a]atrim=start=4.10:end=6.04,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.04,afade=t=out:st=1.89:d=0.05[s3];"
        "[0:a]atrim=start=6.34:end=6.92,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.04,afade=t=out:st=0.44:d=0.14[s4];"
        "[s1][s2][s3][s4]concat=n=4:v=0:a=1,highpass=f=80,acompressor=threshold=-20dB:ratio=2.4:attack=12:release=140,atrim=0:5.75[out]"
    )
    run_cmd(
        [
            str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(TEAMMATE_AHHAO_WAV), "-filter_complex", fc, "-map", "[out]",
            "-ar", "48000", "-ac", "2", str(out),
        ],
        "prepare REAL teammate Ah Hao dying Cantonese voice (5.75s, untouched 1.0x pitch/gasps)",
    )
    return out


def build_cinema_v5_audio(jiamin_promise_wav: Path, teammate_ahhao_wav: Path) -> Path:
    """Full studio orchestral film score + real game/teammate voices + organic horror SFX (ZERO synthetic beeps, ZERO extra AI narration!)."""
    v6v = ROOT / "assets" / "audio" / "v6" / "voice"
    v6 = ROOT / "assets" / "audio" / "v6"
    demo = ROOT / "assets" / "audio" / "demo"
    rec = ROOT / "assets" / "audio" / "recorded"

    audio_tracks = [
        # === ACT I: Opening Bookend + HKZM Bridge + Unhurried Transmac MOP $6 + Camera + Jiamin Promise (00.00 - 13.35) ===
        # Warm nostalgic HK/Macau twilight piano score (bgm_hong_kong_evening.wav) gently ducked under voices!
        (demo / "bgm_hong_kong_evening.wav", 0, 0.24, "atrim=0:13.30,afade=t=in:st=0:d=0.55,afade=t=out:st=12.60:d=0.70"),
        # Transmac Bus (03.45 - 07.00): FULL Cantonese + Portuguese ('請緊握扶手，Segure o corrimão', 2.55s, ZERO cut-off!) + brass coin drop!
        (v6v / "bus_handrail_4lang_v6.wav", 3550, 1.30, "atrim=0:2.55,afade=t=in:st=0:d=0.05,afade=t=out:st=2.36:d=0.19"),
        (demo / "pickup_coin.wav", 4250, 0.96, ""),
        # St. Paul's camera viewfinder shutter at 08.35s
        (rec / "camera_shutter.wav", 8350, 1.12, ""),
        # Jiamin setup promise (08.55 - 13.35)
        (jiamin_promise_wav, 8580, 1.46, "atrim=0:4.75"),

        # === ACT II-a: Night Falls + REAL Teammate Ah Hao Dying + Room 304 Peephole Buildup->Eyeball (13.35 - 23.80) ===
        (demo / "scare_door_bang.wav", 13350, 1.15, ""),
        (demo / "scare_bulb_pop.wav", 13370, 0.90, ""),
        (demo / "power_failure_026.wav", 14200, 0.65, "atrim=0:1.35,afade=t=out:st=1.05:d=0.30"),
        (demo / "jumpscare_shriek_122.wav", 14880, 0.78, "atrim=0:0.72,afade=t=out:st=0.48:d=0.24"),
        # Mournful slow piano & weeping ghostly wail blooming gently under teammate Ah Hao dying + peephole dread!
        (demo / "bgm_tenement_horror.wav", 15600, 0.28, "atrim=0:8.10,afade=t=in:st=0:d=0.75,afade=t=out:st=7.65:d=0.45"),
        # REAL TEAMMATE DYING VOICE (15.65 - 21.40): 100% authentic choking/gasping Cantonese!
        (teammate_ahhao_wav, 15650, 1.50, "atrim=0:5.75"),
        # Room 304 Peephole (21.45 - 23.80): 1.15s ominous door knock while choosing '凑近猫眼往外看' -> 22.60s BOOM EYEBALL!
        (v6 / "menu_door_knock_v6.wav", 21480, 0.88, "atrim=0:1.10,afade=t=out:st=0.95:d=0.15"),
        (v6 / "peephole_grudge_croak_v6.wav", 22600, 1.38, "atrim=0:1.15,afade=t=out:st=0.95:d=0.20"),
        (demo / "scare_door_bang.wav", 22600, 1.12, "lowpass=f=320,atrim=0:1.00,afade=t=out:st=0.76:d=0.24"),

        # === ACT II-b: 3 Real-vs-Game Landmark Gold Wipes + St. Paul's Crypt (23.80 - 34.45) — CINEMA TEMPLE BELLS & DREAD! ===
        (demo / "boss_roar_impact.wav", 23800, 0.68, "lowpass=f=240,atrim=0:1.25,afade=t=out:st=0.85:d=0.40"),
        # Studio stereo bgm_main_menu_v6.wav (haunting Macau temple bells + orchestral dread swells!) — NO OPERA!
        (v6 / "bgm_main_menu_v6.wav", 23850, 0.44, "atrim=0:10.60,afade=t=in:st=0:d=0.45,afade=t=out:st=10.05:d=0.55"),
        (demo / "scare_pipe_scrape.wav", 25450, 0.24, "lowpass=f=1100,atrim=0:0.75,afade=t=in:st=0:d=0.18,afade=t=out:st=0.48:d=0.27"),
        (demo / "scare_pipe_scrape.wav", 28100, 0.24, "lowpass=f=1100,atrim=0:0.75,afade=t=in:st=0:d=0.18,afade=t=out:st=0.48:d=0.27"),
        (demo / "beach_waves_ambience.wav", 29950, 0.36, "atrim=0:2.60,afade=t=in:st=0:d=0.25,afade=t=out:st=2.20:d=0.40"),
        (demo / "jumpscare_priest_v10.wav", 33050, 0.60, "atrim=0:1.30,afade=t=in:st=0:d=0.12,afade=t=out:st=0.95:d=0.35"),

        # === ACT III:「八仙饭店」ONLY -> 78rpm Cantonese Opera《蝴蝶梦》+ AI Scale Unlock + Butcher Chase! (34.45 - 39.30) ===
        (demo / "scare_door_bang.wav", 34450, 0.88, "lowpass=f=360"),
        (v6 / "cantonese_opera_butterfly_v6.wav", 34480, 0.86, "atrim=0:4.80,afade=t=in:st=0:d=0.20,afade=t=out:st=4.42:d=0.38"),
        # Real brass scale weight drop + settling beam + iron cabinet lock pop during 35.30..36.85
        (rec / "ch3_balance_weight.wav", 35600, 0.92, ""),
        (rec / "ch3_balance_settle.wav", 36150, 0.95, ""),
        (rec / "lock_mechanism.wav", 36450, 0.88, "atrim=0:0.65,afade=t=out:st=0.50:d=0.15"),
        # Exact frame Butcher cleaver bursts onto shop floor (36.88s)!
        (v6 / "jumpscare_butcher_v6.wav", 36880, 0.86, "atrim=0:2.35,afade=t=out:st=2.00:d=0.35"),

        # === ACT IV: Unhurried Bus 33 Cantonese Showcase -> Pipe Payoff -> Thunderous Orchestral High-Voltage Climax (39.30 - 51.15) ===
        (demo / "scare_door_bang.wav", 39300, 0.96, ""),
        # Studio Hollywood-grade war drums & soaring dark horror orchestra (chase_butcher_v6.wav):
        # Dynamically sculpted! Quiet pulsing tension (0.14) under Cantonese PA (0..4.9s),
        # then EXPLODES (0.38 -> 0.56) through Window Handprints -> Red Bell -> Pipe Knock -> Electric Arc Kill!
        (
            v6 / "chase_butcher_v6.wav",
            39350,
            1.00,
            "atrim=start=12.00:duration=11.80,asetpts=PTS-STARTPTS,"
            "volume='if(lt(t,4.85),0.14,if(lt(t,5.45),0.14+(t-4.85)*0.40,min(0.56,0.38+(t-5.45)*0.032)))':eval=frame,"
            "afade=t=in:st=0:d=0.35,afade=t=out:st=11.66:d=0.14",
        ),
        # FULL UNHURRIED Bus 33 Cantonese PA ('下一站……枉死坡……千祈唔好落车……', 40.15..44.30, ZERO cut-off!)
        (v6v / "bus_anomaly_pa_v6.wav", 40150, 1.48, "atrim=0:4.20,afade=t=out:st=3.95:d=0.25"),
        # SLAP! Native 1080p wet pale window handprints at 44.48s!
        (demo / "window_slap.wav", 44480, 1.24, ""),
        # DING! Pull red brass bell at 46.15s!
        (demo / "bus_bell_chime.wav", 46150, 1.32, ""),
        # PAYOFF: Two short, one long pipe knock echoing 08.58s promise!
        (demo / "step_metal_0.wav", 47950, 1.30, ""),
        (demo / "step_metal_0.wav", 48320, 1.30, ""),
        (demo / "step_metal_1.wav", 48850, 1.38, ""),
        # High-voltage cyan arc blast + lowpass roar -> HARD CUT TO -91 dB DEAD SILENCE AT 51.15s!
        (demo / "electric_arc_blast.wav", 50200, 1.10, "atrim=0:0.94,afade=t=out:st=0.80:d=0.14"),
        (demo / "boss_roar_impact.wav", 50230, 0.86, "lowpass=f=320,atrim=0:0.91,afade=t=out:st=0.77:d=0.14"),

        # === [51.15 - 51.80: 0.65s ABSOLUTE DEAD SILENCE BREATH!] ===
        # === ACT V:「阿豪呢？」-> Assisted Dawn Walk -> Theatrical Title「澳诡实录」-> HKZM Bookend Credits (51.80 - 62.30) ===
        (v6v / "jiamin_ch6_where_ahhao_v6.wav", 51800, 1.52, "atrim=0:3.77,afade=t=out:st=3.62:d=0.15"),
        # Weeping solo piano gently returning under the heartbreak of「阿豪呢？」
        (demo / "bgm_tenement_horror.wav", 52600, 0.22, "atrim=0:4.20,afade=t=in:st=0:d=0.85,afade=t=out:st=3.10:d=1.10"),
        # Deep resonant dawn cello/bell swelling gracefully across Dawn Walk ->「澳诡实录」->「菜農子弟 出品」bookend!
        (demo / "bgm_after_the_tide.wav", 55100, 0.76, "atrim=0:7.20,afade=t=in:st=0:d=1.20,afade=t=out:st=5.85:d=1.35"),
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

    mixed_wav = V5_WORK / "trailer_v5_audio_62s.wav"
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
        f"mix {len(audio_tracks)}-track studio orchestral & real-voice V5 audio ({TOTAL_DUR:.2f}s)",
    )
    return mixed_wav


def render_v5_single_pass_master(mixed_wav: Path) -> None:
    """Single-pass Zero-B-Frame ConstQP-17 1920x1080 @ 60fps Theatrical V5 Master!"""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not _ppm_ok(HANDPRINT_CACHED, 108):
        raise RuntimeError(f"Missing cached 1080p Bus 33 handprints at {HANDPRINT_CACHED}")
    if not SRC_AI_SCALE.exists():
        raise FileNotFoundError(f"Missing AI scale capture: {SRC_AI_SCALE}")

    # EXACT 62.30s V5 THEATRICAL TIMELINE (28 crisp segments):
    # ("seq_card", dir, dur) -> GPU card with pixel-locked 108px cinema letterbox bars
    # ("seq", dir, dur)      -> GPU wipe / handprint sequence
    # ("src_ov", st, in_dur, out_dur, extra_vf, overlay_png) -> 2K gameplay + cinema grade + top banner
    # ("src", st, in_dur, out_dur, extra_vf)                 -> 2K gameplay + cinema grade
    # ("ai_clip", path, out_dur, extra_vf)                   -> AI 60fps capture + lanczos + cinema grade
    # ("blk", dur)                                           -> pure dead-silence black frame
    timeline = [
        # ACT I: Opening HKZM Bridge Cinema Bookend + Unhurried Crossing + Setup Promise (00.00 - 13.35)
        ("seq_card", SEQS_DIR / "v5_card_opening", 1.35),                                                           # 00.00-01.35 原本，只是周末两日游 (Bridge bookend!)
        ("src_ov", 172.80, 2.10, 2.10, "fade=t=in:st=0:d=0.22:color=black", CARDS_DIR / "ov_hkzm_bus.png"),        # 01.35-03.45 港珠澳大桥 · 金巴跨海
        ("src_ov", 184.70, 3.55, 3.55, "", CARDS_DIR / "ov_transmac_bus.png"),                                      # 03.45-07.00 澳门口岸 · 新福利巴士 MOP $6 (DOUBLE!)
        ("src", 212.55, 1.55, 1.55, "fade=t=out:st=1.39:d=0.16:color=white"),                                       # 07.00-08.55 Green viewfinder + flash
        ("src", 294.20, 4.80, 4.80, "fade=t=in:st=0:d=0.14:color=white,fade=t=out:st=4.60:d=0.20:color=black"),     # 08.55-13.35 Jiamin knock promise setup!

        # ACT II-a: Night Falls + Teammate Real Dying Voice + Room 304 Peephole Buildup->Eyeball (13.35 - 23.80)
        ("seq_card", SEQS_DIR / "v5_card_night", 0.85),                                                             # 13.35-14.20 入夜，一切都变了
        ("src", 380.45, 1.40, 1.40, "fade=t=in:st=0:d=0.08:color=black"),                                           # 14.20-15.60 Tenement blackout -> screaming ghost
        ("src", 398.35, 5.15, 5.85, "fade=t=out:st=5.63:d=0.22:color=black"),                                       # 15.60-21.45 Ah Hao dying (TEAMMATE REAL VOICE!)
        ("src", 525.25, 2.35, 2.35, "fade=t=in:st=0:d=0.12:color=black,fade=t=out:st=2.17:d=0.18:color=black"),     # 21.45-23.80 304 Peephole buildup -> 2K Eyeball!

        # ACT II-b: 3 Real-vs-Game Landmark Gold Wipes (full-map Hac Sa!) + St. Paul's Crypt (23.80 - 34.45)
        ("seq_card", SEQS_DIR / "v5_card_landmarks", 0.85),                                                         # 23.80-24.65 所有地标 · 高度还原
        ("seq", SEQS_DIR / "v5_wipe_stpaul", 2.65),                                                                 # 24.65-27.30 WIPE 1 大三巴实景 <-> 游戏场景还原
        ("seq", SEQS_DIR / "v5_wipe_bunker", 2.65),                                                                 # 27.30-29.95 WIPE 2 作者实地夜探 <-> 游戏 1:1 还原
        ("seq", SEQS_DIR / "v5_wipe_hacsa", 2.65),                                                                  # 29.95-32.60 WIPE 3 黑沙夜拍 <-> 全地图无UI黑沙!
        ("src", 739.05, 1.85, 1.85, "fade=t=out:st=1.67:d=0.18:color=black"),                                       # 32.60-34.45 St. Paul's Crypt freeze (NO OPERA!)

        # ACT III:「八仙饭店」Cantonese Opera + Rich AI-Captured Scale & Butcher Chase (34.45 - 39.30)
        ("seq_card", SEQS_DIR / "v5_card_baxian", 0.85),                                                            # 34.45-35.30 八仙饭店 (4 chars!)
        ("ai_clip", SRC_AI_SCALE, 4.00, "fade=t=in:st=0:d=0.10:color=black,fade=t=out:st=3.82:d=0.18:color=black"), # 35.30-39.30 AI 16-liang scale + Butcher chase!

        # ACT IV: Unhurried Bus 33 Cantonese Showcase + Pipe Knock Payoff + High-Voltage Climax (39.30 - 51.15)
        ("seq_card", SEQS_DIR / "v5_card_bus33", 0.80),                                                             # 39.30-40.10 33 路末班车
        ("src", 1278.65, 4.35, 4.35, "fade=t=in:st=0:d=0.10:color=black"),                                          # 40.10-44.45 Bus 33 枉死坡 LED (UNHURRIED PA!)
        ("seq", HANDPRINT_CACHED, 1.45),                                                                            # 44.45-45.90 Native 1080p wet window handprints
        ("src", 1284.60, 1.80, 1.80, ""),                                                                           # 45.90-47.70 Pull red brass bell & rear exit
        ("src", 1560.35, 1.55, 1.55, ""),                                                                           # 47.70-49.25 PAYOFF: Jiamin pipe knock 2-1!
        ("src", 1603.45, 1.80, 1.90, ""),                                                                           # 49.25-51.15 2K high-voltage cyan arc boss kill!

        # ACT V: 0.65s Dead Silence ->「阿豪呢？」-> Assisted Dawn Walk -> Theatrical Title -> Bookend Credits (51.15 - 62.30)
        ("blk", 0.28),                                                                                              # 51.15-51.43 Pure black dead silence
        ("src", 1618.25, 0.37, 0.37, "fade=t=in:st=0:d=0.10:color=black"),                                          # 51.43-51.80 Silent blast door opening
        ("src", 1618.70, 2.95, 3.55, "fade=t=out:st=3.31:d=0.24:color=black"),                                      # 51.80-55.35 Jiamin tearful dialog「阿豪呢？」
        ("src", 1633.10, 1.55, 1.55, "fade=t=in:st=0:d=0.20:color=black,fade=t=out:st=1.15:d=0.40:color=black"),    # 55.35-56.90 Assisted escape walk into dawn
        ("seq_card", SEQS_DIR / "v5_end_title", 2.50),                                                              # 56.90-59.40 Theatrical Title「澳诡实录」
        ("seq_card", SEQS_DIR / "v5_end_credits", 2.90),                                                            # 59.40-62.30 HKZM Bookend「菜農子弟 出品」
    ]

    total = 0.0
    for item in timeline:
        kind = item[0]
        if kind == "blk":
            total += item[1]
        elif kind in ("seq", "seq_card", "ai_clip"):
            total += item[2]
        else:
            total += item[3]
    assert abs(total - TOTAL_DUR) < 0.001, f"Timeline mismatch: {total:.3f}s vs {TOTAL_DUR:.3f}s"
    print(f"Verified exact V5 Theatrical timeline: {len(timeline)} segments = {total:.2f}s")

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
        elif kind == "seq":
            _, seq_dir, dur = item
            ff_inputs += ["-framerate", "60", "-i", str(seq_dir / "f_%04d.ppm")]
            fc_parts.append(
                f"[{in_idx}:v]scale=1920:1080:flags=bicubic,fps=60,setsar=1,trim=duration={dur:.3f},setpts=PTS-STARTPTS{tag}"
            )
            in_idx += 1
        elif kind == "ai_clip":
            _, clip_path, dur, extra = item
            ff_inputs += ["-i", str(clip_path)]
            chain = [SCALE_AI_CINEMA, "setpts=PTS-STARTPTS", "fps=60", f"trim=duration={dur:.3f}", "setpts=PTS-STARTPTS"]
            if extra:
                chain.append(extra)
            chain.append("setsar=1")
            fc_parts.append(f"[{in_idx}:v]{','.join(chain)}{tag}")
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

    fc_file = V5_WORK / "filter_complex_v5.txt"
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
        f"SINGLE-PASS ZERO-B-FRAME CONSTQP-17 1080p60 V5 THEATRICAL MASTER -> {FINAL_MP4.name}",
    )


def main() -> None:
    if not SRC_2K.exists():
        raise FileNotFoundError(f"Missing 2K gameplay video: {SRC_2K}")
    render_gpu_cards()
    render_landmark_wipes()
    jiamin_promise_wav = build_jiamin_promise_wav()
    teammate_ahhao_wav = build_teammate_ahhao_dying_wav()
    mixed_wav = build_cinema_v5_audio(jiamin_promise_wav, teammate_ahhao_wav)
    render_v5_single_pass_master(mixed_wav)
    size_mb = FINAL_MP4.stat().st_size / (1024 * 1024)
    print(f"\n=== CINEMA V5 THEATRICAL MASTER COMPLETE: {FINAL_MP4.name} ({size_mb:.2f} MB, {TOTAL_DUR:.2f}s) ===")


if __name__ == "__main__":
    main()
