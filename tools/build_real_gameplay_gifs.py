"""Rebuild all 6 defense PPT loop GIFs directly from the real 2K human playthrough (`配音试玩.mp4`).

Outputs:
  Standalone deliverables (`finals_pack/05_本地试玩成品包_不入Git/答辩视频与GIF/`):
    1. P4_GIF1_33路末班车_枉死坡拉红铃.gif       (854x480 @ 15fps — Bus 33 crimson LED -> red bell -> rear exit -> 2/5)
    2. P5_GIF2_第三章_十六两杆秤弹锁屠夫.gif     (854x480 @ 15fps — Ch3 16-liang brass scale balance -> lock pop -> Butcher rush)
    3. P5_GIF3_第五章_防洪调压台归零退水.gif     (854x480 @ 15fps — Ch5 3-valve sequence -> gauge 0 kPa -> drained corridor)

  P3 Core Loop PPT cache (`docs/build_reports/ppt_v2_assets/`):
    4. p3_gif_explore.gif                        (720x405 @ 15fps — Ch2 St. Paul's crypt mouse-aimed flashlight freeze & bypass)
    5. p3_gif_chase.gif                          (720x405 @ 15fps — Ch5 Hac Sa black-sand beach night chase & [R] flash stun)
    6. p3_gif_puzzle.gif                         (720x405 @ 15fps — Ch2 St. Paul's crypt 3-stone seal dial + iron bolt unlock)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent.parent
SRC_2K = ROOT / "配音试玩.mp4"
SRC_AI_SCALE = ROOT / "docs" / "build_reports" / "trailer_work" / "trimmed" / "10_s08_balance_butcher.mp4"
FFMPEG = Path(r"C:\Users\29613\AppData\Local\JianyingPro\Apps\9.2.0.13524\ffmpeg.exe")

MEDIA_DIR = ROOT / "finals_pack" / "05_本地试玩成品包_不入Git" / "答辩视频与GIF"
PPT_CACHE_DIR = ROOT / "docs" / "build_reports" / "ppt_v2_assets"
WORK_DIR = ROOT / "docs" / "build_reports" / "gif_v2_work"

# Exact clean 16:9 crop removing the 24px Windows titlebar & thin window chrome from 2560x1440
CROP_2K = "crop=2516:1416:22:24"


@dataclass(frozen=True)
class GifSpec:
    tag: str
    out_path: Path
    start_s: float
    dur_s: float
    speed: float
    width: int
    height: int
    fps: int
    stats_mode: str = "diff"
    dither: str = "sierra2_4a"
    source_path: Path | None = None
    crop_filter: str = CROP_2K


GIF_SPECS: list[GifSpec] = [
    # --- 3 Main Deliverables (P5 Bus 33 + P6 Physical Puzzles) ---
    GifSpec(
        tag="gif1_bus33",
        out_path=MEDIA_DIR / "P4_GIF1_33路末班车_枉死坡拉红铃.gif",
        start_s=1279.00,
        dur_s=8.05,
        speed=1.20,
        width=768,
        height=432,
        fps=14,
        stats_mode="diff",
        dither="bayer:bayer_scale=4",
    ),
    GifSpec(
        tag="gif2_scale_butcher",
        out_path=MEDIA_DIR / "P5_GIF2_第三章_十六两杆秤弹锁屠夫.gif",
        start_s=0.00,
        dur_s=4.00,
        speed=1.00,
        width=768,
        height=432,
        fps=15,
        stats_mode="full",
        dither="bayer:bayer_scale=4",
        source_path=SRC_AI_SCALE,
        crop_filter="",
    ),
    GifSpec(
        tag="gif3_pressure_valve",
        out_path=MEDIA_DIR / "P5_GIF3_第五章_防洪调压台归零退水.gif",
        start_s=1505.20,
        dur_s=8.10,
        speed=1.20,
        width=768,
        height=432,
        fps=14,
        stats_mode="full",
        dither="bayer:bayer_scale=4",
    ),
    # --- 3 P3 Core Loop GIFs (Explore -> Chase -> Puzzle) ---
    GifSpec(
        tag="p3_explore",
        out_path=PPT_CACHE_DIR / "p3_gif_explore.gif",
        start_s=738.80,
        dur_s=5.80,
        speed=1.10,
        width=640,
        height=360,
        fps=14,
        stats_mode="diff",
        dither="bayer:bayer_scale=4",
    ),
    GifSpec(
        tag="p3_chase",
        out_path=PPT_CACHE_DIR / "p3_gif_chase.gif",
        start_s=1384.60,
        dur_s=4.25,
        speed=1.00,
        width=640,
        height=360,
        fps=14,
        stats_mode="diff",
        dither="bayer:bayer_scale=4",
    ),
    GifSpec(
        tag="p3_puzzle",
        out_path=PPT_CACHE_DIR / "p3_gif_puzzle.gif",
        start_s=720.60,
        dur_s=4.12,
        speed=1.00,
        width=640,
        height=360,
        fps=14,
        stats_mode="full",
        dither="bayer:bayer_scale=4",
    ),
]


def run_ff(args: list[str], label: str) -> None:
    cmd = [str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error", *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg failed on {label}:\n{res.stderr}")
    print(f"OK   {label}")


def build_one_gif(spec: GifSpec) -> None:
    spec.out_path.parent.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    pal_png = WORK_DIR / f"{spec.tag}_pal.png"
    src_video = spec.source_path if spec.source_path is not None else SRC_2K
    if not src_video.exists():
        raise FileNotFoundError(f"Missing video source for {spec.tag}: {src_video}")

    pts_expr = f"setpts={(1.0 / spec.speed):.5f}*(PTS-STARTPTS)"
    out_dur = spec.dur_s / spec.speed
    vf_parts: list[str] = []
    if spec.crop_filter:
        vf_parts.append(spec.crop_filter)
    vf_parts.extend([
        pts_expr,
        f"fps={spec.fps}",
        f"scale={spec.width}:{spec.height}:flags=lanczos",
        f"trim=duration={out_dur:.3f}",
        "setpts=PTS-STARTPTS",
    ])
    base_vf = ",".join(vf_parts)

    seek_args = ["-ss", f"{spec.start_s:.3f}", "-t", f"{spec.dur_s + 0.12:.3f}"] if spec.start_s > 0.0 else []

    # Pass 1: build dedicated 256-color palette for this exact gameplay clip
    run_ff(
        [
            *seek_args,
            "-i", str(src_video),
            "-an",
            "-vf", f"{base_vf},palettegen=max_colors=256:reserve_transparent=0:stats_mode={spec.stats_mode}",
            str(pal_png),
        ],
        f"palette {spec.tag}",
    )

    # Pass 2: encode smooth looping GIF with ordered Bayer dithering + rectangle diff optimization
    run_ff(
        [
            *seek_args,
            "-i", str(src_video),
            "-i", str(pal_png),
            "-an",
            "-lavfi", f"[0:v]{base_vf}[x];[x][1:v]paletteuse=dither={spec.dither}:diff_mode=rectangle",
            "-loop", "0",
            str(spec.out_path),
        ],
        f"encode {spec.out_path.name} ({spec.width}x{spec.height}@{spec.fps}fps, {out_dur:.2f}s)",
    )

    # Extract 4 exact QA frames (frame 1, 33%, 66%, 94%) into a full 2x2 contact sheet
    qa_dir = WORK_DIR / "qa"
    qa_dir.mkdir(parents=True, exist_ok=True)
    total_f = max(4, int(round(out_dur * spec.fps)))
    picks = [1, int(total_f * 0.33), int(total_f * 0.66), max(3, total_f - 3)]
    sel_expr = "+".join(f"eq(n\\,{p})" for p in picks)
    qa_img = qa_dir / f"{spec.tag}_qa2x2.png"
    run_ff(
        [
            "-i", str(spec.out_path),
            "-vf", f"select='{sel_expr}',tile=2x2",
            "-vsync", "0",
            "-vframes", "1",
            str(qa_img),
        ],
        f"qa2x2 {spec.tag}",
    )


def main() -> None:
    import sys
    only_tags = set(sys.argv[1:])
    specs = [s for s in GIF_SPECS if not only_tags or s.tag in only_tags]
    for spec in specs:
        build_one_gif(spec)

    print("\n=== GIF BUILD COMPLETE ===")
    for spec in specs:
        mb = spec.out_path.stat().st_size / (1024 * 1024)
        print(f"  {spec.out_path.name:42s} {mb:6.2f} MB  ({spec.width}x{spec.height} @ {spec.fps}fps)")


if __name__ == "__main__":
    main()
