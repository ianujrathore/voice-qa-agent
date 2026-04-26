"""
Cross-platform setup and run script.
Works on Windows, macOS, and Linux.

Usage:
    python setup.py          # Install deps + run app
    python setup.py install  # Install deps only
    python setup.py run      # Run app only
"""

import os
import sys
import subprocess
import platform

SYSTEM = platform.system()  # 'Windows', 'Darwin', 'Linux'


def print_header():
    print()
    print("=" * 60)
    print("  Voice Q&A Agent")
    print("  Production-Grade Voice-Powered Document Q&A")
    print("=" * 60)
    print()


def run_cmd(cmd, check=True, shell=False):
    """Run a command, return True on success."""
    try:
        subprocess.run(cmd, check=check, shell=shell)
        return True
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Command failed: {e}")
        return False
    except FileNotFoundError as e:
        print(f"[ERROR] Not found: {e}")
        return False


def check_env():
    if not os.path.exists(".env"):
        print("[ERROR] .env file not found!")
        print()
        print("Create it from the template:")
        print("  Windows:       copy .env.example .env")
        print("  macOS/Linux:   cp .env.example .env")
        print()
        print("Then fill in your API keys.")
        sys.exit(1)
    print("[OK] Environment file found")


def check_python():
    major, minor = sys.version_info[:2]
    if major < 3 or minor < 9:
        print(f"[ERROR] Python 3.9+ required, found {major}.{minor}")
        sys.exit(1)
    print(f"[OK] Python {major}.{minor} detected")


def check_ffmpeg():
    result = subprocess.run(
        ["ffmpeg", "-version"],
        capture_output=True,
    )
    if result.returncode != 0:
        print("[WARNING] FFmpeg not found.")
        print()
        if SYSTEM == "Darwin":
            print("  Install with:  brew install ffmpeg")
        elif SYSTEM == "Linux":
            print("  Install with:  sudo apt-get install ffmpeg")
        elif SYSTEM == "Windows":
            print("  Install with:  winget install ffmpeg")
            print("  Or download from: https://ffmpeg.org/download.html")
        print()
        print("Continuing without FFmpeg (some audio formats may not work)...")
    else:
        print("[OK] FFmpeg available")


def setup_venv():
    venv_python = get_venv_python()

    if not os.path.exists("venv"):
        print("[INFO] Creating virtual environment...")
        if not run_cmd([sys.executable, "-m", "venv", "venv"]):
            sys.exit(1)

    print("[OK] Virtual environment ready")
    return venv_python


def get_venv_python():
    """Get the path to the venv Python executable."""
    if SYSTEM == "Windows":
        return os.path.join("venv", "Scripts", "python.exe")
    return os.path.join("venv", "bin", "python")


def install_deps(venv_python):
    print("[INFO] Installing dependencies...")
    run_cmd([venv_python, "-m", "pip", "install", "--upgrade", "pip", "-q"])
    if not run_cmd([venv_python, "-m", "pip", "install", "-r", "requirements.txt"]):
        sys.exit(1)
    print("[OK] Dependencies installed")


def download_whisper(venv_python):
    print("[INFO] Downloading Whisper model...")
    run_cmd(
        [venv_python, "-c", "import whisper; whisper.load_model('base')"],
        check=False,
    )
    print("[OK] Whisper model ready")


def run_app(venv_python):
    print()
    print("Starting Voice Q&A Agent...")
    print()
    print("  Local:   http://localhost:8000")
    print("  API:     http://localhost:8000/api")
    print("  Docs:    http://localhost:8000/docs")
    print()
    print("Press Ctrl+C to stop")
    print()

    # Load .env into environment
    load_dotenv()

    # Run uvicorn on localhost (required for mic access in browsers)
    run_cmd([
        venv_python, "-m", "uvicorn",
        "app.main:app",
        "--host", "127.0.0.1",
        "--port", "8000",
        "--reload",
    ])


def load_dotenv():
    """Manually load .env into os.environ (no external deps needed here)."""
    if not os.path.exists(".env"):
        return
    with open(".env") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            # Strip surrounding quotes
            value = value.strip().strip('"').strip("'")
            os.environ.setdefault(key.strip(), value)


def main():
    print_header()

    mode = sys.argv[1] if len(sys.argv) > 1 else "all"

    if mode == "help":
        print("Usage: python setup.py [install|run|help]")
        print()
        print("  (none)   Install dependencies and start the app")
        print("  install  Install dependencies only")
        print("  run      Run the app (skip install)")
        print("  help     Show this message")
        return

    check_env()
    check_python()
    check_ffmpeg()

    venv_python = setup_venv()

    if mode in ("all", "install"):
        install_deps(venv_python)
        download_whisper(venv_python)

    if mode in ("all", "run"):
        run_app(venv_python)


if __name__ == "__main__":
    main()
