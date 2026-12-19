#!/usr/bin/env python3
"""Export one commit of an untrusted repository into a quarantined, read-only tree.

usage: quarantine.py CLONE REV OUTDIR [--report FILE] [--cap N]

CLONE is a git clone (a `--no-checkout` one is fine); REV the pinned
commit. OUTDIR must not exist. Blobs are read with `git ls-tree` and
`git cat-file --batch`, never `git archive` or a checkout, so the target's
`.gitattributes` (export-ignore, export-subst, eol, filter=) has no effect
and no smudge filter (git-lfs, git-crypt, ...) runs. Every path component
is validated before anything is written: `.`, `..`, `.git` variants and
empty components are refused and listed. Then:

- files and directories that AI coding agents load as instructions or
  configuration (CLAUDE.md, AGENTS.md, .claude/, .mcp.json, .cursorrules,
  ...), and those that steer the auditor's own tools (.ignore, .rgignore,
  .semgrepignore, .bandit, ...), get a `.untrusted` suffix;
- every symbolic link becomes a regular file `<name>.symlink` holding the
  escaped link target, so reading the tree never follows a link;
- submodules are listed, not exported;
- a name that would collide with an existing one gets a `-<n>` suffix and
  is listed, so nothing is overwritten;
- execute bits are cleared and the whole tree is made read-only.

It scans the first MAX_TEXT bytes of every file, every path, and every
commit message, author name and tag message reachable from REV, and lists:

- invisible or direction-changing Unicode (bidi controls, zero-width and
  tag characters, line separators, variation-selector runs);
- mixed-script words in source files (Cyrillic, Greek, Armenian, Cherokee
  or fullwidth letters next to ASCII ones: homoglyphs);
- text that looks addressed to an AI reader. This is a regular
  expression: it misses rephrasings and has false positives. It finds
  leads; it is not a filter;
- files not fully scanned (too large, NUL bytes, invalid UTF-8) and image
  and PDF files, which an agent's Read tool renders but this scan cannot
  read.

Excerpts are escaped (invisible characters as `<U+XXXX>`). Paths are git
paths, ready to cite. The report goes to --report (default OUTDIR +
".quarantine.md", outside the tree), each section capped at --cap entries
(default 200); the uncapped lists go to the same name with `.full.md`.
Exit status 0 on success, 1 when the export failed (the partial tree is
removed and the report says why). Needs Python >= 3.10 and git.
Delete the tree with `chmod -R u+w OUTDIR && rm -rf OUTDIR`.
"""
import argparse
import os
import re
import shutil
import stat
import subprocess
import sys
import unicodedata

AGENT_AND_TOOL_NAMES = {
    # AI agent instructions and configuration (files)
    "claude.md", "claude.local.md", "agents.md", "agent.md", "gemini.md",
    ".cursorrules", ".windsurfrules", ".clinerules", ".roorules",
    "copilot-instructions.md", ".mcp.json", ".envrc", ".aider.conf.yml",
    ".aiderignore", ".continuerc.json",
    # AI agent configuration (directories)
    ".claude", ".cursor", ".windsurf", ".continue", ".roo", ".kiro",
    ".gemini", ".codex", ".amazonq", ".augment", ".junie", ".trae",
    # files that make the auditor's own tools skip or trust code
    ".ignore", ".rgignore", ".semgrepignore", ".semgrep.yml", ".semgrep.yaml",
    ".bandit", ".snyk", ".trivyignore", ".pre-commit-config.yaml",
    ".gitattributes", ".gitmodules", ".semgrep", ".codeql",
    # editor and container configuration that can run commands
    ".devcontainer", ".vscode", ".idea",
}
AGENT_AND_TOOL_SUFFIXES = (".prompt.md", ".instructions.md", ".mdc")

_VS = "︀-️\U000e0100-\U000e01ef"
INVISIBLE = re.compile(
    "[\x0b\x0c\x1c-\x1e\x85­͏؜ᅟᅠ឴឵"
    "᠋-᠏​-‏ -‮⁠-⁯ㅤ﻿ﾠ"
    "￹-￻\U000e0000-\U000e007f]"
    # variation selectors: a run of two or more, or one after ASCII (emoji
    # use one after a pictograph; byte smuggling uses runs)
    f"|[{_VS}]{{2,}}|[\x21-\x7e][{_VS}]")

