"""Build a disposable example, compare it and verify expected outcomes."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def make_source(root):
    root.mkdir()
    for number in range(1, 6):
        user = root / f"user{number:02d}"
        for name in ("Desktop", "Documents", "Documents/Empty", "Mail", "Settings"):
            (user / name).mkdir(parents=True)
        (user / "Desktop" / "note.txt").write_text(f"Test {number}", encoding="utf-8")
        (user / "Documents" / "Отчёт.csv").write_bytes(b"year,total\n2026,100\n")
        (user / "Documents" / "blank.txt").touch()
        (user / "Mail" / "sample.bin").write_bytes(bytes([number]) * 1048576)
        (user / "Settings" / "app.ini").write_bytes(b"[test]\nscale=100\n")


def verify(source, copy, expected):
    script = Path(__file__).with_name("profilecheck.py")
    result = subprocess.run([sys.executable, str(script), str(source), str(copy)])
    if result.returncode != expected:
        raise SystemExit(f"Unexpected exit code {result.returncode}")


def main():
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "source"
        restored = Path(folder) / "restored"
        make_source(source)
        shutil.copytree(source, restored)
        print("1. Clean copy", flush=True)
        verify(source, restored, 0)
        empty = restored / "user02/Documents/Empty"
        settings = restored / "user03/Settings/app.ini"
        empty.rmdir()
        settings.write_bytes(b"[test]\nscale=125\n")
        print("2. Missing empty directory and equal-size edit", flush=True)
        verify(source, restored, 1)
        empty.mkdir()
        shutil.copy2(source / settings.relative_to(restored), settings)
        print("3. Repaired copy", flush=True)
        verify(source, restored, 0)


if __name__ == "__main__":
    main()
