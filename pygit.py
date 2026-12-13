#!/usr/bin/env python3
"""Knit - a small remake of Git in pure Python (standard library only).

Uses Git's real object model: SHA-256 content-addressed, zlib-compressed objects
(blob / tree / commit) stored under .knit/objects, branches as files under
.knit/refs/heads, and a HEAD pointer.

Commands:
  init, add, remove, status, commit, log, branch, checkout,
  merge (fast-forward), get-index, get-hash, get-object
"""
from cli import main

if __name__ == "__main__":
    main()
