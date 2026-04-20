"""
Screen Mirror - Windows PC Server

How it works:
  1. On startup, fetches this PC's public IP and publishes it to a shared
     JSONBin slot (free, no account needed by the phone).
  2. Listens on port 37320 for the phone to connect.
  3. When the phone checks in, ADB connects and scrcpy launches automatically.
  4. Re-publishes IP every 10 minutes in case it changes (dynamic IP).

One-time router setup:
  - Port forward port 37320 (TCP) to this PC's local IP.
  - That's it. No config on the phone needed.
"""

import socket
import subprocess
import sys
import json
import time
import threading
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime

# ── Config ────────────────────────────────────────────────────────────────────
LISTEN_PORT   = 37320
ADB_PORT      = 5555
SECRET_TOKEN  = "screenmirror-secret-2024"

# JSONBin.io — free IP registry. Both PC and phone use the same BIN_ID + API_KEY.
# These are baked in at build time so the phone needs zero configuration.
JSONBIN_API_KEY = "$2a$10$PLACEHOLDER_REPLACE_WITH_REAL_KEY"
JSONBIN_BIN_ID  = "PLACEHOLDER_REPLACE_WITH_REAL_BIN_ID"
JSONBIN_URL     = f"https://api.jsonbin.io/v3/b/{JSONBIN_BIN_ID}"

# Re-publish IP every N seconds (handles dynamic IP changes)
IP_PUBLISH_INTERVAL = 600  # 10 minutes
# ──────────────────────────────────────────────────────────────────────────────

def get_base_dir() -> Path:
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent.parent.parent
    return Path(__file__).parent.parent

SCRCPY_PATH = get_base_dir() / "scrcpy" / "scrcpy-win64-v3.3.4"
ADB_EXE     = SCRCPY_PATH / "adb.exe"
SCRCPY_EXE  = SCRCPY_PATH / "scrcpy.exe"

_scrcpy_proc   = None
_last_phone_ip = None


def log(msg: str):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def get_public_ip() -> str | None:
    """Fetch this machine's current public IP."""
    for url in [
        "https://api.ipify.org",
        "https://ifconfig.me/ip",
        "https://icanhazip.com",
    ]:
        try:
            with urllib.request.urlopen(url, timeout=5) as r:
                return r.read().decode().strip()
        except Exception:
            continue
    return None


def publish_ip(public_ip: str) -> bool:
    """Write current public IP to JSONBin so the phone can find us."""
    if "PLACEHOLDER" in JSONBIN_BIN_ID:
        log("WARNING: JSONBin not configured — phone auto-discovery disabled.")
        log("         Run setup_jsonbin.py to configure, or set IP manually on phone.")
        return False
    try:
        payload = json.dumps({
            "pc_ip": public_ip,
            "port": LISTEN_PORT,
            "token": SECRET_TOKEN,
            "updated": datetime.utcnow().isoformat()
        }).encode()
        req = urllib.request.Request(
            JSONBIN_URL,
            data=payload,
            method="PUT",
            headers={
                "Content-Type": "application/json",
                "X-Master-Key": JSONBIN_API_KEY,
            }
        )
        urllib.request.urlopen(req, timeout=10)
        return True
    except Exception as e:
        log(f"Failed to publish IP: {e}")
        return False


def ip_publisher_loop():
    """Background thread: keeps the published IP fresh."""
    while True:
        ip = get_public_ip()
        if ip:
            ok = publish_ip(ip)
            if ok:
                log(f"Published public IP: {ip}")
        else:
            log("Could not determine public IP.")
        time.sleep(IP_PUBLISH_INTERVAL)


def connect_adb(ip: str, port: int) -> bool:
    log(f"Connecting ADB to {ip}:{port}...")
    try:
        r = subprocess.run(
            [str(ADB_EXE), "connect", f"{ip}:{port}"],
            capture_output=True, text=True, timeout=15
        )
        out = r.stdout + r.stderr
        log(f"  ADB: {out.strip()}")
        return "connected" in out.lower() or "already connected" in out.lower()
    except Exception as e:
        log(f"  ADB error: {e}")
        return False


