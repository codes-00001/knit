# Knit – Documentation

Knit is a small, Git-inspired version control system written in pure Python (standard library only). Version 0.1.0 · requires Python 3.11 or newer.

## Per-file documentation

| Python file             | Documentation                                  |
|-------------------------|------------------------------------------------|
| `pygit.py`              | None                                           |
| `cli.py`                | None                                           |
| `repo.py`               | [repo.md](repo.md)                             |
| `color.py`              | None                                           |
| `commands/__init__.py`  | None                                           |
| `commands/plumbing.py`  | [commands/plumbing.md](commands/plumbing.md)   |
| `commands/staging.py`   | [commands/staging.md](commands/staging.md)     |
| `commands/history.py`   | [commands/history.md](commands/history.md)     |
| `commands/branching.py` | [commands/branching.md](commands/branching.md) |

---

## 1. User Guide

### 1.1 What Knit does

Knit tracks the history of the files in a project folder. You can stage files, save snapshots of them (commits), view the history, create branches, switch between branches or commits, and fast-forward merge one branch into another. It uses the same object model as Git (blob, tree and commit objects that are content-addressed and zlib-compressed), but hashes them with SHA-256 instead of SHA-1. Everything is stored in a hidden `.knit` folder inside the project.

### 1.2 Installation and running

Requirements: Python 3.11+. No third-party packages are needed.

There are two ways to run Knit:

- **Without installing:** run the entry script directly from the source folder, for example `python pygit.py status`. Use the full path to `pygit.py` if you are working in a different folder.
- **Installed:** run `pip install .` from the folder that contains `pyproject.toml`. This creates a `knit` command, so you can type `knit status` from anywhere.

In this documentation the command is written as `knit <command>`. If you did not install it, replace `knit` with `python pygit.py`.

### 1.3 Project layout

- `pygit.py` – entry script; calls `cli.main()`.
- `cli.py` – builds the argument parser and maps each command name to its function.
- `repo.py` – core logic: the `Repo` class, the error helper `die`, and constants.
- `color.py` – ANSI colour codes used when printing.
- `commands/` – one module per command group:
    - `plumbing.py` – init, get-hash, get-object, get-index
    - `staging.py` – add, remove, status, commit
    - `history.py` – log
    - `branching.py` – branch, checkout, merge
    - `__init__.py` – exposes every command function to `cli.py`

### 1.4 Quick start

```
mkdir demo
cd demo
knit init
echo "hello" > a.txt
knit status
knit add a.txt
knit commit -m "first commit"
knit log
knit branch feature
knit checkout feature
```

1. `knit init` creates the `.knit` folder and sets the current branch to `main`.
2. `knit status` shows `a.txt` as untracked.
3. `knit add a.txt` stages the file; `knit commit -m` saves a snapshot of everything staged.
4. `knit log` lists the commits, newest first.
5. `knit branch feature` creates a branch at the current commit; `knit checkout feature` switches to it.

### 1.5 Command reference

| Command    | Syntax                              | What it does                                                                                                                                     |
|------------|-------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------|
| init       | `knit init [path]`                  | Creates an empty Knit repository in `path` (default: current folder).                                                                            |
| add        | `knit add <paths...>`               | Stages files or whole folders (`knit add .` stages everything). Also stages deletions of tracked files.                                          |
| remove     | `knit remove [--cached] <paths...>` | Unstages tracked files and deletes them from disk. With `--cached`, the files stay on disk.                                                      |
| status     | `knit status`                       | Shows the current branch, staged changes, unstaged changes and untracked files.                                                                  |
| commit     | `knit commit -m "message"`          | Saves the staged files as a new commit.                                                                                                          |
| log        | `knit log [rev] [--oneline] [-n N]` | Shows commit history from `rev` (default: HEAD), newest first.                                                                                   |
| branch     | `knit branch [name]`                | With no name, lists branches (current one marked `*`). With a name, creates a branch at the current commit.                                      |
| checkout   | `knit checkout [-b] [-f] <target>`  | Switches to a branch or commit. `-b` creates the branch first. `-f` discards local changes that would be overwritten.                            |
| merge      | `knit merge <branch>`               | Fast-forward merges `<branch>` into the current branch.                                                                                          |
| get-index  | `knit get-index`                    | Lists every file in the index with its blob hash.                                                                                                |
| get-hash   | `knit get-hash <file>`              | Prints the blob hash a file would have.                                                                                                          |
| get-object | `knit get-object [-t \| -s] <hash>` | Shows an object. `-t` prints its type, `-s` prints its size, no flag prints its content. Abbreviated hashes (4 or more characters) are accepted. |

Errors are printed to standard error in the form `fatal: <message>` and the program exits with status 1.

### 1.6 Ignoring files

Create a file named `.knitignore` in the project root with one pattern per line (shell-style wildcards such as `*.log` or `build/`). Lines starting with `#` are comments. The `.knit` and `.git` folders are always ignored. Ignored files do not appear as untracked and are skipped by `knit add`.

### 1.7 Layout of the .knit folder

- `.knit/HEAD` – either `ref: refs/heads/<branch>` (on a branch) or a raw commit hash (detached HEAD).
- `.knit/refs/heads/<branch>` – one file per branch, containing the commit hash the branch points to. Branch names containing `/` become sub-folders.
- `.knit/objects/<2 hex chars>/<62 hex chars>` – every stored object, zlib-compressed. The first two characters of the SHA-256 hash are the folder name and the remaining characters are the file name.
- `.knit/index` – the staging area, stored as JSON mapping file paths to blob hashes.

### 1.8 Object formats

Every object is stored as `<type> <payload length>` + a null byte + the payload, then compressed. The hash is the SHA-256 of that uncompressed byte string.

- **blob** – the raw bytes of one file.
- **tree** – a list of entries, each written as `<mode> <name>` + a null byte + the 32-byte raw hash. Mode `100644` is a file and `40000` is a subdirectory (another tree).
- **commit** – lines `tree <hash>`, optional `parent <hash>`, `author ...`, `committer ...`, a blank line, then the commit message.

---

## 2. Notes

- Only fast-forward merges are supported; there is no conflict resolution.
- `log` follows the first parent only, so side branches of a merge commit are not listed.
- All files are recorded with mode `100644`; executable bits and symbolic links are not tracked.
- Empty folders are not tracked, as in Git, because only files are stored in the index.
