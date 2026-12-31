# The project profile

What is specific to one upstream project, worked out from its repository
and its history rather than assumed. The profile is stored in the queue as
`meta/profile`, so every machine and session reads the same one, and the
user can read and edit it on the page.

It answers four questions:
1. **Where and how do contributions go?** The issue tracker and the
   review channel (a forge, Gerrit, a bug tracker, a mailing list), the
   commands that file, read and revise there, and the project's notation.
   Everything below is read through them.
2. **What rules must every contribution follow?** Contributing guide, AI
   policy, templates, sign-off, changelog, formatting, CI. Enforced at
   drafting, review and filing.
3. **What does a welcome contribution look like here?** Measured from
   merged PRs and issues that were addressed, not from general taste. Every
   draft matches it.
4. **Who reviews, and what do they know?** The maintainers' expertise,
   which the review agents take on, and what "correct" means for this
   project.

## Fields of `meta/profile`

The six sections (`channels`, `policies`, `style`, `reviewers`, `build`,
`routing`) are Markdown, written for the session and the review agents,
terse, each claim with its source (file, PR or issue number, URL). The
other fields are plain values; `forge` and `edited` are objects.

| Field | Content |
| :--- | :--- |
| `project` | short name used in titles ("Catala") |
| `repo`, `fork`, `base` | the upstream repository as its forge names it (`Owner/repo`, `group/sub/repo`, a Gerrit project), the user's remote, the main branch |
| `url` | https link to the project's page, shown at the top of the queue and on the dashboard. Optional on GitHub, where it is worked out from `repo`; elsewhere give the repository's page, or the project's site when it has no repository |
| `forge` | the page's view of the channels: names, notation, link templates (`forges.md`) |
| `channels` | where issues and changes go, the accounts and set-up they need, and the checked commands to file, search, read, revise and sync there |
| `derivedAt` | ms timestamp |
| `derivedFrom` | what was read, on one plain line (the page shows it after "Derived … from"): PR and issue ranges sampled |
| `derivedSha` | the main-branch SHA the profile was derived at |
| `policyPaths` | `[path]`: the repo-relative files read for `policies` in step 2 |
| `policies` | the rules to enforce, each quoted or cited |
| `style` | the measured register for issues, PRs, commits and comments |
| `reviewers` | the maintainers, their expertise, what they push back on, what "correct" means here: the persona for review agents |
| `build` | build, test and run commands, toolchain needs, quirks that cost a round |
| `routing` | optional: project rules that override "PR alone vs issue + PR" |
| `edited` | `{field: true}` for sections the user edited on the page |

A section with `edited.<field>` true is the user's: propose changes to it,
don't overwrite it.

## Deriving it

Run this when the project has no profile, and refresh it (below). Use a
general-purpose subagent if the sampling would flood the session; give it
this section as its brief and have it return the fields.

### 1. Channels

