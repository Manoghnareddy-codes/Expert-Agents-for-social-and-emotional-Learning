"""Set up and start Class Companion with one command, on Windows, Mac and Linux.

    Windows:      python run.py
    Mac / Linux:  python3 run.py

The first run makes a private Python folder (.venv), installs the packages, creates env.txt
and builds the databases. Later runs skip what is already done and start the app.

    python run.py --setup      set up only, do not start
    python run.py --check      test the AI keys in env.txt
    python run.py --test       run the automated tests
    python run.py --rebuild    build the databases again, then start
    python run.py --port 8001  use another port
"""
import argparse
import hashlib
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
STAMP = VENV / "installed.txt"          # remembers which requirements were installed
DATABASES = [ROOT / "data" / "knowledge.kuzu", ROOT / "data" / "roster.kuzu"]


def say(text):
    print("\n>> " + text, flush=True)


def stop(text):
    sys.exit("\nSTOPPED: " + text)


def run(*args):
    return subprocess.call([str(PY), *args], cwd=str(ROOT))


def check_python():
    if not (3, 10) <= sys.version_info[:2] <= (3, 13):
        stop("This project needs Python 3.10 to 3.13, but this is Python %d.%d.\n"
             "Install Python 3.13 from https://www.python.org/downloads/ and run this file with it."
             % sys.version_info[:2])


def make_venv():
    if PY.exists() and subprocess.call([str(PY), "-c", "import pip"], stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL) == 0:
        return
    say("Step 1 of 4: making a private Python folder (.venv)")
    if subprocess.call([sys.executable, "-m", "venv", "--clear", str(VENV)]) != 0:
        stop("The .venv folder could not be made.\n"
             "On Ubuntu or Debian, run: sudo apt install python3-venv   and try again.")


def install():
    wanted = hashlib.sha256((ROOT / "requirements.txt").read_bytes()).hexdigest()
    if STAMP.exists() and STAMP.read_text() == wanted:
        return
    say("Step 2 of 4: installing the packages (this takes a few minutes)")
    if run("-m", "pip", "install", "--disable-pip-version-check", "-r", "requirements.txt") != 0:
        stop("The packages could not be installed. Check your internet connection and run this file again.")
    STAMP.write_text(wanted)


def make_env():
    if (ROOT / "env.txt").exists():
        return                          # never overwrite the user's own keys
    say("Step 3 of 4: creating env.txt (put an AI key in it if you have one; the app works without)")
    shutil.copyfile(str(ROOT / "env.example.txt"), str(ROOT / "env.txt"))


def build(again=False):
    if not again and all(d.exists() for d in DATABASES):
        return
    say("Step 4 of 4: building the databases")
    if run("-m", "sel_agent.build_graph") != 0:
        stop("The databases could not be built. Close other windows that run the app and try again.")


def free_port(port):
    for p in range(port, port + 20):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", p)) != 0:
                return p
    stop("No free port was found. Close other programs or use --port.")


def open_when_ready(url, server, browser):
    for _ in range(600):                # the first start downloads a small model
        if server.poll() is not None:
            return
        try:
            urllib.request.urlopen(url + "/api/status", timeout=2).close()
        except OSError:
            time.sleep(1)
            continue
        say("READY. Open " + url + "   (press Ctrl + C here to stop)")
        if browser:
            webbrowser.open(url)
        return


def start(port, browser):
    free = free_port(port)
    if free != port:
        say("Port %d is in use, so port %d is used instead." % (port, free))
    url = "http://localhost:%d" % free
    say("Starting the app. The first start downloads a small model, so please wait.")
    server = subprocess.Popen([str(PY), "-m", "uvicorn", "sel_agent.api:api", "--port", str(free)], cwd=str(ROOT))
    threading.Thread(target=open_when_ready, args=(url, server, browser), daemon=True).start()
    try:
        code = server.wait()
    except KeyboardInterrupt:           # Ctrl + C also reaches the server, which closes itself
        try:
            server.wait(timeout=10)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            server.kill()
        say("Stopped.")
        return
    if code != 0:
        stop("The app ended with an error. The lines above say why.")


def main():
    a = argparse.ArgumentParser(description="Set up and start Class Companion.")
    a.add_argument("--setup", action="store_true", help="set up only, do not start")
    a.add_argument("--check", action="store_true", help="test the AI keys in env.txt")
    a.add_argument("--test", action="store_true", help="run the automated tests")
    a.add_argument("--rebuild", action="store_true", help="build the databases again")
    a.add_argument("--port", type=int, default=8000, help="port of the web page (usually 8000)")
    a.add_argument("--no-browser", action="store_true", help="do not open the browser")
    o = a.parse_args()
    check_python()
    make_venv()
    install()
    make_env()
    build(o.rebuild)
    if o.check:
        sys.exit(run("-m", "sel_agent.check_llm"))
    if o.test:
        sys.exit(run("-m", "pytest", "-q", "--ignore=tests/test_ui.py"))
    if o.setup:
        say("Setup is finished. Start the app with: python run.py")
        return
    start(o.port, not o.no_browser)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        say("Stopped.")
