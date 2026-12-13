# repo.py

**Role:** Core logic of Knit: the `Repo` class, the error helper `die`, and the constants. All reading and writing of the `.knit` folder goes through the `Repo` methods.

In this reference, "Exits" means the function calls `die()`, which prints a fatal error and ends the program with status 1.

## Constants

| Name          | Value         | Meaning                                            |
|---------------|---------------|----------------------------------------------------|
| `KNIT_DIR`    | `.knit`       | Name of the repository folder.                     |
| `IGNORE_FILE` | `.knitignore` | Name of the user-defined ignore file.              |
| `HASH_NAME`   | `sha256`      | Hash algorithm used.                               |
| `RAW_LEN`     | `32`          | Length of a raw (binary) SHA-256 digest in bytes.  |
| `HEX_LEN`     | `64`          | Length of a SHA-256 digest written in hexadecimal. |

## Module-level functions

### `die(msg)`

- **Purpose:** Central error handler. Prints a coloured `fatal:` message to standard error and terminates the program.
- **Input:** `msg` (str) – the error message to show.
- **Output:** Nothing is returned. The program exits with status 1.

### `findRoot(start=".")`

- **Purpose:** Finds the repository root by starting in a folder and moving up through its parent folders until one containing `.knit` is found.
- **Input:** `start` (str, optional) – folder to start searching from; defaults to the current working directory.
- **Output:** (str) the absolute path of the folder that contains `.knit`. Exits with "not a knit repository" if the top of the file system is reached without finding one.

### `getRepository()`

- **Purpose:** Convenience function used by almost every command to obtain a `Repo` object for the repository the user is currently inside.
- **Input:** None.
- **Output:** (Repo) a repository object whose root is the result of `findRoot()`. Exits if the current folder is not inside a repository.

## class `Repo`

Represents one repository.

### Setup and paths

#### `Repo.__init__(self, root)`

- **Purpose:** Constructor. Remembers where the project and its `.knit` folder are.
- **Input:** `root` (str) – absolute path of the project folder.
- **Output:** A `Repo` object with the attributes `root` (the project folder) and `knitdir` (`root/.knit`).

#### `Repo.p(self, *parts)`

- **Purpose:** Builds a path inside the `.knit` folder so that other methods do not have to join paths by hand.
- **Input:** `*parts` (str) – any number of path segments, e.g. `"refs"`, `"heads"`, `"main"`.
- **Output:** (str) the path `root/.knit/<parts...>`. Nothing is read or created.

### Object database

#### `Repo.writeObject(self, objectType, data)`

- **Purpose:** Stores an object (blob, tree or commit) in the object database. It builds the header, hashes header + data with SHA-256, compresses the result with zlib and saves it under `objects/<first 2 chars>/<remaining chars>`. If an object with the same hash already exists it is not written again (so identical content is stored once).
- **Input:** `objectType` (str) – `"blob"`, `"tree"` or `"commit"`; `data` (bytes) – the payload.
- **Output:** (str) the 64-character hexadecimal hash of the object. Side effect: creates the object file if needed.

#### `Repo.readObject(self, objectHash)`

- **Purpose:** Loads an object from the object database, decompresses it, splits off the header and checks that the stored length matches the real length.
- **Input:** `objectHash` (str) – a full hash or an abbreviated hash of at least 4 characters.
- **Output:** (tuple) `(objectType, payload)` where `objectType` is a str and `payload` is bytes. An `AssertionError` ("corrupt object") is raised if the length check fails; `resolveHashPrefix` may exit if the hash is unknown or ambiguous.

#### `Repo.resolveHashPrefix(self, hashPrefix)`

- **Purpose:** Expands an abbreviated hash to a full hash by looking for object files whose names start with the prefix.
- **Input:** `hashPrefix` (str) – a hash or the first few characters of one.
- **Output:** (str) the full 64-character hash. A 64-character input is returned unchanged. Exits if the prefix is shorter than 4 characters, matches no object, or matches more than one object.

### HEAD and branches

#### `Repo.getBranchNameOfHEAD(self)`

