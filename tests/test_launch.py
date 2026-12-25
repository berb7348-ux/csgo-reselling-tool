import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

import launch


def test_launcher_uses_free_port_and_shuts_down(tmp_path):
    root = Path(launch.__file__).parent
    folder = tmp_path / "SKINLAB test installation"
    folder.mkdir()
    for name in [
        "launch.py",
        "main.py",
        "adapter.py",
        "analytics.py",
        "research.py",
        "storage.py",
        "demo.py",
        "schema.json",
    ]:
        shutil.copy(root / name, folder)
    shutil.copytree(root / "skinlab", folder / "skinlab")
    (folder / "dist").mkdir()
    (folder / "dist/index.html").write_text("<title>SKINLAB</title>")
    marker = folder / launch.PORT_FILE
    with socket.socket() as occupied:
        try:
            occupied.bind((launch.HOST, 8765))
            occupied.listen()
        except OSError:
            pass  # Another process already occupies the default port.
        proc = subprocess.Popen(
            [sys.executable, str(folder / "launch.py")],
            env=dict(
                os.environ, SKINLAB_NO_BROWSER="1", DATABASE_URL="sqlite:///test.db"
            ),
        )
        try:
            for _ in range(300):
                if marker.exists() and marker.stat().st_size or proc.poll() is not None:
                    break
                time.sleep(0.1)
            assert proc.poll() is None and marker.exists()
            port = int(marker.read_text())
            assert port != 8765 and launch.ready(port)
            marker.unlink()
            assert proc.wait(timeout=15) == 0
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=10)
