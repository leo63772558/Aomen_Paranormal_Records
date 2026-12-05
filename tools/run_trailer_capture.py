"""Capture individual trailer shots cleanly via Godot 4.7.2 --write-movie on a hidden desktop."""

from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import re
import subprocess
import time

ROOT = Path(__file__).resolve().parent.parent
WORK_DIR = ROOT / "docs" / "build_reports" / "trailer_work"
GODOT = ROOT / "tools" / "engine" / "Godot_v4.7.2-stable_win64_console.exe"

ALL_SHOTS = [
    "s01_bus_coin",
    "s02_s03_street",
    "s04_ahhao",
    "s05a_peephole",
    "s05b_payphone",
    "s06b1_bunker_gate",
    "s06b2_99steps",
    "s07_crypt_priest",
    "s08_balance_butcher",
    "s09_beach_chase",
    "s10_pressure_valve",
    "s11_bus33_anomaly",
    "s12a_pipe_knock",
    "s12b_electric_arc",
    "s13_sunrise_walk",
]


def run_shot(shot_id: str, timeout: int = 90) -> dict:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    avi_path = WORK_DIR / f"{shot_id}.avi"
    if avi_path.exists():
        avi_path.unlink()
    log_path = WORK_DIR / f"{shot_id}.log"

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.CreateDesktopW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p,
        wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
    ]
    user32.CreateDesktopW.restype = wintypes.HANDLE
    user32.CloseDesktop.argtypes = [wintypes.HANDLE]
    user32.CloseDesktop.restype = wintypes.BOOL
    hide_cb_t = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [hide_cb_t, wintypes.LPARAM]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]

    desktop_name = f"AomenTrailer_{os.getpid()}_{shot_id}"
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
        "--write-movie", str(avi_path),
        "--fixed-fps", "60",
        "--resolution", "1280x720",
        "--position", "-32000,-32000",
        "--single-window",
        "res://tools/trailer_capture.tscn",
        "--",
        "--profile=test",
        f"--run-id=trailer_{shot_id}",
        f"--shot={shot_id}",
    ]

    env = os.environ.copy()
    appdata = ROOT / "tools" / "recovery" / "qa_appdata"
    appdata.mkdir(parents=True, exist_ok=True)
    for var in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP"):
        env[var] = str(appdata)

    t0 = time.monotonic()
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
            deadline = time.monotonic() + timeout
            while proc.poll() is None:
                if not desktop:
                    @hide_cb_t
                    def hide_win(hwnd, _lp):
                        owner = wintypes.DWORD()
                        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
                        if owner.value == proc.pid:
                            user32.ShowWindow(hwnd, 0)
                        return True
                    user32.EnumWindows(hide_win, 0)
                if time.monotonic() > deadline:
                    proc.kill()
                    proc.wait()
                    raise RuntimeError(f"Timeout capturing {shot_id}")
                time.sleep(0.05)
            rc = proc.returncode
    finally:
        if desktop:
            user32.CloseDesktop(desktop)

    text = log_path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"TRAILER_MARK shot=(\S+) start=(\d+) end=(\d+)", text)
    elapsed = time.monotonic() - t0
    if rc != 0 or not m or not avi_path.exists() or avi_path.stat().st_size < 10000:
        print(f"FAIL {shot_id} rc={rc} elapsed={elapsed:.1f}s")
        print(text[-1200:])
        raise RuntimeError(f"Capture failed for {shot_id}")

    info = {
        "shot": shot_id,
        "avi": str(avi_path),
        "start_frame": int(m.group(2)),
        "end_frame": int(m.group(3)),
        "duration_s": round((int(m.group(3)) - int(m.group(2))) / 60.0, 3),
        "size_mb": round(avi_path.stat().st_size / (1024 * 1024), 2),
    }
    print(f"OK   {shot_id:20s} frames={info['start_frame']}..{info['end_frame']} ({info['duration_s']:.2f}s) {info['size_mb']:.1f}MB in {elapsed:.1f}s")
    return info


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("shots", nargs="*", help="Shot IDs to capture (default: all)")
    args = parser.parse_args()
    targets = args.shots if args.shots else ALL_SHOTS

    manifest_path = WORK_DIR / "shots_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}

    for sid in targets:
        manifest[sid] = run_shot(sid)
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
