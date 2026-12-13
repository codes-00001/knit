# commands/branching.py

**Role:** Branch commands: `branch`, `checkout` and `merge`.

All functions receive `args`, the object produced by argparse in cli.py. The attributes used are listed under *Input*. "Exits" means the function calls `die()` (see [repo.md](../repo.md)), which prints a fatal error and ends the program with status 1.

## `cmdBranch(args)`

- **Purpose:** Implements `knit branch`. With a name it creates a new branch pointing at the current commit; without a name it lists all branches.
- **Input:** `args.name` (str or None) – name of the branch to create. Names containing `/` (e.g. `feature/login`) are allowed.
- **Output:** Creating a branch prints nothing and writes `.knit/refs/heads/<name>`. Listing prints one branch per line, with `* ` in front of the current branch and two spaces in front of the others. Exits if there is no commit yet ("cannot create a branch before the first commit") or if the branch already exists.

## `cmdCheckout(args)`

- **Purpose:** Implements `knit checkout`. Switches the working folder, the index and HEAD to a branch or a commit. With `-b` the branch is created at the current commit first. Unless `--force` is given, it refuses to run if uncommitted changes would be lost. If the target is a branch, HEAD is attached to it; if the target is a commit hash, HEAD becomes detached.
- **Input:** `args.target` (str) – branch name, or full/abbreviated commit hash; `args.create` (bool) – `-b` flag; `args.force` (bool) – `-f` / `--force` flag.
- **Output:** Prints `Switched to branch '<name>'` or `HEAD is now at <7-char hash> (detached)`. Side effects: files in the working folder are added, changed or removed; the index is replaced with the target commit's files; HEAD is rewritten. If local changes conflict, an error listing the files is printed to standard error and the program exits with status 1. Also exits if `-b` is used with no commits or an existing branch name, or if the target cannot be resolved.

## `cmdMerge(args)`

- **Purpose:** Implements `knit merge`. Performs a fast-forward merge: the current branch is simply moved forward to the commit of the other branch. Merges that need a real three-way merge are rejected.
- **Input:** `args.branch` (str) – name of the branch to merge into the current one.
- **Output:** Prints `Already up to date.` if the other branch is the same as, or behind, the current commit; otherwise prints `Fast-forward to <7-char hash>`. Side effects: working folder, index and the current branch/HEAD are updated. Exits if the name is not a branch ("is not a branch") or if the histories have diverged ("not a fast-forward").

## Note

- Only fast-forward merges are supported; there is no conflict resolution.
