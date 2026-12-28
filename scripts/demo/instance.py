"""The demo's environment and process. Only the standard library here."""

import ipaddress
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import time
import tomllib

ROOT = Path(__file__).resolve().parents[2]
# Everything generated, ignored by git
DEMO = ROOT / ".demo"
CONFIG = DEMO / "config"
VENV = DEMO / "venv"
PYTHON = VENV / "bin" / "python"
PID = DEMO / "hass.pid"
LOG = DEMO / "hass.log"
TOKEN = DEMO / "token.json"
SHOTS = DEMO / "shots"
_STAMP = VENV / ".homeassistant-version"
_SOURCES = Path(__file__).parent


def domain() -> str:
    """Return the domain of the integration of this repository."""
    manifests = list((ROOT / "custom_components").glob("*/manifest.json"))
    if len(manifests) != 1:
        sys.exit(f"Expected one integration, found {len(manifests)}")
    return manifests[0].parent.name


def locked_version() -> str:
    """Return the Home Assistant of uv.lock."""
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    return next(p["version"] for p in lock["package"] if p["name"] == "homeassistant")


def in_venv() -> bool:
    return Path(sys.prefix) == VENV


def ensure_venv(version: str) -> None:
    """Install Home Assistant in the demo's own environment.

    Not in .venv: Home Assistant installs the packages it needs while it runs.
    """
    if _STAMP.exists() and _STAMP.read_text() == version:
        return
    if running_pid():
        sys.exit("Stop the demo before changing its Home Assistant version")
    print(f"Installing Home Assistant {version} in {VENV}", flush=True)
    DEMO.mkdir(exist_ok=True)
    shutil.rmtree(VENV, ignore_errors=True)
    subprocess.run(["uv", "venv", "-q", "-p", "3.14", str(VENV)], check=True)
    install = ["uv", "pip", "install", "-q", "--python", str(PYTHON)]
    subprocess.run([*install, f"homeassistant=={version}", "playwright"], check=True)
    _STAMP.write_text(version)


def write_config(port: int) -> None:
    """Write the configuration: the repository's, plus a localhost-only server."""
    name = domain()
    components = CONFIG / "custom_components"
    components.mkdir(parents=True, exist_ok=True)

    yaml = (_SOURCES / "configuration.yaml").read_text()
    if any(line.startswith("http:") for line in yaml.splitlines()):
        sys.exit("Remove `http:` from configuration.yaml: the demo writes its own")
    yaml += f"\nhttp:\n  server_host: 127.0.0.1\n  server_port: {port}\n"
    (CONFIG / "configuration.yaml").write_text(yaml)
    for file, empty in (("automations.yaml", "[]\n"), ("scripts.yaml", "{}\n")):
        if not (CONFIG / file).exists():
            (CONFIG / file).write_text(empty)

    # A link, so that the demo runs the working copy
    link = components / name
    if not link.is_symlink():
        link.symlink_to(ROOT / "custom_components" / name)

    house = components / "demo_home"
    shutil.copytree(_SOURCES / "house", house, dirs_exist_ok=True)
    # Written here, so that no check takes the house for a published integration
    (house / "manifest.json").write_text(
        json.dumps(
            {
                "domain": "demo_home",
                "name": "Demo home",
                "codeowners": [],
                "config_flow": True,
                "documentation": "https://www.home-assistant.io",
                "iot_class": "local_push",
                "version": "1.0.0",
            }
        )
    )


def running_pid() -> int | None:
    """Return the process of the demo, if it runs."""
    try:
        pid = int(PID.read_text())
        command = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
    except OSError, ValueError:
        return None
    # The number may have been given to another program since
    return pid if str(CONFIG).encode() in command else None


def port_in_use(port: int) -> bool:
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            return True
    return False


def _address(text: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    """Read an address of /proc/net/tcp, in words of the host's byte order."""
    raw = bytes.fromhex(text)
    words = [raw[i : i + 4] for i in range(0, len(raw), 4)]
    if sys.byteorder == "little":
        words = [word[::-1] for word in words]
    address = ipaddress.ip_address(b"".join(words))
    return getattr(address, "ipv4_mapped", None) or address


def listeners(pid: int) -> set[tuple[str, int]]:
    """Return the addresses and ports on which a process listens (Linux)."""
    sockets = set()
    for link in Path(f"/proc/{pid}/fd").iterdir():
        try:
            target = os.readlink(link)
        except OSError:
            continue
        if target.startswith("socket:["):
            sockets.add(target[8:-1])
    found = set()
    for table in ("tcp", "tcp6"):
        for line in Path(f"/proc/net/{table}").read_text().splitlines()[1:]:
            fields = line.split()
            # 0A is LISTEN
            if fields[3] == "0A" and fields[9] in sockets:
                address, port = fields[1].split(":")
                found.add((str(_address(address)), int(port, 16)))
    return found


def exposed(pid: int) -> set[tuple[str, int]]:
    """Return the listeners which other machines can reach."""
    return {
        (address, port)
        for address, port in listeners(pid)
        if not ipaddress.ip_address(address).is_loopback
    }


def launch() -> int:
    """Start Home Assistant in the background."""
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
    # Packages which Home Assistant installs must go to the demo's environment
    env["VIRTUAL_ENV"] = str(VENV)
    env["PATH"] = f"{VENV / 'bin'}{os.pathsep}{env['PATH']}"
    with LOG.open("a") as log:
        process = subprocess.Popen(
            [str(PYTHON), "-m", "homeassistant", "-c", str(CONFIG)],
            cwd=DEMO,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    PID.write_text(str(process.pid))
    return process.pid


def alive(pid: int) -> bool:
    try:
        # Reap it if it is our child, or it would stay as a zombie
        if os.waitpid(pid, os.WNOHANG)[0] == pid:
            return False
    except ChildProcessError:
        pass
    try:
        state = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
    except OSError:
        return False
    return state != "Z"


def _ended(pid: int, seconds: int) -> bool:
    """Wait for a process to end, and say whether it did."""
    for _ in range(seconds * 2):
        if not alive(pid):
            return True
        time.sleep(0.5)
    return False


def stop() -> None:
    """Stop the demo, and only the demo."""
    if (pid := running_pid()) is None:
        print("The demo does not run")
        PID.unlink(missing_ok=True)
        return
    os.kill(pid, signal.SIGTERM)
    if not _ended(pid, 60):
        os.kill(pid, signal.SIGKILL)
        if not _ended(pid, 10):
            sys.exit(f"Process {pid} of the demo does not end")
    PID.unlink(missing_ok=True)
    print("The demo is stopped")


def reset() -> None:
    """Forget the configuration and the screenshots; keep the environment."""
    stop()
    shutil.rmtree(CONFIG, ignore_errors=True)
    shutil.rmtree(SHOTS, ignore_errors=True)
    TOKEN.unlink(missing_ok=True)
    LOG.unlink(missing_ok=True)


def show_log(lines: int) -> None:
    if not LOG.exists():
        sys.exit("No log yet")
    print("\n".join(LOG.read_text(errors="replace").splitlines()[-lines:]))
