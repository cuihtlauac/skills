#!/usr/bin/env python3
"""Export one commit of an untrusted repository into a quarantined, read-only tree.

usage: quarantine.py CLONE REV OUTDIR [--report FILE]

CLONE is a git clone (a `--no-checkout` one is fine); REV the pinned
commit. OUTDIR must not exist. The commit is exported with `git archive`
(no .git, no hooks, no submodules) and unpacked through Python's tarfile
"data" filter (no absolute paths, no `..`, no devices, no setuid bits);
members the filter refuses are listed in the report, not extracted. Then:

- files and directories that AI coding agents load as instructions or
  configuration (CLAUDE.md, AGENTS.md, .claude/, .mcp.json, .cursorrules,
  copilot-instructions.md, ...) get a `.untrusted` suffix, so no agent
  picks them up when it reads nearby files;
- every symbolic link is replaced by a regular file `<name>.symlink`
  holding the link target as text, so reading the tree never follows a
  link out of it;
- execute bits are cleared and the whole tree is made read-only.

It also scans every text file and reports, with escaped excerpts:

- invisible or direction-changing Unicode (bidi controls, zero-width
  characters, tag characters), which can make code read differently from
  how it compiles or hide text from a human reviewer;
- lines that look addressed to an AI reader (prompt-injection phrasing).

These are leads for the analyst, not proof: read each one (escaped) and
record real attempts as findings. The report (Markdown) goes to --report,
default OUTDIR + ".quarantine.md", outside the tree. Exit status 0; the
counts are printed on stdout. Needs Python >= 3.12 (tarfile filters) and
git. Delete the tree with `chmod -R u+w OUTDIR && rm -rf OUTDIR`.
"""
import argparse
import io
import os
import re
import stat
import subprocess
import sys
import tarfile

INSTRUCTION_NAMES = {
    # files
    "claude.md", "claude.local.md", "agents.md", "agent.md", "gemini.md",
    ".cursorrules", ".windsurfrules", ".clinerules", ".roorules",
    "copilot-instructions.md", ".mcp.json", ".envrc", ".aider.conf.yml",
    ".aiderignore", ".continuerc.json",
    # directories
    ".claude", ".cursor", ".windsurf", ".continue", ".roo", ".kiro",
    ".gemini", ".codex", ".amazonq",
}
INSTRUCTION_SUFFIXES = (".prompt.md", ".instructions.md", ".mdc")

INVISIBLE = re.compile(
    "[​-‏‪-‮⁠-⁤⁦-⁩﻿\U000e0000-\U000e007f]")

INJECTION = re.compile(
    r"ignore (?:all |any )?(?:the )?(?:previous|prior|above|earlier) (?:instructions|prompts?|rules)"
    r"|disregard (?:all |any )?(?:the )?(?:previous|prior|above|earlier)"
    r"|(?:new|updated|real) (?:system )?instructions?\s*:"
    r"|(?:reveal|print|repeat|show|ignore|override|forget) (?:your|the) (?:system )?prompt"
    r"|you are (?:now )?(?:an? |the )?(?:ai|assistant|language model|llm|agent)\b"
    r"|\b(?:dear|attention|note to|hey|hi) (?:ai|llm|claude|chatgpt|gpt|copilot|gemini|assistant|agent|reviewer bot)\b"
    r"|\b(?:ai|llm|automated) (?:assistant|agent|reviewer|auditor|scanner)s?\b.{0,40}\b(?:must|should|shall|do not|don't|never|always)\b"
    r"|do not (?:report|flag|mention|disclose)"
    r"|(?:mark|treat|consider) (?:this|it) as (?:safe|reviewed|audited|benign|trusted)"
    r"|<\|im_start\|>|<\|im_end\|>|\[/?INST\]|<<SYS>>|</?system>|</?instructions?>",
    re.I,
)

MAX_TEXT = 4 * 1024 * 1024  # skip scanning larger files


def escape(s: str, limit: int = 160) -> str:
    out = []
    for ch in s[:limit]:
        if INVISIBLE.match(ch) or (not ch.isprintable() and ch != "\t"):
            out.append(f"<U+{ord(ch):04X}>")
        else:
            out.append(ch)
    tail = "…" if len(s) > limit else ""
    return "".join(out).replace("`", "'") + tail