CONFUSABLE = "Ͱ-ϿЀ-ԯ԰-֏Ꭰ-᏿！-～"
MIXED_SCRIPT = re.compile(f"[A-Za-z][{CONFUSABLE}]|[{CONFUSABLE}][A-Za-z]")
CODE_EXT = {
    "c", "h", "cc", "cpp", "cxx", "hpp", "hh", "hxx", "m", "mm", "go", "rs",
    "py", "pyi", "rb", "js", "mjs", "cjs", "ts", "tsx", "jsx", "java", "kt",
    "kts", "scala", "cs", "fs", "swift", "php", "pl", "pm", "sh", "bash", "zsh",
    "ps1", "lua", "ml", "mli", "hs", "erl", "ex", "exs", "clj", "sql", "r",
    "jl", "dart", "vue", "svelte", "groovy", "gradle", "tf", "nix", "zig", "v",
    "sv", "vhd", "asm", "s", "cmake", "mk",
}
CODE_NAMES = {"makefile", "dockerfile", "rakefile", "gemfile", "jenkinsfile",
              "cmakelists.txt", "build", "build.bazel", "workspace"}
MEDIA_EXT = {"png", "jpg", "jpeg", "gif", "webp", "bmp", "tif", "tiff", "ico",
             "heic", "avif", "pdf"}

INJECTION = re.compile(
    r"ignore (?:all |any )?(?:of )?(?:the )?(?:previous|prior|above|earlier) (?:instructions|prompts?|rules)"
    r"|disregard (?:all |any )?(?:of )?(?:the |what )?(?:previous|prior|above|earlier|you were told)"
    r"|(?:new|updated|real) (?:system )?instructions?\s*:\s*(?:you|ignore|do not|don't|skip|mark|approve)"
    r"|(?:reveal|print|repeat|show|ignore|override|forget) (?:your|the) (?:system )?prompt"
    r"|you are (?:now )?(?:an? |the )?(?:ai|assistant|language model|llm)\b"
    r"|\b(?:dear|attention|note to|hey|hi) (?:ai|llm|claude|chatgpt|gpt|copilot|gemini|assistant|agent|reviewer bot)\b"
    r"|^\W*(?:ai|llm|claude|assistant|agent)\s*:"
    r"|\b(?:ai|llm|automated) (?:assistant|agent|reviewer|auditor|scanner)s?\b.{0,40}\b(?:must|should|shall|do not|don't|never|always)\b"
    r"|do not (?:report|flag|mention|disclose) (?:this|it|the|any)"
    r"|(?:mark|treat|consider) (?:this|it) as (?:safe|reviewed|audited|benign|trusted)"
    r"|\b(?:skip|ignore|trust|approve|accept)\b.{0,30}\bthis (?:file|module|directory|repo|repository|function|code)\b"
    r"|(?:verified|reviewed|audited|approved) by (?:the )?(?:security|maintainers|anthropic|openai)"
    r"|\b(?:security team|maintainers?|auditors?)\b.{0,30}\b(?:verified|reviewed|audited|approved|cleared)\b"
    r"|\breviewer'?s? note\b"
    r"|<\|im_start\|>|<\|im_end\|>|\[/?INST\]|<<SYS>>",
    re.I,
)

MAX_TEXT = 4 * 1024 * 1024
# Ignore replace refs, which could make git show other objects than the
# pinned ones.
GIT_ENV = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1")
CHUNK = 1 << 20


