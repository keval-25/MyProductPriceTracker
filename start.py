import os
import sys
import subprocess
import webbrowser
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
BACKEND_DIR = BASE_DIR / "backend"

# Add backend directory to sys.path
sys.path.insert(0, str(BACKEND_DIR))

if __name__ == "__main__":
    print("=" * 65)
    print(" Personal Product Price Tracker Launcher")
    print("=" * 65)
    print(" - Backend API:   http://localhost:8000")
    print(" - API Docs:      http://localhost:8000/docs")
    print(" - Web Dashboard: http://localhost:8000 (or http://localhost:5173 for Vite dev)")
    print("=" * 65)

    import uvicorn
    from app.config import settings

    # Open browser automatically after a short delay
    def open_browser():
        time.sleep(1.5)
        webbrowser.open(f"http://localhost:{settings.PORT}")

    import threading
    threading.Thread(target=open_browser, daemon=True).start()

    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=False)
