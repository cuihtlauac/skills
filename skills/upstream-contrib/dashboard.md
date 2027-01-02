# The contrib dashboard

One private artifact, "Contrib dashboard", over all the user's queues: a row
per queue with how many of its steps are at each stage, its steps, and links
to the queue and to the upstream project (as "host: repo/project" when the
link is the repository's page). A step's id links to its row in the queue.
Its buttons show one stage across every queue ("what is waiting for my
review?"). Each queue links back to it.

A page cannot read another artifact's database, so the dashboard keeps a
copy: one summary per queue, which the sessions write. It is only a view.
Never read a step's state from it, and never act on it; read the queue.
What the user ticks on a queue's page shows here at the next refresh, so
each row carries the date of its summary.

## Data model

`queues/<slug>`, one document per queue, `<slug>` being the queue
artifact's id (a UUID). `scripts/queue_summary.py` computes it whole:

| Field | Meaning |
| :--- | :--- |
| `name`, `project`, `repo` | from `meta/queue` and `meta/profile` |
| `url` | the queue's link |
| `upstreamUrl` | the project's page: `meta/profile.url`, else its GitHub repository; empty when neither is known |
| `counts` | `{draft, review, ready, upstream, done}`: steps per stage |
| `steps` | `[{id, kind, title, stage, ref, refUrl, state, comments, reviews, dependsOn}]` in queue order, without drafts, notes or diffs |
| `openRequests` | requests from the page that no session took |
| `syncedAt` | the queue's last sync with upstream |
| `refreshedAt` | when this summary was made |

Stages, by who moves the step next:

| Stage | Means | Next |
| :--- | :--- | :--- |
| `draft` | no text yet | Claude drafts it |
| `review` | there is a text, `manualReview` is false (or it is an unposted comment, which has no such box) | the user reads it |
| `ready` | reviewed by the user, not filed | the user says to file it |
| `upstream` | filed, still open there | the maintainers |
| `done` | merged, closed or posted | nobody |

Steps in a queue's `discarded` group (kept as a record, never to be filed)
are left out.

## Refreshing a queue's row

At the end of a session's work on a queue, and after every sync:
1. Read the queue's `meta`, `steps` and `requests` collections to files
   (`ArtifactData list` with `out_dir`, in a scratchpad directory of the
   queue's own, emptied first). Read them again even if the session has
   them already: the user may have ticked a box since.
2. `scripts/queue_summary.py --url <queue link> <files or directory> >
   summary.json`. It stops when a step came without its data; read that
   step on its own and add its file.
3. `set` `queues/<slug>` on the dashboard from `summary.json`, pinned on
   the version of the document there, if there is one.

"Refresh the dashboard" from the user means every queue: list the artifacts
(`queue.md`, "A new queue"), do the above for each "… contrib queue ·
<Name>", then delete the documents whose queue no longer exists. If the
dashboard's page has no `stepLink` in its source, it is older than
`dashboard.html`: republish that file to its link, with the capabilities
below.

## Finding it, or creating it

Its link is `meta/queue.dashboard` in any queue; else look for the user's
own artifact titled "Contrib dashboard". There is only ever one. If there
is none, publish `dashboard.html` with `icon: "dashboard"`, a one-sentence
`description`, and

```json
{"db": {"rules": [{"path": "queues", "read": "view", "write": "admin"}]}}
```

as `capabilities`, then write one document per queue, and set
`meta/queue.dashboard` to its link in every queue.

It gathers the titles and states of unfiled work from every queue, those
kept private included. So it stays private even when a queue is shared: a
colleague who opens a shared queue sees the link but cannot open it. If the
user wants to share the dashboard, say this first.
