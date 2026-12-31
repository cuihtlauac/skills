# skills

My Claude Code global config and skills. Snapshot of how I run Claude
Code day-to-day — opinionated for OCaml work and empirical/lab-notebook
projects.

## What's in here

- `CLAUDE.md` — global instructions loaded for every project I open.
  Web-search rules, OCaml build conventions (`opam exec --`), and a
  redaction rule for any text destined for a public record (commits,
  PRs, issues, Slack to non-private channels).
- `skills/lab-notebook/` — discipline for projects that keep an
  append-only `lab/results/` notebook of experimental runs. Enforces
  "results files are never overwritten", "sweep drivers print, don't
  persist", "the human decides what to record".
- `skills/session-backlog/` — pattern for organizing work across
  Claude Code sessions via `backlog.md` (pending) and `changelog.md`
  (done). Three phases: start, mid-session, wrap.
- `skills/ingest-document/` — turn a new source document (PDF, slide
  deck, Word file, spreadsheet) into page-anchored text, a vision
  transcription of slides and figures (Gantt charts as tables), and
  cited facts whose quotes are machine-checked against the PDF text
  layer. Local-only, for confidential dossiers. Ships three checkers:
  low-text page triage, transcript coverage, quote verification.
- `skills/ingest-repo/` — the same for a git repository: pin it at a
  commit, inventory it (with a triage of generated and vendored files),
  compute contributor statistics (activity, areas, bus factor), map its
  architecture, and extract facts cited to `<slug>@<commit>:<path>#L<a>-<b>`
  whose quotes are machine-checked against git. Shares the registry and
  facts tree with `ingest-document`.
- `skills/fpva/` — manual, asset-first vulnerability assessment of a
  codebase with First Principles Vulnerability Assessment (Kupsch et al.,
  CCSW 2010): architecture and attack surface, resources and their
  value, privileges and trust delegation, then component evaluation
  along the paths to high-value assets. Findings are cited
  source-to-sink traces, reachability included, checked against git by
  `ingest-repo`'s checker (`--exact --require-source`); no exploit code
  is written and the target is never built or run. The target is
  treated as possibly hostile: a quarantine script exports the pinned
  commit read-only straight from git objects (no `.gitattributes`, no
  smudge filters), renames agent-instruction and tool-config files
  (ignore files included), defuses symlinks, and flags bidi/invisible
  Unicode, homoglyphs, and text addressed to an AI reader in files,
  paths and commit messages. A read-only subagent definition and an
  out-of-band disclosure channel keep findings from leaking.
- `skills/upstream-contrib/` — contributing bug reports and fixes to a
  project you don't maintain: a PR alone for simple or test-free
  changes, an issue and a fix PR for the rest; tests-then-fix branches
  on a fork; Fable reviews; filing only on request. Per project, it
  derives a profile (contributing and AI rules to enforce, the style of
  merged PRs and addressed issues, the maintainers' expertise for the
  review agents). Ships a "contrib queue" artifact page, each queue
  named after a tributary picked at random, whose shared
  database holds the profile and the work, for every machine and
  session, with a GitHub-like draft and diff view and a box that sends
  requests from the page to a Claude session, and a "contrib dashboard"
  page over all the queues: what is to review, ready to file or upstream.

## Layout

The repo is intended to be cloned directly as `~/.claude` (or copied
into an existing one). The published tree contains only the shareable
parts; the rest of `~/.claude` (sessions, caches, history) is excluded
by an allowlist `.gitignore`.

```
.
├── CLAUDE.md
├── README.md
├── LICENSE
└── skills/
    ├── fpva/
    ├── ingest-document/
    ├── ingest-repo/
    ├── lab-notebook/
    ├── narrative-science/
    ├── ocaml/
    ├── redact-publish/
    ├── session-backlog/
    └── upstream-contrib/
```

## Install

If you do not yet have `~/.claude`:

```
git clone git@github.com:cuihtlauac/skills.git ~/.claude
```

If `~/.claude` already exists, clone elsewhere and copy what you want:

```
git clone git@github.com:cuihtlauac/skills.git /tmp/skills
cp /tmp/skills/CLAUDE.md ~/.claude/
cp -r /tmp/skills/skills ~/.claude/
```

## License

[CC0 1.0 Universal](LICENSE) — public domain dedication. Copy, adapt,
remix without attribution.
