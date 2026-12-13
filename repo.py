"""Core repository logic: constants, error helper, and the Repo class."""
import fnmatch
import hashlib
import json
import os
import sys
import zlib
from color import K

KNIT_DIR = ".knit"
IGNORE_FILE = ".knitignore"
HASH_NAME = "sha256"
RAW_LEN = 32   # bytes in a raw digest (20 for SHA-1)
HEX_LEN = 64   # hex chars in a digest (40 for SHA-1)


def die(msg):

    print(f"{K.CYAN}fatal:{K.RESET} {K.YELLOW}{msg}{K.RESET}", file=sys.stderr)
    sys.exit(1)


# Finds and returns the directory containing /.knit.

def findRoot(start="."):

    currentPath = os.path.abspath(start)

    while True:

        # If currentPath/.knit exists, return currentPath.

        if os.path.isdir(os.path.join(currentPath, KNIT_DIR)):
            return currentPath

        parentPath = os.path.dirname(currentPath)

        # Reached filesystem root but could not find the repository.

        if parentPath == currentPath:
            die("not a knit repository (run `knit init`)")

        # Moves currentPath up one level in the directory tree.

        currentPath = parentPath


class Repo:

    # Repo object constructor.
    # A Repo object has a root, and a knitdir.

    def __init__(self, root : str):

        self.root : str = root
        self.knitdir : str = os.path.join(root, KNIT_DIR)



    # Returns the literal string representation of paths inside /.knit.

    def p(self, *parts):

        return os.path.join(self.knitdir, *parts)



    # Stores objects to /.knit.

    def writeObject(self, objectType, data : bytes) -> str:

        # Builds a header that contains the object type and the payload's length.
        # Encodes the header and the payload into raw bytes and hashes it.

        header = f"{objectType} {len(data)}".encode() + b"\x00"
        rawBytes = header + data
        objectHash = hashlib.sha256(rawBytes).hexdigest()

        # Builds the object path using the SHA-256 hash.
        # First 2 characters are used for the directory name.
        # Remaining characters become the file name.

        objectFilePath = self.p("objects", objectHash[:2], objectHash[2:])

        if not os.path.exists(objectFilePath):

            # Creates directories (NOT THE FILE) if they do not already exist.

            os.makedirs(os.path.dirname(objectFilePath), exist_ok=True)

            # Stores the compressed object in the corresponding object file.

            with open(objectFilePath, "wb") as f:
                f.write(zlib.compress(rawBytes))

        return objectHash



    # Reads objects from /.knit.

    def readObject(self, objectHash : str):

        # Find the object objectFilePath using supplied hash.

        objectHash = self.resolveHashPrefix(objectHash)
        objectFilePath = self.p("objects", objectHash[:2], objectHash[2:])

        # Reads the compressed content, decompresses it into raw bytes and stores it in a variable.

        with open(objectFilePath, "rb") as f:
            rawBytes = zlib.decompress(f.read())

        # Decodes the header and extracts the object type and declared payload length.

        header, nullByte, data = rawBytes.partition(b"\x00")
        objectType, payloadLength = header.decode().split()

        # If the actual payload length does not match
        # with the length declared by the header, the data is corrupted.

        assert int(payloadLength) == len(data), "corrupt object"

        return objectType, data



    # Determines the complete hash, using just an abbreviated hash.

    def resolveHashPrefix(self, hashPrefix : str) -> str:

        if len(hashPrefix) == HEX_LEN:
            return hashPrefix

        # Short prefixes are prone to ambiguity.

        if len(hashPrefix) < 4:
            die(f"ambiguous or too-short object name '{hashPrefix}'")

        directoryOfTheObject = self.p("objects", hashPrefix[:2])
        matches = []

        # If the directory exists, find only objects whose hash have the prefix.

        if os.path.isdir(directoryOfTheObject):
            matches = [hashPrefix[:2]
                       + objectFileName for objectFileName in os.listdir(directoryOfTheObject)
                       if (hashPrefix[:2] + objectFileName).startswith(hashPrefix)]

        # If there is not exactly 1 matching object, the prefix is ambiguous and should not be used.

        if len(matches) != 1:
            die(f"unknown or ambiguous object '{hashPrefix}'")

        return matches[0]



    # Get the name of the active branch.

    def getBranchNameOfHEAD(self):

        with open(self.p("HEAD")) as f:
            content = f.read().strip()

        # Return the name of the active branch.

        if content.startswith("ref: refs/heads/"):
            return content[len("ref: refs/heads/"):]

        return None



    # Get the hash of the active commit.

    def getCommitHashOfHEAD(self):

        with open(self.p("HEAD")) as f:
            content = f.read().strip()

        # If HEAD contains a branch path, open that path and return the commit hash inside.

        if content.startswith("ref: "):
            activeBranchReferencePath = self.p(content[len("ref: "):])

            if os.path.exists(activeBranchReferencePath):

                with open(activeBranchReferencePath) as f: return f.read().strip()

            return None

        # If HEAD already contains a commit hash (HEAD is detached), return that instead.

        return content or None



    # Update the commit that HEAD points to.

    def updateCommitHashOfHEAD(self, newCommitHash):

        currentBranch = self.getBranchNameOfHEAD()

        # If HEAD contains a branch path, open that path and update the commit hash inside.

        if currentBranch:

            path = self.p("refs", "heads", currentBranch)

            os.makedirs(os.path.dirname(path), exist_ok=True)

            with open(path, "w") as f:
                f.write(newCommitHash + "\n")

        # If HEAD already contains a commit hash (HEAD is detached), update that instead.

        else:

            with open(self.p("HEAD"), "w") as f:
                f.write(newCommitHash + "\n")



    # Obtain all branch names.

    def getAllBranchNames(self):

        base = self.p("refs", "heads")
        out = []

        # Recursively traverse /.knit/refs/heads.

        for directoryPath, subdirectories, files in os.walk(base):

            # Obtain all files relative to /.knit/refs/heads.

            for fileName in files:
                out.append(os.path.relpath(os.path.join(directoryPath, fileName), base))

        return sorted(out)



    # Get the commit hash of a given branch.

    def getCommitHashOfBranch(self, name):

        pathToBranchFile = self.p("refs", "heads", name)

        if os.path.exists(pathToBranchFile):
            with open(pathToBranchFile) as f:
                return f.read().strip()

        return None



    # Read from /.knit/index.

    def readIndex(self):

        pathToIndexFile = self.p("index")

        if not os.path.exists(pathToIndexFile):
            return {}

        with open(pathToIndexFile) as f:
            return json.load(f)



    # Write to /.knit/index.

    def writeIndex(self, index):

        with open(self.p("index"), "w") as f:
            json.dump(index, f, indent=1, sort_keys=True)



    # Stores tree objects to .knit/objects/

    def writeTree(self, index):

        def build(entries):

            # "directFiles" contains files of the current directory.
            # "directories" contains subdirectories and their files.

            directFiles, directories = {}, {}

            for filePath, sha in entries.items():

                if "/" in filePath:

                    # Split the file path at the first occurrence of "/".

                    head, rest = filePath.split("/", 1)

                    if head not in directories:
                        directories[head] = {}

                    directories[head][rest] = sha

                else:

                    directFiles[filePath] = sha

            items = []

            # Builds 3-tuples and appends them to a list. A tuple uses the format (entry name, entry mode, hash encoded to bytes).
            # There are 2 types of 3-tuples, one for files, and one for directories.
            # For files, the bytes come from a blob hash.
            # For directories, the bytes come from a tree hash.

            for fileName, sha in directFiles.items():
                items.append((fileName, b"100644", bytes.fromhex(sha)))

            for directoryName, sub in directories.items():
                items.append((directoryName, b"40000", bytes.fromhex(build(sub))))

            items.sort(key=lambda it: it[0] + ("/" if it[1] == b"40000" else ""))

            # Serializes every tuple into one continuous byte sequence. This is the tree object's payload.
            # Each entry consists of its mode, name, a null byte, and the raw object hash.
            # This payload is then passed into writeObject.

            data = b"".join(entryMode + b" " + name.encode() + b"\x00" + rawHash for name, entryMode, rawHash in items)

            return self.writeObject("tree", data)

        return build(index)



    # Reads tree objects from .knit/objects and returns a dictionary mapping filepaths to blob hashes.

    def readTree(self, treeHash, prefix=""):

        objectType, data = self.readObject(treeHash)
        assert objectType == "tree"

        result = {}
        i = 0

        while i < len(data):

            # Get the entry mode.

            spaceIndex = data.index(b" ", i)
            entryMode = data[i:spaceIndex].decode()

            # Get the entry name (file or directory).

            nullByteIndex = data.index(b"\x00", spaceIndex)
            fileName = data[spaceIndex + 1:nullByteIndex].decode()

            # Get the hash.

            shaHash = data[nullByteIndex + 1:nullByteIndex + 1 + RAW_LEN].hex()

            # Move i to the next tree entry.

            i = nullByteIndex + 1 + RAW_LEN
            filePath = f"{prefix}{fileName}"

            # Entry a subdirectory, so run readTree recursively.

            if entryMode == "40000":

                result.update(self.readTree(shaHash, filePath + "/"))

            # Entry is a file, so add the file path directly.

            else:

                result[filePath] = shaHash

        return result



    # Deserializes commit objects into a dictionary.

    def readCommit(self, commitHash):

        # Verifies that the inputted hash is a commit hash.

        objectType, payload = self.readObject(commitHash)
        assert objectType == "commit", f"{commitHash} is not a commit"

        # Deserializes the payload and partitions it into 2 parts.
        # The metadata and the commit message.

        metadata, separator, message = payload.decode().partition("\n\n")

        # Initializes a dictionary to store the commit object's information.

        commitInfo = {
            "parents": [],
            "message": message.rstrip("\n"),
            "sha": self.resolveHashPrefix(commitHash)
        }

        # Populates the dictionary with metadata.

        for line in metadata.split("\n"):

            key, separator, val = line.partition(" ")

            if key == "parent": commitInfo["parents"].append(val)

            else: commitInfo[key] = val

        return commitInfo



    # Get the tree file of a given commit.

    def getCommitTreeFiles(self, commitHash):

        if not commitHash: return {}

        return self.readTree(self.readCommit(commitHash)["tree"])



    # Checks whether a given commit is the ancestor of another given commit.

    def isAncestor(self, ancestorCommitHash, descendantCommitHash) -> bool:

        seen, stack = set(), [descendantCommitHash]

        while stack:

            cur = stack.pop()

            if cur == ancestorCommitHash:
                return True

            if cur in seen:
                continue

            seen.add(cur)
            stack.extend(self.readCommit(cur)["parents"])

        return False



    def resolveReference(self, name):

        if name == "HEAD":

            return self.getCommitHashOfHEAD()

        sha = self.getCommitHashOfBranch(name)

        if sha:

            return sha

        return self.resolveHashPrefix(name)



    # Specifies paths to be ignored by Knit.

    def getIgnoredPatterns(self):

        ignoredPaths = [KNIT_DIR, ".git"]
        knitIgnorePath = os.path.join(self.root, IGNORE_FILE)

        # Opens .knitignore and populates ignoredPaths with the remaining paths.

        if os.path.exists(knitIgnorePath):

            with open(knitIgnorePath) as f:
                ignoredPaths += [l.strip().rstrip("/") for l in f if l.strip() and not l.startswith("#")]

        return ignoredPaths



    # Checks whether a relative path matches any ignore pattern.

    def isIgnored(self, relativePath, patterns = None):

        patterns = patterns or self.getIgnoredPatterns()
        parts = relativePath.split("/")
        return any(fnmatch.fnmatch(part, pat) or fnmatch.fnmatch(relativePath, pat)
                   for pat in patterns for part in parts)

    # Gets a list of working files, starting from the project root.

    def getWorkingFiles(self):

        ignoredPatterns = self.getIgnoredPatterns()
        listOfWorkingFiles = []

        for directory, subdirectory, fileName in os.walk(self.root):

            relativeDirectory = os.path.relpath(directory, self.root)

            subdirectory[:] = [d for d in subdirectory
                               if not self.isIgnored(os.path.normpath(os.path.join(relativeDirectory, d)).replace(os.sep, "/"), ignoredPatterns)]

            for fn in fileName:
                rel = os.path.normpath(os.path.join(relativeDirectory, fn)).replace(os.sep, "/")

                if not self.isIgnored(rel, ignoredPatterns):
                    listOfWorkingFiles.append(rel)

        return sorted(listOfWorkingFiles)



    # Gets the blob hash of a given file.

    def getFileBlobHash(self, relativePath):

        # Reads the file as bytes and builds the hash using those bytes.

        with open(os.path.join(self.root, relativePath), "rb") as f:

            data = f.read()

        return hashlib.sha256(f"blob {len(data)}".encode() + b"\x00" + data).hexdigest()



    # Compares HEAD, the index, and the working directory.
    # Returns (staged, unstaged, untracked).

    def computeStatus(self):

        index = self.readIndex()
        head = self.getCommitTreeFiles(self.getCommitHashOfHEAD())
        work = {f: self.getFileBlobHash(f) for f in self.getWorkingFiles()}

        # The "staged" dictionary contains all staged changes.
        # "new" contains filepaths that were recently added to the index.
        # "modified" contains filepaths whose contents were recently changed.
        # "deleted" contains filepaths that were recently deleted.

        staged = {"new": [], "modified": [], "deleted": []}

        for p, sha in index.items():

            if p not in head:

                staged["new"].append(p)

            elif head[p] != sha:

                staged["modified"].append(p)

        staged["deleted"] = [p for p in head if p not in index]

        # The "unstaged" dictionary contains all unstaged changes.
        # "modified" contains filepaths whose contents were changed after it was staged.
        # "deleted" contains filepaths

        unstaged = {"modified": [], "deleted": []}

        for p, sha in index.items():

            if p not in work:

                unstaged["deleted"].append(p)

            elif work[p] != sha:

                unstaged["modified"].append(p)

        # The "untracked" dictionary contains all untracked filepaths.
        # Untracked filepaths are filepaths that exist in the working directory, but do not appear in the index.

        untracked = sorted(p for p in work if p not in index)

        return staged, unstaged, untracked



    def checkoutTree(self, oldFiles, newFiles):

        # Performs a set difference operation.
        # This determines which files need to be removed when moving between commits.

        filesToBeRemoved = set(oldFiles) - set(newFiles)

        for filePath in filesToBeRemoved:

            full = os.path.join(self.root, filePath)

            if os.path.exists(full):

                # Deletes files not found in the new commit.

                os.remove(full)

                parentDirectory = os.path.dirname(full)

                # Deletes empty directories.

                while parentDirectory != self.root and os.path.isdir(parentDirectory) and not os.listdir(parentDirectory):

                    os.rmdir(parentDirectory)
                    parentDirectory = os.path.dirname(parentDirectory)

        for filePath, blobHash in newFiles.items():

            full = os.path.join(self.root, filePath)
            os.makedirs(os.path.dirname(full), exist_ok=True)

            with open(full, "wb") as f:
                f.write(self.readObject(blobHash)[1])


def getRepository() -> Repo:
    return Repo(findRoot())
