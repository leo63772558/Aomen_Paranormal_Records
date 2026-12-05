"""Download 100% REAL human-composed Scott Buckley (CC-BY 4.0) / Kevin MacLeod (CC-BY 4.0) BGM
and Mixkit Free License Hollywood trailer SFX into docs/build_reports/trailer_v6_work/real_audio/."""

from __future__ import annotations

from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "docs" / "build_reports" / "trailer_v6_work" / "real_audio"
SFX_DIR = OUT_DIR / "mixkit_sfx"

HDR = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36",
    "Accept": "*/*",
}


def fetch_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers=HDR)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read()


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SFX_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Scott Buckley official CC-BY 4.0 library pages -> discover direct MP3 download links
    sb_pages = {
        "sb_with_these_hands": "https://www.scottbuckley.com.au/library/with-these-hands/",
        "sb_moonlight": "https://www.scottbuckley.com.au/library/moonlight/",
        "sb_simulacra": "https://www.scottbuckley.com.au/library/simulacra/",
        "sb_the_fury": "https://www.scottbuckley.com.au/library/the-fury/",
        "sb_omega": "https://www.scottbuckley.com.au/library/omega/",
        "sb_legionnaire": "https://www.scottbuckley.com.au/library/legionnaire/",
    }
    print("=== SCOTT BUCKLEY (CC-BY 4.0) ===")
    for name, page in sb_pages.items():
        dest = OUT_DIR / f"{name}.mp3"
        if dest.exists() and dest.stat().st_size > 100_000:
            print(f"SKIP {dest.name} ({dest.stat().st_size / 1024:.0f} KB)")
            continue
        try:
            html = fetch_bytes(page).decode("utf-8", "ignore")
            mp3s = re.findall(r"https?://[^\s\"'<>]+\.mp3(?:\?[^\s\"'<>]*)?", html)
            # Also inspect audio/download hrefs if obfuscated
            if not mp3s:
                mp3s = re.findall(r'href="(https?://[^"]*(?:download|mp3|dropbox|wp-content/uploads)[^"]*)"', html)
            uniq = list(dict.fromkeys(mp3s))
            print(f"  {name}: candidates={uniq[:3]}")
            for cand in uniq:
                if ".mp3" in cand.lower():
                    data = fetch_bytes(cand)
                    if len(data) > 50_000:
                        dest.write_bytes(data)
                        print(f"OK   {dest.name} ({len(data) / 1024:.0f} KB) <- {cand}")
                        break
        except Exception as exc:
            print(f"FAIL {name}: {exc}")

    # 2. Mixkit Free License real studio cinema trailer SFX
    mixkit_items = {
        "riser_trailer_2350": 2350,
        "riser_trailer_1144": 1144,
        "riser_drama_645": 645,
        "impact_big_1486": 1486,
        "impact_epic_2182": 2182,
        "whoosh_impact_488": 488,
        "whoosh_heartbeat_788": 788,
        "horror_drum_hit_2566": 2566,
        "horror_drum_hit_490": 490,
        "heartbeat_deep_495": 495,
        "heartbeat_swoosh_492": 492,
        "horror_sweep_565": 565,
        "terror_transition_2630": 2630,
        "terror_radio_1157": 1157,
        "reverse_impact_2902": 2902,
    }
    print("\n=== MIXKIT CINEMA TRAILER SFX ===")
    for name, sid in mixkit_items.items():
        dest = SFX_DIR / f"{name}.mp3"
        if dest.exists() and dest.stat().st_size > 5_000:
            print(f"SKIP {dest.name} ({dest.stat().st_size / 1024:.0f} KB)")
            continue
        url = f"https://assets.mixkit.co/active_storage/sfx/{sid}/{sid}-preview.mp3"
        try:
            data = fetch_bytes(url)
            dest.write_bytes(data)
            print(f"OK   {dest.name:28s} ({len(data) / 1024:.0f} KB)")
        except Exception as exc:
            print(f"FAIL {name}: {exc}")


if __name__ == "__main__":
    main()