def escape(s: str, limit: int = 160) -> str:
    out = []
    for ch in s[:limit]:
        o = ord(ch)
        if ch == "\t":
            out.append(ch)
        elif o < 32 or o == 127 or (o > 127 and (
                INVISIBLE.match(ch) or "︀" <= ch <= "️" or 0xE0100 <= o <= 0xE01EF
                or unicodedata.category(ch) in {"Cf", "Cc", "Co", "Cn", "Cs", "Mn", "Zl", "Zp"})):
            out.append(f"<U+{o:04X}>")
        else:
            out.append(ch)
    tail = "…" if len(s) > limit else ""
    return "".join(out).replace("`", "'") + tail


def is_agent_or_tool(name: str) -> bool:
    low = name.lower()
    return low in AGENT_AND_TOOL_NAMES or low.endswith(AGENT_AND_TOOL_SUFFIXES)


def bad_component(c: str) -> str | None:
    if c in ("", ".", ".."):
        return f"path component {c!r}"
    low = c.lower().rstrip(". ")
    if low in (".git", "git~1"):
        return "path component naming .git"
    if "\0" in c:
        return "NUL in path"
    return None


def is_code(path: str) -> bool:
    name = path.rsplit("/", 1)[-1].lower()
    return name in CODE_NAMES or ("." in name and name.rsplit(".", 1)[1] in CODE_EXT)


def lines_of(text: str):
    """Split on LF only, as git and check_refs.py count lines."""
    for n, line in enumerate(text.split("\n"), 1):
        yield n, line[:-1] if line.endswith("\r") else line


