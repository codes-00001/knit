"""FastAPI backend for the Knit commit-graph viewer.

Reads a Knit repository through the existing Repo class (repo.py), read-only.
Run from the project root (the folder containing repo.py):

    KNIT_REPO=/path/to/your/knit/repo uvicorn server.main:app --reload
"""
import difflib
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from repo import KNIT_DIR, Repo

ROOT = os.path.abspath(os.environ.get("KNIT_REPO", "."))
MAX_DIFF_LINES = 300

app = FastAPI(title="Knit Visualizer")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["GET"], allow_headers=["*"])


def get_repo() -> Repo:
    if not os.path.isdir(os.path.join(ROOT, KNIT_DIR)):
        raise HTTPException(500, f"No Knit repository found at {ROOT}. Set KNIT_REPO.")
    return Repo(ROOT)


def safe(fn, *args):
    """Repo helpers call die() -> sys.exit(); turn that (and bad objects) into a 404."""
    try:
        return fn(*args)
    except (SystemExit, AssertionError, FileNotFoundError, ValueError):
        raise HTTPException(404, "Unknown or invalid object")


def parse_person(raw: str) -> dict:
    rest, stamp, tz = raw.rsplit(" ", 2)
    name, _, email = rest.partition(" <")
    return {"name": name, "email": email.rstrip(">"), "timestamp": int(stamp), "tz": tz}


def summarize(c: dict) -> dict:
    author = parse_person(c["author"])
    return {
        "sha": c["sha"],
        "short": c["sha"][:7],
        "parents": c["parents"],
        "summary": c["message"].splitlines()[0] if c["message"] else "",
        "author": author["name"],
        "timestamp": author["timestamp"],
    }


@app.get("/api/graph")
def graph():
    repo = get_repo()
    branches = [{"name": n, "sha": repo.getCommitHashOfBranch(n)} for n in repo.getAllBranchNames()]
    head_sha = repo.getCommitHashOfHEAD()
    head = {"branch": repo.getBranchNameOfHEAD(), "sha": head_sha}

    # Walk every commit reachable from a branch tip (or a detached HEAD).
    stack = [b["sha"] for b in branches if b["sha"]] + ([head_sha] if head_sha else [])
    commits = {}
    while stack:
        sha = stack.pop()
        if sha in commits:
            continue
        c = safe(repo.readCommit, sha)
        commits[sha] = summarize(c)
        stack.extend(c["parents"])

    return {"repo": os.path.basename(ROOT), "head": head, "branches": branches,
            "commits": sorted(commits.values(), key=lambda c: c["timestamp"])}


def blob_lines(repo: Repo, sha):
    if sha is None:
        return [], False
    data = repo.readObject(sha)[1]
    try:
        return data.decode("utf-8").splitlines(), False
    except UnicodeDecodeError:
        return [], True


def make_diff(repo: Repo, path, old, new):
    a, bin_a = blob_lines(repo, old)
    b, bin_b = blob_lines(repo, new)
    if bin_a or bin_b:
        return {"binary": True, "lines": [], "truncated": False}
    lines = list(difflib.unified_diff(a, b, f"a/{path}", f"b/{path}", lineterm="", n=3))[2:]
    return {"binary": False, "lines": lines[:MAX_DIFF_LINES], "truncated": len(lines) > MAX_DIFF_LINES}


@app.get("/api/commits/{sha}")
def commit_detail(sha: str):
    repo = get_repo()
    c = safe(repo.readCommit, sha)
    full = c["sha"]

    files = safe(repo.getCommitTreeFiles, full)
    parent_files = safe(repo.getCommitTreeFiles, c["parents"][0]) if c["parents"] else {}

    changes = []
    for path in sorted(set(files) | set(parent_files)):
        old, new = parent_files.get(path), files.get(path)
        if old == new:
            continue
        status = "added" if old is None else "deleted" if new is None else "modified"
        changes.append({"path": path, "status": status, "diff": make_diff(repo, path, old, new)})

    # Branches whose history contains this commit.
    contained_in = [n for n in repo.getAllBranchNames()
                    if (tip := repo.getCommitHashOfBranch(n)) and repo.isAncestor(full, tip)]

    return {
        **summarize(c),
        "message": c["message"],
        "tree": c["tree"],
        "author_info": parse_person(c["author"]),
        "committer_info": parse_person(c["committer"]),
        "file_count": len(files),
        "changes": changes,
        "branches": contained_in,
    }
