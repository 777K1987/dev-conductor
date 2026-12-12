#!/usr/bin/env python3
"""
Start one or more servers, wait for them to be ready, run a command, then clean up.
Cross-platform (Windows process tree cleanup + .cmd resolution + deadlock-free stdio).
"""

import argparse
import os
import shutil
import signal
import socket
import subprocess
import sys
import time


def is_server_ready(port, process, timeout=30):
    """Wait for server to be ready by polling 127.0.0.1 / localhost."""
    start_time = time.time()
    while time.time() - start_time < timeout:
        if process.poll() is not None:
            raise RuntimeError(f"Server process exited early with code {process.returncode}")
        for host in ("127.0.0.1", "localhost"):
            try:
                with socket.create_connection((host, port), timeout=0.5):
                    return True
            except OSError:
                pass
        time.sleep(0.3)
    return False


def stop_process_tree(process):
    """Terminate the entire process tree cleanly across Windows and POSIX."""
    if process.poll() is not None:
        return
    if sys.platform == "win32":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(process.pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
    else:
        try:
            os.killpg(os.getpgid(process.pid), signal.SIGTERM)
            process.wait(timeout=5)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            try:
                os.killpg(os.getpgid(process.pid), signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()


def main():
    parser = argparse.ArgumentParser(description="Run command with one or more servers")
    parser.add_argument("--server", action="append", dest="servers", required=True, help="Server command")
    parser.add_argument("--port", action="append", dest="ports", type=int, required=True, help="Port for each server")
    parser.add_argument("--timeout", type=int, default=30, help="Timeout in seconds per server (default: 30)")
    parser.add_argument("--verbose", action="store_true", help="Stream server stdout/stderr")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="Command to run after server(s) ready")

    args = parser.parse_args()
    if args.command and args.command[0] == "--":
        args.command = args.command[1:]

    if not args.command:
        print("Error: No command specified to run")
        sys.exit(1)

    if len(args.servers) != len(args.ports):
        print("Error: Number of --server and --port arguments must match")
        sys.exit(1)

    servers = [{"cmd": cmd, "port": port} for cmd, port in zip(args.servers, args.ports)]
    server_processes = []
    stdio_target = None if args.verbose else subprocess.DEVNULL

    try:
        for i, server in enumerate(servers):
            print(f"Starting server {i+1}/{len(servers)}: {server['cmd']}")
            popen_kwargs = {
                "shell": True,
                "stdout": stdio_target,
                "stderr": stdio_target,
            }
            if sys.platform != "win32":
                popen_kwargs["start_new_session"] = True

            process = subprocess.Popen(server["cmd"], **popen_kwargs)
            server_processes.append(process)

            print(f"Waiting for server on port {server['port']}...")
            if not is_server_ready(server["port"], process, timeout=args.timeout):
                raise RuntimeError(f"Server failed to start on port {server['port']} within {args.timeout}s")
            print(f"Server ready on port {server['port']}")

        cmd = list(args.command)
        if sys.platform == "win32":
            resolved = shutil.which(cmd[0])
            if resolved:
                cmd[0] = resolved

        print(f"\nAll {len(servers)} server(s) ready. Running: {' '.join(cmd)}\n")
        result = subprocess.run(cmd)
        sys.exit(result.returncode)
    finally:
        print(f"\nStopping {len(server_processes)} server(s)...")
        for i, process in enumerate(server_processes):
            stop_process_tree(process)
            print(f"Server {i+1} stopped")
        print("All servers stopped")


if __name__ == "__main__":
    main()
