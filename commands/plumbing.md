# commands/plumbing.py

**Role:** Low-level commands: `init`, `get-hash`, `get-object` and `get-index`.

Each function receives `args`, the object produced by argparse in cli.py. "Exits" means the function calls `die()` (see [repo.md](../repo.md)), which prints a fatal error and ends the program with status 1.

## `cmdInit(args)`

- **Purpose:** Implements `knit init`. Creates the `.knit` folder with `objects/` and `refs/heads/` and a `HEAD` file pointing at `refs/heads/main`.
- **Input:** `args.path` (str) – folder to initialise; defaults to `.`.
- **Output:** Prints `Initialized empty Knit repository in <path>/.knit`. If `.knit` already exists nothing is changed and `Reinitialized existing knit repository in <path>/.knit` is printed.

## `cmdGetHash(args)`

- **Purpose:** Implements `knit get-hash`. Shows the blob hash that a file would be given, without storing anything.
- **Input:** `args.file` (str) – path to a regular file.
- **Output:** Prints the 64-character hash. Exits with "is not a regular file" if the path is not a file.

## `cmdGetObject(args)`

- **Purpose:** Implements `knit get-object`. Inspects any stored object. With `-t` it shows the type, with `-s` the payload size. With no flag it shows a tree as a readable list of entries, and any other object (blob or commit) as text.
- **Input:** `args.sha` (str) – full or abbreviated hash; `args.type` (bool) – `-t` flag; `args.size` (bool) – `-s` flag. `-t` and `-s` cannot be used together.
- **Output:**
    - `-t`: `The supplied hash belongs to a <type>.`
    - `-s`: `The payload length is <n>.`
    - Tree: one line per entry with its mode, whether it is a tree/directory or blob/file, its name and its hash.
    - Otherwise: the decoded content of the object.
    - Exits if the hash is unknown, too short or ambiguous.

## `cmdGetIndex(args)`

- **Purpose:** Implements `knit get-index`. Shows what is currently staged.
- **Input:** `args` – no attributes used.
- **Output:** Prints a header line, then one line per indexed file (sorted by path) showing the mode (always `100644`), the file path and its blob hash.