- **Purpose:** Tells which branch is currently checked out by reading HEAD.
- **Input:** None.
- **Output:** (str or None) the branch name if HEAD contains `ref: refs/heads/<name>`; `None` if HEAD is detached (contains a raw commit hash).

#### `Repo.getCommitHashOfHEAD(self)`

- **Purpose:** Finds the commit that HEAD currently refers to, whether HEAD is attached to a branch or detached.
- **Input:** None.
- **Output:** (str or None) the commit hash. `None` if the branch exists in HEAD but has no commits yet (for example, right after `init`).

#### `Repo.updateCommitHashOfHEAD(self, newCommitHash)`

- **Purpose:** Moves HEAD to a new commit. If HEAD is on a branch, the branch file is overwritten; if HEAD is detached, the HEAD file itself is overwritten.
- **Input:** `newCommitHash` (str) – the full hash of the commit to point at.
- **Output:** Nothing is returned. Side effect: rewrites the branch file or HEAD.

#### `Repo.getAllBranchNames(self)`

- **Purpose:** Lists every branch by walking through `.knit/refs/heads` (including sub-folders, so names such as `feature/login` are found).
- **Input:** None.
- **Output:** (list of str) branch names sorted alphabetically.

#### `Repo.getCommitHashOfBranch(self, name)`

- **Purpose:** Reads the commit hash a branch points to. Also used to test whether a branch exists.
- **Input:** `name` (str) – branch name.
- **Output:** (str or None) the commit hash stored in the branch file, or `None` if no such branch exists.

### Index (staging area)

#### `Repo.readIndex(self)`

- **Purpose:** Loads the staging area from `.knit/index`.
- **Input:** None.
- **Output:** (dict) mapping file path -> blob hash. An empty dictionary if the index file does not exist yet.

#### `Repo.writeIndex(self, index)`

- **Purpose:** Saves the staging area to `.knit/index` as sorted, indented JSON.
- **Input:** `index` (dict) – mapping file path -> blob hash.
- **Output:** Nothing is returned. Side effect: overwrites the index file.

### Trees and commits

#### `Repo.writeTree(self, index)`

- **Purpose:** Converts the flat index (a list of file paths) into a hierarchy of tree objects, one per directory, and stores them. Used by `commit` to record the folder structure. Contains an inner helper `build(entries)` that does the work recursively: it separates files in the current directory from files in subdirectories, builds the child trees first, sorts the entries, serializes them (`mode name\0 raw-hash`) and stores the result as a tree object.
- **Input:** `index` (dict) – mapping file path -> blob hash, with `/` separating folders.
- **Output:** (str) the hash of the root tree object.

#### `Repo.readTree(self, treeHash, prefix="")`

- **Purpose:** The reverse of `writeTree`. Reads a tree object and, recursively, all the trees below it, returning a flat list of every file.
- **Input:** `treeHash` (str) – hash of a tree object; `prefix` (str, optional) – path text added in front of each name, used internally when recursing into sub-folders.
- **Output:** (dict) mapping file path -> blob hash. Raises an `AssertionError` if the hash is not a tree.

#### `Repo.readCommit(self, commitHash)`

- **Purpose:** Reads a commit object and converts its text into a dictionary.
- **Input:** `commitHash` (str) – full or abbreviated hash of a commit.
- **Output:** (dict) with the keys `sha` (full hash), `tree`, `parents` (list of parent hashes, empty for the first commit), `author`, `committer` and `message`. Raises an `AssertionError` if the object is not a commit.

#### `Repo.getCommitTreeFiles(self, commitHash)`

- **Purpose:** Gets the complete list of files recorded in a commit.
- **Input:** `commitHash` (str or None) – a commit hash; `None` means "no commit".
- **Output:** (dict) mapping file path -> blob hash; an empty dictionary if `commitHash` is empty.

#### `Repo.isAncestor(self, ancestorCommitHash, descendantCommitHash)`

