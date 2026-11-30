"""Check that POSIX bench oracle files are private and never overwritten."""

import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile


def main():
    bench = Path(sys.argv[1])
    with tempfile.TemporaryDirectory(prefix="rw-oracle-permissions-") as directory:
        oracle = Path(directory) / "oracle.json"
        command = [str(bench), "--fault", "message_loss", "--case-id", "permission-test",
                   "--run-id", "permission-test", "--oracle-file", str(oracle)]
        previous_umask = os.umask(0o777)
        try:
            first = subprocess.run(command, capture_output=True, text=True, check=False)
        finally:
            os.umask(previous_umask)
        if first.returncode != 0 or not oracle.is_file():
            raise SystemExit(f"Bench failed to create oracle: {first.stderr}")
        mode = stat.S_IMODE(oracle.stat().st_mode)
        if mode != 0o600:
            raise SystemExit(f"Oracle mode is {mode:04o}, expected 0600")
        original = oracle.read_bytes()
        duplicate = subprocess.run(command, capture_output=True, check=False)
        if duplicate.returncode == 0 or oracle.read_bytes() != original:
            raise SystemExit("Existing oracle was overwritten or accepted")


if __name__ == "__main__":
    main()
