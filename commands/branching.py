# Branching commands: branch, merge, checkout.

import os
import sys

from color import K
from repo import die, getRepository



# Creates or lists branches.

def cmdBranch(args):

    repo = getRepository()

    # If the name argument is provided, a new branch is created.
    # If the name argument is not provided, a list of all branch names is displayed.

    if args.name:

        commitHash = repo.getCommitHashOfHEAD()

        # If there are no commits yet, an error is thrown.

        if not commitHash:

            die("cannot create a branch before the first commit")

        # If a branch name already exists, an error is thrown.

        if repo.getCommitHashOfBranch(args.name):

            die(f"a branch named '{args.name}' already exists")


        # Build the path to the branch reference file and write to it the current commit's hash.

        path = repo.p("refs", "heads", args.name)

        os.makedirs(os.path.dirname(path), exist_ok=True)

        with open(path, "w") as f:

            f.write(commitHash + "\n")

        return

    # Prints the name of every branch.
    # The asterisk * denotes that this is the branch the user is currently on.

    current = repo.getBranchNameOfHEAD()

    for branch in repo.getAllBranchNames():

        print(("* " if branch == current else "  ") + branch)



def cmdCheckout(args):

    repo = getRepository()
    oldCommitHashOfHead = repo.getCommitHashOfHEAD()
    oldFiles = repo.getCommitTreeFiles(oldCommitHashOfHead)

    if args.create:
        commit = oldCommitHashOfHead
        if not commit:
            die("cannot create a branch before the first commit")
        path = repo.p("refs", "heads", args.target)
        if os.path.exists(path):
            die(f"a branch named '{args.target}' already exists")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(commit + "\n")

    target = args.target
    is_branch = repo.getCommitHashOfBranch(target) is not None
    commit = repo.getCommitHashOfBranch(target) if is_branch else repo.resolveHashPrefix(target)
    repo.readCommit(commit)  # validate

    if not args.force:
        staged, unstaged, _ = repo.computeStatus()
        dirty = set(staged["new"] + staged["modified"] + staged["deleted"]
                    + unstaged["modified"] + unstaged["deleted"])
        new_files = repo.getCommitTreeFiles(commit)
        conflicts = sorted(p for p in dirty if oldFiles.get(p) != new_files.get(p))
        if conflicts:
            print("error: local changes would be overwritten by checkout:", file=sys.stderr)
            for p in conflicts:
                print(f"\t{p}", file=sys.stderr)
            print("Commit your changes or use --force.", file=sys.stderr)
            sys.exit(1)

    new_files = repo.getCommitTreeFiles(commit)
    repo.checkoutTree(oldFiles, new_files)
    repo.writeIndex(new_files)
    with open(repo.p("HEAD"), "w") as f:
        f.write(f"ref: refs/heads/{target}\n" if is_branch else commit + "\n")
    print(f"Switched to branch '{target}'" if is_branch else f"HEAD is now at {commit[:7]} (detached)")


# Performs a fast-forward merge.
# A fast-forwad merge is when you merge one branch into another
# and the target branch has no new commits since the source branch was created.

def cmdMerge(args):

    repo = getRepository()

    head = repo.getCommitHashOfHEAD()
    other = repo.getCommitHashOfBranch(args.branch)

    # If the target branch does not exist, an error is thrown.

    if not other:

        die(f"'{args.branch}' is not a branch")

    #

    if head == other or repo.isAncestor(other, head):

        print(f"{K.CYAN}Already up to date.{K.RESET}")
        return

    # If the merge is a three-way merge (trying to combine 2 diverging branches),
    # an error is thrown.

    if head and not repo.isAncestor(head, other):

        die("not a fast-forward; Knit only supports fast-forward merges")

    # Get all files from each branch.

    oldFiles = repo.getCommitTreeFiles(head)
    newFiles = repo.getCommitTreeFiles(other)

    # Updates the working directory.

    repo.checkoutTree(oldFiles, newFiles)

    # Updates the entries inside the index.

    repo.writeIndex(newFiles)

    # Move target branch pointer to that active branch pointer.

    repo.updateCommitHashOfHEAD(other)

    print(f"Fast-forward to {other[:7]}")