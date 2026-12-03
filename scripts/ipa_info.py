#!/usr/bin/env python3

import json
import os
import plistlib
import subprocess
import sys


def load_plist(path):
    with open(path, "rb") as f:
        return plistlib.load(f)


def entitlements_of(bundle):
    info = load_plist(os.path.join(bundle, "Info.plist"))
    exe = info.get("CFBundleExecutable")
    if not exe:
        return {}
    exe_path = os.path.join(bundle, exe)
    if not os.path.isfile(exe_path):
        return {}
    try:
        out = subprocess.run(["ldid", "-e", exe_path], capture_output=True, check=False).stdout
    except FileNotFoundError:
        sys.exit("ldid not found")
    out = out.strip()
    if not out:
        return {}
    end = out.find(b"</plist>")
    if end != -1:
        out = out[: end + len(b"</plist>")]
    try:
        ents = plistlib.loads(out)
    except Exception:
        return {}
    return ents if isinstance(ents, dict) else {}


def bundles(app):
    yield app
    for root, dirs, _ in os.walk(app):
        for d in sorted(dirs):
            if d.endswith(".appex"):
                yield os.path.join(root, d)


def main():
    app = sys.argv[1]
    info = load_plist(os.path.join(app, "Info.plist"))

    per_bundle = {}
    keys = set()
    for b in bundles(app):
        ents = entitlements_of(b)
        per_bundle[os.path.relpath(b, os.path.dirname(app))] = sorted(ents)
        keys.update(ents)

    privacy = {
        k: (v if v != "" else "No usage description provided by app's developer")
        for k, v in info.items()
        if k.startswith("NS") and k.endswith("UsageDescription")
    }

    json.dump(
        {
            "executable": info.get("CFBundleExecutable", ""),
            "bundleIdentifier": info.get("CFBundleIdentifier", ""),
            "version": info.get("CFBundleShortVersionString", ""),
            "minOSVersion": info.get("MinimumOSVersion", ""),
            "entitlements": sorted(keys),
            "entitlementsByBundle": per_bundle,
            "privacy": privacy,
        },
        sys.stdout,
        ensure_ascii=False,
    )


if __name__ == "__main__":
    main()
