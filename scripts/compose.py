#!/usr/bin/env python3
"""Compose sing-box rule sets from rules/manifest.json.

Each manifest entry names its sources:
  geosite:<name>  upstream geo/geosite/<name>.json (MetaCubeX, built from v2fly)
  geoip:<name>    upstream geo/geoip/<name>.json
  local:<name>    rules/local/<name>.json (frozen snapshots and supplements kept in this repo)
Entries with "adguard" instead build an AdGuard-syntax rule set from filter-list URLs.

For every entry the script writes <name>.json (plain text, readable in the browser)
and <name>.srs (compiled). It stops without output on any error, so a bad upstream
never replaces the published rule sets.
"""
import argparse
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import time
import urllib.request

FIELDS_DOMAIN = ("domain", "domain_suffix", "domain_keyword", "domain_regex")
FIELDS_IP = ("ip_cidr",)
FIELDS = FIELDS_DOMAIN + FIELDS_IP
VERSION = 2  # sing-box >= 1.10 reads it; nothing here needs a newer format


def die(msg):
    print(f"::error::{msg}", file=sys.stderr)
    sys.exit(1)


def warn(msg):
    print(f"::warning::{msg}", file=sys.stderr)


def source_path(src, geo, local):
    kind, _, name = src.partition(":")
    if kind == "geosite":
        return os.path.join(geo, "geosite", name + ".json")
    if kind == "geoip":
        return os.path.join(geo, "geoip", name + ".json")
    if kind == "local":
        return os.path.join(local, name + ".json")
    die(f"unknown source kind: {src}")


def load_source(path):
    if not os.path.isfile(path):
        die(f"source missing: {path}")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    out = {k: set() for k in FIELDS}
    for rule in data.get("rules", []):
        extra = set(rule) - set(FIELDS)
        if extra:  # logical / invert / port rules cannot be merged by plain union
            die(f"{path}: unsupported rule keys {sorted(extra)}")
        for k, v in rule.items():
            out[k].update([v] if isinstance(v, str) else v)
    return out


def compose(name, entry, geo, local):
    acc = {k: set() for k in FIELDS}
    for src in entry["from"]:
        part = load_source(source_path(src, geo, local))
        for k in FIELDS:
            acc[k] |= part[k]
    for src in entry.get("exclude", []):
        part = load_source(source_path(src, geo, local))
        for k in FIELDS:
            acc[k] -= part[k]
    if entry.get("domain_only"):
        acc["ip_cidr"].clear()
    rules = []
    dom = {k: sorted(acc[k]) for k in FIELDS_DOMAIN if acc[k]}
    if dom:
        rules.append(dom)
    if acc["ip_cidr"]:
        rules.append({"ip_cidr": sorted(acc["ip_cidr"])})
    count = sum(len(v) for v in acc.values())
    return {"version": VERSION, "rules": rules}, count


def fetch(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "rules-builder"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001 - retried, then reported
            last = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"{url}: {last}")


def build_adguard(name, entry, out, sing_box):
    lines, seen = [], set()
    for url in entry["adguard"]["required"] + entry["adguard"].get("optional", []):
        try:
            text = fetch(url)
        except RuntimeError as e:
            if url in entry["adguard"]["required"]:
                die(f"{name}: required list failed: {e}")
            warn(f"{name}: optional list skipped: {e}")
            continue
        for ln in text.splitlines():
            ln = ln.strip()
            if ln and ln not in seen:
                seen.add(ln)
                lines.append(ln)
    txt = os.path.join(out, name + ".txt")
    with open(txt, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    srs = os.path.join(out, name + ".srs")
    r = subprocess.run([sing_box, "rule-set", "convert", "--type", "adguard", "--output", srs, txt],
                       capture_output=True, text=True)
    os.remove(txt)  # ~35 MB of filter text: too big to publish every day; the source URLs are in the manifest
    if r.returncode or not os.path.isfile(srs) or not os.path.getsize(srs):
        die(f"{name}: adguard convert failed: {r.stderr.strip()}")
    return len(lines)


def previous_count(prev, name):
    if not prev:
        return None
    path = os.path.join(prev, name + ".json")
    if not os.path.isfile(path):
        return None
    try:
        return sum(len(v) for v in load_source(path).values())
    except SystemExit:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--local", required=True)
    ap.add_argument("--geo", required=True, help="upstream geo/ directory")
    ap.add_argument("--out", required=True)
    ap.add_argument("--sing-box", default="sing-box")
    ap.add_argument("--prev", help="previously published rs/ directory, for the shrink check")
    ap.add_argument("--max-shrink", type=float, default=0.5,
                    help="fail when a rule set loses more than this fraction of its entries")
    a = ap.parse_args()

    with open(a.manifest, encoding="utf-8") as f:
        manifest = {k: v for k, v in json.load(f).items() if not k.startswith("_")}
    os.makedirs(a.out, exist_ok=True)

    report, to_compile, problems = [], [], []
    for name, entry in manifest.items():
        if "adguard" in entry:
            count = build_adguard(name, entry, a.out, a.sing_box)
        else:
            data, count = compose(name, entry, a.geo, a.local)
            path = os.path.join(a.out, name + ".json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.write("\n")
            to_compile.append(path)
        prev = previous_count(a.prev, name)
        if count < entry.get("min", 1):
            problems.append(f"{name}: {count} entries, expected at least {entry.get('min', 1)}")
        if prev and count < prev * (1 - a.max_shrink):
            problems.append(f"{name}: shrank from {prev} to {count} entries")
        report.append((name, prev, count))

    def compile_one(path):
        r = subprocess.run([a.sing_box, "rule-set", "compile", path, "-o", path[:-5] + ".srs"],
                           capture_output=True, text=True)
        return path, r.returncode, r.stderr.strip()

    with cf.ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as ex:
        for path, rc, err in ex.map(compile_one, to_compile):
            if rc:
                problems.append(f"{os.path.basename(path)}: compile failed: {err}")

    print(f"{'rule set':28} {'before':>8} {'now':>8}")
    for name, prev, count in report:
        print(f"{name:28} {prev if prev is not None else '-':>8} {count:>8}")
    if problems:
        for p in problems:
            print(f"::error::{p}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
