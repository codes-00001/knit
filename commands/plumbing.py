# Low-level commands: init, get-hash, get-object, get-index.

import hashlib
import os
import sys

from color import K
from repo import KNIT_DIR, RAW_LEN, getRepository, die


# Initializes a Knit repository.

def cmdInit(args):

    root = os.path.abspath(args.path)
    pathToKnitRepository = os.path.join(root, KNIT_DIR)

    # If the repository already exists, do nothing.

    if os.path.exists(pathToKnitRepository):

        print(f"{K.CYAN}Reinitialized existing Knit repository in{K.RESET} {K.YELLOW}{pathToKnitRepository}{K.RESET}")
        return

    # If the repository does not exist, initialize it.

    for directories in ("objects", os.path.join("refs", "heads")):

        # Make .knit/refs/heads/ and .knit/objects/.

        os.makedirs(os.path.join(pathToKnitRepository, directories))

    # Make .knit/HEAD.

    with open(os.path.join(pathToKnitRepository, "HEAD"), "w") as f:

        f.write("ref: refs/heads/main\n")

    print(f"{K.CYAN}Initialized empty Knit repository in{K.RESET} {K.YELLOW}{pathToKnitRepository}{K.RESET}")



# Displays the blob hash of a given filepath.

def cmdGetHash(args):

    if not os.path.isfile(args.file):

        die(f"'{args.file}' is not a regular file")

    with open(args.file, "rb") as f:

        data = f.read()

    blobHash = hashlib.sha256(f"blob {len(data)}".encode() + b"\x00" + data).hexdigest()

    print(f"{K.YELLOW}{blobHash}{K.RESET}")



# Displays information about an object, given its hash.

def cmdGetObject(args):

    repo = getRepository()
    objectType, objectPayload = repo.readObject(args.sha)

    # If the "-t" flag is provided, display the object type.

    if args.type:

        print(f"{K.CYAN}The supplied hash belongs to a{K.RESET} {K.YELLOW}{objectType}{K.RESET}")

    # If the "-s" flag is provided, display the payload length.

    elif args.size:

        print(f"{K.CYAN}The payload length is{K.RESET} {K.YELLOW}{len(objectPayload)}{K.RESET}")

    # If no flag is provided, and the object type is a tree, display details about objects inside.

    elif objectType == "tree":

        i = 0

        while i < len(objectPayload):

            spaceIndex = objectPayload.index(b" ", i)
            nullByteIndex = objectPayload.index(b"\x00", spaceIndex)

            entryMode = objectPayload[i:spaceIndex].decode().rjust(6, "0")
            fileOrDirectoryName = objectPayload[spaceIndex + 1:nullByteIndex].decode()
            objectHash = objectPayload[nullByteIndex + 1:nullByteIndex + 1 + RAW_LEN].hex()
            typeOfObject = "tree/directory" if entryMode.startswith("04") else "blob/file"

            print(f"{K.CYAN}{entryMode}{K.RESET} "
                  f"{K.YELLOW}{typeOfObject}{K.RESET} "
                  f"{K.GREEN}{fileOrDirectoryName}{K.RESET}\t\t"
                  f"{K.YELLOW}{objectHash}{K.RESET}")

            i = nullByteIndex + 1 + RAW_LEN

    else:

        sys.stdout.write(objectPayload.decode(errors="replace"))



# Displays every filepath that is in the index.

def cmdGetIndex(args):

    repo = getRepository()

    print(f"entry mode\tfile name\t\t\t\thash")

    for path, blobHash in sorted(repo.readIndex().items()):

        print(f"{K.CYAN}100644{K.RESET}\t\t"
              f"{K.GREEN}{path:12}{K.RESET}\t\t\t\t"
              f"{K.YELLOW}{blobHash}{K.RESET}")