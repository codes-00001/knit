# commands/staging.py

**Role:** Commands that manage the staging area and create commits: `add`, `remove`, `status` and `commit`.

Each command function receives `args`, the object produced by argparse in cli.py. "Exits" means the function calls `die()` (see [repo.md](../repo.md)), which prints a fatal error and ends the program with status 1.

## `expandPaths(repo, paths, index)`

- **Purpose:** Helper for `add`. Converts the paths typed by the user into a list of individual file paths relative to the project root. A folder (or `.`) is expanded into all non-ignored files inside it, plus tracked files in it that no longer exist on disk so that their deletion can be staged. A file is kept as it is. A path that does not exist is matched against the index, so deleted tracked files can still be staged by name.
- **Input:** `repo` (Repo) – the repository; `paths` (list of str) – paths typed by the user; `index` (dict) – the current index.
- **Output:** (list of str) relative file paths using `/` as the separator. A path that matches nothing is returned unchanged (so that `cmdAdd` can report it).

## `cmdAdd(args)`

- **Purpose:** Implements `knit add`. For each expanded path: an existing, non-ignored file is stored as a blob and its hash is written into the index (creating or updating the entry); a path that only exists in the index has its entry removed (staging a deletion); ignored files are skipped silently.
- **Input:** `args.paths` (list of str) – one or more files or folders.
- **Output:** Prints nothing on success. Side effects: blob objects are written and `.knit/index` is updated. Exits with "pathspec '<path>' did not match any files" if a path is on disk nowhere and not in the index.

## `cmdRemove(args)`

- **Purpose:** Implements `knit remove`. Removes tracked files from the index, and from disk too unless `--cached` is given.
- **Input:** `args.paths` (list of str) – tracked files; `args.cached` (bool) – `--cached` flag.
- **Output:** Prints `rm '<path>'` for each file removed. Side effects: index updated; files deleted from disk when `--cached` is not used. Exits with "did not match any tracked files" if a path is not in the index.

## `cmdStatus(args)`

- **Purpose:** Implements `knit status`. Reports the state of the repository using `Repo.computeStatus`.
- **Input:** `args` – no attributes used.
- **Output:** Prints, in order:
    1. the current branch (or `HEAD detached at <7-char hash>`);
    2. `No commits yet.` if applicable;
    3. Changes to be committed (new file / modified / deleted);
    4. Changes not staged for commit (modified / deleted);
    5. Untracked files;

  or `Nothing to commit - working tree clean.` when there is nothing to report.

## `cmdCommit(args)`

- **Purpose:** Implements `knit commit`. Writes the index as a tree, builds a commit object that points to that tree and to the previous commit (the parent), and moves the current branch to it. If HEAD is detached, a new branch named `detached-<hash>` is created automatically so the commit is not lost, and HEAD is attached to it.
- **Input:** `args.message` (str) – the commit message. Author name and email are taken from `KNIT_AUTHOR_NAME` and `KNIT_AUTHOR_EMAIL` (defaults `John Doe`, `john@example.com`); the time is the current time and time zone.
- **Output:** Prints `[<branch> (root-commit) <7-char hash>] <first line of message>` (the `(root-commit)` note appears only for the first commit). On a detached HEAD it also prints a line stating which branch was created. Prints `Nothing to commit, working tree clean` if the staged tree equals the last commit's tree, or ``Nothing to commit (use `knit add`)`` if nothing is staged and there are no commits.