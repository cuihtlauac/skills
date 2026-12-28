# Forges and other channels

Every upstream takes contributions through two channels, which need not
be the same: where **issues** go (a forge's tracker, a Bugzilla, a mailing
list, an email address) and where **changes** go (pull or merge requests,
Gerrit changes, patches by mail). On top of those, the user needs a remote
for their own branches. GCC, for example, takes bugs in its Bugzilla and
patches on gcc-patches; Go takes issues on GitHub and changes on Gerrit.

The profile records both channels twice, for two readers:
- `forge` (structured): what the page needs to name things and build links.
- `channels` (Markdown): what sessions and reviewers need. That covers the
  commands to file, search, read, revise and sync, the accounts and
  set-up they assume, and the project's notation. Every command in it was
  checked on this project.

This file is the starting point for both. Commands marked *check* are not
verified yet. Run the CLI's `--help` and one read against the project,
then record what worked.

## Finding the channels

Look, in this order, and cite what you found in `channels`:
- the contributing guide, README ("Reporting bugs", "Submitting
  patches"), `MAINTAINERS` (the kernel and projects modelled on it), and
  package metadata: opam `bug-reports` and `dev-repo`, `package.json`
  `bugs`, `Cargo.toml` `repository`, PyPI project URLs;
- `.gitreview` (Gerrit), `.b4-config` (b4), and a `git config
  sendemail.to` the README suggests;
- trailers in merged commits: `Reviewed-on: https://<gerrit>/…`,
  `Change-Id:` (Gerrit), `Link: https://lore.kernel.org/…` (mail),
  `Differential Revision:` (Phabricator), `Closes: <tracker URL>`;
- the mirror trap: a GitHub or GitLab repository can be a read-only
  mirror. Signs are a description saying so, outside PRs closed by a bot,
  or a guide saying PRs are not accepted there. A mirror's tracker is not
  the project's.

Accounts are the user's: a forge login, an AT Protocol handle, a Gerrit
account, a signed CLA, a Bugzilla API key, an SMTP set-up. Say which ones
the channel needs and ask; never create one. Credentials never go into
the queue.

## The user's remote (`fork`)

Branches are how code moves between machines, so every project needs one
remote the user can push to, named `fork`:
- GitHub, GitLab, Forgejo, Tangled: a fork of the upstream on the same
  forge, under the user's account.
- Gerrit and mail: no fork takes part in the review. Use any repository
  the user owns (ask which; a private one is fine) as `fork`, and set
  `forge.fork` templates only if it has a web view.

## `forge`: the page's view

```json
{"issues":  {"name": "GitLab", "word": "issue", "ref": "#", "id": "number",
             "markup": "markdown", "bodyLabel": "Description",
             "url": "https://gitlab.com/{repo}/-/issues/{n}",
             "newUrl": "https://gitlab.com/{repo}/-/issues/new",
             "commentUrl": ""},
 "changes": {"name": "GitLab", "word": "MR", "ref": "!", "id": "number",
             "markup": "markdown", "bodyLabel": "Description", "revision": "",
             "url": "https://gitlab.com/{repo}/-/merge_requests/{n}",
             "newUrl": "https://gitlab.com/<fork>/-/merge_requests/new?merge_request%5Bsource_branch%5D={branch}&merge_request%5Btarget_branch%5D={base}",
             "diffUrl": "https://gitlab.com/{repo}/-/merge_requests/{n}/diffs",
             "compareUrl": ""},
 "fork":    {"name": "<fork>",
             "branchUrl": "https://gitlab.com/<fork>/-/tree/{branch}",
             "commitUrl": "https://gitlab.com/<fork>/-/commit/{sha}"}}
```

| Key | Meaning |
| :--- | :--- |
| `name` | the place, as the page names it: "File on `name`", "`name`: open" ("GitLab", "Gerrit", "GCC Bugzilla", "linux-mm") |
| `word` | what one item is called there: issue, bug, ticket, report; PR, MR, CL, change, patch |
| `ref` | the prefix of a number in texts: `#`, `!`, or what the project writes ("PR ", "bug ", "CL "). The page links a bare `#N` or `!N` to `url`; it links no other prefix |
| `id` | `number`, or `message-id` for mail: the step's `issue` or `pr` then holds the Message-ID, without angle brackets |
| `markup` | `markdown`, or `text` for plain text (mail, Gerrit commit messages): the page's preview shows it as written |
| `bodyLabel` | what the draft body is: "Description", "Commit message", "Cover letter", "Message" |
| `revision` | `changes` only: the word for one revision of a change ("version", "patchset", "v"), shown with the step's `revision`; empty when the forge keeps none |
| `url`, `newUrl`, `commentUrl`, `diffUrl`, `compareUrl` | https templates: an item, a new item, the comment box, a change's diff, the branch compared with the base. Empty: no link |
| `fork.branchUrl`, `fork.commitUrl` | a branch and a commit on the user's remote |

Templates take `{repo}` (the group's `repo` if it has one, else the
queue's), `{base}`, `{branch}`, `{n}` (number or Message-ID) and `{sha}`.
Anything else in them is written out. A profile without `forge` gets
GitHub's from `repo` and `fork`.

## GitHub

- Forge: the page's default. `#N` is shared by issues and PRs.
- File: `gh issue create -R <repo> --title … --body-file …`; `gh pr create
  -R <repo> --base <base> --head <user>:<branch> --title … --body-file …`;
  comment `gh issue comment N -R <repo> --body-file …`.
- Search: `gh issue list -R <repo> --state all --search …`, same with `gh
  pr list`.
- Read and sync: `gh pr view N -R <repo> --json
  state,mergedAt,headRefOid,comments,reviews,updatedAt`; issues `gh api
  repos/<repo>/issues/N` and `…/N/comments` (when `gh issue view` prints
  nothing, `gh api` still works).
- Revise: push to the branch; the PR follows.

## GitLab (gitlab.com and self-hosted)

- Forge: as in the example above. `#N` is an issue and `!N` a merge
  request. Repository paths may nest groups (`group/sub/repo`). Closing
  keywords: `Closes #N`, `Fixes #N`, `Resolves #N`.
- File, with `glab` (flags checked on glab 1.53): `glab issue create -R
  <repo> --title … --description "$(cat body.md)" --yes`; `glab mr create
  -R <repo> --head <fork> --source-branch <branch> --target-branch <base>
  --title … --description "$(cat body.md)" --yes`; comments `glab issue
  note N -R <repo> -m "$(cat …)"`, `glab mr note N …`.
- Self-hosted: pass `-R https://<host>/<repo>`, after `glab auth login
  --hostname <host>`.
- Search: `glab issue list -R <repo> --all --search …`, `glab mr list -R
  <repo> --all --search …`.
- Read and sync: `glab mr view N -R <repo> -F json` gives `state`
  (`opened`, `closed`, `merged`, `locked`), `user_notes_count`, `sha` (the
  head) and `updated_at`. `glab issue view N -R <repo> -F json` gives
  `state`, `user_notes_count` and `updated_at` for an issue. Record
  `opened` as `open`. Approvals: `glab api
  projects/<repo, URL-encoded>/merge_requests/N/approvals`.
- Revise: push to the branch; GitLab keeps each push as a version.

## Forgejo and Gitea (Codeberg)

- Forge: `url` `https://<host>/{repo}/issues/{n}` and
  `…/pulls/{n}`; `diffUrl` `…/pulls/{n}/files`; `compareUrl`
  `https://<host>/{repo}/compare/{base}...<user>:{branch}` (*check* in a
  browser: Codeberg answers scripts with a decoy page, and the API's
  compare endpoint fails on forks; Gitea also accepts
  `<user>/<repo>:{branch}`). `#N` is shared by issues and pulls.
- File: the `gt` CLI (`https://gitea.com/gitea/cli`, which replaces the
  archived `tea`): `gt auth login --host https://<host>`, then `gt issue`,
  `gt pr`, `gt issue comment`, `gt pr comment`, with `-R <repo>` (*check*
  the create flags with `gt issue create --help`). `tea` still works:
  `tea login add` (it prompts for the URL and a token), then `tea issues
  create --repo <repo> --title … --description …`; `tea pulls create
  --repo <repo> --head <user>:<branch> --base <base> --title …
  --description …`; `tea comment --repo <repo> <n> <text>`. Or the web
  form (Filing, in SKILL.md).
- Read and sync, no login needed for a public repository: `curl -s
  https://<host>/api/v1/repos/<repo>/pulls/N` gives `state` (`open`,
  `closed`), `merged`, `comments`, `head.sha` and `updated_at`. Issues:
  `…/issues/N`.
- Revise: push to the branch.

## Tangled (tangled.org)

- Repositories are `https://tangled.org/<owner>/<repo>`, where the owner
  is an AT Protocol handle or domain (`gazagnaire.org`, `alice.tngl.sh`).
  Issues are under `…/issues/{n}` and pulls under `…/pulls/{n}`.
  Version `r` of a pull is `…/pulls/{n}/{r}` (from 0; `…/pulls/{n}/latest`
  is the last one). New pull from a branch (*check* the parameters):
  `…/pulls/new?source=branch&sourceBranch={branch}&targetBranch={base}`.
- Forge: `changes.revision` is `version`. Issues and pulls share one
  number space (`/issues/{n}` and `/pulls/{n}` redirect to whichever `n`
  is). How texts refer to them is not documented: read the project's
  existing issues and pulls, and record it.
- File: the `tangled` CLI (`https://cli.tangled.org`; `tangled auth login
  <handle>`, then `tangled auth setup-git`). `-R <owner/repo>` names the
  repository on every command. `tangled issue create -R <owner/repo>
  --title … --body -` (body on stdin); `tangled pull create -R
  <owner/repo> --from <branch> --to <base> --title … --body -` (run in the
  clone; `--fill` takes both from the last commit); `tangled comment
  create -R <owner/repo> <n> --body -`. The user needs an AT Protocol
  account.
- Pulls can come from a branch, a fork or a pasted patch. Which of these
  a repository accepts depends on its knot, the server hosting it.
- Revise: a pull is a series of immutable versions, numbered from 0.
  Pushing to the branch changes nothing reviewers see; `tangled pull
  resubmit <n> --after <revision>` submits the pushed head as the next
  version (`--after` refuses if upstream is already past the version the
  queue knows). It is filed like the first version, on the user's word
  (SKILL.md, Filing). Record the new number in `revision`.
- Read and sync: `tangled pull view <n> -R <owner/repo> -T json -c` and
  `tangled issue view <n> -R <owner/repo> -T json -c` (*check* the JSON's
  field names on the project, and whether they need a login). The XRPC
  read API at `https://api.tangled.org/xrpc/` keys
  `org.tangled.repo.listPulls` and `listIssues` on a `subject` DID, not a
  repository, and `org.tangled.feed.countComments` on an
  `org.tangled.track.ticket` or `org.tangled.review.patch` AT URI: use
  the CLI.

## Gerrit

- Recognise it by a `.gitreview` file, or by `Change-Id:` and
  `Reviewed-on:` trailers in history. The tracker is elsewhere: GitHub
  for Go, Launchpad for OpenStack, Bugzilla, Google's issue tracker. Fill
  `forge.issues` from that tracker.
- Forge: `changes` gets `word` "CL" or "change", `ref` as the project
  writes it, `markup` `text`, `bodyLabel` "Commit message", `revision`
  "patchset", and `url` `https://<host>/c/{repo}/+/{n}`, where `repo` is
  the Gerrit project. Leave `newUrl` empty.
- The commit message is the change's description, so a `pr` step's
  `draftTitle` and `draftBody` are the commit's subject and body, without
  trailers. Filing composes the message as subject, blank line, body,
  blank line, then the commit's trailers. One commit is one change. A
  branch of several commits becomes a chain of related changes, so the
  tests-then-fix layout makes two changes. Many Gerrit projects want the
  test and the fix in one change; the profile says which.
- Set-up, once per clone: the `commit-msg` hook that adds `Change-Id`:
  `f=$(git rev-parse --git-path hooks/commit-msg); curl -fsSLo "$f"
  https://<host>/tools/hooks/commit-msg; chmod +x "$f"`. Also a push URL
  with the user's credentials (SSH on port 29418, or HTTPS with a
  generated password). Ask the user for it, and keep it out of the queue.
- File: `git push <gerrit remote> HEAD:refs/for/<base>%topic=<branch>`,
  or `git review` where the project uses it. The push prints the change's
  URL; record its number in `pr`.
- Revise: amend, keeping the `Change-Id`, and push again. That makes a new
  patchset; record its number in `revision`.
- Search: `curl -s 'https://<host>/changes/?q=project:<repo>+<terms>' |
  sed 1d` (the first line is the `)]}'` guard).
- Read and sync, no login needed on public instances: `curl -s
  'https://<host>/changes/<repo, URL-encoded>~N?o=LABELS&o=CURRENT_REVISION&o=MESSAGES'
  | sed 1d` gives `status` (`NEW`, `MERGED`, `ABANDONED`; record `NEW` as
  `open`), `current_revision` (compare it with the head you pushed),
  `revisions.<sha>._number` (the patchset), `messages` (count them) and
  `updated`. From `labels`, write the votes cast into `upstream.votes`,
  e.g. "Code-Review +2, Verified +1".

## Mail (mailing lists, SourceHut lists, a maintainer's address)

- Recognise it by a `MAINTAINERS` file, a `SubmittingPatches` or
  contributing page, a list archive (lore.kernel.org, lists.sr.ht,
  public-inbox, mail-archive.com), or `Link:` trailers to one.
- Forge: `id` is `message-id`, `markup` `text`, and `name` the list
  ("linux-mm"). `issues.word` is "report" and `changes.word` "patch";
  `revision` is "v". `url` is the archive's message URL: lore takes
  `https://lore.kernel.org/r/{n}`; for another archive, *check* its form.
  Leave `newUrl` empty.
- Plain text only: no Markdown, no HTML. Wrap at 72 columns, except
  quoted output, logs and URLs. Replies are interleaved with trimmed
  quotes, never top-posted.
- Recipients go in the step's `recipients` (`to`, `cc`, and
  `inReplyTo` for a reply). They are lists and the maintainers' public
  addresses, from `MAINTAINERS` (`scripts/get_maintainer.pl <patch>` in
  the kernel) or the contributing guide.
