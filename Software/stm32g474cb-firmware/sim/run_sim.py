"""Start Renode (GUI) with sim/sim.resc in a detached process and wait until the
GDB server on :3333 accepts connections. Idempotent: if :3333 is already open
(a simulator session is running), it just reports that and returns.

Used by the VS Code task "Simulator: start (Renode GUI)" and as the
preLaunchTask of "Debug in simulator (Renode)". Log: build/renode.log.
"""
import glob
import os
import socket
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GDB_PORT = 3333


def find_renode():
    exe = os.environ.get("RENODE_PATH")
    if exe and os.path.isfile(exe):
        return exe
    pat = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "renode", "*", "renode.exe")
    cands = sorted(glob.glob(pat))
    if cands:
        return cands[-1]
    sys.exit("Renode not found: unzip the portable release under "
             "%LOCALAPPDATA%\\Programs\\renode\\<version>\\ or set RENODE_PATH")


def port_open(port, timeout=0.3):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True
    except OSError:
        return False


def main():
    if port_open(GDB_PORT):
        print("Renode simulator already running (GDB port %d open)." % GDB_PORT)
        return
    os.makedirs(os.path.join(ROOT, "build"), exist_ok=True)
    log = os.path.join(ROOT, "build", "renode.log")
    flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
    with open(log, "w") as f:
        subprocess.Popen([find_renode(), "--plain", "-e", "include @sim/sim.resc"],
                         cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, creationflags=flags)
    deadline = time.time() + 40
    while time.time() < deadline:
        if port_open(GDB_PORT):
            print("Renode simulator ready (GDB localhost:%d, log: %s)." % (GDB_PORT, log))
            return
        time.sleep(0.5)
    sys.exit("Renode did not open GDB port %d in time - see %s" % (GDB_PORT, log))


if __name__ == "__main__":
    main()
