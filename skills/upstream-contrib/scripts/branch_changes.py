#!/usr/bin/env python3
"""Print a branch's commits and diff as the queue's `changes` field.

usage: branch_changes.py REPO BRANCH BASE [BASE_LABEL]

REPO is the clone, BRANCH and BASE are git refs (e.g. fork/proof-x and
origin/master, or pr-1201 for a branch stacked on PR #1201), BASE_LABEL is
what the page shows ("master", "#1201"; default: BASE). The diff is taken
from the merge base of BASE and BRANCH. Output, on stdout:
{"changes": {"base", "head", "commits": [...], "files": [...]}}, ready for
an ArtifactData update with file_path.

A queue document holds at most 256 KiB, drafts included, so the output is
kept under MAX_BYTES: the hunks of the largest files are dropped first, and
each such file, and `changes` itself, gets "truncated": true.
"""
import json
import re
import subprocess
import sys

MAX_BYTES = 200_000

# Settings that would change the patch text this script parses: external
# diff drivers, textconv, path prefixes, blank context lines, colour.
DIFF = ["-c", "diff.suppressBlankEmpty=false", "diff", "--no-color",
        "--no-ext-diff", "--no-textconv", "--src-prefix=a/",
        "--dst-prefix=b/", "-M"]


def git(repo, *args):
    # A file git takes for text need not be UTF-8 (Latin-1 sources): show
    # its undecodable bytes as U+FFFD rather than fail.
    return subprocess.run(["git", "-C", repo, *args], check=True,
                          capture_output=True, encoding="utf-8",
                          errors="replace").stdout


def numstat(repo, mb, branch):
    """[(path, add, del)] in diff order. Paths come NUL-terminated and
    unquoted, so any file name survives; binary files count 0/0."""
    out = git(repo, *DIFF, "--numstat", "-z", mb, branch).split("\0")
    entries, i = [], 0
    while i < len(out) and out[i]:
        add, dele, path = out[i].split("\t", 2)
        if path == "":  # rename or copy: old and new paths follow
            path, i = out[i + 2], i + 3
        else:
            i += 1
        entries.append((path, int(add) if add != "-" else 0,
                        int(dele) if dele != "-" else 0))
    return entries


def hunks_by_file(repo, mb, branch):
    """[(status, hunks)] in diff order, one per `diff --git` header."""
    files, cur, hunk = [], None, None
    old = new = 0
    for line in git(repo, *DIFF, "-U3", mb, branch).split("\n"):
        if line.startswith("diff --git "):
            cur = {"status": "modified", "hunks": []}
            files.append(cur)
            hunk = None
            continue
        if cur is None:
            continue
        if hunk is None:
            if line.startswith("new file mode"):
                cur["status"] = "added"
            elif line.startswith("deleted file mode"):
                cur["status"] = "deleted"
            elif line.startswith("rename from"):
                cur["status"] = "renamed"
        m = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", line)
        if m:
            old, new = int(m.group(1)), int(m.group(2))
            hunk = {"header": line, "lines": []}
            cur["hunks"].append(hunk)
            continue
        if hunk is None or line.startswith("\\"):
            continue
        if line.startswith("+"):
            hunk["lines"].append(["+", None, new, line[1:]])
            new += 1
        elif line.startswith("-"):
            hunk["lines"].append(["-", old, None, line[1:]])
            old += 1
        elif line.startswith(" "):
            hunk["lines"].append([" ", old, new, line[1:]])
            old += 1
            new += 1
    return files


def size(doc):
    return len(json.dumps(doc, ensure_ascii=False).encode("utf-8"))


def changes(repo, branch, base, base_label):
    mb = git(repo, "merge-base", base, branch).strip()
    head = git(repo, "rev-parse", branch).strip()
    commits = []
    for line in git(repo, "log", "--reverse", "--format=%H%x09%s",
                    mb + ".." + branch).splitlines():
        sha, subject = line.split("\t", 1)
        commits.append({"sha": sha, "subject": subject})
    stats, patches = numstat(repo, mb, branch), hunks_by_file(repo, mb, branch)
    if len(stats) != len(patches):
        sys.exit("numstat lists %d files but the patch has %d"
                 % (len(stats), len(patches)))
    files = [{"path": path, "status": p["status"], "hunks": p["hunks"],
              "add": add, "del": dele}
             for (path, add, dele), p in zip(stats, patches)]
    doc = {"changes": {"base": base_label, "head": head,
                       "commits": commits, "files": files}}
    while size(doc) > MAX_BYTES:
        full = [f for f in files if f["hunks"]]
        if not full:
            sys.exit("over %d bytes even without any hunk" % MAX_BYTES)
        big = max(full, key=lambda f: sum(len(h["lines"]) for h in f["hunks"]))
        big["hunks"], big["truncated"] = [], True
        doc["changes"]["truncated"] = True
    return doc


def main():
    if len(sys.argv) not in (4, 5):
        sys.exit(__doc__.strip().splitlines()[2])
    repo, branch, base = sys.argv[1:4]
    label = sys.argv[4] if len(sys.argv) == 5 else base
    doc = changes(repo, branch, base, label)
    json.dump(doc, sys.stdout, ensure_ascii=False)
    c = doc["changes"]
    print("%s: %d commits, %d files, +%d -%d%s" % (
        branch, len(c["commits"]), len(c["files"]),
        sum(f["add"] for f in c["files"]), sum(f["del"] for f in c["files"]),
        ", diff truncated" if c.get("truncated") else ""),
        file=sys.stderr)


if __name__ == "__main__":
    main()
