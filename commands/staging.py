# Staging and committing: add, rm, status, commit.

import os
import time

from color import K
from repo import die, getRepository, Repo

def expandPaths(repo : Repo, paths, index):

    out = []

    for path in paths:

        absolutePath = os.path.abspath(path)
        relativePath = os.path.relpath(absolutePath, repo.root).replace(os.sep, "/")

        # Running "knit add ." stages every file in the working directory.
        # So the prefix is "" and matches everything.

        if relativePath == ".":

            prefix = ""

        # Running "knit add abc/" stages every file in the abc directory.
        # So the prefix is "abc/" and matches only filepaths starting with that prefix.

        else:

            prefix = relativePath + "/"

        # If the user tries to stage a directory.

        if os.path.isdir(absolutePath):

            # Appends all filepaths in the working directory matched by the prefix.

            out += [f for f in repo.getWorkingFiles() if f.startswith(prefix)]

            # Appends all filepaths in the index matched by the prefix.
            # These filepaths cannot exist in the disc.

            out += [f for f in index if f.startswith(prefix) and not os.path.exists(os.path.join(repo.root, f))]

        # If the user tries to stage a filepath.

        elif os.path.exists(absolutePath):

            out.append(relativePath)

        # If the user tries to stage a path that does not exist.

        else:

            matches = [f for f in index if f == relativePath or f.startswith(relativePath + "/")]
            out += matches or [relativePath]

    return out



# Adds filepaths to the index.

def cmdAdd(args):

    repo = getRepository()
    index = repo.readIndex()

    for relativePath in expandPaths(repo, args.paths, index):

        fullPath = os.path.join(repo.root, relativePath)

        # If the filepath is not in the index, a new entry is created.
        # If the filepath is in the index, its hash is replaced.

        if os.path.isfile(fullPath):

            if repo.isIgnored(relativePath):

                continue

            with open(fullPath, "rb") as f:

                index[relativePath] = repo.writeObject("blob", f.read())

        # If the filepath is only in the index, its entry is removed.

        elif relativePath in index:

            del index[relativePath]

        # If the filepath is not on disc and not in the index, an error is thrown.

        else:

            die(f"pathspec '{relativePath}' did not match any files")

    # Update the index.

    repo.writeIndex(index)



# Removes filepaths and/or its entry from the index.

def cmdRemove(args):

    repo = getRepository()
    index = repo.readIndex()

    for p in args.paths:

        relativePath = os.path.relpath(os.path.abspath(p), repo.root).replace(os.sep, "/")

        # If the filepath is not in the index, an error is thrown.
        # If the filepath is in the index, its entry is removed.

        if relativePath not in index:
            die(f"pathspec '{p}' did not match any tracked files")

        del index[relativePath]

        # If the "--cached" flag is not provided, the filepath and its entry in the index is removed.
        # If the "--cached" flag is provided, only the filepath's entry in the index is removed.

        if not args.cached and os.path.exists(os.path.join(repo.root, relativePath)):
            os.remove(os.path.join(repo.root, relativePath))

        print(f"{K.CYAN}rm '{relativePath}'{K.RESET}")

    # Update the index.

    repo.writeIndex(index)




def cmdStatus(args):

    repo = getRepository()
    branch = repo.getBranchNameOfHEAD()

    print(f"{K.CYAN}On branch{K.RESET} {K.YELLOW}{branch}{K.RESET}" if branch else f"{K.CYAN}HEAD detached at{K.RESET} {K.YELLOW}{repo.getCommitHashOfHEAD()[:7]}{K.RESET}")

    # If HEAD does not point to a commit, no commits exist.

    if not repo.getCommitHashOfHEAD():

        print("\n\033[36mNo commits yet.\033[0m")

    staged, unstaged, untracked = repo.computeStatus()

    # If there are staged filepaths, display them.

    if any(staged.values()):

        print("\n\033[36mChanges to be committed:\033[0m")

        for label, key in (("new file", "new"), ("modified", "modified"), ("deleted", "deleted")):

            for p in sorted(staged[key]):

                print(f"\033[36m\t{label}:\033[0m   \033[33m{p}\033[0m")

    # If there are unstaged filepaths, display them.

    if any(unstaged.values()):

        print(f"\n{K.CYAN}Changes not staged for commit:{K.RESET}")

        for key in (f"modified", f"deleted"):

            for p in sorted(unstaged[key]):
                print(f"{K.CYAN}\t{key}{K.RESET}:   {K.YELLOW}{p}{K.RESET}")

    # If there are untracked filepaths, display them.

    if untracked:

        print("\nUntracked files:")

        for p in untracked:

            print(f"\t{p}")

    # If no new changes were made after the commit, there is nothing to commit.

    if not (any(staged.values()) or any(unstaged.values()) or untracked):

        print(f"{K.CYAN}Nothing to commit - working tree clean.{K.RESET}")



def cmdCommit(args):

    # Get the commit hash of HEAD.

    repo = getRepository()
    parentCommitHash = repo.getCommitHashOfHEAD()

    # Get the tree object of the current index.

    index = repo.readIndex()
    tree = repo.writeTree(index)

    # If the staging area is the same as it was when a commit was made.

    if parentCommitHash and repo.readCommit(parentCommitHash)["tree"] == tree:
        print(f"{K.CYAN}Nothing to commit, working tree clean.{K.RESET}")
        return

    # If the staging area is empty, and if there is no prior commit.

    if not index and not parentCommitHash:
        print(f"{K.CYAN}Nothing to commit (use {K.YELLOW}`knit add`{K.CYAN}){K.RESET}")
        return

    name = os.environ.get("KNIT_AUTHOR_NAME", "John Doe")
    email = os.environ.get("KNIT_AUTHOR_EMAIL", "john@example.com")
    timezone = time.strftime("%z") or "+0000"
    stamp = f"{int(time.time())} {timezone}"

    # Builds the commit metadata.

    lines = [f"tree {tree}"]

    if parentCommitHash:
        lines.append(f"parent {parentCommitHash}")

    lines += [f"author {name} <{email}> {stamp}",
              f"committer {name} <{email}> {stamp}",
              "",
              args.message,
              ""]

    # Builds the commit hash.

    commitHash = repo.writeObject("commit", "\n".join(lines).encode())

    branch = repo.getBranchNameOfHEAD()
    autoBranched = False

    if branch is None and parentCommitHash:

        # HEAD is detached, so a commit here would be reachable from nothing.
        # Create a branch for it instead, lengthening the name on a collision.

        length = 7
        branch = f"detached-{commitHash[:length]}"

        while repo.getCommitHashOfBranch(branch):
            length += 1
            branch = f"detached-{commitHash[:length]}"

        branchPath = repo.p("refs", "heads", branch)
        os.makedirs(os.path.dirname(branchPath), exist_ok=True)

        with open(branchPath, "w") as f:
            f.write(commitHash + "\n")

        # Re-attach HEAD to the new branch.

        with open(repo.p("HEAD"), "w") as f:
            f.write(f"ref: refs/heads/{branch}\n")

        autoBranched = True

    else:

        # Updates the commit hash that HEAD points to.

        repo.updateCommitHashOfHEAD(commitHash)

    # Displays the commit information.

    rootNote = " (root-commit)" if not parentCommitHash else ""
    print(f"{K.YELLOW}[{branch}{rootNote} {commitHash[:7]}]{K.RESET} {K.CYAN}{args.message.splitlines()[0]}{K.RESET}")

    if autoBranched:
        print(f"Committed on a detached HEAD, so branch '{branch}' was created for it.")