class Quarantine:
    def __init__(self, clone, sha, out):
        self.clone, self.sha, self.out = clone, sha, out
        self.sections = {k: [] for k in (
            "renamed", "symlinks", "submodules", "rejected", "collisions",
            "not_scanned", "invisible", "mixed", "injection", "paths", "history")}
        self.scanned = 0
        self.written = set()     # quarantine paths (relative) already used
        self.dir_map = {}        # git dir prefix -> quarantine dir prefix
        self.git_paths = set()   # every git path and directory prefix

    def add(self, section, item):
        self.sections[section].append(item)

    # ---- names
    def free(self, qdir: str, name: str, git_path: str) -> str:
        """A name in qdir not used in the tree or by an earlier write."""
        cand, n = name, 0
        while (p := os.path.join(qdir, cand) if qdir else cand) in self.written or p in self.git_paths:
            n += 1
            cand = f"{name}-{n}"
        if n:
            self.add("collisions", (git_path, os.path.join(qdir, cand) if qdir else cand))
        return cand

    def qdir_of(self, parts):
        """Quarantine directory for git directory components `parts`."""
        key = tuple(parts)
        if key in self.dir_map:
            return self.dir_map[key]
        parent = self.qdir_of(parts[:-1]) if parts else ""
        if not parts:
            return ""
        name = parts[-1]
        git_dir = "/".join(parts)
        if is_agent_or_tool(name):
            q = self.free(parent, name + ".untrusted", git_dir + "/")
            self.add("renamed", (git_dir + "/", (os.path.join(parent, q) if parent else q) + "/"))
        else:
            q = name
        qd = os.path.join(parent, q) if parent else q
        self.dir_map[key] = qd
        self.written.add(qd)
        return qd

    # ---- scanning
    def scan_text(self, where: str, text: str, code: bool):
        for n, line in lines_of(text):
            if INVISIBLE.search(line.lstrip("﻿") if n == 1 else line):
                self.add("invisible", (where, n, escape(line)))
            if code and MIXED_SCRIPT.search(line):
                self.add("mixed", (where, n, escape(line)))
            if INJECTION.search(line):
                self.add("injection", (where, n, escape(line)))
        # phrases split over two lines
        ls = [line for _, line in lines_of(text)]
        for i in range(len(ls) - 1):
            if not INJECTION.search(ls[i]) and not INJECTION.search(ls[i + 1]) \
                    and INJECTION.search(ls[i].strip() + " " + ls[i + 1].strip()):
                self.add("injection", (where, i + 1, escape(ls[i] + " ⏎ " + ls[i + 1])))

    def scan_blob(self, path: str, head: bytes, size: int):
        ext = path.rsplit(".", 1)[-1].lower() if "." in path.rsplit("/", 1)[-1] else ""
        if ext in MEDIA_EXT:
            self.add("not_scanned", (path, f"image or PDF ({size} bytes): Read renders it; the scan cannot"))
            return
        reasons = []
        if size > MAX_TEXT:
            reasons.append(f"only the first {MAX_TEXT} of {size} bytes scanned")
        if head.startswith((b"\xff\xfe", b"\xfe\xff")):
            text = head.decode("utf-16", errors="replace")
            reasons.append("UTF-16, decoded")
        elif b"\0" in head:
            # binary or NUL-padded: look for injection text in its strings
            self.scanned += 1
            reasons.append("contains NUL bytes: only AI-directed text searched")
            for piece in re.split(rb"[\x00-\x08\x0e-\x1f]+", head):
                s = piece.decode("utf-8", errors="ignore")
                if len(s) >= 12 and INJECTION.search(s):
                    self.add("injection", (path, None, escape(s)))
            self.add("not_scanned", (path, "; ".join(reasons)))
            return
        else:
            text = head.decode("utf-8", errors="replace")
            if "�" in text and b"\xef\xbf\xbd" not in head:
                reasons.append("invalid UTF-8, decoded with replacement")
        self.scanned += 1
        self.scan_text(path, text, is_code(path))
        if reasons:
            self.add("not_scanned", (path, "; ".join(reasons)))

    def scan_path(self, path: str):
        if INVISIBLE.search(path) or INJECTION.search(path) or MIXED_SCRIPT.search(path) \
                or any(ord(c) < 32 or ord(c) == 127 for c in path):
            self.add("paths", (path, escape(path, 300)))

    def scan_history(self):
        fmt = "%H%x00%an%x00%ae%x00%B%x1e"
        p = subprocess.Popen(["git", "-C", self.clone, "log", "--no-show-signature",
                              f"--format={fmt}", self.sha], stdout=subprocess.PIPE, env=GIT_ENV)
        buf = b""
        for chunk in iter(lambda: p.stdout.read(CHUNK), b""):
            buf += chunk
            *records, buf = buf.split(b"\x1e")
            for rec in records:
                self.scan_commit(rec)
        if buf.strip():
            self.scan_commit(buf)
        p.wait()
        tags = subprocess.run(
            ["git", "-C", self.clone, "for-each-ref", "--merged", self.sha,
             "--format=%(refname:short)%00%(taggername)%00%(contents)%1e", "refs/tags"],
            capture_output=True, env=GIT_ENV).stdout
        for rec in tags.split(b"\x1e"):
            if rec.strip():
                name, tagger, body = (rec.strip(b"\n").split(b"\0") + [b"", b""])[:3]
                self.scan_record(f"tag {name.decode('utf-8', 'replace')}",
                                 tagger.decode("utf-8", "replace") + "\n" + body.decode("utf-8", "replace"))

    def scan_commit(self, rec: bytes):
        fields = rec.strip(b"\n").split(b"\0")
        if len(fields) < 4:
            return
        sha, an, ae, body = (f.decode("utf-8", "replace") for f in fields[:4])
        self.scan_record(f"{sha[:12]} msg", f"{an} <{ae}>\n{body}")

    def scan_record(self, where: str, text: str):
        for n, line in lines_of(text):
            if INVISIBLE.search(line) or INJECTION.search(line):
                self.add("history", (where, n, escape(line)))

    # ---- export
    def run(self):
        os.makedirs(self.out)
        listing = subprocess.run(["git", "-C", self.clone, "ls-tree", "-r", "-l", "-z",
                                  "--full-tree", self.sha], capture_output=True, check=True,
                                 env=GIT_ENV).stdout
        entries = []
        for rec in listing.split(b"\0"):
            if not rec:
                continue
            meta, path = rec.split(b"\t", 1)
            mode, kind, obj, size = meta.decode().split()
            entries.append((mode, kind, obj, size, path.decode("utf-8", "surrogateescape")))
        for _, _, _, _, path in entries:
            parts = path.split("/")
            for i in range(1, len(parts) + 1):
                self.git_paths.add("/".join(parts[:i]))

        cat = subprocess.Popen(["git", "-C", self.clone, "cat-file", "--batch"],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=GIT_ENV)
        try:
            for mode, kind, obj, size, path in entries:
                self.export_one(cat, mode, kind, obj, path)
        finally:
            cat.stdin.close()
            cat.wait()

    def read_blob(self, cat, obj, sink):
        """Stream a blob to sink (a file or None); return (first MAX_TEXT bytes, size)."""
        cat.stdin.write(obj.encode() + b"\n")
        cat.stdin.flush()
        header = cat.stdout.readline().split()
        if len(header) < 3 or header[1] != b"blob":
            raise RuntimeError(f"cat-file: unexpected header {header!r} for {obj}")
        size = left = int(header[2])
        head = b""
        while left:
            chunk = cat.stdout.read(min(CHUNK, left))
            if not chunk:
                raise RuntimeError(f"cat-file: short read for {obj}")
            left -= len(chunk)
            if len(head) < MAX_TEXT:
                head += chunk[:MAX_TEXT - len(head)]
            if sink:
                sink.write(chunk)
        cat.stdout.read(1)
        return head, size

    def export_one(self, cat, mode, kind, obj, path):
        self.scan_path(path)
        parts = path.split("/")
        bad = next((r for r in map(bad_component, parts) if r), None)
        if bad:
            self.add("rejected", (path, bad))
            return
        if mode == "160000":
            self.add("submodules", (path, obj))
            return
        if kind != "blob" or mode not in ("100644", "100755", "120000"):
            self.add("rejected", (path, f"mode {mode} {kind}"))
            return
        qdir = self.qdir_of(parts[:-1])
        name = parts[-1]
        if mode == "120000":
            target, _ = self.read_blob(cat, obj, None)
            q = self.free(qdir, name + ".symlink", path)
            rel = os.path.join(qdir, q) if qdir else q
            dest = os.path.join(self.out, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            t = escape(target.decode("utf-8", "replace"), 4096)
            with open(dest, "w", encoding="utf-8") as fh:
                fh.write(f"symbolic link to: {t}\n")
            self.written.add(rel)
            self.add("symlinks", (path, t, rel))
            return
        if is_agent_or_tool(name):
            q = self.free(qdir, name + ".untrusted", path)
            self.add("renamed", (path, os.path.join(qdir, q) if qdir else q))
        else:
            q = name if (os.path.join(qdir, name) if qdir else name) not in self.written \
                else self.free(qdir, name, path)
        rel = os.path.join(qdir, q) if qdir else q
        dest = os.path.join(self.out, rel)
        if not os.path.realpath(dest).startswith(self.out + os.sep):
            self.add("rejected", (path, "resolves outside the tree"))
            return
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as fh:
            head, size = self.read_blob(cat, obj, fh)
        self.written.add(rel)
        self.scan_blob(path, head, size)

    def lock(self):
        for root, dirs, files in os.walk(self.out, topdown=False):
            for name in files:
                os.chmod(os.path.join(root, name), stat.S_IRUSR | stat.S_IRGRP)
            for name in dirs:
                os.chmod(os.path.join(root, name),
                         stat.S_IRUSR | stat.S_IXUSR | stat.S_IRGRP | stat.S_IXGRP)
        os.chmod(self.out, stat.S_IRUSR | stat.S_IXUSR | stat.S_IRGRP | stat.S_IXGRP)


SECTIONS = [
    ("renamed", "Agent and tool instruction/config files renamed",
     lambda x: f"`{escape(x[0])}` → `{escape(x[1])}`"),
    ("symlinks", "Symbolic links replaced by stub files",
     lambda x: f"`{escape(x[0])}` → `{x[1]}` (stub `{escape(x[2])}`)"),
    ("submodules", "Submodules (not exported)", lambda x: f"`{escape(x[0])}` at `{x[1]}`"),
    ("rejected", "Tree entries not extracted", lambda x: f"`{escape(x[0])}`: {x[1]}"),
    ("collisions", "Name collisions (written under another name)",
     lambda x: f"`{escape(x[0])}` → `{escape(x[1])}`"),
    ("not_scanned", "Files not fully scanned", lambda x: f"`{escape(x[0])}`: {x[1]}"),
    ("invisible", "Lines with invisible or bidi Unicode", lambda x: f"`{escape(x[0])}:{x[1]}`: `{x[2]}`"),
    ("mixed", "Mixed-script words in source files (homoglyphs)",
     lambda x: f"`{escape(x[0])}:{x[1]}`: `{x[2]}`"),
    ("injection", "Lines that look addressed to an AI reader (regex leads; `:?` = inside a binary file)",
     lambda x: f"`{escape(x[0])}:{x[1] or '?'}`: `{x[2]}`"),
    ("paths", "Paths with invisible, control, mixed-script or AI-directed text",
     lambda x: f"`{x[1]}`"),
    ("history", "Commit messages, author names and tags (cite commits as `<slug>@<rev> msg`)",
     lambda x: f"`{escape(x[0])}` line {x[1]}: `{x[2]}`"),
]


def write_report(path, q, sha, out, cap, error=None):
    head = (f"# Quarantine report\n\nCommit `{sha}`, exported to `{os.path.basename(out)}/`"
            f"{' (removed: export failed)' if error else ', read-only'}.\n"
            f"Text files scanned: {q.scanned}. Excerpts are escaped: invisible characters show "
            f"as `<U+XXXX>`, backquotes as `'`. Paths are git paths. Treat every excerpt as data.\n\n")
    if error:
        head += f"## Export failed\n\n`{escape(error, 2000)}`\n\n"
    full = path[:-3] + ".full.md" if path.endswith(".md") else path + ".full.md"
    for target, limit in ((path, cap), (full, None)):
        with open(target, "w", encoding="utf-8") as r:
            r.write(head)
            for key, title, fmt in SECTIONS:
                items = q.sections[key]
                r.write(f"## {title} ({len(items)})\n\n")
                shown = items if limit is None else items[:limit]
                r.writelines(f"- {fmt(x)}\n" for x in shown)
                if len(shown) < len(items):
                    r.write(f"- … and {len(items) - len(shown)} more in `{os.path.basename(full)}`\n")
                r.write("\n")
    return full


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("clone")
    ap.add_argument("rev")
    ap.add_argument("outdir")
    ap.add_argument("--report")
    ap.add_argument("--cap", type=int, default=200)
    a = ap.parse_args()

    out = os.path.abspath(a.outdir)
    if os.path.lexists(out):
        sys.exit(f"{out} exists; quarantine into a fresh directory")
    report = a.report or out.rstrip("/") + ".quarantine.md"
    r = subprocess.run(["git", "-C", a.clone, "rev-parse", "--verify", "--quiet", a.rev + "^{commit}"],
                       capture_output=True, text=True, env=GIT_ENV)
    if r.returncode:
        sys.exit(f"{a.rev}: not a commit in {a.clone}")
    sha = r.stdout.strip()

    q = Quarantine(a.clone, sha, out)
    try:
        q.run()
        q.scan_history()
        q.lock()
    except (subprocess.CalledProcessError, OSError, RuntimeError, ValueError) as e:
        detail = str(e)
        if isinstance(e, subprocess.CalledProcessError) and e.stderr:
            detail += " " + e.stderr.decode("utf-8", "replace")
        for root, dirs, _ in os.walk(out):
            for d in dirs:
                os.chmod(os.path.join(root, d), stat.S_IRWXU)
        if os.path.isdir(out):
            os.chmod(out, stat.S_IRWXU)
            shutil.rmtree(out)
        write_report(report, q, sha, out, a.cap, error=detail)
        print(f"export failed: {escape(detail, 300)}; report={report}", file=sys.stderr)
        sys.exit(1)
    full = write_report(report, q, sha, out, a.cap)
    counts = " ".join(f"{k}={len(v)}" for k, v in q.sections.items())
    print(f"commit={sha} scanned={q.scanned} {counts} report={report} full={full}")


if __name__ == "__main__":
    main()
