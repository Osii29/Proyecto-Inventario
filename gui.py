"""Native desktop launcher: local FastAPI server + GPU-accelerated Edge WebView2 window."""

from __future__ import annotations

import socket
import subprocess
import threading
import time
import webbrowser

import uvicorn

import main
import server as api_server


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for_port(port: int, timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.15):
                return
        except OSError:
            time.sleep(0.03)


def _start_api_server(port: int) -> tuple[uvicorn.Server, threading.Thread]:
    config = uvicorn.Config(
        api_server.app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
        access_log=False,
    )
    uvi_server = uvicorn.Server(config)
    thread = threading.Thread(target=uvi_server.run, daemon=True)
    thread.start()
    _wait_for_port(port)
    return uvi_server, thread


def launch() -> None:
    port = _find_free_port()
    url = f"http://127.0.0.1:{port}"
    uvi_server, _thread = _start_api_server(port)

    saved_theme = (main.ObtenerConfiguracion("theme", "dark") or "dark").lower()
    bg_color = "#f7f4ee" if saved_theme == "light" else "#161513"

    try:
        import webview

        window = webview.create_window(
            title="Almacén — Gestión de inventario",
            url=url,
            width=1280,
            height=800,
            min_size=(1024, 680),
            background_color=bg_color,
        )
        api_server.set_active_window(window)
        webview.start(gui="edgechromium")
    except Exception:
        # Graceful fallback to Edge app-mode window or default browser
        edge_paths = (
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        )
        launched = False
        for edge in edge_paths:
            try:
                proc = subprocess.Popen([edge, f"--app={url}", "--window-size=1280,800"])
                proc.wait()
                launched = True
                break
            except OSError:
                continue
        if not launched:
            webbrowser.open(url)
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                pass
    finally:
        uvi_server.should_exit = True


if __name__ == "__main__":
    launch()
