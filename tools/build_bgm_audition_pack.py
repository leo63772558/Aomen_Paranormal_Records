"""Discover exact Mixkit music URLs, download 16 diverse REAL human-composed BGM candidates
(Kevin MacLeod CC-BY 4.0 + Mixkit Free Music + Scott Buckley CC-BY 4.0), and check Wikimedia Commons
for real CC/PD Cantonese Opera video clips."""

from __future__ import annotations

import json
from pathlib import Path
import re
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
PACK_DIR = ROOT / "finals_pack" / "05_本地试玩成品包_不入Git" / "答辩视频与GIF" / "BGM候选试听包"
OPERA_DIR = ROOT / "docs" / "build_reports" / "trailer_v6_work" / "opera_pip"

HDR = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36",
    "Accept": "*/*",
}
WIKI_HDR = {
    "User-Agent": "AomenParanormalRecordsStudentProject/1.0 (https://github.com/leo63772558/Aomen_Paranormal_Records)",
    "Accept": "application/json",
}


def fetch(url: str, headers: dict[str, str] | None = None) -> bytes:
    req = urllib.request.Request(url, headers=headers or HDR)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read()


def discover_mixkit_tracks() -> dict[str, str]:
    """Accurately pair each Mixkit card title with its own preview MP3 URL."""
    found: dict[str, str] = {}
    for slug in ["mood/scary", "mood/dramatic", "mood/sad", "mood/dreamy", "tag/horror", "tag/piano", "mood/happy"]:
        try:
            html = fetch(f"https://mixkit.co/free-stock-music/{slug}/").decode("utf-8", "ignore")
            # Each card div has data-audio-player-preview-url-value="..." and an h2 item-grid-card__title inside the same item block
            items = re.split(r'<div[^>]+class="item-grid__item"', html)[1:]
            for blk in items:
                tm = re.search(r'item-grid-card__title[^>]*>\s*([^<]+?)\s*<', blk)
                um = re.search(r'(https://assets\.mixkit\.co/music/\d+/\d+\.mp3)', blk)
                if tm and um:
                    title = tm.group(1).strip()
                    if title not in found:
                        found[title] = um.group(1)
        except Exception as exc:
            print(f"WARN mixkit {slug}: {exc}")
    return found


