"""Release checks for a clean checkout. No installation in real user profiles."""
import os
from pathlib import Path
import subprocess
import sys

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for args in (["scripts/audit_plugin.py"], ["-m", "unittest", "discover", "-s", "scripts"],
                 ["scripts/check_privacy.py"]):
        subprocess.run([sys.executable, "-B", "-X", "utf8", *args],
                       env=env, cwd=root, check=True, timeout=240)