- A report (`issue`): `draftTitle` is the subject and `draftBody` the
  body.
- A patch series (`pr`): one commit is one patch. With several commits,
  `draftTitle` and `draftBody` are the cover letter (`[PATCH 0/N]`). With
  one, they are its commit message, as on Gerrit. Prepare the series with
  `git format-patch -v<revision> [--cover-letter] -o <scratchpad>/<step>
  <base>..<branch>`, write the draft into the cover letter, and add the
  recipients. Use `b4 prep` and `b4 send` where the project uses b4. From
  v2 on, say what changed since the last version, where the project's
  style puts it (in the cover letter, or below the `---` of each patch).
- A reply (`comment`): `inReplyTo` is the thread's Message-ID (`git
  send-email --in-reply-to=…`, or the user's mail client).
- Sending: Filing, in SKILL.md. `git send-email` prints each message's
  headers, `Message-ID` included; record it without angle brackets.
  Otherwise find the message on the archive. A `Message-ID` that ends in
  the machine's hostname is a leak (`redact-publish`): send with
  `--from` set to the user's address, whose domain git uses.
- Search: the archive (`https://lore.kernel.org/<list>/?q=…`), fetched
  with `-A Mozilla/5.0`: lore returns 403 to curl's own agent.
- Read and sync: lore's thread feed `curl -sLA Mozilla/5.0
  https://lore.kernel.org/all/<id>/t.atom` lists the messages (count its
  `<entry>` elements). A patchwork instance gives a patch's state:
  `curl -s 'https://<patchwork>/api/patches/?msgid=<id>'` returns its
  `state`, one of the instance's own (`new`, `under-review`, `accepted`,
  `changes-requested`, `rejected`, `superseded`, `rfc`, …): record it as
  is. A patch is merged when its commit is on the main branch
  (`git log origin/<base> --grep=<subject>`, or a `Link:` trailer naming
  its Message-ID).

