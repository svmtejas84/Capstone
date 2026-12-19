#!/usr/bin/env python3
"""Start Fudge Routing (Bengaluru clean-air routing) with one command.

    python3 bangalore/launch.py          (or ./start.sh / start.cmd from the repository root)

What it does, using only the standard library:
  1. creates bangalore/.venv-app and installs app/requirements.txt (first run, or when it changes)
  2. runs `npm install` in app/frontend (first run, or when package-lock.json changes)
  3. starts the FastAPI backend (uvicorn) and the Vite frontend, picking free ports
  4. waits for both, opens the browser, and stops both on Ctrl+C

Options: --no-browser, --api-port N, --web-port N, --offline (skip live API calls),
         --lan (listen on the Wi-Fi network so the Fudge Routing Android app can connect).
Keys for live ground monitors go in bangalore/.env (see .env.example): OPENAQ_API_KEY, AQICN_TOKEN.
Without them the app still runs on keyless Open-Meteo data.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request
import venv
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT / "app" / "frontend"
REQUIREMENTS = ROOT / "app" / "requirements.txt"
VENV = ROOT / ".venv-app"
IS_WIN = os.name == "nt"


def say(msg: str) -> None:
	print(f"\033[38;5;173m▸\033[0m {msg}" if sys.stdout.isatty() and not IS_WIN else f"> {msg}", flush=True)


def fail(msg: str) -> None:
	print(f"\nERROR: {msg}", file=sys.stderr)
	sys.exit(1)


def digest(path: Path) -> str:
	return hashlib.sha256(path.read_bytes()).hexdigest()[:16] if path.exists() else "none"


def venv_python() -> Path:
	return VENV / ("Scripts/python.exe" if IS_WIN else "bin/python")


def ensure_python_env() -> Path:
	py = venv_python()
	if not py.exists():
		say(f"Creating Python environment in {VENV.relative_to(ROOT.parent)} (first run only)")
		venv.EnvBuilder(with_pip=True, clear=False).create(VENV)
	stamp = VENV / ".requirements.sha"
	want = digest(REQUIREMENTS)
	if not stamp.exists() or stamp.read_text().strip() != want:
		say("Installing backend dependencies (first run takes a minute)")
		subprocess.check_call([str(py), "-m", "pip", "install", "--quiet", "--upgrade", "pip"])
		subprocess.check_call([str(py), "-m", "pip", "install", "--quiet", "-r", str(REQUIREMENTS)])
		stamp.write_text(want)
	return py


def ensure_frontend() -> str:
	npm = shutil.which("npm")
	if not npm:
		fail("npm was not found. Install Node.js 18 or newer from https://nodejs.org and run this again.")
	stamp = FRONTEND / "node_modules" / ".lock.sha"
	want = digest(FRONTEND / "package-lock.json")
	if not stamp.exists() or stamp.read_text().strip() != want:
		say("Installing frontend dependencies (first run only)")
		subprocess.check_call([npm, "install", "--no-audit", "--no-fund"], cwd=FRONTEND)
		stamp.write_text(want)
	return npm


def free_port(preferred: int) -> int:
	for port in range(preferred, preferred + 50):
		with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
			try:
				s.bind(("127.0.0.1", port))
				return port
			except OSError:
				continue
	fail(f"no free port near {preferred}")
	return preferred


def wait_http(url: str, timeout: float, proc: subprocess.Popen) -> bool:
	deadline = time.time() + timeout
	while time.time() < deadline:
		if proc.poll() is not None:
			return False
		try:
			with urllib.request.urlopen(url, timeout=2) as r:
				if r.status < 500:
					return True
		except Exception:  # noqa: BLE001 - fall back on any failure
			time.sleep(0.4)
	return False


def spawn(cmd: list[str], cwd: Path, env: dict[str, str]) -> subprocess.Popen:
	kwargs: dict = {"cwd": cwd, "env": env}
	if IS_WIN:
		kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP  # type: ignore[attr-defined]
	else:
		kwargs["start_new_session"] = True
	return subprocess.Popen(cmd, **kwargs)


def stop(proc: subprocess.Popen | None) -> None:
	if proc is None or proc.poll() is not None:
		return
	try:
		if IS_WIN:
			proc.send_signal(signal.CTRL_BREAK_EVENT)  # type: ignore[attr-defined]
		else:
			os.killpg(proc.pid, signal.SIGTERM)
		proc.wait(timeout=8)
	except Exception:  # noqa: BLE001 - fall back on any failure
		proc.kill()


def lan_ip() -> str | None:
	"""The address other devices on the Wi-Fi use to reach this computer."""
	s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
	try:
		s.connect(("192.168.0.1", 9))  # no packet is sent for UDP connect; this just picks the outgoing interface
		ip = s.getsockname()[0]
		return None if ip.startswith("127.") else ip
	except OSError:
		return None
	finally:
		s.close()


def main() -> None:
	ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	ap.add_argument("--no-browser", action="store_true")
	ap.add_argument("--api-port", type=int, default=8000)
	ap.add_argument("--web-port", type=int, default=5173)
	ap.add_argument("--offline", action="store_true", help="do not call live air-quality APIs")
	ap.add_argument("--lan", action="store_true", help="listen on the local network for the Android app")
	args = ap.parse_args()

	if sys.version_info < (3, 11):  # noqa: UP036 - may run under an old system python
		fail("Python 3.11 or newer is needed.")
	if not (ROOT / "router/assets/bangalore_roads.npz").exists():
		fail("router/assets/bangalore_roads.npz is missing; pull the latest repository.")

	py = ensure_python_env()
	npm = ensure_frontend()
	api_port = free_port(args.api_port)
	web_port = free_port(args.web_port)
	api_url = f"http://127.0.0.1:{api_port}"
	web_url = f"http://127.0.0.1:{web_port}"
	# Google sign-in only accepts http://localhost origins (never a bare IP), so show and open that.
	open_url = f"http://localhost:{web_port}"

	env = dict(os.environ)
	env["FRONTEND_ORIGIN"] = open_url
	env["PYTHONUNBUFFERED"] = "1"
	if args.offline:
		env["TOXICITY_LIVE_DATA"] = "0"
	if not (ROOT / ".env").exists():
		say("No bangalore/.env found: using keyless Open-Meteo data. Add OPENAQ_API_KEY / AQICN_TOKEN there for live ground monitors.")

	api = web = None
	try:
		say(f"Starting backend on {api_url}")
		host = "0.0.0.0" if args.lan else "127.0.0.1"
		api = spawn([str(py), "-m", "uvicorn", "router.api.main:app", "--host", host, "--port", str(api_port), "--log-level", "warning"], ROOT, env)
		if not wait_http(f"{api_url}/health", 90, api):
			fail("the backend did not start; see the messages above.")
		say(f"Starting frontend on {web_url}")
		web_env = dict(env, TOXICITY_API_URL=api_url, FRONTEND_PORT=str(web_port))
		web_args = [npm, "run", "dev", "--", "--port", str(web_port), "--strictPort"] + (["--host", "0.0.0.0"] if args.lan else [])
		web = spawn(web_args, FRONTEND, web_env)
		if not wait_http(web_url, 60, web):
			fail("the frontend did not start; see the messages above.")
		say(f"Ready: {open_url}   (backend API docs: {api_url}/docs)   Ctrl+C to stop")
		if args.lan:
			ip = lan_ip()
			if ip:
				say(f"Android app: open Fudge Routing > Settings > Server and enter  {ip}:{api_port}")
				say(f"Phone browser on the same Wi-Fi: http://{ip}:{web_port}")
			else:
				say("Could not find this computer's Wi-Fi address; use the IP shown in your network settings.")
			say("If the phone cannot connect, allow Python through the firewall for private networks.")
		if not args.no_browser:
			webbrowser.open(open_url)
		while api.poll() is None and web.poll() is None:
			time.sleep(0.5)
		if api.poll() is not None:
			say("backend stopped")
		if web.poll() is not None:
			say("frontend stopped")
	except KeyboardInterrupt:
		print()
		say("Stopping…")
	finally:
		stop(web)
		stop(api)


if __name__ == "__main__":
	main()