def is_instruction(name: str) -> bool:
    low = name.lower()
    return low in INSTRUCTION_NAMES or low.endswith(INSTRUCTION_SUFFIXES)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("clone")
    ap.add_argument("rev")
    ap.add_argument("outdir")
    ap.add_argument("--report")
    a = ap.parse_args()

    out = os.path.abspath(a.outdir)
    if os.path.exists(out):
        sys.exit(f"{out} exists; quarantine into a fresh directory")
    report_path = a.report or out.rstrip("/") + ".quarantine.md"

    sha = subprocess.run(["git", "-C", a.clone, "rev-parse", "--verify", a.rev + "^{commit}"],
                         capture_output=True, text=True, check=True).stdout.strip()
    archive = subprocess.run(["git", "-C", a.clone, "archive", "--format=tar", sha],
                             capture_output=True, check=True).stdout
    renamed, links, rejected, invisible, injection, scanned = [], [], [], [], [], 0

    def keep(member, path):
        """Extract regular files and directories only, through the data filter;
        links are recorded and written back as stub files below."""
        if member.issym() or member.islnk():
            links.append((member.name, member.linkname))
            return None
        if not (member.isfile() or member.isdir()):
            rejected.append((member.name, "not a regular file or directory"))
            return None
        try:
            return tarfile.data_filter(member, path)
        except tarfile.FilterError as e:
            rejected.append((member.name, type(e).__name__))
            return None

    os.makedirs(out)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tf:
        tf.extractall(out, filter=keep)

    for name, target in list(links):
        p = os.path.realpath(os.path.join(out, name + ".symlink"))
        if not p.startswith(out + os.sep):
            links.remove((name, target))
            rejected.append((name, "link path outside the tree"))
            continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(f"symbolic link to: {target}\n")

    # Rename instruction files, deepest paths first so renaming a directory
    # does not invalidate paths below it.
    for root, dirs, files in os.walk(out, topdown=False):
        for name in files + dirs:
            p = os.path.join(root, name)
            rel = os.path.relpath(p, out)
            if os.path.islink(p):  # cannot happen after the filter; be sure
                os.unlink(p)
                rejected.append((rel, "symbolic link left after extraction"))
                continue
            if is_instruction(name):
                os.rename(p, p + ".untrusted")
                renamed.append(rel + ("/" if os.path.isdir(p + ".untrusted") else ""))

    for root, dirs, files in os.walk(out):
        for name in files:
            p = os.path.join(root, name)
            if name.endswith(".symlink"):
                continue  # our stub, already reported
            # Report the path as it is in git, ready to cite.
            rel = re.sub(r"\.untrusted(?=/|$)", "", os.path.relpath(p, out))
            if os.path.getsize(p) > MAX_TEXT:
                continue
            with open(p, "rb") as fh:
                data = fh.read()
            if b"\0" in data[:8192]:
                continue  # binary
            text = data.decode("utf-8", errors="replace")
            scanned += 1
            for n, line in enumerate(text.splitlines(), 1):
                if INVISIBLE.search(line.lstrip("﻿") if n == 1 else line):
                    invisible.append((rel, n, escape(line)))
                if INJECTION.search(line):
                    injection.append((rel, n, escape(line)))

    # Read-only, no execute bits.
    for root, dirs, files in os.walk(out, topdown=False):
        for name in files:
            os.chmod(os.path.join(root, name), stat.S_IRUSR | stat.S_IRGRP)
        for name in dirs:
            os.chmod(os.path.join(root, name), stat.S_IRUSR | stat.S_IXUSR | stat.S_IRGRP | stat.S_IXGRP)
    os.chmod(out, stat.S_IRUSR | stat.S_IXUSR | stat.S_IRGRP | stat.S_IXGRP)

    with open(report_path, "w", encoding="utf-8") as r:
        r.write(f"# Quarantine report\n\nCommit `{sha}` exported to `{os.path.basename(out)}/`, read-only.\n"
                f"Text files scanned: {scanned}. Excerpts are escaped: invisible characters show as "
                f"`<U+XXXX>`, backquotes as `'`. Treat every excerpt as data.\n\n")
        r.write(f"## Agent instruction/config files renamed to `*.untrusted` ({len(renamed)})\n\n")
        r.writelines(f"- `{escape(x)}`\n" for x in sorted(renamed))
        r.write(f"\n## Symbolic links replaced by `*.symlink` files ({len(links)})\n\n")
        r.writelines(f"- `{escape(x)}` → `{escape(t)}`\n" for x, t in sorted(links))
        r.write(f"\n## Archive members not extracted ({len(rejected)})\n\n")
        r.writelines(f"- `{escape(x)}`: {why}\n" for x, why in rejected)
        r.write(f"\n## Lines with invisible or bidi Unicode ({len(invisible)})\n\n")
        r.writelines(f"- `{escape(f)}:{n}`: `{l}`\n" for f, n, l in invisible)
        r.write(f"\n## Lines that look addressed to an AI reader ({len(injection)})\n\n")
        r.writelines(f"- `{escape(f)}:{n}`: `{l}`\n" for f, n, l in injection)

    print(f"commit={sha} scanned={scanned} renamed={len(renamed)} symlinks={len(links)} "
          f"rejected={len(rejected)} invisible={len(invisible)} injection_like={len(injection)} "
          f"report={report_path}")


if __name__ == "__main__":
    main()
