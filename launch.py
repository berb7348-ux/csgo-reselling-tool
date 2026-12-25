"""Run the local dashboard and keep startup errors visible in the console."""

import asyncio
from contextlib import closing
from http.client import HTTPConnection, HTTPException
import json
import os
from pathlib import Path
import socket
import webbrowser

import uvicorn

HOST = "127.0.0.1"
PORT_FILE = Path(".skinlab-port")


def ready(port):
    # A direct loopback connection avoids system web proxies.
    try:
        with closing(HTTPConnection(HOST, port, timeout=5)) as client:
            client.request("GET", "/")
            page = client.getresponse()
            if page.status != 200 or b"SKINLAB" not in page.read():
                return False
            client.request("GET", "/api/data")
            response = client.getresponse()
            if response.status != 200:
                return False
            return bool(json.load(response)["rows"][0]["bars"])
    except (HTTPException, OSError, ValueError, KeyError, IndexError, TypeError):
        return False


def open_dashboard(port):
    url = f"http://{HOST}:{port}/"
    print(f"SKINLAB is ready. Open {url} in your browser.", flush=True)
    if not os.environ.get("SKINLAB_NO_BROWSER"):
        try:
            webbrowser.open(url)
        except (webbrowser.Error, OSError):
            print("Could not open the browser automatically. Use the address above.")


async def launch():
    if not Path("dist/index.html").is_file():
        raise SystemExit(
            "Missing dashboard files. Extract the entire ZIP or run setup.bat."
        )
    if PORT_FILE.exists():
        try:
            previous = int(PORT_FILE.read_text(encoding="ascii"))
        except ValueError:
            previous = 0
        if 0 < previous <= 65535 and await asyncio.to_thread(ready, previous):
            open_dashboard(previous)
            return

    with socket.socket() as listener:
        try:
            listener.bind((HOST, 8765))
        except OSError:
            print("Port 8765 unavailable. Selecting another local port.")
            listener.bind((HOST, 0))
        port = listener.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config("main:app", host=HOST, port=port))
        running = asyncio.create_task(server.serve(sockets=[listener]))
        try:
            while not server.started:
                if running.done():
                    await running
                    raise SystemExit("SKINLAB failed to start. Check the error above.")
                await asyncio.sleep(0.1)
            if not await asyncio.to_thread(ready, port):
                raise SystemExit(
                    f"Dashboard readiness check failed at http://{HOST}:{port}/"
                )
            PORT_FILE.write_text(str(port), encoding="ascii")
            print("Keep this window open. Use stop.bat or Ctrl+C to stop.")
            await asyncio.to_thread(open_dashboard, port)
            while not running.done() and PORT_FILE.exists():
                await asyncio.sleep(0.5)
        finally:
            server.should_exit = True
            await running
            if PORT_FILE.exists() and PORT_FILE.read_text(encoding="ascii") == str(
                port
            ):
                PORT_FILE.unlink(missing_ok=True)


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    try:
        asyncio.run(launch())
    except KeyboardInterrupt:
        pass
