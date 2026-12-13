# commands/history.py

**Role:** Commit history display: the `log` command.

Functions receive `args` from cli.py where noted. "Exits" means the function calls `die()` (see [repo.md](../repo.md)), which prints a fatal error and ends the program with status 1.

## `formatCommit(commit, full=True)`

- **Purpose:** Turns a commit dictionary into the multi-line, coloured text shown by `knit log`: the hash, a `Merge:` line for commits with more than one parent, the author, the date and the indented message. (The `full` parameter is accepted but not currently used.)
- **Input:** `commit` (dict) – as returned by `Repo.readCommit`; `full` (bool, optional).
- **Output:** (str) the formatted text, without a trailing newline.

## `cmdLog(args)`

- **Purpose:** Implements `knit log`. Starts at a commit and follows the first-parent chain back to the first commit, printing each one.
- **Input:** `args.rev` (str or None) – branch name, `HEAD` or hash to start from (default: `HEAD`); `args.oneline` (bool) – `--oneline` flag; `args.n` (int or None) – `-n` maximum number of commits to show.
- **Output:** Prints commits newest first. In normal mode each commit is shown in full followed by a blank line; with `--oneline`, only the 7-character hash and the first line of the message are shown. Exits with "Your current branch has no commits yet" if there is nothing to show, or if `rev` cannot be resolved.

## Note
- `log` follows the first parent only, so side branches of a merge commit are not listed.
