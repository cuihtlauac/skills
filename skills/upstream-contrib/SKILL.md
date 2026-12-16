---
name: upstream-contrib
description: Contribute bug reports and fixes to an open-source project the user does not maintain, through a review loop that ends with the user filing on GitHub. Covers the project profile (its contributing and AI policies, the style of its merged PRs and addressed issues, the expertise of its maintainers, which the review agents take on), choosing between a PR alone and an issue plus fix PR, drafting texts in the maintainers' register, fix branches on the user's fork (tests commit, then fix commit), Fable reviews, and a "contrib queue" artifact whose shared database is the state every machine and session works from. Use when the user reports or fixes a bug in someone else's project, asks to draft, review, reword, file or track an upstream issue, PR, branch or issue comment, mentions the contrib queue (formerly "PR queue"), or when a turn starts with a request sent from a queue page.
---

# Contributing upstream

The loop: find a bug, prove it on the project's main branch, write it up,
fix it on a branch of the user's fork, have a fresh reviewer with the
maintainers' expertise tear the branch and the texts apart, apply the list,
let the user edit the text in the queue, and file only when the user says
so. The queue artifact gives a GitHub-like view (draft, checks, commits,
diff) before anything is public.

Three things change from one project to the next, and they make up its
**project profile** (`profile.md`): the contributing and AI rules to
enforce, the style to match, and the maintainers' profile the review
agents take on. Everything else in this skill is the same for every
project.

Other files here:
- `profile.md`: deriving, storing and refreshing the project profile.
- `writing.md`: the user's own bar for every text, on top of the profile's
  style. Read it before drafting or rewording anything.
- `review-brief.md`: the briefs for the Fable reviewers.
- `queue.md`: the queue artifact (data model, sync, requests from the page,
  several machines). Read it before touching the queue.
- `queue.html`: the queue page to publish for a new queue.
- `scripts/branch_changes.py`: a branch's commits and diff as the queue's
  `changes` field.
- `scripts/queue_name.py`: a fresh name for a new queue, a tributary picked
  at random.

## Shared state, several machines

The user works from several computers and several sessions at once. Only
these are shared, so only these hold state:

| What | Where |
| :--- | :--- |
| Profile, status, order, drafts, notes, requests, branch heads | the queue artifact's database |
| Code | branches on the user's fork (the `fork` remote) |
| What is public | the upstream repository (`origin`) |
| This process | this skill (the user's skills repo) |

Not shared: the scratchpad, worktrees, local branches, toolchains, and
Claude's memory directory. So:
- Never record a local path in the queue; use branch names, SHAs and
  repo-relative paths.
- A rule about the project goes into its profile; a rule about the process
  goes into this skill (by PR to the skills repo). Not into memory: the
  other machines never see it.
- Push every commit you want kept.

## Start of every session

1. Find the clone: the git repo whose `origin` is the upstream (ask if
   there is none). Check it has a `fork` remote on the user's account.
2. `git fetch origin` and `git fetch fork`, separately (a combined fetch
   failed in some setups).
3. Find the project's queue: the URL the user gave, or the queue they
   named ("the Moselle queue"), or else `Artifact` `action: "list"`,
   titles starting "<Project> contrib queue". Several and none named: ask
   which, listing their names. A queue titled "<Project> PR queue" (the
   old name) or without a name: upgrade it (`queue.md`, "A new queue, or
   upgrading an old one"). No queue yet, or the user asks for a fresh one:
   create one (same section), and give the user its name with its link.
4. Read `meta/profile`, `meta/queue`, `steps` and the open `requests` with
   `ArtifactData` (`out_dir` in the scratchpad; step documents can be
   large). No profile, or a stale one: derive it (`profile.md`) before
   drafting anything.
5. Sync (`queue.md`, "Sync") and report drift in a few lines: new
   maintainer reviews and comments first.
6. List open requests from the page, oldest first, and work them
   (`queue.md`, "Requests from the page").

## Issue, PR, or both

Unless the profile's policies say otherwise (some projects want an issue
before any PR, or a discussion before a large change):

- **PR alone**, no issue: the change is simple or cannot carry a test, and
  the PR text alone explains it (a doc fix, a one-file fix whose symptom
  fits in two sentences).
- **Issue, then a fix PR**: anything that needs a reproduction, a test, a
  soundness argument or a design choice, or that someone else may fix.
  File the issue first; the PR says `Fixes #N`.
- **Issue alone**: the user is not fixing it (a feature request, a bug
  outside their reach). Say so; don't start a branch.
- Before drafting either, search issues **and** PRs, open and closed
  (`gh pr list -R <repo> --state all --search …`, same with `gh issue
  list`). An issue already fixed by an open PR is noise for the
  maintainers. When a filed issue turns out to overlap someone's PR, post
  a one-line comment ("Fix proposed in #N.") and drop or stack your branch.

## The pipeline

Each item is a step in the queue. Kinds: `issue` (a draft issue), `pr` (a
branch and its PR text), `comment` (an issue comment to post).

1. **Prove it.** Reproduce on the main branch, pinned to a SHA. Where the
   bug is about what one tool claims, compare with what actually happens at
   run time. Note the exact command and output.
2. **Draft the issue** (kind `issue`) straight into the queue: `draftTitle`,
   `draftBody`, `draftNotes` (evidence, and anything not for GitHub).
   Style: the profile, then `writing.md`.
3. **Review the draft** with a Fable reviewer (`review-brief.md`, issue
   brief). Apply its list; bump `fableReviews`.
4. **File the issue** when the user says so (Filing). Record the number.
5. **Branch.** On the fork, from the main branch or stacked on the open PR
   it needs (record `dependsOn`, and `needsPrOf` when the base is one of
   the queue's own steps). Two commits, unless the profile says the project
   squashes or wants one: the tests recording the current wrong output,
   then the fix that flips them. Every commit builds; the last passes the
   tests and the project's formatter. Trailers as the profile requires
   (`git commit -s` for a DCO) and as the session's attribution says. Push,
   then write `changes` (`scripts/branch_changes.py`) and the PR draft into
   the step.
6. **Review the branch** with a Fable reviewer (`review-brief.md`, branch
   brief): correctness first, then tests, commit messages, PR draft. Re-run
   after any rework of substance; a re-review is "fresh" (told that earlier
   reviews exist and not to trust them).
7. **Apply the list** the user picks ("apply 1 to 5"), amend or reword the
   commits, push with a lease (`queue.md`), refresh `changes` and the draft.
   Items the reviewer put under Decisions go to the user as questions with
   a recommendation; never pick an option silently.
8. **The user edits the draft** in the queue (`draftEdited` turns true).
   From then on their text wins: propose wording in a reply or in
   `draftNotes`, never over their fields.
9. **File the PR** when the user says so (Filing). Record the number, tick
   `filed`; follow-ups (a comment on the issue, a rebase of stacked
   branches) become their own steps.
10. **After filing**: sync picks up reviews and comments; a maintainer's
    request becomes a new round of 7–9 on the same branch. CHANGELOG
    entries follow the profile, and need the PR number, so they come after
    filing.

A closely related bug found while fixing one is fixed in the same branch,
with its own test, not pushed off to "its own issue". The PR text then
numbers the bugs, each tagged **#N** or **New**, the reported one first,
the rest in order of discovery.

## Filing

Claude files only on an explicit instruction ("file 1215", "post the
comment"), from the terminal or from a page request the user confirmed
(`queue.md`). Then:
- Read the step fresh and file its `draftTitle`/`draftBody` verbatim.
  Don't "fix" text the user edited; if something in it is wrong, stop and
  say so. A placeholder still in it (`#ISSUE_sNN`, `#PR_sNN`) means a step
  it needs is not filed: stop and say which.
- Check it against the profile's policies (required template sections or
  checkboxes, AI disclosure, sign-off) and run the `redact-publish` checks.
- Issue: `gh issue create -R <repo> --title … --body-file …`. PR: `gh pr
  create -R <repo> --base <main> --head <user>:<branch> --title …
  --body-file …` (a stacked PR still targets the main branch; its text
  says what it is stacked on). Comment: `gh issue comment N -R <repo>
  --body-file …`.
- Write the number back, tick `filed`/`posted`, set `syncedAt`. Then
  replace this step's placeholder (`#ISSUE_sNN` or `#PR_sNN`) with the
  number in the other steps (`str_replace`, `replace_all`); in a step whose
  `draftEdited` is true, ask first.

## The user's defaults

They apply unless the profile's policies say otherwise; the project's rules
always win.
- Issues end, after a blank line, with
  `Discovered and drafted by Claude, reviewed, verified and edited manually`
  (no period).
- PR descriptions end with `Written with Claude's help`; never the
  "Generated with Claude Code" footer.
- Commits carry the `Co-Authored-By:` trailer from the session's
  attribution.
- PR descriptions are drafts the user rewrites; never present one as final.

## Tooling notes

- If `gh issue view` prints nothing, `gh api repos/<repo>/issues/N`
  gives the same issue.
- zsh neither word-splits unquoted variables nor reads `$b:c` literally
  (`:c` is a modifier); in loops that build commands, use `${=b}` to
  split, `${b}` before a `:`, or `sh -c`.
- Project build quirks (toolchains, switches, test harness flags) belong in
  the profile's `build` section, where reviewers get them too.