Find where issues and where changes go, and how (`forges.md`, "Finding
the channels"). Check every command on this project before recording it:
run the CLI's `--help` and read one existing issue and one existing change
with it. Then write `channels` with commands, accounts, set-up, notation
and markup. Off GitHub, write `url`. Also write `forge` from the matching
`forges.md` section, with this project's hosts and paths in its templates.

The samples below use GitHub's commands. On another channel, use the
read and search commands of `channels`. Where a channel has no corpus to
sample (a private address, a new tracker), say so, and let the
channel's own conventions stand in, as for mail: plain text, 72
columns, interleaved replies.

### 2. Policies

Read, in the clone and in the org's `.github` repository (`gh api
repos/<owner>/.github/contents/…`), whichever exist:
- `CONTRIBUTING*`, `.github/CONTRIBUTING.md`, `docs/contributing*`;
- `.github/pull_request_template.md`, `.github/ISSUE_TEMPLATE/*`;
- an AI policy: a dedicated file, or a section of the contributing guide,
  README or docs (`grep -riE "\bAI\b|LLM|generated|copilot|claude|chatgpt"`).
  Also search PR discussions for maintainers stating one (`gh search prs
  --repo <repo> "AI"`, `gh search issues …`);
- sign-off: DCO (`Signed-off-by` in recent merged commits, a DCO bot), a
  CLA bot's comments on recent PRs;
- for mail and Gerrit projects: `Documentation/process/`,
  `SubmittingPatches`, the list's posting rules, and the review system's
  required trailers and votes;
- `CHANGELOG*`/`CHANGES*` conventions, and maintainers' comments about
  them on PRs ("the changelog should only…");
- formatter and CI configuration: what fails a PR.

Write each rule as the project states it, quoted or closely cited, then
what it means for a contribution by the user with Claude's help (who writes
the description, what to disclose, what scope to keep, whether to ask
before a large change). Record every file read in `policyPaths`, those of
the org's `.github` repository as `<owner>/.github:<path>`.

### 3. Style

Sample, with `gh … --json` and `jq`:
- the last 30 merged PRs (`gh pr list -R <repo> --state merged --limit 30
  --json number,title,body,author,additions,deletions`), noting which are
  by maintainers;
- the last 30 issues closed as completed (`gh issue list -R <repo> --state
  closed --search "reason:completed" --limit 30 --json …`): these got
  addressed, so they are the register that works;
- the last 50 non-merge commits on the main branch, and whether PRs land
  squashed, rebased or merged.

Measure and record: title length (median, range), sentence case, area
prefixes and how often; body length in words (median, middle half), for
maintainers' and outsiders' texts; code blocks, headings, bullet lists,
template sections kept or deleted; first lines (`Fixes #N`); how a cause or
a fix is offered; commit subject and body habits, trailers. Quote two or
three short phrases that show the tone. End with plain guidelines: "Issue:
title under 70 characters, 60–160 words, symptom → snippet → command and
output → what is wrong."

### 4. Reviewers

- Maintainers: `CODEOWNERS`, `MAINTAINERS*`, and who merges and reviews
  (`gh pr list --state merged --limit 100 --json mergedBy,reviews`; on
  Gerrit, who votes Code-Review +2; on a list, who applies patches and
  who answers them).
- Expertise: the repository's languages and domain (README, papers or docs
  it cites), and what the maintainers comment on in reviews (`gh api
  repos/<repo>/pulls/N/comments` on a few reviewed PRs): what they ask for,
  what they reject.
- What "correct" means here, as the review's first question: for a
  compiler, the semantics are preserved; for a verifier, it never reports
  success where the program fails; for a library, the API contract and
  compatibility hold; for docs, what is written matches the code.

Write `reviewers` as the persona a review agent takes on: "Readers are
<who>: experts in <fields>. They <habits>." followed by the correctness
question and the specific cases that matter in this codebase.

### 5. Build

From the project's `CLAUDE.md`, README, Makefile or CI: build, test, run
one test, accept new expected output, format. Then the quirks found while
working (a toolchain only one environment has, a flag without which a tool
uses the wrong libraries, what a fresh worktree lacks). Name toolchains by
what they need ("the opam switch with the z3 binding"), not by one
machine's local name, or give the name as "was <name>".

## Refreshing it

Re-derive the affected section, and tell the user what changed, when:
- it is over three months old;
- filing, reading or syncing fails, or upstream moves (a new tracker, a
  repository leaving GitHub): re-derive `channels` and `forge`;
- the policy files changed since it was derived (`git log --oneline
  <derivedSha>..origin/<base> -- <policyPaths…>`; for the org's `.github`
  files, `gh api 'repos/<owner>/.github/commits?path=<path>&since=<derivedAt
  as ISO 8601>'` lists the commits), or a new one appeared (`git diff
  --name-only --diff-filter=A <derivedSha> origin/<base>`, matched against
  the patterns of step 2);
- a maintainer pushes back on a contribution's form or scope: add what they
  said to `policies` or `style`, with the PR number;
- working on a branch reveals a build quirk: add it to `build`.

Write with a pinned `ArtifactData update` like any other queue document.