- **Purpose:** Checks whether one commit appears in the history of another, by walking backwards through the parents (all parents, so merge commits are handled). Used by `merge` to decide whether a fast-forward is possible.
- **Input:** `ancestorCommitHash` (str) – the commit to look for; `descendantCommitHash` (str) – the commit to start from.
- **Output:** (bool) `True` if the ancestor is found (a commit counts as its own ancestor), otherwise `False`.

#### `Repo.resolveReference(self, name)`

- **Purpose:** Turns a user-supplied name into a commit hash. It tries, in order: the word `HEAD`, a branch name, then a hash or hash prefix.
- **Input:** `name` (str) – `"HEAD"`, a branch name, or a full/abbreviated hash.
- **Output:** (str or None) the commit hash. Returns `None` for `HEAD` in a repository with no commits; exits if the name is not a branch and is not a valid or unique hash prefix.

### Ignoring and working files

#### `Repo.getIgnoredPatterns(self)`

- **Purpose:** Builds the list of patterns that Knit must ignore: always `.knit` and `.git`, plus every non-empty, non-comment line of `.knitignore` (trailing `/` removed).
- **Input:** None.
- **Output:** (list of str) ignore patterns.

#### `Repo.isIgnored(self, relativePath, patterns=None)`

- **Purpose:** Decides whether a path should be ignored. A path is ignored if the whole path, or any single folder/file name within it, matches a pattern (shell-style wildcards through `fnmatch`).
- **Input:** `relativePath` (str) – path relative to the project root using `/`; `patterns` (list, optional) – patterns to use; loaded with `getIgnoredPatterns()` if not given.
- **Output:** (bool) `True` if the path is ignored.

#### `Repo.getWorkingFiles(self)`

- **Purpose:** Lists every non-ignored file currently in the project folder. Ignored folders are skipped entirely so they are never searched.
- **Input:** None.
- **Output:** (list of str) relative file paths, sorted alphabetically.

#### `Repo.getFileBlobHash(self, relativePath)`

- **Purpose:** Calculates the blob hash of a file on disk without storing it. Used to compare the working folder against the index and the last commit.
- **Input:** `relativePath` (str) – path of the file relative to the project root.
- **Output:** (str) the 64-character blob hash of the file's current contents.

### Status and checkout

#### `Repo.computeStatus(self)`

- **Purpose:** Compares three states – the last commit (HEAD), the index and the working folder – to find out what has changed. It powers `status` and is used by `checkout` to detect local changes.
- **Input:** None.
- **Output:** (tuple) `(staged, unstaged, untracked)`:
    - `staged` – dict with lists `new`, `modified`, `deleted` (index compared with HEAD).
    - `unstaged` – dict with lists `modified`, `deleted` (working folder compared with the index).
    - `untracked` – sorted list of files that exist on disk but are not in the index.

#### `Repo.checkoutTree(self, oldFiles, newFiles)`

- **Purpose:** Updates the working folder when moving from one commit to another. Files that exist only in the old commit are deleted (and folders left empty are removed); every file in the new commit is written to disk with the content stored in its blob.
- **Input:** `oldFiles` (dict) – path -> blob hash of the commit being left; `newFiles` (dict) – path -> blob hash of the commit being entered.
- **Output:** Nothing is returned. Side effect: files and folders in the working directory are created, overwritten or deleted.

## Storage formats (written and read by this module)

- `.knit/HEAD` – either `ref: refs/heads/<branch>` or a raw commit hash (detached HEAD).
- `.knit/refs/heads/<branch>` – one file per branch containing a commit hash; names with `/` become sub-folders.
- `.knit/objects/<2 hex chars>/<62 hex chars>` – zlib-compressed objects. Each is stored as `<type> <payload length>` + null byte + payload, and the hash is the SHA-256 of that uncompressed byte string.
- `.knit/index` – JSON mapping file paths to blob hashes.
- **blob** – raw bytes of one file. **tree** – entries of `<mode> <name>` + null byte + 32-byte raw hash (mode `100644` = file, `40000` = subdirectory). **commit** – `tree <hash>`, optional `parent <hash>`, `author ...`, `committer ...`, a blank line, then the message.
