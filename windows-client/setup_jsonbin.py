"""
One-time setup: creates a free JSONBin slot and patches both the PC server
and the Android app with the credentials so everything is fully automatic.

Run this ONCE on your PC before building the apps:
    python setup_jsonbin.py
"""

import urllib.request
import urllib.error
import json
import re
import sys
from pathlib import Path

JSONBIN_REGISTER = "https://api.jsonbin.io/v3/b"

def create_bin(api_key: str) -> str:
    """Create a new private JSONBin and return its ID."""
    payload = json.dumps({"pc_ip": "", "port": 37320, "token": "screenmirror-secret-2024"}).encode()
    req = urllib.request.Request(
        JSONBIN_REGISTER,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "X-Master-Key": api_key,
            "X-Bin-Private": "true",
            "X-Bin-Name": "ScreenMirrorPC",
        }
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        resp = json.loads(r.read())
        return resp["metadata"]["id"]


def patch_file(path: Path, placeholder: str, value: str):
    text = path.read_text(encoding="utf-8")
    if placeholder not in text:
        print(f"  Already patched: {path.name}")
        return
    path.write_text(text.replace(placeholder, value), encoding="utf-8")
    print(f"  Patched: {path.name}")


def main():
    print("=" * 50)
    print("  Screen Mirror - One-Time Setup")
    print("=" * 50)
    print()
    print("This creates a free JSONBin account slot so your phone")
    print("can automatically find your PC's IP without any config.")
    print()
    print("Step 1: Go to https://jsonbin.io and sign up (free).")
    print("Step 2: Go to API Keys and copy your Master Key.")
    print()

    api_key = input("Paste your JSONBin Master Key here: ").strip()
    if not api_key:
        print("No key entered. Exiting.")
        sys.exit(1)

    print()
    print("Creating JSONBin slot...")
    try:
        bin_id = create_bin(api_key)
        print(f"  Created bin: {bin_id}")
    except Exception as e:
        print(f"  Failed: {e}")
        print("  Check your API key and try again.")
        sys.exit(1)

    # Patch PC server
    base = Path(__file__).parent
    pc_file = base / "mirror_connect.py"
    patch_file(pc_file, "PLACEHOLDER_REPLACE_WITH_REAL_KEY", api_key)
    patch_file(pc_file, "PLACEHOLDER_REPLACE_WITH_REAL_BIN_ID", bin_id)

    # Patch Android service
    android_file = base.parent / "android-app" / "app" / "src" / "main" / \
                   "java" / "com" / "screenmirror" / "app" / "MirrorService.kt"
    if android_file.exists():
        patch_file(android_file, "PLACEHOLDER_REPLACE_WITH_REAL_KEY", api_key)
        patch_file(android_file, "PLACEHOLDER_REPLACE_WITH_REAL_BIN_ID", bin_id)
    else:
        print(f"  Android file not found at {android_file} — patch manually.")

    print()
    print("Done! Both apps are now configured.")
    print()
    print("Next steps:")
    print("  1. Rebuild mirror_connect.exe  (run build_exe.bat)")
    print("  2. Rebuild the Android APK in Android Studio")
    print("  3. Forward port 37320 on your router to this PC")
    print("  4. Install the APK on your phone — no setup needed on the phone")
    print()
    input("Press Enter to exit...")


if __name__ == "__main__":
    main()
