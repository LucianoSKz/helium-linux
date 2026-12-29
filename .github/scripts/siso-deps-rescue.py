#!/usr/bin/env python3
"""Sync legacy Ninja deps log mtimes with the restored build tree.

siso falls back to the legacy `# ninjadeps` format when .siso_deps was absent
on the first build. That format validates outputs by exact nanosecond mtime,
so any cache round-trip that changes mtimes makes every recorded edge stale.
Rewrite the recorded mtimes to match the files currently on disk.
"""

import argparse
import os
import pathlib
import struct
import sys

SIGNATURE = b"# ninjadeps\n"
VERSION = 4


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deps", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    deps = pathlib.Path(a.deps)
    if not deps.exists():
        print("siso-deps-rescue: no .siso_deps; skipping")
        return
    data = bytearray(deps.read_bytes())
    if not data.startswith(SIGNATURE):
        if data.startswith(b"# siso_deps\n"):
            print("siso-deps-rescue: new deps log format; skipping")
            return
        sys.exit("siso-deps-rescue: unknown .siso_deps format")
    if len(data) < len(SIGNATURE) + 4:
        sys.exit("siso-deps-rescue: truncated .siso_deps header")
    version = struct.unpack_from("<i", data, len(SIGNATURE))[0]
    if version != VERSION:
        sys.exit(f"siso-deps-rescue: unsupported legacy version {version}")

    out_dir = pathlib.Path(a.out_dir).resolve()
    src_dir = out_dir.parent.parent
    offset = len(SIGNATURE) + 4
    paths = []
    records = 0
    updated = 0
    missing = 0
    while offset < len(data):
        if offset + 4 > len(data):
            sys.exit(f"siso-deps-rescue: truncated record header at {offset}")
        header = struct.unpack_from("<I", data, offset)[0]
        is_deps = bool(header & 0x80000000)
        size = header & 0x07FFFFFF
        payload = offset + 4
        if payload + size > len(data):
            sys.exit(f"siso-deps-rescue: truncated record at {offset}")
        if is_deps:
            if size < 12 or size % 4:
                sys.exit(f"siso-deps-rescue: bad deps record size {size} at {offset}")
            out_id = struct.unpack_from("<i", data, payload)[0]
            if 0 <= out_id < len(paths):
                rel = paths[out_id]
                full = out_dir / rel
                if not full.exists():
                    full = src_dir / rel
                try:
                    mtime = os.stat(full).st_mtime_ns
                except FileNotFoundError:
                    missing += 1
                else:
                    old_lo, old_hi = struct.unpack_from("<II", data, payload + 4)
                    new_lo = mtime & 0xFFFFFFFF
                    new_hi = (mtime >> 32) & 0xFFFFFFFF
                    if (new_lo, new_hi) != (old_lo, old_hi):
                        if not a.dry_run:
                            struct.pack_into("<II", data, payload + 4, new_lo, new_hi)
                        updated += 1
            records += 1
        else:
            if size < 4:
                sys.exit(f"siso-deps-rescue: bad path record size {size} at {offset}")
            raw = bytes(data[payload : payload + size - 4])
            for _ in range(3):
                if raw.endswith(b"\0"):
                    raw = raw[:-1]
            paths.append(raw.decode("utf-8", errors="surrogateescape"))
        offset = payload + size

    if updated and not a.dry_run:
        tmp = deps.with_name(deps.name + ".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, deps)
    print(
        f"siso-deps-rescue: {records} records, {len(paths)} paths, "
        f"{updated} mtimes updated, {missing} missing"
    )


if __name__ == "__main__":
    main()
