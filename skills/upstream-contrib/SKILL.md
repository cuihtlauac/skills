---
name: upstream-contrib
description: Contribute bug reports and fixes to open-source projects the user does not maintain, through a review loop that ends with filing upstream, wherever it takes contributions (GitHub, GitLab, Forgejo, Tangled, Gerrit, SourceHut, Bugzilla, mailing lists, email). Covers the project profile (where and how it takes issues and changes, its contributing and AI policies, the style of its merged changes and addressed issues, its maintainers' expertise, which reviewers take on), choosing between a change alone and an issue plus fix, drafting in the maintainers' register, fix branches on the user's remote (tests, then fix), Fable reviews, and a "contrib queue" artifact whose database is the state every machine and session shares. Use when the user reports or fixes a bug in someone else's project, or asks to draft, review, reword, file or track an upstream issue, PR, MR, Gerrit change, patch series, mail report or comment, mentions the contrib queue or the contrib dashboard, or a turn starts with a request from a queue page.
---

# Contributing upstream

The loop: find a bug, prove it on the project's main branch, write it up,
fix it on a branch of the user's fork, have a fresh reviewer with the
maintainers' expertise tear the branch and the texts apart, apply the list,
let the user edit the text in the queue, and file only when the user says
so. The queue artifact gives a forge-like view (draft, checks, commits,
diff) before anything is public.

Four things change from one project to the next, and they make up its
**project profile** (`profile.md`). They are where and how it takes
issues and changes, the contributing and AI rules to enforce, the style
to match, and the maintainers' profile the review agents take on.
Everything else in this skill is the same for every project. Its words
follow GitHub's ("PR", "fork", "file"); read them as whatever the
profile's channels call them: a merge request, a Gerrit change, a patch
series, a mail.

Other files here:
- `profile.md`: deriving, storing and refreshing the project profile.
- `forges.md`: each channel (GitHub, GitLab, Forgejo, Tangled, Gerrit,
  mail, SourceHut, Bugzilla, others): how to find it, file, search, read,
  revise and sync there, and the profile's `forge` object.
- `writing.md`: the user's own bar for every text, on top of the profile's
  style. Read it before drafting or rewording anything.
- `review-brief.md`: the briefs for the Fable reviewers.
- `queue.md`: the queue artifact (data model, sync, requests from the page,
  several machines). Read it before touching the queue.
- `queue.html`: the queue page to publish for a new queue.
- `dashboard.md`: the dashboard over all the queues (data model, refreshing
  a queue's row, creating it).
- `dashboard.html`: the dashboard page to publish when there is none.
- `scripts/branch_changes.py`: a branch's commits and diff as the queue's
  `changes` field.
- `scripts/queue_summary.py`: a queue's documents as its dashboard row.
- `scripts/queue_name.py`: a fresh name for a new queue, a tributary picked
  at random.

## Shared state, several machines

The user works from several computers and several sessions at once. Only
these are shared, so only these hold state:

| What | Where |
| :--- | :--- |
| Profile, status, order, drafts, notes, requests, branch heads | the queue artifact's database |
| Code | branches on the user's remote (`fork`): a fork on the forge, or for Gerrit and mail a repository the user owns |
| What is public | upstream: its repository (`origin`), tracker, review system or mailing list |
| The overview of every queue | the dashboard artifact's database: copies, refreshed from the queues, never the source |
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
   there is none; a project with no repository, such as a specification,
   has no clone and no branches). Check it has a `fork` remote the user
   can push to (`forges.md`, "The user's remote").
2. `git fetch origin` and `git fetch fork`, separately (a combined fetch
   failed in some setups).
3. Find the project's queue: the URL the user gave, or the queue they named
   ("the Moselle queue"), or else `Artifact` `action: "list"`, titles
   starting "<Project> contrib queue". Several and none named: ask which,
   listing their names. A queue whose `meta/queue.schema` is missing or
   below 2: upgrade it first (`queue.md`, "A new queue, or upgrading an old
   one"); one whose `meta/queue.page` is missing or below 2: republish its
   page (same section). No queue yet, or the user asks for a fresh one:
   create one (same section), and give the user its name with its link.
4. Read `meta/profile`, `meta/queue`, `steps` and the open `requests` with
   `ArtifactData` (`out_dir` in the scratchpad; step documents can be
   large). No profile, or a stale one, or one without `channels`: derive
   it (`profile.md`) before drafting anything.
5. Sync (`queue.md`, "Sync") and report drift in a few lines: new
   maintainer reviews and comments first.
6. List open requests from the page, oldest first, and work them
   (`queue.md`, "Requests from the page").

When the work on a queue is done, refresh its row on the dashboard
(`dashboard.md`). If the user names no project ("what's waiting for me?",
"show my queues"), refresh the whole dashboard and give its link.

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
- Before drafting either, search issues **and** changes, open and closed,
  with the search commands of the profile's `channels` (`gh pr list -R
  <repo> --state all --search …` and `gh issue list` on GitHub). An issue
  already fixed by an open change is noise for the maintainers. When a
  filed issue turns out to overlap someone's change, post a one-line
  comment ("Fix proposed in #N.") and drop or stack your branch.
- Where issues and changes share one channel (a mailing list), "issue,
  then a fix" is a report and then a patch replying to it, or the patch
  alone with the report in its message; the profile's `routing` says
  which the project prefers.

## The pipeline

Each item is a step in the queue, named by its id. Whenever you name one to
the user, make the id a link to its row: `[s04](<queue link>#s04)`
(`queue.md`, "Identifiers"). Kinds: `issue` (a draft issue, bug or report),
`pr` (a branch and its change: PR, MR, Gerrit change or patch series),
`comment` (a comment on an issue, or a reply in a mail thread).

1. **Prove it.** Reproduce on the main branch, pinned to a SHA. Where the
   bug is about what one tool claims, compare with what actually happens at
   run time. Note the exact command and output.
2. **Draft the issue** (kind `issue`) straight into the queue: `draftTitle`,
   `draftBody`, `draftNotes` (evidence, and anything not for upstream),
   in the channel's markup (Markdown, or plain text for mail). Style: the
   profile, then `writing.md`. Every check starts false.
3. **Review the draft** with a Fable reviewer (`review-brief.md`, issue
   brief). Apply its list; bump `fableReviews`. Never tick
   `manualReview`: that box is the user's own reading, and a Fable review
   is not one (`queue.md`, "Checks").
4. **File the issue** when the user says so (Filing). Record the number.
5. **Branch.** On the fork, from the main branch or stacked on the open PR
   it needs (record `dependsOn`, and `needsPrOf` when the base is one of
   the queue's own steps). Two commits, unless the profile says the project
   squashes or wants one: the tests recording the current wrong output,
   then the fix that flips them. Every commit builds; the last passes the
   tests and the project's formatter. Trailers as the profile requires
   (`git commit -s` for a DCO) and as the session's attribution says. Push,
   then write `changes` (`scripts/branch_changes.py`) and the PR draft into
   the step. Where the commit message is the description (Gerrit, a
   single mailed patch), the draft is that message's subject and body; a
   series of several mailed patches has a cover letter as its draft.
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
   `draftNotes`, never over their fields. The user ticks `manualReview`
   once they have read it.
9. **File the PR** when the user says so (Filing). Record the number or
   Message-ID, tick `filed`; follow-ups (a comment on the issue, a rebase
   of stacked branches) become their own steps.
10. **After filing**: sync picks up reviews and comments; a maintainer's
    request sends the branch through 6–9 again. Where upstream numbers
    revisions (a Gerrit patchset, a Tangled version, a mailed v2), each
    new one is filed like the first, on the user's word, and bumps
    `revision`. CHANGELOG entries follow the profile, and need the PR
    number, so they come after filing.

A closely related bug found while fixing one is fixed in the same branch,
with its own test, not pushed off to "its own issue". The PR text then
numbers the bugs, each tagged **#N** or **New**, the reported one first,
the rest in order of discovery.

## Filing

Claude files only on an explicit instruction ("file s12", "post the
comment", "send v2"), from the terminal or from a page request the user
confirmed (`queue.md`). Then:
- Read the step fresh and file its `draftTitle`/`draftBody` verbatim.
  Don't "fix" text the user edited; if something in it is wrong, stop and
  say so. A placeholder still in it (`#ISSUE_sNN`, `#PR_sNN`) means a step
  it needs is not filed: stop and say which.
- Where the commit message is the text (Gerrit, a single mailed patch),
  first make the commit's subject and body equal the draft, keeping its
  trailers. Then push to `fork` with a lease and refresh `changes`
  (`queue.md`), so that what is filed is what the queue shows.
- Check it against the profile's policies (required template sections or
  checkboxes, AI disclosure, sign-off) and run the `redact-publish` checks.
- File with the commands of the profile's `channels` (`forges.md` has
  them per channel; on GitHub: `gh issue create -R <repo> --title …
  --body-file …`, `gh pr create -R <repo> --base <main> --head
  <user>:<branch> --title … --body-file …`, `gh issue comment N -R <repo>
  --body-file …`). A stacked change still targets the main branch; its
  text says what it is stacked on.
- When Claude cannot file there (a web form only, an account or key
  Claude has no access to), the user files. Give them the title and the
  body, the body piped to `wl-copy` as well, and the link to the form
  (`forge` `newUrl`). Then ask for the number or URL.
- Mail to a public list, or a tracker that takes mail, is filing like any
  other. Claude sends it only where `git send-email` or `b4` is set up on
  this machine (`git config sendemail.smtpServer`), with a `--dry-run`
  first. Otherwise Claude prepares the messages (`git format-patch` files,
  or the subject and body) and the user sends them. Patches never go
  through a webmail, which rewraps lines.
- Mail addressed only to people, with no public list, is person-to-person
  correspondence in the user's name. Claude prepares it (a draft in the
  user's mailbox through the Gmail connector when there is one, else the
  text) and the user sends it. On an explicit request to send it, Claude
  does not act on that request but asks for a second confirmation, and
  sends only after it; never from a page request.
- Write the number (or Message-ID, and `revision` where there is one)
  back and tick `filed`/`posted`. Then replace this step's placeholder
  (`#ISSUE_sNN` or `#PR_sNN`) with the reference, in the project's
  notation, in the other steps (`str_replace`, `replace_all`).
  In a step whose `draftEdited` is true, ask first.

## The user's defaults

They apply unless the profile's policies say otherwise; the project's rules
always win.
- Issues and reports end, after a blank line, with
  `Discovered and drafted by Claude, reviewed, verified and edited manually`
  (no period).
- PR descriptions and cover letters end with `Written with Claude's help`;
  never the "Generated with Claude Code" footer. Where the description is
  a commit message (Gerrit, a single mailed patch), the line would land
  in the project's history, so it is left out. The commit's trailer is
  the disclosure there: `Co-Authored-By:`, or the tag the project asks
  for.
- Commits carry the `Co-Authored-By:` trailer from the session's
  attribution.
- PR descriptions are drafts the user rewrites; never present one as final.

## Tooling notes

- Per-channel quirks (an empty `gh issue view`, Gerrit's `)]}'` guard,
  GitLab's `opened` state) are in `forges.md`; project-specific ones go
  in the profile's `channels`.
- zsh neither word-splits unquoted variables nor reads `$b:c` literally
  (`:c` is a modifier); in loops that build commands, use `${=b}` to
  split, `${b}` before a `:`, or `sh -c`.
- Project build quirks (toolchains, switches, test harness flags) belong in
  the profile's `build` section, where reviewers get them too.
