"""
run.py — One-command launcher for the AI Codebase Assistant.

Usage:
    python run.py

What it does:
  1. Checks Python version (3.10+)
  2. Validates .env / OPENAI_API_KEY
  3. Installs dependencies (if not already installed)
  4. Starts the FastAPI server
  5. Opens the browser
"""

import sys
import os
import subprocess
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).parent

# -----------------------------------------------------------------------
# 1. Python version check
# -----------------------------------------------------------------------
if sys.version_info < (3, 10):
    print(f"❌  Python 3.10+ required. You have {sys.version}.")
    sys.exit(1)

print(f"✅  Python {sys.version.split()[0]}")

# -----------------------------------------------------------------------
# 2. .env check
# -----------------------------------------------------------------------
env_file = ROOT / ".env"
if not env_file.exists():
    example = ROOT / ".env.example"
    if example.exists():
        import shutil
        shutil.copy(example, env_file)
        print("⚠️   Created .env from .env.example — please set your OPENAI_API_KEY in .env")
    else:
        print("⚠️   No .env file found. Set OPENAI_API_KEY environment variable or create .env")

# Load .env early to verify key
try:
    from dotenv import load_dotenv
    load_dotenv(env_file)
except ImportError:
    pass  # Will be installed below

api_key = os.getenv("GROQ_API_KEY", "")
if not api_key or api_key.startswith("gsk_your"):
    print("\n⚠️   GROQ_API_KEY not configured!")
    print("   Get a FREE key at: https://console.groq.com/keys")
    print("   Edit .env and set:  GROQ_API_KEY=gsk_xxxxxxxx\n")
    # Don't block startup — user may set it via env var

# -----------------------------------------------------------------------
# 3. Install dependencies
# -----------------------------------------------------------------------
req_file = ROOT / "requirements.txt"
if req_file.exists():
    print("📦  Installing / verifying dependencies …")
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", str(req_file), "-q"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print("❌  pip install failed:")
        print(result.stderr)
        sys.exit(1)
    print("✅  Dependencies ready")

# -----------------------------------------------------------------------
# 4. Start FastAPI
# -----------------------------------------------------------------------
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))

print(f"\n🚀  Starting CodeLens AI at http://{HOST}:{PORT}")
print("    Press Ctrl+C to stop.\n")

# Open browser after a short delay
def open_browser():
    time.sleep(2.5)
    webbrowser.open(f"http://{HOST}:{PORT}")

import threading
threading.Thread(target=open_browser, daemon=True).start()

# Start uvicorn
os.chdir(ROOT)
subprocess.run([
    sys.executable, "-m", "uvicorn",
    "backend.app:app",
    "--host", HOST,
    "--port", str(PORT),
    "--reload",
    "--reload-dir", "backend",
])
