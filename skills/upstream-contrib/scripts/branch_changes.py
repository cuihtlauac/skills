#!/usr/bin/env python3
"""Print a branch's commits and diff as the queue's `changes` field.

usage: branch_changes.py REPO BRANCH BASE [BASE_LABEL]

REPO is the clone, BRANCH and BASE are git refs (e.g. fork/proof-x and
origin/master, or pr-1201 for a branch stacked on PR #1201), BASE_LABEL is
what the page shows ("master", "#1201"; default: BASE). The diff is taken
from the merge base of BASE and BRANCH. Output, on stdout:
{"changes": {"base", "head", "commits": [...], "files": [...]}}, ready for
an ArtifactData update with file_path.
"""
import json
import re
import subprocess
import sys


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], check=True,
                          capture_output=True, text=True).stdout


def changes(repo, branch, base, base_label):
    mb = git(repo, "merge-base", base, branch).strip()
    head = git(repo, "rev-parse", branch).strip()
    commits = []
    for line in git(repo, "log", "--reverse", "--format=%H%x09%s",
                    mb + ".." + branch).splitlines():
        sha, subject = line.split("\t", 1)
        commits.append({"sha": sha, "subject": subject})
    files, cur, hunk = [], None, None
    old = new = 0
    for line in git(repo, "diff", "--no-color", "-M", "-U3", mb, branch).split("\n"):
        if line.startswith("diff --git "):
            m = re.match(r"diff --git a/(.*) b/(.*)$", line)
            cur = {"path": m.group(2), "status": "modified", "hunks": []}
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
    for f in files:  # binary files have no hunks: 0/0
        f["add"] = sum(ln[0] == "+" for h in f["hunks"] for ln in h["lines"])
        f["del"] = sum(ln[0] == "-" for h in f["hunks"] for ln in h["lines"])
    return {"changes": {"base": base_label, "head": head,
                        "commits": commits, "files": files}}


def main():
    if len(sys.argv) not in (4, 5):
        sys.exit(__doc__.strip().splitlines()[2])
    repo, branch, base = sys.argv[1:4]
    label = sys.argv[4] if len(sys.argv) == 5 else base
    doc = changes(repo, branch, base, label)
    json.dump(doc, sys.stdout, ensure_ascii=False)
    c = doc["changes"]
    print("%s: %d commits, %d files, +%d -%d" % (
        branch, len(c["commits"]), len(c["files"]),
        sum(f["add"] for f in c["files"]), sum(f["del"] for f in c["files"])),
        file=sys.stderr)


if __name__ == "__main__":
    main()
