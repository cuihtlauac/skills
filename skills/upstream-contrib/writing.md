# The user's bar for every text

The project profile's `style` sets the register (length, structure, tone)
for each project. This file is the user's own bar, on top of it, for every
issue, report, PR description, cover letter, commit message and comment.
The user files under their own name and does not want to sound like a
robot.

## Why, not what

A text carries only what the issue and the diff don't show:
- why a non-obvious part of the change is needed (the cause, not a
  walk-through of the mechanism);
- a symptom the issue missed;
- the evidence: what was run, counts, a concrete before/after value.

Before proposing a text, label every sentence issue-repeat, old-code,
new-code or why/evidence, and drop all but the last kind. A sentence
giving the cause of the bug counts as why. Short is the goal.

Issues: symptom first, then how it was seen (file, command, output,
version pinned to a commit), then why it is wrong. Facts only: no
"probably". When pointing at a cause, state what you saw and ask the
maintainers ("Am I right to assume it should be a real division?") rather
than teach them their own semantics. The cause gets one sentence and a
permalink pinned to a commit.

Plain text (mail, and Gerrit where the commit message is the
description): no Markdown, so no backticks, headings or link syntax.
Wrap lines at 72 columns, but leave commands, output, logs and URLs
unwrapped and indented. Give a permalink to a web view of the file at a
commit (cgit, gitweb, the forge), or the path and line with the commit.
In replies, quote only the lines you answer and answer under them.

Commit messages: subject in the project's register; body says why, for a
reader of `git log` who has the diff. A tests commit says what the expected
outputs record ("record the current behaviour: the translation fails with
…").

## Sentence-level bar

Each of these cost a round of rewording on a real PR (CatalaLang/catala
#1230). Check every sentence against them before the user sees it:

- **No tautology, no paraphrase**: of the diff, the issue, or another
  sentence of the same text.
- **One idea per sentence.** No stacked logic ("thus always … whole only"
  in one sentence is too much).
- **Unambiguous referents.** "this", "those", "it", "which" point at
  exactly one noun, and a close one. "This already broke" with no obvious
  "this" was rejected; so was a "which" that could bind to the nearest noun.
- **Tense matches time.** "assumes" (still does) vs "assumed" (until this
  PR); "can" vs "could".
- **Causality is explicit.** "Two changes broke this invariant": say
  whether each broke it or only both together.
- **No dangling negatives.** "…but was not reported": by whom, where? Say
  it or cut it.
- **List items stand alone.** Each bullet reads without the one before; no
  notation carried from item to item.
- **Notation is explained or avoided.** Symbols and generated names
  (`t_1`) appear only where the reader needs them, introduced once.
- **Don't open on a subordinate clause.** A first sentence starting with
  "Whether…" was unsettling; lead with the fact.
- **Start from the key fact**, the one the rest follows from.
- **Claims never overreach.** Each is checked against the source at a
  pinned commit or by running it; history claims name the commit and the
  PR (the PR, not the issue it implements).
- **Plain over terse.** "it gives, twice" was rejected as hard to read.
- **Say when text describes the change.** Paragraphs about what the PR
  changes read as such ("This PR takes …"), not as statements about the
  main branch.
- **Old comments**: when the diff removes a comment that was already wrong,
  or right in idea but stale, say which, once.

## Before anything public

Run the `redact-publish` checks: no hostnames, IPs, or paths that name a
user or the local layout. Output pasted from a terminal is the usual leak.
