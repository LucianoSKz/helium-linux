#!/usr/bin/env python3
"""Restore siso fs state agreement after restoring a build cache.

Archives created without nanosecond mtimes (GNU tar default format) make siso
treat every restored file as changed. For state entries whose content matches
the recorded digest, restore the recorded mtime on disk (writable tree) or
patch the recorded mtime in the state (outside the writable tree), then import
the state back into siso.
"""

import argparse
import concurrent.futures
import hashlib
import json
import os
import pathlib
import subprocess
import sys

FILE, SYMLINK = 1, 3


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def judge(entry, writable):
    name = entry["name"]
    recorded = int(entry.get("id", {}).get("mod_time", 0))
    try:
        st = os.lstat(name)
    except FileNotFoundError:
        return "missing", entry
    if st.st_mtime_ns == recorded:
        return "right", entry
    kind = entry.get("kind")
    if kind == SYMLINK:
        if not os.path.islink(name) or os.readlink(name) != entry.get("target"):
            return "changed", entry
    elif kind == FILE:
        digest = entry.get("digest")
        if not digest or not os.path.isfile(name) or os.path.islink(name):
            return "changed", entry
        if st.st_size != int(digest.get("size_bytes", -1)) or sha256(name) != digest.get("hash"):
            return "changed", entry
    else:
        return "right", entry
    if any(name.startswith(prefix) for prefix in writable):
        return "restore", entry
    return "patch", entry


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--siso", required=True)
    ap.add_argument("--writable", action="append", default=[])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    out = pathlib.Path(a.out).resolve()
    state_path = out / ".siso_fs_state"
    if not state_path.exists():
        print("siso-mtime-rescue: no .siso_fs_state; skipping")
        return

    exported = subprocess.run(
        [a.siso, "fs", "export", "-C", str(out)],
        capture_output=True,
        check=True,
    ).stdout
    state = json.loads(exported)
    if state.get("digest_function") not in (None, 1):
        sys.exit(f"siso-mtime-rescue: unexpected digest function {state.get('digest_function')}")

    given = a.writable or [str(out.parent.parent)]
    writable = sorted(
        {str(pathlib.Path(w)) + "/" for w in given}
        | {str(pathlib.Path(w).resolve()) + "/" for w in given}
    )

    counts = {"right": 0, "restore": 0, "patch": 0, "changed": 0, "missing": 0}
    patched = False
    workers = max((os.cpu_count() or 4) * 2, 4)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        for verdict, entry in pool.map(
            lambda e: judge(e, writable), state.get("entries", []), chunksize=256
        ):
            counts[verdict] += 1
            if a.dry_run or verdict not in ("restore", "patch"):
                continue
            recorded = int(entry["id"]["mod_time"])
            if verdict == "restore":
                st = os.lstat(entry["name"])
                os.utime(entry["name"], ns=(st.st_atime_ns, recorded), follow_symlinks=False)
            else:
                disk = os.lstat(entry["name"]).st_mtime_ns
                entry["id"]["mod_time"] = disk
                if "updated_time" in entry:
                    entry["updated_time"] = max(int(entry["updated_time"]), disk)
                patched = True

    if patched:
        subprocess.run(
            [a.siso, "fs", "import", "-C", str(out)],
            input=json.dumps(state).encode(),
            check=True,
        )
    print("siso-mtime-rescue: " + ", ".join(f"{v} {k}" for k, v in counts.items()))


if __name__ == "__main__":
    main()
