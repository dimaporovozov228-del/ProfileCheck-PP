"""Compare static directory trees without writing to either directory."""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import sys


def check_path(path):
    info = path.lstat()
    flags = getattr(info, "st_file_attributes", 0)
    if stat.S_ISLNK(info.st_mode) or flags & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f"Link or reparse point: {path}")
    return info.st_mode


def inventory(root):
    entries = {}
    pending = [root]
    while pending:
        folder = pending.pop()
        with os.scandir(folder) as listing:
            for entry in listing:
                path = Path(entry.path)
                key = path.relative_to(root).as_posix()
                mode = check_path(path)
                if stat.S_ISDIR(mode):
                    entries[key] = None
                    pending.append(path)
                elif stat.S_ISREG(mode):
                    with path.open("rb") as stream:
                        entries[key] = hashlib.file_digest(stream, "sha256").hexdigest()
                else:
                    raise ValueError(f"Unsupported entry: {path}")
    return entries


def differences(before, after):
    for path in sorted(before.keys() | after.keys()):
        if path not in after:
            reason, value = "MISSING", before[path]
        elif path not in before:
            reason, value = "EXTRA", after[path]
        elif before[path] != after[path]:
            reason, value = "CHANGED", after[path]
        else:
            continue
        kind = "DIR" if value is None else "FILE"
        yield f"{reason} {kind} {path}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("restored", type=Path)
    args = parser.parse_args()
    try:
        for folder in (args.source, args.restored):
            if not stat.S_ISDIR(check_path(folder)):
                raise ValueError(f"Expected a directory: {folder}")
        left, right = args.source.resolve(), args.restored.resolve()
        if left.is_relative_to(right) or right.is_relative_to(left) or left.samefile(right):
            raise ValueError("Select two independent directories")
        before = inventory(left)
        after = inventory(right)
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2

    for name, items in (("Source", before), ("Restored", after)):
        folders = sum(value is None for value in items.values())
        print(f"{name}: {len(items) - folders} files, {folders} directories")
    count = 0
    for message in differences(before, after):
        print(message)
        count += 1
    if count:
        print(f"DIFFERENCES: {count}")
        return 1
    print("MATCH")
    return 0


if __name__ == "__main__":
    sys.exit(main())
