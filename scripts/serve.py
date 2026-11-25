"""Run Nuxt and its loopback-only API in one Render web service."""
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import threading


def main():
    root = Path(__file__).resolve().parent.parent
    backend_port = os.environ.get("BACKEND_PORT", "8000")
    env = {
        **os.environ,
        "NITRO_HOST": "0.0.0.0",
        "NITRO_PORT": os.environ.get("PORT", "10000"),
        "NUXT_API_BASE": f"http://127.0.0.1:{backend_port}",
        "PYTHONIOENCODING": "utf-8",
    }
    node = shutil.which("node")
    if not node:
        raise RuntimeError("Node.js is required to serve the frontend")
    stopping = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stopping.set())
    children = []
    exit_code = 0
    try:
        children.append(subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "backend.app.main:app",
             "--host", "127.0.0.1", "--port", backend_port],
            cwd=root, env=env,
        ))
        children.append(subprocess.Popen(
            [node, ".output/server/index.mjs"], cwd=root, env=env,
        ))
        while not stopping.wait(0.25):
            if any(child.poll() is not None for child in children):
                # A partially running service is unhealthy; let Render restart it.
                exit_code = 1
                break
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
