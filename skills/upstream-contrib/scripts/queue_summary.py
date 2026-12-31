#!/usr/bin/env python3
"""Summarise one contrib queue as its `queues/<slug>` dashboard document.

usage: queue_summary.py --url QUEUE_URL PATH... > summary.json

PATH are the queue's documents as read from its database: `meta/queue`,
`meta/profile`, every step, and the requests. Each PATH is a file, or a
directory whose files are all read. A file holds one JSON object per line,
or a single JSON object; an object is either `{"id": ..., "data": {...}}`
or the bare document, whose id is then the file's name without `.json`.

Prints the document described in `dashboard.md`. Exits with status 1 when
`meta/queue` or `meta/profile` is missing, or a document came without its
data (too large for the listing: read it on its own and add its file).
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

STAGES = ("draft", "review", "ready", "upstream", "done")
CLOSED = {"closed", "merged", "abandoned", "resolved", "verified",
          "accepted", "rejected", "superseded"}
GITHUB = "https://github.com/{repo}/"
OWNER_REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")


def documents(path):
    """Yield (id, data) for each document in a file."""
    text = path.read_text(encoding="utf-8")
    try:
        objects = [json.loads(text)]
    except json.JSONDecodeError:
        objects = [json.loads(line) for line in text.split("\n") if line.strip()]
    for obj in objects:
        if "id" in obj and ("data" in obj or "tooLarge" in obj):
            if not isinstance(obj.get("data"), dict):
                sys.exit(f"{path}: document {obj['id']} has no data; "
                         "read it on its own")
            yield obj["id"], obj["data"]
        else:
            yield path.name.removesuffix(".json"), obj


def load(paths):
    docs = {}
    for path in map(Path, paths):
        files = sorted(p for p in path.rglob("*") if p.is_file()) \
            if path.is_dir() else [path]
        for file in files:
            docs.update(documents(file))
    return docs


def upstream_url(profile, repo):
    """The project's page: `profile.url`, else its GitHub repository."""
    url = profile.get("url")
    if isinstance(url, str) and url.startswith("https://"):
        return url
    forge = profile.get("forge")
    on_github = not forge or any(
        str((forge.get(k) or {}).get("url") or "").startswith(GITHUB)
        for k in ("issues", "changes"))
    if on_github and OWNER_REPO.fullmatch(repo):
        return f"https://github.com/{repo}"
    return ""


def stage(step):
    """Where a step stands, by who moves it next (see dashboard.md)."""
    checks = step.get("checks") or {}
    state = str((step.get("upstream") or {}).get("state") or "").lower()
    if step.get("kind") == "comment":
        if checks.get("posted"):
            return "done"
    elif checks.get("merged"):
        return "done"
    elif checks.get("filed"):
        return "done" if state in CLOSED else "upstream"
    if not (step.get("draftBody") or step.get("draftTitle")):
        return "draft"
    return "ready" if checks.get("manualReview") else "review"


def reference(step, profile, repo):
    """(label, https URL or "") of the step's own item upstream."""
    kind = step.get("kind")
    field, channel = ("pr", "changes") if kind == "pr" else ("issue", "issues")
    value = step.get(field)
    if value in (None, ""):
        return "", ""
    forge = profile.get("forge")
    if forge:
        chan = forge.get(channel) or {}
        prefix, url = chan.get("ref", "#"), chan.get("url") or ""
    else:
        prefix = "#"
        url = GITHUB + ("pull/{n}" if kind == "pr" else "issues/{n}")
    if not str(value).isdigit():  # a mail Message-ID
        return "mail", ""
    if "{repo}" in url and not repo:
        url = ""
    url = url.replace("{repo}", repo).replace("{n}", str(value))
    return f"{prefix}{value}", url if url.startswith("https://") else ""


def summarise(docs, url, now):
    queue, profile = docs.get("queue"), docs.get("profile")
    if queue is None or profile is None:
        sys.exit("meta/queue and meta/profile are both needed")
    repo = queue.get("repo") or profile.get("repo") or ""
    group_repo = {g["id"]: g.get("repo") for g in queue.get("groups") or []}
    counts = dict.fromkeys(STAGES, 0)
    steps = []
    found = [(i, d) for i, d in docs.items() if re.fullmatch(r"s\d+", i)]
    for ident, step in sorted(found, key=lambda s: (s[1].get("order", 0), s[0])):
        if step.get("group") == "discarded":
            continue
        where = stage(step)
        counts[where] += 1
        label, link = reference(
            step, profile, group_repo.get(step.get("group")) or repo)
        up = step.get("upstream") or {}
        steps.append({
            "id": ident, "kind": step.get("kind", ""),
            "title": step.get("title", ""), "stage": where,
            "ref": label, "refUrl": link, "state": up.get("state") or "",
            "comments": up.get("comments") or 0,
            "reviews": up.get("reviews") or 0,
            "dependsOn": step.get("dependsOn") or "",
        })
    return {
        "name": queue.get("name", ""), "project": profile.get("project", ""),
        "url": url, "repo": repo, "upstreamUrl": upstream_url(profile, repo),
        "counts": counts, "steps": steps,
        "openRequests": sum(1 for d in docs.values()
                            if d.get("status") == "open" and "action" in d),
        "syncedAt": queue.get("syncedAt"), "refreshedAt": now,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--url", required=True, help="the queue's https link")
    parser.add_argument("paths", nargs="+", metavar="PATH")
    args = parser.parse_args()
    if not args.url.startswith("https://"):
        parser.error("--url must be an https link")
    json.dump(summarise(load(args.paths), args.url, int(time.time() * 1000)),
              sys.stdout, ensure_ascii=False, indent=1)
    print()


if __name__ == "__main__":
    main()
