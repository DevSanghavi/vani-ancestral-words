"""VANI — Voices of the Ancestors. Entry point: python console_script.py."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app, config  # noqa: E402

if __name__ == "__main__":
    import uvicorn

    print("=" * 54)
    print("  VANI  ·  Voices of the Ancestors")
    print(f"  Web  → http://127.0.0.1:{config.PORT}")
    print(f"  Data → {config.DATA_DIR}")
    print("  Stop with Ctrl + C")
    print("=" * 54, flush=True)
    uvicorn.run(app, host=config.HOST, port=config.PORT)