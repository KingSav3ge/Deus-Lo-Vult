#!/usr/bin/env python3
"""Add descr_names keys for characters moved between existing factions (transfer.json)."""
import sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))
from apply_royal_families import apply_descr_names
WANT = {"novgorod": {"characters": {"Vladimir"}, "surnames": {"Svyatoslavich"}, "women": set()}}
p = sys.argv[1]
raw = open(p, "rb").read().decode("latin-1")
nl = "\r\n" if "\r\n" in raw else "\n"
t, added = apply_descr_names(raw.replace("\r\n", "\n"), WANT)
open(p, "wb").write(t.replace("\n", nl).encode("latin-1"))
print("descr_names moved-character keys added:", added)