def launch_scrcpy(phone_ip: str):
    global _scrcpy_proc, _last_phone_ip
    if _scrcpy_proc and _scrcpy_proc.poll() is None and _last_phone_ip == phone_ip:
        log("scrcpy already running, skipping relaunch.")
        return
    if _scrcpy_proc and _scrcpy_proc.poll() is None:
        log("Phone reconnected, restarting scrcpy...")
        _scrcpy_proc.terminate()
    log("Launching scrcpy...")
    _scrcpy_proc = subprocess.Popen([
        str(SCRCPY_EXE),
        "--video-bit-rate=8M",
        "--max-fps=60",
        "--window-title=Screen Mirror",
        "--turn-screen-off",
    ])
    _last_phone_ip = phone_ip
    log("scrcpy launched.")


def connect_and_launch(ip: str, port: int):
    connected = connect_adb(ip, port)
    if not connected:
        log("Retrying ADB in 3s...")
        time.sleep(3)
        connected = connect_adb(ip, port)
    if connected:
        launch_scrcpy(ip)
    else:
        log(f"ADB failed for {ip}:{port} — is Wireless Debugging on?")


def handle_phone(conn: socket.socket, addr: tuple):
    phone_addr = addr[0]
    try:
        conn.settimeout(10)
        data = conn.recv(2048).decode().strip()
        info = json.loads(data)
        if info.get("token") != SECRET_TOKEN or info.get("app") != "ScreenMirror":
            log(f"Rejected {phone_addr} — bad token/app.")
            return
        adb_port = info.get("adb_port", ADB_PORT)
        log(f"Phone checked in from {phone_addr}:{adb_port}")
        ack = json.dumps({"status": "ok", "message": "PC is ready"})
        conn.sendall((ack + "\n").encode())
        threading.Thread(
            target=connect_and_launch, args=(phone_addr, adb_port), daemon=True
        ).start()
    except Exception as e:
        log(f"Error handling {phone_addr}: {e}")
    finally:
        conn.close()


def validate_tools():
    if not ADB_EXE.exists():
        print(f"ERROR: adb.exe not found at {ADB_EXE}")
        input("Press Enter to exit...")
        sys.exit(1)
    if not SCRCPY_EXE.exists():
        print(f"ERROR: scrcpy.exe not found at {SCRCPY_EXE}")
        input("Press Enter to exit...")
        sys.exit(1)


def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server.bind(("0.0.0.0", LISTEN_PORT))
    except OSError as e:
        log(f"ERROR: Cannot bind to port {LISTEN_PORT}: {e}")
        input("Press Enter to exit...")
        sys.exit(1)
    server.listen(5)

    local_ip = socket.gethostbyname(socket.gethostname())
    print("=" * 54)
    print("  Screen Mirror - PC Server")
    print("=" * 54)
    print(f"  Local IP   : {local_ip}")
    print(f"  Port       : {LISTEN_PORT}")
    print(f"  Auto-pub   : every {IP_PUBLISH_INTERVAL//60} min")
    print()
    print("  Waiting for phone to connect...")
    print("  (Port 37320 must be forwarded on your router)")
    print("=" * 54)
    print()

    # Publish IP immediately on start, then keep refreshing in background
    threading.Thread(target=ip_publisher_loop, daemon=True).start()

    while True:
        try:
            conn, addr = server.accept()
            log(f"Incoming from {addr[0]}")
            threading.Thread(
                target=handle_phone, args=(conn, addr), daemon=True
            ).start()
        except KeyboardInterrupt:
            log("Shutting down.")
            break
        except Exception as e:
            log(f"Server error: {e}")
    server.close()


if __name__ == "__main__":
    validate_tools()
    start_server()
