#!/usr/bin/env python3
"""SHA-256 source asset change planner. Standard library only; never imports or deletes assets.
Snapshots are explicit, immutable receipts of successfully integrated source/config sets.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
from datetime import datetime, timezone

VERSION = 1

def scan(root):
    root = root.resolve()
    if not root.is_dir():
        raise ValueError(f"Missing source directory: {root}")
    files = {}
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise ValueError(f"Symlink not supported: {p}")
        if not p.is_file():
            continue
        h = hashlib.sha256()
        with p.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(block)
        files[p.relative_to(root).as_posix()] = h.hexdigest()
    return files

def diff(old, current):
    return {
        "added": sorted(current.keys() - old.keys()),
        "changed": sorted(p for p in current.keys() & old.keys() if current[p] != old[p]),
        "removed_review_only": sorted(old.keys() - current.keys()),
        "unchanged_count": sum(current[p] == old[p] for p in current.keys() & old.keys()),
    }

def read_state(path):
    if not path.is_file():
        return {"version": VERSION, "files": {}, "root": None, "recipe": None}
    state = json.loads(path.read_text(encoding="utf-8"))
    if state.get("version") != VERSION or not isinstance(state.get("files"), dict):
        raise ValueError("Invalid snapshot format")
    return state

def snapshot(path, state):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation: retain the previous approved snapshot instead of replacing it.
    with path.open("x", encoding="utf-8") as f:
        json.dump(state, f, indent=2, sort_keys=True)
        f.write("\n")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["plan", "record"])
    p.add_argument("--root", required=True, type=Path, help="One source folder, including its import recipes/configs")
    p.add_argument("--snapshot", required=True, type=Path, help="Existing approved baseline for plan; NEW receipt for record")
    p.add_argument("--recipe", required=True, help="Importer/settings version; change when import settings change")
    p.add_argument("--verified", action="store_true", help="Confirm actual UE import and validation succeeded before recording")
    a = p.parse_args()
    root = a.root.resolve()
    path = a.snapshot.resolve()
    if path == root or root in path.parents:
        p.error("Store snapshots outside source folder")
    current = scan(root)
    if a.mode == "plan":
        old = read_state(path)
        if old["root"] is not None and old["root"] != str(root):
            p.error("Snapshot belongs to another source root")
        result = diff(old["files"], current)
        recipe_changed = old["recipe"] != a.recipe
        result["recipe_changed"] = recipe_changed
        result["requires_revalidation"] = sorted(current) if recipe_changed else sorted(set(result["added"] + result["changed"]))
        result["scope"] = str(root)
        result["recipe"] = a.recipe
        result["warning"] = "Review dependencies, missing UE assets, existing approvals and settings; never auto-delete removed sources."
        print(json.dumps(result, indent=2))
    else:
        if not a.verified:
            p.error("Record only after successful local import and validation (--verified)")
        snapshot(path, {"version": VERSION, "root": str(root), "recipe": a.recipe,
                        "created_utc": datetime.now(timezone.utc).isoformat(), "files": current})
        print(f"Recorded {len(current)} verified source files: {path}")
if __name__ == "__main__":
    main()
