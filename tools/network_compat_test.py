#!/usr/bin/env python3
"""Run upstream SuperTuxKart network AI clients against a dedicated server.

The reference client is an unmodified upstream build that still contains the
client lobby and network AI controllers, for example upstream ``stk-code``
configured with ``SERVER_ONLY=ON``. Each scenario starts the server under test
on a free localhost port, connects AI clients with ``--connect-now`` and
``--network-ai``, and checks that the server completes full lobby, loading,
game, and result cycles that the clients observe.

Only the server binary and its data package are under test. Pass the same
server binary as ``--server`` and ``--client`` to obtain a reference run.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from typing import Sequence


ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")

SERVER_CONFIG = """<?xml version="1.0"?>
<server-config version="6" >
    <server-mode value="{server_mode}" />
    <server-max-players value="{clients}" />
    <voting-timeout value="3" />
    <owner-less value="true" />
    <start-game-counter value="5" />
    <min-start-game-players value="{clients}" />
    <auto-end value="false" />
    <live-spectate value="false" />
    <soccer-goal-target value="false" />
    <time-limit-ffa value="10" />
    <time-limit-ctf value="10" />
</server-config>
"""


@dataclass(frozen=True)
class Scenario:
    name: str
    server_mode: int
    server_args: tuple[str, ...] = ()
    games: int = 2
    clients: int = 2
    # Upstream network AI clients crash while loading team modes, against
    # upstream servers as well, so these scenarios need another client.
    ai_client_supported: bool = True


# Server modes as stored in server_config.xml. Free-for-all and capture the
# flag use the short time limits above; soccer uses the time limit chosen by
# the clients' votes.
SCENARIOS = {
    scenario.name: scenario
    for scenario in (
        Scenario("normal-race", 3, ("--laps=1",)),
        Scenario("time-trial", 4, ("--laps=1",)),
        Scenario("grand-prix", 0, ("--laps=1",)),
        Scenario("free-for-all", 7),
        Scenario("capture-the-flag", 8, ai_client_supported=False),
        Scenario("soccer", 6, ai_client_supported=False),
    )
}

# Ordered checkpoints of one game cycle, as logged by the server lobby.
SERVER_CYCLE = (
    "ServerLobbyRoom: Starting the race loading.",
    "has finished loading world",
    "ServerLobby: The game is considered finished.",
    "ServerLobby: End of game message sent",
)
CLIENT_FINISHED = "ClientLobby: Server notified that the race is finished."
RESULT_GRACE_SECONDS = 10.0
FAILURE_MARKERS = ("[fatal", "Segmentation fault", "Aborted", "terminate called")


class CompatError(RuntimeError):
    """Raised when a scenario does not reach its expected checkpoints."""


def _free_udp_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def _read_log(path: Path) -> str:
    if not path.is_file():
        return ""
    return ANSI_ESCAPE.sub("", path.read_text(encoding="utf-8", errors="replace"))


def count_cycles(server_log: str) -> int:
    """Count complete server game cycles whose checkpoints appear in order."""
    cycles = 0
    position = 0
    while True:
        for marker in SERVER_CYCLE:
            found = server_log.find(marker, position)
            if found < 0:
                return cycles
            position = found + len(marker)
        cycles += 1


def _environment(datadir: Path, savedir: Path, assets: Path | None) -> dict[str, str]:
    env = dict(os.environ)
    env["SUPERTUXKART_DATADIR"] = str(datadir)
    env["SUPERTUXKART_SAVEDIR"] = str(savedir)
    env.pop("SUPERTUXKART_ASSETS_DIR", None)
    if assets is not None:
        env["SUPERTUXKART_ASSETS_DIR"] = str(assets) + os.sep
    return env


def _stop(process: subprocess.Popen) -> int | None:
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        return None
    return process.returncode


def run_scenario(scenario: Scenario, args: argparse.Namespace, work: Path) -> str:
    root = work / scenario.name
    shutil.rmtree(root, ignore_errors=True)
    server_home = root / "server"
    client_home = root / "client"
    server_home.mkdir(parents=True)
    client_home.mkdir(parents=True)

    config = root / "server_config.xml"
    config.write_text(
        SERVER_CONFIG.format(server_mode=scenario.server_mode, clients=scenario.clients),
        encoding="utf-8",
    )
    port = _free_udp_port()
    server_log_path = root / "server.log"
    client_log_path = root / "client.log"

    server_cmd = [
        str(args.server),
        f"--lan-server=compat-{scenario.name}",
        f"--port={port}",
        f"--server-config={config}",
        *scenario.server_args,
    ]
    if args.trace_file_access:
        # Record every file system call of the server for
        # tools/report_file_access.py.
        server_cmd = ["strace", "-f", "-qq", "-e", "trace=%file",
                      "-o", str(root / "server.trace"), *server_cmd]
    client_cmd = [
        str(args.client),
        f"--connect-now=127.0.0.1:{port}",
        f"--network-ai={scenario.clients}",
    ]

    with server_log_path.open("wb") as server_out, client_log_path.open("wb") as client_out:
        server = subprocess.Popen(
            server_cmd,
            stdout=server_out,
            stderr=subprocess.STDOUT,
            env=_environment(args.server_datadir, server_home, args.server_assets),
        )
        client = None
        try:
            deadline = time.monotonic() + args.startup_timeout
            while "Listening has been started" not in _read_log(server_log_path):
                if server.poll() is not None:
                    raise CompatError(f"server exited during startup ({server.returncode})")
                if time.monotonic() > deadline:
                    raise CompatError("server did not start listening")
                time.sleep(0.2)

            client = subprocess.Popen(
                client_cmd,
                stdout=client_out,
                stderr=subprocess.STDOUT,
                env=_environment(args.client_datadir, client_home, args.client_assets),
            )
            deadline = time.monotonic() + args.timeout
            while count_cycles(_read_log(server_log_path)) < scenario.games:
                if server.poll() is not None:
                    raise CompatError(f"server exited during play ({server.returncode})")
                if client.poll() is not None:
                    raise CompatError(f"client exited during play ({client.returncode})")
                if time.monotonic() > deadline:
                    raise CompatError(
                        f"completed {count_cycles(_read_log(server_log_path))} of "
                        f"{scenario.games} game cycles before the timeout"
                    )
                time.sleep(0.5)
            # The server logs the end of a game as it sends the message, so
            # give the client time to receive the last result.
            deadline = time.monotonic() + RESULT_GRACE_SECONDS
            while (_read_log(client_log_path).count(CLIENT_FINISHED) < scenario.games
                   and time.monotonic() < deadline and client.poll() is None):
                time.sleep(0.2)
        finally:
            client_status = _stop(client) if client is not None else None
            server_status = _stop(server)

    server_log = _read_log(server_log_path)
    client_log = _read_log(client_log_path)
    for marker in FAILURE_MARKERS:
        if marker in server_log:
            raise CompatError(f"server log contains {marker!r}")
    if server_status not in (None, 0):
        raise CompatError(f"server exited with status {server_status}")
    if client_status not in (None, 0):
        raise CompatError(f"client exited with status {client_status}")
    finished = client_log.count(CLIENT_FINISHED)
    if finished < scenario.games:
        raise CompatError(f"client saw {finished} of {scenario.games} game results")
    return f"{count_cycles(server_log)} game cycles, {finished} client results"


def _existing_file(value: str) -> Path:
    path = Path(value).resolve()
    if not path.is_file():
        raise argparse.ArgumentTypeError(f"not a file: {value}")
    return path


def _existing_directory(value: str) -> Path:
    path = Path(value).resolve()
    if not path.is_dir():
        raise argparse.ArgumentTypeError(f"not a directory: {value}")
    return path


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", type=_existing_file, required=True,
                        help="Dedicated server binary under test")
    parser.add_argument("--server-datadir", type=_existing_directory, required=True,
                        help="SUPERTUXKART_DATADIR for the server (a runtime package root)")
    parser.add_argument("--server-assets", type=_existing_directory,
                        help="Optional SUPERTUXKART_ASSETS_DIR for the server")
    parser.add_argument("--client", type=_existing_file, required=True,
                        help="Upstream binary that provides network AI clients")
    parser.add_argument("--client-datadir", type=_existing_directory, required=True,
                        help="SUPERTUXKART_DATADIR for the client (an upstream checkout)")
    parser.add_argument("--client-assets", type=_existing_directory,
                        help="SUPERTUXKART_ASSETS_DIR for the client (an stk-assets tree)")
    parser.add_argument("--scenario", action="append", choices=sorted(SCENARIOS),
                        help="Scenario to run; repeat as needed (default: every "
                             "scenario that upstream network AI clients support)")
    parser.add_argument("--work-dir", type=Path,
                        help="Directory for logs and writable state (default: temporary)")
    parser.add_argument("--timeout", type=float, default=180.0,
                        help="Seconds allowed per scenario after the client starts")
    parser.add_argument("--startup-timeout", type=float, default=60.0,
                        help="Seconds allowed for the server to start listening")
    parser.add_argument("--trace-file-access", action="store_true",
                        help="Run the server under strace and keep server.trace "
                             "in each scenario directory")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    names = args.scenario or [
        name for name, scenario in SCENARIOS.items() if scenario.ai_client_supported
    ]
    keep = args.work_dir is not None
    work = args.work_dir.resolve() if keep else Path(tempfile.mkdtemp(prefix="stk-compat-"))
    work.mkdir(parents=True, exist_ok=True)

    failures = 0
    for name in names:
        started = time.monotonic()
        try:
            summary = run_scenario(SCENARIOS[name], args, work)
            print(f"PASS {name}: {summary} ({time.monotonic() - started:.0f}s)", flush=True)
        except CompatError as error:
            failures += 1
            print(f"FAIL {name}: {error}; logs in {work / name}", flush=True)
            keep = True

    if not keep:
        shutil.rmtree(work, ignore_errors=True)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