def main() -> None:
    PACK_DIR.mkdir(parents=True, exist_ok=True)
    OPERA_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Discover exact Mixkit music catalog
    mk = discover_mixkit_tracks()
    print(f"=== Discovered {len(mk)} exact Mixkit music tracks ===")
    for k in sorted(mk.keys()):
        if any(w in k.lower() for w in ("horror", "shadow", "fright", "descent", "piano", "night", "sleepy", "mist", "echo", "dream", "reflection", "sad", "rain", "acoustic", "cat", "sun", "sky")):
            print(f"  {k:30s} -> {mk[k]}")

    # 2. Download curated 16-track REAL human-composed BGM audition pack across A (Opening), B (Horror/Chase Core), C (Ending)!
    # Format: (filename, source_url_or_mixkit_title, is_mixkit)
    candidates: list[tuple[str, str, bool]] = [
        # --- Group A: Opening Warm Macau Weekend Trip (00-12s) ---
        ("A1_傍晚温柔原声钢琴_KevinMacLeod_EveningFall.mp3",
         "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Evening%20Fall%20-%20Piano.mp3", False),
        ("A2_柔和旅行钢琴_KevinMacLeod_TouchingMoments4.mp3",
         "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Touching%20Moments%20Four%20-%20Melody.mp3", False),
        ("A3_轻快港澳假日爵士_KevinMacLeod_BossaAntigua.mp3",
         "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Bossa%20Antigua.mp3", False),
        ("A4_慵懒午后治愈旋律_Mixkit_SleepyCat.mp3", "Sleepy Cat", True),
        ("A5_纯净生活感钢琴_Mixkit_PianoReflections.mp3", "Piano Reflections", True),
        ("A6_港风微醺怀旧爵士_Mixkit_SadJazz.mp3", "Sad Jazz", True),

        # --- Group B: Core Horror / Suspense / Chase (12-51s, ONE cohesive dark track!) ---
        ("B1_阴森诡异恐怖钢琴_Mixkit_PianoHorror.mp3", "Piano Horror", True),
        ("B2_鬼屋惊悚强节奏弦乐_Mixkit_FrightNight.mp3", "Fright Night", True),
        ("B3_暗黑步步逼近悬疑_Mixkit_SilentDescent.mp3", "Silent Descent", True),
        ("B4_诡异八音盒与大提琴_KevinMacLeod_DarkestChild.mp3",
         "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Darkest%20Child.mp3", False),
        ("B5_老鬼片走音恐怖钢琴_KevinMacLeod_ClassicHorror1.mp3",
         "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Classic%20Horror%201.mp3", False),
        ("B6_压迫步进惊悚追逐_KevinMacLeod_TheDescent.mp3",
         "https://incompetech.com/music/royalty-free/mp3-royaltyfree/The%20Descent.mp3", False),
        ("B7_暗潮涌动纯悬疑弦乐_KevinMacLeod_UnseenHorrors.mp3",
         "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Unseen%20Horrors.mp3", False),
        ("B8_深邃暗黑阴霾压迫_Mixkit_DarkShadows.mp3", "Dark Shadows", True),

        # --- Group C: Ending Heartbreak「阿豪呢？」-> Dawn Finale (51-59.5s) ---
        ("C1_极简痛心独奏钢琴_KevinMacLeod_Heartbreaking.mp3",
         "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Heartbreaking.mp3", False),
        ("C2_港片遗憾告别弦乐_KevinMacLeod_Bittersweet.mp3",
         "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Bittersweet.mp3", False),
        ("C3_静谧夜空余韵钢琴_Mixkit_StaringAtTheNightSky.mp3", "Staring at the Night Sky", True),
        ("C4_沉重哀悼黎明微光_KevinMacLeod_AwaitingReturn.mp3",
         "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Awaiting%20Return.mp3", False),
    ]

    print("\n=== DOWNLOADING 16-TRACK REAL BGM AUDITION PACK ===")
    for fname, src, is_mk in candidates:
        dest = PACK_DIR / fname
        if dest.exists() and dest.stat().st_size > 50_000:
            print(f"SKIP {fname}")
            continue
        url = mk.get(src) if is_mk else src
        if not url:
            print(f"MISS {fname} (Mixkit title '{src}' not found)")
            continue
        try:
            data = fetch(url)
            dest.write_bytes(data)
            print(f"OK   {fname:52s} ({len(data) / 1024:.0f} KB)")
        except Exception as exc:
            print(f"FAIL {fname}: {exc}")

    # 3. Extract 9s mid-track audition WAVs so we listen to EVERY candidate ourselves!
    import subprocess
    ff = Path(r"C:\Users\29613\AppData\Local\JianyingPro\Apps\9.2.0.13524\ffmpeg.exe")
    prev_dir = ROOT / "docs" / "build_reports" / "trailer_v6_work" / "bgm_previews"
    prev_dir.mkdir(parents=True, exist_ok=True)
    for mp3 in sorted(PACK_DIR.glob("*.mp3")):
        wav = prev_dir / (mp3.stem + ".wav")
        if not wav.exists():
            subprocess.run(
                [str(ff), "-y", "-hide_banner", "-loglevel", "error", "-ss", "10", "-t", "9", "-i", str(mp3), "-ar", "22050", "-ac", "1", str(wav)],
                check=True,
            )
    print(f"\nPREVIEWS_READY: {len(list(prev_dir.glob('*.wav')))} wavs")

    # 4. Inspect direct URL & CC license of Wikimedia Commons real Cantonese Opera videos
    print("\n=== WIKIMEDIA COMMONS CANTONESE OPERA VIDEO METADATA ===")
    for title in [
        "File:鳳閣恩仇未了情 (王超群阮兆輝).webm",
        "File:Chinese opera, cantonese 春花笑六郎.webm",
    ]:
        u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
            "action": "query",
            "titles": title,
            "prop": "imageinfo",
            "iiprop": "url|size|extmetadata",
            "format": "json",
        })
        try:
            d = json.loads(fetch(u, WIKI_HDR).decode("utf-8"))
            for pg in d.get("query", {}).get("pages", {}).values():
                ii = pg.get("imageinfo", [{}])[0]
                em = ii.get("extmetadata", {})
                lic = em.get("LicenseShortName", {}).get("value", "?")
                print(f"  {title}\n    lic={lic} | size={ii.get('size')} | url={ii.get('url')}")
        except Exception as exc:
            print(f"  FAIL {title}: {exc}")


if __name__ == "__main__":
    main()