## SourceHut

- Patches go by mail to a lists.sr.ht list (see Mail).
- Tickets live at `https://todo.sr.ht/~<user>/<tracker>/{n}` and are
  numbered `#N`. File them on the web, by mail to the tracker's address,
  or with `hut todo -t ~<user>/<tracker> ticket create --stdin < file`, the
  file's first line being the subject and the rest the body. By mail:
  `~<user>/<tracker>@todo.sr.ht`.

## Bugzilla

- Forge: `url` `https://<host>/show_bug.cgi?id={n}`, `newUrl`
  `https://<host>/enter_bug.cgi?product=<product>`. `word` and `ref` are
  the project's own: GCC writes "PR 12345", others "bug 12345".
- File: the REST API (`POST /rest/bug`) needs the user's API key, so by
  default the user files on the web form (Filing, in SKILL.md).
- Search: `curl -s 'https://<host>/rest/bug?quicksearch=<terms>&include_fields=id,summary,status'`.
- Read and sync, no login needed for public bugs: `curl -s
  'https://<host>/rest/bug/N?include_fields=status,resolution,last_change_time'`
  and `…/rest/bug/N/comment`. Record `state` as the status, lowercased,
  with the resolution (`resolved fixed`).

## Others

Jira, Launchpad, Phabricator, the Debian BTS (`reportbug`, or mail to
`submit@bugs.debian.org`), forums and web forms: the user files (Filing,
in SKILL.md). Claude drafts in the markup the place renders (`markdown`
or `text`), records the number or URL the user gives, and syncs through a
public read where one exists. Describe what was found in `channels`.
