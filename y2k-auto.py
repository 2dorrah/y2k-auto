#!/usr/bin/env python3
"""
HOST AUTO LAUNCHER
Place this file beside host_v20_singularity.py, then run:
    python host_auto.py

Starts the HOST dashboard, waits for it to become available, sends the
local ACTIVATE command, and keeps the dashboard process in the foreground.
Press CTRL+C to stop HOST and exit.
"""
import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError

HERE = Path(__file__).resolve().parent
HOST_SCRIPT = HERE / "host_v20_singularity.py"
HOST_URL = "http://127.0.0.1:8443"
MAX_WAIT = 20

def main():
    if not HOST_SCRIPT.is_file():
        print("ERROR: host_v20_singularity.py must be in the same folder as host_auto.py")
        return 2

    print("[HOST AUTO] Starting local dashboard…")
    process = subprocess.Popen([sys.executable, str(HOST_SCRIPT)])

    try:
        ready = False
        for _ in range(MAX_WAIT):
            if process.poll() is not None:
                print("[HOST AUTO] HOST exited before the dashboard became ready.")
                return process.returncode or 1
            try:
                with urlopen(HOST_URL + "/api/status", timeout=1) as response:
                    if response.status == 200:
                        ready = True
                        break
            except (URLError, TimeoutError, OSError):
                time.sleep(1)

        if not ready:
            print("[HOST AUTO] Dashboard did not become ready. Stopping launcher.")
            process.terminate()
            process.wait(timeout=5)
            return 1

        payload = json.dumps({"action": "activate"}).encode("utf-8")
        request = Request(
            HOST_URL + "/api/control",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=5) as response:
            result = json.loads(response.read().decode("utf-8"))

        if not result.get("ok"):
            raise RuntimeError("HOST did not confirm activation")

        print("[HOST AUTO] HOST activated.")
        print("[HOST AUTO] Dashboard: " + HOST_URL)
        print("[HOST AUTO] Press CTRL+C to stop.")

        while process.poll() is None:
            time.sleep(1)
        return process.returncode or 0

    except KeyboardInterrupt:
        print("\n[HOST AUTO] Stopping HOST…")
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        return 0
    except Exception as exc:
        print(f"[HOST AUTO] Error: {exc}")
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=5)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
