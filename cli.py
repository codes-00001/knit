import argparse

import commands as c


def build_parser():
    ap = argparse.ArgumentParser(prog="knit", description="A tiny Git remake in Python")
    sub = ap.add_subparsers(dest="cmd", required=True)

    # Staging commands.

    s = sub.add_parser("add",       help = "Stages files to the index."); s.add_argument("paths", nargs="+"); s.set_defaults(fn=c.cmdAdd)
    s = sub.add_parser("remove",    help = "Remove files from the index (and disc)."); s.add_argument("--cached", action="store_true"); s.add_argument("paths", nargs="+"); s.set_defaults(fn=c.cmdRemove)
    s = sub.add_parser("status",    help = "Displays working tree status."); s.set_defaults(fn=c.cmdStatus)
    s = sub.add_parser("commit",    help = "Creates a commit."); s.add_argument("-m", "--message", required=True); s.set_defaults(fn=c.cmdCommit)

    # Logging command.

    s = sub.add_parser("log",       help="Displays commit history"); s.add_argument("rev", nargs="?"); s.add_argument("--oneline", action="store_true"); s.add_argument("-n", type=int); s.set_defaults(fn=c.cmdLog)

    # Branching commands.

    s = sub.add_parser("branch",    help = "Lists or creates branches."); s.add_argument("name", nargs="?"); s.set_defaults(fn=c.cmdBranch)
    s = sub.add_parser("checkout",  help = "Switch between branches or commits."); s.add_argument("-b", dest="create", action="store_true"); s.add_argument("-f", "--force", action="store_true"); s.add_argument("target"); s.set_defaults(fn=c.cmdCheckout)
    s = sub.add_parser("merge",     help = "fast-forward merge a branch"); s.add_argument("branch"); s.set_defaults(fn=c.cmdMerge)

    # Plumbing commands.

    s = sub.add_parser("init",      help = "Creates an empty Knit repository."); s.add_argument("path", nargs="?", default="."); s.set_defaults(fn=c.cmdInit)
    s = sub.add_parser("get-index", help = "Lists files in the index."); s.set_defaults(fn=c.cmdGetIndex)
    s = sub.add_parser("get-hash",  help = "Displays the hash of a given file."); s.add_argument("file"); s.set_defaults(fn=c.cmdGetHash)
    s = sub.add_parser("get-object",help = "Displays the object of a given hash."); g = s.add_mutually_exclusive_group(); g.add_argument("-t", dest="type", action="store_true"); g.add_argument("-s", dest="size", action="store_true"); s.add_argument("sha"); s.set_defaults(fn=c.cmdGetObject)

    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.fn(args)
