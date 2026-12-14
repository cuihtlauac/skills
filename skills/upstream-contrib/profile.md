# The project profile

What is specific to one upstream project, worked out from its repository
and its history rather than assumed. The profile is stored in the queue as
`meta/profile`, so every machine and session reads the same one, and the
user can read and edit it on the page.

It answers three questions:
1. **What rules must every contribution follow?** Contributing guide, AI
   policy, templates, sign-off, changelog, formatting, CI. Enforced at
   drafting, review and filing.
2. **What does a welcome contribution look like here?** Measured from
   merged PRs and issues that were addressed, not from general taste. Every
   draft matches it.
3. **Who reviews, and what do they know?** The maintainers' expertise,
   which the review agents take on, and what "correct" means for this
   project.

## Fields of `meta/profile`

The five sections (`policies`, `style`, `reviewers`, `build`, `routing`)
are Markdown, written for the session and the review agents, terse, each
claim with its source (file, PR or issue number). The other fields are plain
values; `edited` is an object.

| Field | Content |
| :--- | :--- |
| `project` | short name used in titles ("Catala") |
| `repo`, `fork`, `base` | `Owner/repo` upstream, the user's fork, the main branch |
| `derivedAt` | ms timestamp |
| `derivedFrom` | what was read, on one plain line (the page shows it after "Derived … from"): PR and issue ranges sampled |
| `derivedSha` | the main-branch SHA the profile was derived at |
| `policyPaths` | `[path]`: the repo-relative files read for `policies` in step 1 |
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

### 1. Policies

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
- `CHANGELOG*`/`CHANGES*` conventions, and maintainers' comments about
  them on PRs ("the changelog should only…");
- formatter and CI configuration: what fails a PR.

Write each rule as the project states it, quoted or closely cited, then
what it means for a contribution by the user with Claude's help (who writes
the description, what to disclose, what scope to keep, whether to ask
before a large change). Record every file read in `policyPaths`, those of
the org's `.github` repository as `<owner>/.github:<path>`.

### 2. Style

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

### 3. Reviewers

- Maintainers: `CODEOWNERS`, `MAINTAINERS*`, and who merges and reviews
  (`gh pr list --state merged --limit 100 --json mergedBy,reviews`).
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

### 4. Build

From the project's `CLAUDE.md`, README, Makefile or CI: build, test, run
one test, accept new expected output, format. Then the quirks found while
working (a toolchain only one environment has, a flag without which a tool
uses the wrong libraries, what a fresh worktree lacks). Name toolchains by
what they need ("the opam switch with the z3 binding"), not by one
machine's local name, or give the name as "was <name>".

## Refreshing it

Re-derive the affected section, and tell the user what changed, when:
- it is over three months old;
- the policy files changed since it was derived (`git log --oneline
  <derivedSha>..origin/<base> -- <policyPaths…>`; for the org's `.github`
  files, `gh api 'repos/<owner>/.github/commits?path=<path>&since=<derivedAt
  as ISO 8601>'` lists the commits), or a new one appeared (`git diff
  --name-only --diff-filter=A <derivedSha> origin/<base>`, matched against
  the patterns of step 1);
- a maintainer pushes back on a contribution's form or scope: add what they
  said to `policies` or `style`, with the PR number;
- working on a branch reveals a build quirk: add it to `build`.

Write with a pinned `ArtifactData update` like any other queue document.
