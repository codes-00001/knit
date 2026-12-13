# Inspecting history and changes: log.

import time

from color import K
from repo import die, getRepository, Repo


# Takes a commit dictionary and formats it as a string.

def formatCommit(commit, full=True):

    out = [f"{K.CYAN}Commit{K.RESET}: {K.GREEN}{commit['sha']}{K.RESET}"]

    # If the commit is a merge commit, append the merge line.

    if len(commit["parents"]) > 1:

        out.append("Merge: " + " ".join(p[:7] for p in commit["parents"]))

    # Gets the timestamp, timezone, author and date.

    timestamp, timezone = commit["author"].rsplit(" ", 2)[-2:]
    author = commit["author"].rsplit(" ", 2)[0]
    date = time.strftime("%a %b %d %H:%M:%S %Y", time.localtime(int(timestamp)))

    # Appends all the information, then returns the formatted result.

    out += [f"{K.CYAN}Author:{K.RESET}\t{K.YELLOW}{author}{K.RESET}",
            f"{K.CYAN}Date:{K.RESET}\t{K.YELLOW}{date} {timezone}{K.RESET}", ""]

    out += ["    " + l for l in commit["message"].splitlines()]

    return "\n".join(out)


def cmdLog(args):

    repo : Repo = getRepository()
    sha = repo.resolveReference(args.rev) if args.rev else repo.getCommitHashOfHEAD()

    # If there is no commit, an error is thrown.

    if not sha:

        die("Your current branch has no commits yet")


    count = 0

    while sha and (args.n is None or count < args.n):

        commit = repo.readCommit(sha)

        if args.oneline:

            print(f"{K.YELLOW}{sha[:7]}{K.RESET} {K.CYAN}{commit['message'].splitlines()[0]}{K.RESET}")

        else:

            print(formatCommit(commit) + "\n")

        sha = commit["parents"][0] if commit["parents"] else None
        count += 1