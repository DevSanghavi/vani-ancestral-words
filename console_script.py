"""VANI — Voices of the Ancestors
Entry point:  python console_script.py   or   python -m app.main
"""
import sys
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app, config  # noqa: E402

if __name__ == "__main__":
    import uvicorn
    import threading
    import time

    print("=" * 54)
    print("  VANI  ·  Voices of the Ancestors")
    print(f"  Web  → http://127.0.0.1:{config.PORT}")
    print(f"  Data → {config.DATA_DIR}")
    print("  Stop with Ctrl + C")
    print("=" * 54, flush=True)

    # Auto-open browser (critical for windowed .exe where no console URL is visible)
    def _open_browser():
        time.sleep(1.5)  # wait for server to start
        webbrowser.open(f"http://127.0.0.1:{config.PORT}")

    threading.Thread(target=_open_browser, daemon=True).start()

    # CRITICAL FIX: When PyInstaller bundles this as a windowed .exe on
    # Windows, sys.stderr becomes None. uvicorn's default logging config
    # calls sys.stderr.isatty() which crashes. Passing log_config=None
    # skips that entirely — the app still logs but uses simple print output.
    uvicorn.run(
        app,
        host=config.HOST,
        port=config.PORT,
        log_config=None,
    )