"""Cinema V2 Master Pipeline: Single-pass 1920x1080 @ 60fps ~14Mbps trailer from 2K human gameplay + subpixel Ken Burns + strict non-bleeding audio."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import time

ROOT = Path(__file__).resolve().parent.parent
SRC_2K = ROOT / "配音试玩.mp4"
WORK_DIR = ROOT / "docs" / "build_reports" / "trailer_v2_work"
CARDS_DIR = WORK_DIR / "cards_1080p"
SEQS_DIR = WORK_DIR / "seqs_60fps"
HANDPRINT_DIR = WORK_DIR / "handprint_1080p"
OUT_DIR = ROOT / "finals_pack" / "05_本地试玩成品包_不入Git" / "答辩视频与GIF"
FINAL_MP4 = OUT_DIR / "《澳诡实录》50秒终期答辩预告片_电影终版.mp4"

FFMPEG = Path(r"C:\Users\29613\AppData\Local\JianyingPro\Apps\9.2.0.13524\ffmpeg.exe")
GODOT = ROOT / "tools" / "engine" / "Godot_v4.7.2-stable_win64_console.exe"
BUNKER_PHOTO = ROOT / "docs" / "user_references" / "2026-11-09_bunker" / "user_field_photo_group_at_entrance.jpg"

# Exact measured crop of 2560x1440 windowed gameplay in 配音试玩.mp4: removes 24px white Windows titlebar, preserves exact 16:9!
CROP_2K_TO_1080 = "crop=2516:1416:22:24,scale=1920:1080:flags=lanczos"


def run_cmd(cmd: list[str], label: str) -> subprocess.CompletedProcess:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"FAIL [{label}]:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
        raise RuntimeError(f"Command failed: {label}")
    print(f"OK   {label}")
    return res


def run_godot_hidden(scene_res: str, user_args: list[str], log_path: Path, tag: str) -> str:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.CreateDesktopW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p,
        wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
    ]
    user32.CreateDesktopW.restype = wintypes.HANDLE
    user32.CloseDesktop.argtypes = [wintypes.HANDLE]
    user32.CloseDesktop.restype = wintypes.BOOL

    desktop_name = f"AomenTrailerV2_{os.getpid()}_{tag}"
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


def _png_is_1080p(path: Path) -> bool:
    if not path.exists():
        return False
    hdr = path.read_bytes()[:24]
    if len(hdr) < 24:
        return False
    w, h = struct.unpack(">II", hdr[16:24])
    return (w, h) == (1920, 1080)


def _seq_pattern(seq_dir: Path) -> Path:
    if (seq_dir / "f_0000.ppm").exists():
        return seq_dir / "f_%04d.ppm"
    return seq_dir / "f_%04d.png"


def _ppm_is_1080p(path: Path) -> bool:
    if not path.exists():
        return False
    return path.read_bytes()[:20].startswith(b"P6\n1920 1080\n255\n")


def render_all_kenburns() -> None:
    """Render silky-smooth GPU hardware floating-point subpixel 60fps 1920x1080 lossless sequences via Godot SubViewport."""
    jobs = [
        ("card_01", CARDS_DIR / "card_01_weekend.png", 0.90, 1.00, 1.030, 0.50, 0.50, 0.22, 0.00, 0.20, False),
        ("card_02", CARDS_DIR / "card_02_real_places.png", 0.90, 1.00, 1.038, 0.50, 0.50, 0.20, 0.00, 0.18, False),
        ("card_03", CARDS_DIR / "card_03_bus33.png", 0.90, 1.00, 1.030, 0.50, 0.50, 0.20, 0.00, 0.18, False),
        ("real_bunker", BUNKER_PHOTO, 1.90, 1.00, 1.095, 0.44, 0.54, 0.12, 0.14, 0.00, True),
        ("endcard", CARDS_DIR / "s14_endcard_1080p.png", 2.80, 1.00, 1.035, 0.62, 0.48, 0.45, 0.00, 0.25, False),
    ]
    SEQS_DIR.mkdir(parents=True, exist_ok=True)
    for name, src, dur, z0, z1, fx, fy, fib, fow, fob, vig in jobs:
        out_seq = SEQS_DIR / name
        want = int(round(dur * 60))
        existing_png = sorted(out_seq.glob("f_*.png")) if out_seq.exists() else []
        existing_ppm = sorted(out_seq.glob("f_*.ppm")) if out_seq.exists() else []
        if len(existing_png) == want and _png_is_1080p(existing_png[0]) and _png_is_1080p(existing_png[-1]):
            print(f"SKIP GPU 1920x1080 60fps subpixel {name} ({want} PNG frames cached)")
            continue
        if len(existing_ppm) == want and _ppm_is_1080p(existing_ppm[0]) and _ppm_is_1080p(existing_ppm[-1]):
            print(f"SKIP GPU 1920x1080 60fps subpixel {name} ({want} PPM frames cached)")
            continue
        if out_seq.exists():
            shutil.rmtree(out_seq)
        out_seq.mkdir(parents=True, exist_ok=True)
        user_args = [
            f"--img={src.resolve()}",
            f"--out={out_seq.resolve()}",
            f"--dur={dur:.2f}",
            f"--z0={z0:.4f}",
            f"--z1={z1:.4f}",
            f"--fx={fx:.2f}",
            f"--fy={fy:.2f}",
            f"--fib={fib:.2f}",
            f"--fow={fow:.2f}",
            f"--fob={fob:.2f}",
        ]
        if vig:
            user_args.append("--vig")
        log_text = run_godot_hidden(
            "res://tools/kenburns_gpu.tscn",
            user_args,
            SEQS_DIR / f"{name}.log",
            name,
        )
        if "KENBURNS_DONE" not in log_text:
            raise RuntimeError(f"KenBurns failed on {name}: {log_text}")
        cnt = len(list(out_seq.glob("f_*.ppm")))
        print(f"OK   GPU 1920x1080 60fps subpixel {name} ({cnt} lossless PPM frames)")


def capture_bus_handprint_1080p() -> Path:
    """Capture native 1920x1080 lossless PPM sequence of Bus 33 pale window handprints on hidden desktop."""
    clean_dir = HANDPRINT_DIR / "clean"
    existing = sorted(clean_dir.glob("f_*.ppm")) if clean_dir.exists() else []
    if len(existing) == 108 and _ppm_is_1080p(existing[0]) and _ppm_is_1080p(existing[-1]):
        print("SKIP captured s11_handprint_hd native 1920x1080 lossless (108 PPM frames cached)")
        return clean_dir
    if HANDPRINT_DIR.exists():
        shutil.rmtree(HANDPRINT_DIR)
    clean_dir.mkdir(parents=True, exist_ok=True)
    log_path = HANDPRINT_DIR / "capture.log"

    log_text = run_godot_hidden(
        "res://tools/trailer_capture.tscn",
        [
            "--profile=test",
            "--run-id=trailer_v2_handprint",
            "--shot=s11_handprint_hd",
            f"--out={clean_dir.resolve()}",
        ],
        log_path,
        "handprint",
    )
    if "HANDPRINT_HD_DONE" not in log_text:
        raise RuntimeError(f"Handprint capture failed: {log_text}")
    cnt = len(list(clean_dir.glob("f_*.ppm")))
    print(f"OK   captured s11_handprint_hd native 1920x1080 lossless ({cnt} PPM frames)")
    return clean_dir


def build_audio_mix() -> Path:
    """Mix studio lossless .wav tracks with STRICT per-shot non-bleeding boundaries & EBU R128 loudnorm."""
    v6v = ROOT / "assets" / "audio" / "v6" / "voice"
    v6 = ROOT / "assets" / "audio" / "v6"
    demo = ROOT / "assets" / "audio" / "demo"

    # Timeline (50.00s EXACT):
    # 00.00-00.90  Card 1: 原本，只是周末两日游
    # 00.90-02.10  HKZM Golden Bus
    # 02.10-03.70  Transmac Bus MOP $6 coin drop
    # 03.70-07.20  Ah Hao REAL portrait dialog (St. Paul's street)
    # 07.20-09.40  Green camera viewfinder -> 0.18s white flash cut
    # 09.40-11.20  Tenement blackout hallway lunge -> full-screen screaming ghost
    # 11.20-15.80  Ah Hao bleeding on stairs -> REAL dying portrait dialog
    # 15.80-17.50  304 brass peephole eyeball scare
    # 17.50-18.40  Card 2: 所有地标，真实存在
    # 18.40-20.30  Team REAL Guia Hill bunker night photo (60fps subpixel smooth push-in + white flash)
    # 20.30-21.40  Pixel Guia Hill bunker iron gate (flash in)
    # 21.40-22.80  99 stone steps + stair wraith
    # 22.80-26.30  St. Paul's crypt flashlight freezing crimson skeleton priest
    # 26.30-28.50  Ch3 16-liang balance scale unlock
    # 28.50-30.80  Ch3 cleaver Butcher bursting through door
    # 30.80-31.70  Card 3: 33 路末班车 · 听声辨伪
    # 31.70-34.60  Bus 33 crimson「枉死坡」LED (2K human)
    # 34.60-36.40  Bus 33 pale wet window handprints (native 1080p lossless)
    # 36.40-39.20  Bus 33 pulling red brass bell & rear door exit (2K human)
    # 39.20-40.90  Ch6 Jiamin pipe knock two-short-one-long (2K human)
    # 40.90-43.20  Ch6 Dawen high-voltage cyan electric arc killing boss (2K human)
    # 43.20-47.20  [0.35s DEAD SILENCE] -> Jiamin REAL portrait dialog「阿豪呢？」
    # 47.20-50.00  1080p button-free St. Paul's endcard (60fps subpixel smooth push-in)

    # STRICT NON-BLEEDING AUDIO CUES: (path, delay_ms, volume, extra_af)
    audio_tracks = [
        # Act I ambience ONLY during warm opening (stops dead before 09.40 blackout!)
        (demo / "street_macau_ambience.wav", 0, 0.20, "atrim=0:9.25,afade=t=in:st=0:d=0.35,afade=t=out:st=8.85:d=0.40"),
        # Bus 1 Cantonese+Portuguese handrail PA ONLY during 00.90-03.65 (stops dead BEFORE 03.70 St. Paul's!)
        (v6v / "bus_handrail_4lang_v6.wav", 950, 1.30, "atrim=0:2.65,afade=t=out:st=2.35:d=0.30"),
        # MOP $6 coin clink right on coin-drop frame
        (demo / "pickup_coin.wav", 2550, 0.95, ""),
        # Ah Hao happy Cantonese line ONLY during St. Paul's dialog + viewfinder (03.75-08.97, ends 0.43s before cut!)
        (v6v / "ahhao_street_01_v6.wav", 3750, 1.38, "atrim=0:5.22"),
        # Crisp camera shutter right on white flash
        (demo / "pickup_camera.wav", 9120, 1.15, ""),

        # Act II blackout + full-screen ghost scare (09.40-11.15, stops dead BEFORE Ah Hao dying voice!)
        (demo / "scare_bulb_pop.wav", 9400, 1.05, ""),
        (demo / "power_failure_026.wav", 9420, 0.72, "atrim=0:1.65,afade=t=out:st=1.35:d=0.30"),
        (demo / "jumpscare_shriek_122.wav", 10420, 0.78, "atrim=0:0.75,afade=t=out:st=0.52:d=0.23"),
        # Ah Hao dying Cantonese line ONLY during his bleeding stairs + real dying dialog (11.25-15.70!)
        (v6v / "ahhao_dying_v6.wav", 11250, 1.42, "atrim=0:4.45"),
        # Peephole croak ONLY during 304 brass peephole eyeball (15.80-17.42!)
        (v6 / "peephole_grudge_croak_v6.wav", 15800, 1.12, "atrim=0:1.62,afade=t=out:st=1.38:d=0.24"),

        # Real landmarks + Bunker + 99 Steps + Crypt Priest tension bed (17.50-26.25, fades clean BEFORE Ch3!)
        (demo / "bgm_crypt_drone.wav", 17500, 0.44, "atrim=0:8.75,afade=t=in:st=0:d=0.30,afade=t=out:st=8.35:d=0.40"),
        (demo / "heartbeat_tension.wav", 17600, 0.50, "atrim=0:8.60,afade=t=in:st=0:d=0.25,afade=t=out:st=8.25:d=0.35"),
        (demo / "scare_bulb_pop.wav", 20180, 0.55, "atrim=0:0.30"),  # subtle flashlight snap on real->pixel cut

        # Act III - Ch3 Butcher Shop ONLY (26.30-30.72, ZERO bleed into Bus 33!)
        (v6 / "cantonese_opera_butterfly_v6.wav", 26300, 0.54, "atrim=0:4.42,afade=t=in:st=0:d=0.20,afade=t=out:st=4.05:d=0.37"),
        (v6 / "jumpscare_butcher_v6.wav", 28550, 0.92, "atrim=0:2.15,afade=t=out:st=1.82:d=0.33"),

        # Act III - Ch4 Bus 33 ONLY (31.05-39.15, ZERO bleed into Ch6!)
        (demo / "bridge_bus_ambience.wav", 31050, 0.28, "atrim=0:8.10,afade=t=in:st=0:d=0.35,afade=t=out:st=7.75:d=0.35"),
        (v6v / "bus_anomaly_pa_v6.wav", 31750, 1.42, "atrim=0:4.77"),
        (demo / "window_slap.wav", 34900, 1.12, ""),
        (demo / "bus_bell_chime.wav", 36950, 1.28, ""),

        # Act III - Ch6 Climax ONLY (39.20-43.15, stops DEAD for 0.35s dramatic silence before「阿豪呢？」!)
        (demo / "step_metal_0.wav", 39400, 1.18, ""),
        (demo / "step_metal_0.wav", 39820, 1.18, ""),
        (demo / "step_metal_1.wav", 40420, 1.26, ""),
        (demo / "electric_arc_blast.wav", 42080, 1.05, "atrim=0:1.08,afade=t=out:st=0.84:d=0.24"),

        # [43.20 - 43.55s: 0.35s DEAD SILENCE BREATH!]
        # Jiamin「阿豪呢？」ONLY on her real portrait dialog (43.55-47.20!)
        (v6v / "jiamin_ch6_where_ahhao_v6.wav", 43500, 1.48, "atrim=0:3.72,afade=t=out:st=3.52:d=0.20"),
        # Warm piano swelling softly underneath the trailing silence into the 1080p St. Paul's endcard
        (demo / "bgm_after_the_tide.wav", 45500, 0.68, "atrim=0:4.50,afade=t=in:st=0:d=0.95,afade=t=out:st=4.00:d=0.50"),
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
        + "atrim=0:50.000,loudnorm=I=-14:TP=-1.0:LRA=9[aout]"
    )

    mixed_wav = WORK_DIR / "trailer_v2_audio_50s.wav"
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
        "mix 25-track strictly-bounded studio audio & EBU R128 loudnorm",
    )
    return mixed_wav


def render_single_pass_master(handprint_dir: Path, mixed_wav: Path) -> None:
    """Single-pass 1920x1080 @ 60fps ~14Mbps master encode directly from 2K source + lossless 60fps PNG sequences!"""
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Video segment specs (EXACT 50.00s total!):
    # ("seq", path, dur) or ("src", start_s, in_dur_s, out_dur_s, extra_vf)
    timeline = [
        ("seq", SEQS_DIR / "card_01", 0.90),                                                            # 00.00-00.90
        ("src", 173.00, 1.20, 1.20, "fade=t=in:st=0:d=0.14:color=black"),                               # 00.90-02.10 HKZM Golden Bus
        ("src", 185.00, 1.60, 1.60, ""),                                                                # 02.10-03.70 Transmac MOP $6
        ("src", 200.00, 3.50, 3.50, ""),                                                                # 03.70-07.20 Ah Hao portrait dialog
        ("src", 211.95, 2.20, 2.20, "fade=t=out:st=2.02:d=0.18:color=white"),                           # 07.20-09.40 Green viewfinder + white flash
        ("src", 380.05, 1.80, 1.80, "fade=t=in:st=0:d=0.12:color=white"),                               # 09.40-11.20 Hallway chase + full-screen ghost!
        ("src", 397.80, 4.60, 4.60, ""),                                                                # 11.20-15.80 Ah Hao bleeding -> real dying dialog
        ("src", 526.45, 1.40, 1.70, "fade=t=out:st=1.52:d=0.18:color=black"),                           # 15.80-17.50 2K brass peephole eyeball
        ("seq", SEQS_DIR / "card_02", 0.90),                                                            # 17.50-18.40 Card 2: 所有地标，真实存在
        ("seq", SEQS_DIR / "real_bunker", 1.90),                                                        # 18.40-20.30 Real bunker team photo (60fps smooth!)
        ("src", 827.00, 1.10, 1.10, "fade=t=in:st=0:d=0.12:color=white"),                               # 20.30-21.40 Pixel bunker iron gate
        ("src", 975.00, 1.40, 1.40, ""),                                                                # 21.40-22.80 99 stone steps + stair wraith
        ("src", 738.30, 3.50, 3.50, ""),                                                                # 22.80-26.30 St. Paul's crypt priest freeze
        ("src", 1204.00, 2.20, 2.20, ""),                                                               # 26.30-28.50 16-liang balance scale unlock
        ("src", 1206.70, 2.30, 2.30, "fade=t=out:st=2.14:d=0.16:color=black"),                          # 28.50-30.80 Cleaver Butcher chase
        ("seq", SEQS_DIR / "card_03", 0.90),                                                            # 30.80-31.70 Card 3: 33 路末班车 · 听声辨伪
        ("src", 1278.50, 2.90, 2.90, "fade=t=in:st=0:d=0.14:color=black"),                              # 31.70-34.60 Bus 33「枉死坡」LED (2K human)
        ("seq", handprint_dir, 1.80),                                                                   # 34.60-36.40 Bus 33 pale window handprints (1080p lossless)
        ("src", 1284.40, 2.80, 2.80, ""),                                                               # 36.40-39.20 Bus 33 pull red bell & rear exit (2K human)
        ("src", 1560.20, 1.70, 1.70, ""),                                                               # 39.20-40.90 Ch6 Jiamin pipe knock
        ("src", 1603.35, 2.00, 2.30, ""),                                                               # 40.90-43.20 Ch6 2K cyan electric arc boss kill
        ("src", 1618.30, 3.20, 4.00, "fade=t=out:st=3.60:d=0.40:color=black"),                          # 43.20-47.20 Jiamin real dialog「阿豪呢？」
        ("seq", SEQS_DIR / "endcard", 2.80),                                                            # 47.20-50.00 1080p St. Paul's endcard (60fps smooth!)
    ]

    total = sum(x[2] if x[0] == "seq" else x[3] for x in timeline)
    assert abs(total - 50.0) < 0.001, f"Timeline mismatch: {total:.3f}s"
    print(f"Verified exact single-pass timeline: {len(timeline)} segments = {total:.2f}s")

    ff_inputs: list[str] = []
    fc_parts: list[str] = []
    v_labels: list[str] = []

    for idx, item in enumerate(timeline):
        tag = f"[v{idx}]"
        if item[0] == "seq":
            _, seq_dir, dur = item
            ff_inputs += ["-framerate", "60", "-i", str(_seq_pattern(seq_dir))]
            fc_parts.append(
                f"[{idx}:v]scale=1920:1080:flags=lanczos,fps=60,setsar=1,trim=duration={dur:.3f},setpts=PTS-STARTPTS{tag}"
            )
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
            fc_parts.append(f"[{idx}:v]{','.join(chain)}{tag}")
        v_labels.append(tag)

    audio_idx = len(timeline)
    ff_inputs += ["-i", str(mixed_wav)]
    fc_parts.append(f"{''.join(v_labels)}concat=n={len(timeline)}:v=1:a=0[vout]")

    fc_file = WORK_DIR / "filter_complex.txt"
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
            "-preset", "p7",
            "-tune", "hq",
            "-rc", "vbr",
            "-cq", "17",
            "-b:v", "14M",
            "-maxrate", "20M",
            "-bufsize", "28M",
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
        f"SINGLE-PASS 1080p60 MASTER -> {FINAL_MP4.name}",
    )


def main() -> None:
    if not SRC_2K.exists():
        raise FileNotFoundError(f"Missing 2K gameplay video: {SRC_2K}")
    render_all_kenburns()
    handprint_dir = capture_bus_handprint_1080p()
    mixed_wav = build_audio_mix()
    render_single_pass_master(handprint_dir, mixed_wav)
    size_mb = FINAL_MP4.stat().st_size / (1024 * 1024)
    print(f"\n=== CINEMA V2 MASTER COMPLETE: {FINAL_MP4.name} ({size_mb:.2f} MB) ===")


if __name__ == "__main__":
    main()
