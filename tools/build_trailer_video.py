"""Assemble the final 50.0s cinema trailer MP4 and 3 PPT loop GIFs from captured Godot shots."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent.parent
WORK_DIR = ROOT / "docs" / "build_reports" / "trailer_work"
OVERLAY_DIR = WORK_DIR / "overlays"
CLIPS_DIR = WORK_DIR / "trimmed"
OUT_DIR = ROOT / "finals_pack" / "05_本地试玩成品包_不入Git" / "答辩视频与GIF"
RAW_EXPORT_DIR = OUT_DIR / "分段原始素材_剪映备用"

FFMPEG = Path(r"C:\Users\29613\AppData\Local\JianyingPro\Apps\9.2.0.13524\ffmpeg.exe")
BUNKER_PHOTO = ROOT / "docs" / "user_references" / "2026-11-09_bunker" / "user_field_photo_group_at_entrance.jpg"


def run_ff(args: list[str], label: str) -> None:
    cmd = [str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error", *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"FFMPEG FAIL [{label}]:\n{res.stderr}")
        raise RuntimeError(f"ffmpeg failed on {label}")
    print(f"OK  {label}")


def probe_duration(path: Path) -> float:
    cmd = [str(FFMPEG), "-hide_banner", "-i", str(path)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    import re
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", res.stderr)
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def trim_avi_to_mp4(
    avi_path: Path,
    start_s: float,
    dur_s: float,
    out_mp4: Path,
    extra_vf: str = "",
    in_dur_s: float | None = None,
) -> None:
    vf_parts = ["scale=1280:720:flags=neighbor"]
    if extra_vf:
        vf_parts.append(extra_vf)
    vf_parts.extend(["fps=60", "setsar=1"])
    vf = ",".join(vf_parts)
    read_dur = in_dur_s if in_dur_s is not None else dur_s
    run_ff(
        [
            "-ss", f"{start_s:.3f}",
            "-t", f"{read_dur:.3f}",
            "-i", str(avi_path),
            "-an",
            "-vf", vf,
            "-t", f"{dur_s:.3f}",
            "-c:v", "h264_nvenc",
            "-preset", "p5",
            "-rc", "vbr",
            "-cq", "18",
            "-b:v", "10M",
            "-maxrate", "16M",
            "-pix_fmt", "yuv420p",
            str(out_mp4),
        ],
        f"trim {out_mp4.name} ({dur_s:.2f}s)",
    )


def build_photo_clip(photo_path: Path, dur_s: float, out_mp4: Path, zoom_rate: float, end_flash: bool = False) -> None:
    frames = int(round(dur_s * 60))
    # Single input frame -> zoompan expands to EXACTLY `frames` output frames at 60fps (NEVER use -loop 1 with zoompan!)
    vf = (
        f"scale=1920:1080:force_original_aspect_ratio=increase,"
        f"crop=1920:1080,"
        f"zoompan=z='1+{zoom_rate:.5f}*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1280x720:fps=60,"
        f"setsar=1"
    )
    if end_flash:
        vf += f",fade=t=out:st={dur_s - 0.14:.3f}:d=0.14:color=white"
    run_ff(
        [
            "-i", str(photo_path),
            "-vf", vf,
            "-t", f"{dur_s:.3f}",
            "-c:v", "h264_nvenc",
            "-preset", "p5",
            "-rc", "vbr",
            "-cq", "18",
            "-b:v", "10M",
            "-maxrate", "16M",
            "-pix_fmt", "yuv420p",
            str(out_mp4),
        ],
        f"photo {out_mp4.name} ({dur_s:.2f}s)",
    )
    actual = probe_duration(out_mp4)
    if abs(actual - dur_s) > 0.08:
        raise RuntimeError(f"Duration mismatch on {out_mp4.name}: expected {dur_s:.2f}s got {actual:.2f}s")


def make_loop_gif(
    src_mp4: Path,
    out_gif: Path,
    start_s: float = 0.0,
    dur_s: float = 4.0,
    fps: int = 12,
) -> None:
    pal = WORK_DIR / f"{out_gif.stem}_pal.png"
    run_ff(
        [
            "-ss", f"{start_s:.3f}",
            "-t", f"{dur_s:.3f}",
            "-i", str(src_mp4),
            "-vf", f"fps={fps},scale=640:360:flags=neighbor,palettegen=max_colors=192:stats_mode=diff",
            str(pal),
        ],
        f"palette {out_gif.name}",
    )
    run_ff(
        [
            "-ss", f"{start_s:.3f}",
            "-t", f"{dur_s:.3f}",
            "-i", str(src_mp4),
            "-i", str(pal),
            "-lavfi", f"fps={fps},scale=640:360:flags=neighbor[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=3",
            "-loop", "0",
            str(out_gif),
        ],
        f"gif {out_gif.name}",
    )


def main() -> None:
    manifest_path = WORK_DIR / "shots_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    def m_start(sid: str, offset: float = 0.0) -> float:
        return manifest[sid]["start_frame"] / 60.0 + offset

    def m_avi(sid: str) -> Path:
        return Path(manifest[sid]["avi"])

    # 1. Build exact trimmed 1280x720@60fps video segments totaling EXACTLY 50.000s
    segments: list[tuple[str, Path]] = []

    def add_seg(
        name: str,
        sid: str,
        dur: float,
        offset: float = 0.0,
        extra_vf: str = "",
        in_dur: float | None = None,
    ) -> Path:
        out = CLIPS_DIR / f"{name}.mp4"
        avi = m_avi(sid)
        avail = probe_duration(avi)
        read_dur = in_dur if in_dur is not None else dur
        st = m_start(sid, offset)
        if st + read_dur > avail - 0.03:
            st = max(0.0, avail - read_dur - 0.02)
        trim_avi_to_mp4(avi, st, dur, out, extra_vf=extra_vf, in_dur_s=in_dur)
        segments.append((name, out))
        return out

    # S01: 00:00.0 - 00:03.0 (3.00s) Transmac bus MOP $6 coin drop
    add_seg("01_s01_bus_coin", "s01_bus_coin", 3.00, offset=0.05)

    # S02 + S03: 00:03.0 - 00:11.0 (8.00s) St. Paul's street stroll + camera viewfinder + 0.2s white shutter flash at end!
    add_seg(
        "02_s02_s03_street",
        "s02_s03_street",
        8.00,
        offset=0.0,
        extra_vf="fade=t=out:st=7.80:d=0.20:color=white",
    )

    # S04: 00:11.0 - 00:15.5 (4.50s) Ah Hao breaker darkness + stairwell gate ambush (blood pose <= 1.5s)
    add_seg("03_s04_ahhao", "s04_ahhao", 4.50, offset=1.20)

    # S05a: 00:15.5 - 00:17.0 (1.50s) Room 304 brass peephole eyeball scare
    add_seg("04_s05a_peephole", "s05a_peephole", 1.50, offset=0.10)

    # S05b: 00:17.0 - 00:18.0 (1.00s) CTM red payphone dialing 9-9-9 red busy line
    add_seg("05_s05b_payphone", "s05b_payphone", 1.00, offset=0.12)

    # S06a: 00:18.0 - 00:19.5 (1.50s) Real user field photo of Macau Guia Hill bunker + flashlight flash cut!
    s06a_mp4 = CLIPS_DIR / "06_s06a_real_bunker.mp4"
    build_photo_clip(BUNKER_PHOTO, 1.50, s06a_mp4, zoom_rate=0.00095, end_flash=True)
    segments.append(("06_s06a_real_bunker", s06a_mp4))

    # S06b1: 00:19.5 - 00:20.6 (1.10s) Pixel bunker iron gate matching the real photo (flash-in!)
    add_seg(
        "07_s06b1_bunker_gate",
        "s06b1_bunker_gate",
        1.10,
        offset=0.0,
        extra_vf="fade=t=in:st=0.0:d=0.12:color=white",
    )

    # S06b2: 00:20.6 - 00:22.0 (1.40s) 99 steps red light & advancing stair wraith
    add_seg("08_s06b2_99steps", "s06b2_99steps", 1.40, offset=0.10)

    # S07: 00:22.0 - 00:25.0 (3.00s) St. Paul's crypt real-time shadows + freezing black-robed priest
    add_seg("09_s07_crypt_priest", "s07_crypt_priest", 3.00, offset=0.05)

    # S08: 00:25.0 - 00:29.0 (4.00s) Butcher shop balance scale unlock + cleaver Butcher chase -> ALSO P5 GIF-2
    s08_mp4 = add_seg("10_s08_balance_butcher", "s08_balance_butcher", 4.00, offset=0.0)

    # S09: 00:29.0 - 00:31.5 (2.50s) Hac Sa black-sand beach night chase under headlights
    add_seg("11_s09_beach_chase", "s09_beach_chase", 2.50, offset=0.05)

    # S10: 00:31.5 - 00:34.5 (3.00s) Coastal pressure console wheel spin + kPa->0 + water drain -> ALSO P5 GIF-3
    s10_mp4 = add_seg("12_s10_pressure_valve", "s10_pressure_valve", 3.00, offset=0.10)

    # S11: 00:34.5 - 00:41.0 (6.50s) Bus 33 crimson「枉死坡」+ pale window handprints + pull red bell & rear exit -> ALSO P4 GIF-1
    s11_mp4 = add_seg("13_s11_bus33_anomaly", "s11_bus33_anomaly", 6.50, offset=0.0)

    # S12a: 00:41.0 - 00:42.5 (1.50s) Jiamin perspective knocking short steel pipe (two short, one long)
    add_seg("14_s12a_pipe_knock", "s12a_pipe_knock", 1.50, offset=0.10)

    # S12b: 00:42.5 - 00:44.0 (1.50s) High-voltage electric arc blasting Concrete Wraith boss (dramatic 0.72x slow-mo!)
    add_seg(
        "15_s12b_electric_arc",
        "s12b_electric_arc",
        1.50,
        offset=0.0,
        in_dur=1.08,
        extra_vf="setpts=1.39*PTS",
    )

    # S13: 00:44.0 - 00:47.5 (3.50s) Dawen & Jiamin assisted sunrise departure walk (gentle fade out)
    add_seg(
        "16_s13_sunrise_walk",
        "s13_sunrise_walk",
        3.50,
        offset=0.10,
        extra_vf="fade=t=out:st=3.10:d=0.40:color=black",
    )

    # S14: 00:47.5 - 00:50.0 (2.50s) Clean St. Paul's cover endcard with subtle zoom + gentle fade in
    s14_mp4 = CLIPS_DIR / "17_s14_endcard.mp4"
    build_photo_clip(OVERLAY_DIR / "s14_endcard.png", 2.50, s14_mp4, zoom_rate=0.00022, end_flash=False)
    s14_faded = CLIPS_DIR / "17_s14_endcard_fade.mp4"
    run_ff(
        [
            "-i", str(s14_mp4),
            "-vf", "fade=t=in:st=0.0:d=0.45:color=black",
            "-c:v", "h264_nvenc",
            "-preset", "p5",
            "-rc", "vbr",
            "-cq", "18",
            "-b:v", "10M",
            "-maxrate", "16M",
            "-pix_fmt", "yuv420p",
            str(s14_faded),
        ],
        "fade s14 endcard",
    )
    segments.append(("17_s14_endcard", s14_faded))

    # Copy clean raw segments for optional Jianying editing & assert exact cumulative 50.0s timeline!
    total_dur = 0.0
    for name, seg_path in segments:
        d = probe_duration(seg_path)
        total_dur += d
        print(f"SEG {name:24s} {d:5.2f}s  (cum {total_dur:5.2f}s)")
        shutil.copy2(seg_path, RAW_EXPORT_DIR / f"{name}.mp4")
    if abs(total_dur - 50.0) > 0.35:
        raise RuntimeError(f"Cumulative segment duration mismatch: {total_dur:.2f}s != 50.00s")

    # 2. Concat all 17 video segments into raw 50.0s silent video track
    concat_txt = WORK_DIR / "concat.txt"
    concat_txt.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for _, p in segments),
        encoding="utf-8",
    )
    raw_50s = WORK_DIR / "trailer_video_raw_50s.mp4"
    run_ff(
        [
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_txt),
            "-c:v", "h264_nvenc",
            "-preset", "p5",
            "-rc", "vbr",
            "-cq", "18",
            "-b:v", "10M",
            "-maxrate", "16M",
            "-r", "60",
            "-pix_fmt", "yuv420p",
            str(raw_50s),
        ],
        "concat 50s raw video",
    )

    # 3. Composite double-layer transparent PNG overlays (top Songti cards + bottom Cantonese subtitles)
    overlay_schedule = [
        ("top_01_macau.png", 0.05, 5.75),
        ("top_02_weekend.png", 5.85, 10.75),
        ("top_03_stairs.png", 11.05, 15.45),
        ("top_04_real_places.png", 18.05, 21.95),
        ("top_05_light.png", 22.05, 24.95),
        ("top_06_physical.png", 25.05, 34.45),
        ("top_07_bus33.png", 34.55, 40.95),
        ("sub_01_handrail.png", 0.15, 5.65),
        ("sub_02_ahhao_happy.png", 5.85, 10.80),
        ("sub_03_ahhao_dying.png", 11.10, 15.45),
        ("sub_04_bus_anomaly.png", 34.55, 39.40),
        ("sub_05_pipe_code.png", 41.05, 42.45),
        ("sub_06_where_ahhao.png", 44.00, 47.75),
    ]

    ov_inputs = ["-i", str(raw_50s)]
    fc_lines = []
    prev = "[0:v]"
    for idx, (fname, t0, t1) in enumerate(overlay_schedule, start=1):
        ov_inputs += ["-loop", "1", "-t", "50", "-i", str(OVERLAY_DIR / fname)]
        out_tag = f"[v{idx}]"
        # Smooth 0.16s alpha fade-in/out for cinema polish
        fc_lines.append(
            f"[{idx}:v]format=rgba,fade=t=in:st={t0:.2f}:d=0.16:alpha=1,fade=t=out:st={t1 - 0.16:.2f}:d=0.16:alpha=1[ov{idx}]"
        )
        fc_lines.append(
            f"{prev}[ov{idx}]overlay=0:0:enable='between(t,{t0:.2f},{t1:.2f})':shortest=1{out_tag}"
        )
        prev = out_tag

    video_titled = WORK_DIR / "trailer_video_titled_50s.mp4"
    run_ff(
        [
            *ov_inputs,
            "-filter_complex", ";".join(fc_lines),
            "-map", prev,
            "-t", "50.000",
            "-r", "60",
            "-c:v", "h264_nvenc",
            "-preset", "p6",
            "-rc", "vbr",
            "-cq", "23",
            "-b:v", "4200k",
            "-maxrate", "6000k",
            "-bufsize", "8400k",
            "-pix_fmt", "yuv420p",
            str(video_titled),
        ],
        "composite double-layer cinema subtitles",
    )

    # 4. Mix studio lossless .wav audio tracks with exact 0.1s cue alignment & EBU R128 loudness normalization
    v6v = ROOT / "assets" / "audio" / "v6" / "voice"
    v6 = ROOT / "assets" / "audio" / "v6"
    demo = ROOT / "assets" / "audio" / "demo"

    # Each entry: (path, delay_ms, volume, extra_af)
    audio_tracks = [
        (v6v / "bus_handrail_4lang_v6.wav", 50, 1.35, "atrim=0:5.60"),
        (demo / "pickup_coin.wav", 850, 0.90, ""),
        (demo / "street_macau_ambience.wav", 0, 0.22, "atrim=0:10.80,afade=t=in:st=0:d=0.3,afade=t=out:st=10.3:d=0.5"),
        (v6v / "ahhao_street_01_v6.wav", 5800, 1.35, "atrim=0:5.22"),
        (demo / "pickup_camera.wav", 10780, 1.15, ""),
        (demo / "scare_bulb_pop.wav", 11000, 1.05, ""),
        (demo / "power_failure_026.wav", 11050, 0.78, "atrim=0:1.6,afade=t=out:st=1.2:d=0.4"),
        (v6v / "ahhao_dying_v6.wav", 11050, 1.40, "atrim=0:4.45"),
        (v6 / "peephole_grudge_croak_v6.wav", 15500, 1.15, "atrim=0:1.55,afade=t=out:st=1.35:d=0.20"),
        (demo / "use_keypad_dead.wav", 17000, 0.95, "atrim=0:1.00"),
        (demo / "bgm_crypt_drone.wav", 18000, 0.42, "atrim=0:7.20,afade=t=in:st=0:d=0.25,afade=t=out:st=6.7:d=0.5"),
        (demo / "heartbeat_tension.wav", 18000, 0.50, "atrim=0:7.00,afade=t=in:st=0:d=0.2,afade=t=out:st=6.6:d=0.4"),
        (v6 / "cantonese_opera_butterfly_v6.wav", 25000, 0.50, "atrim=0:9.40,afade=t=in:st=0:d=0.25,afade=t=out:st=8.9:d=0.5"),
        (v6 / "jumpscare_butcher_v6.wav", 27100, 0.90, "atrim=0:2.20,afade=t=out:st=1.9:d=0.3"),
        (v6 / "chase_butcher_v6.wav", 29000, 0.42, "atrim=0:2.60,afade=t=in:st=0:d=0.2,afade=t=out:st=2.2:d=0.4"),
        (demo / "valve_turn_heavy.wav", 31750, 1.00, "atrim=0:2.40"),
        (v6v / "bus_anomaly_pa_v6.wav", 34500, 1.40, "atrim=0:4.77"),
        (demo / "window_slap.wav", 37500, 1.05, ""),
        (demo / "bus_bell_chime.wav", 39200, 1.25, ""),
        (demo / "step_metal_0.wav", 41050, 1.15, ""),
        (demo / "step_metal_0.wav", 41480, 1.15, ""),
        (demo / "step_metal_1.wav", 42120, 1.25, ""),
        (demo / "electric_arc_blast.wav", 42900, 1.00, "atrim=0:1.10,afade=t=out:st=0.88:d=0.22"),
        (v6v / "jiamin_ch6_where_ahhao_v6.wav", 44000, 1.45, "atrim=0:3.77"),
        (demo / "bgm_after_the_tide.wav", 46200, 0.65, "atrim=0:3.80,afade=t=in:st=0:d=0.85,afade=t=out:st=3.45:d=0.35"),
    ]

    a_inputs = []
    a_chains = []
    a_labels = []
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

    mixed_wav = WORK_DIR / "trailer_audio_50s.wav"
    run_ff(
        [
            *a_inputs,
            "-filter_complex", mix_filter,
            "-map", "[aout]",
            "-t", "50.000",
            "-ar", "48000",
            "-ac", "2",
            str(mixed_wav),
        ],
        "mix 25-track studio audio & EBU R128 loudnorm",
    )

    # 5. Final mux -> PowerPoint-universal H.264 + AAC MP4 with faststart
    final_mp4 = OUT_DIR / "《澳诡实录》50秒终期答辩预告片_电影终版.mp4"
    run_ff(
        [
            "-i", str(video_titled),
            "-i", str(mixed_wav),
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-ar", "48000",
            "-ac", "2",
            "-movflags", "+faststart",
            "-shortest",
            str(final_mp4),
        ],
        f"mux FINAL MP4 -> {final_mp4.name}",
    )

    # 6. Export 3 optimized PPT loop GIFs directly from the clean raw gameplay clips (no subtitle bars!)
    make_loop_gif(s11_mp4, OUT_DIR / "P4_GIF1_33路末班车_枉死坡拉红铃.gif", start_s=0.8, dur_s=5.5, fps=12)
    make_loop_gif(s08_mp4, OUT_DIR / "P5_GIF2_第三章_十六两杆秤弹锁屠夫.gif", start_s=0.0, dur_s=4.0, fps=12)
    make_loop_gif(s10_mp4, OUT_DIR / "P5_GIF3_第五章_防洪调压台归零退水.gif", start_s=0.0, dur_s=3.0, fps=12)

    print("\n=== ALL DELIVERABLES BUILT ===")
    for p in sorted(OUT_DIR.glob("*")):
        if p.is_file():
            print(f"  {p.name:48s} {p.stat().st_size / (1024*1024):6.2f} MB")


if __name__ == "__main__":
    main()
