# Component evaluation

Evaluate the paths of the plan (`assessment.md` §3) in order. A path runs
from an attack-surface entry to an end target. Walk it hop by hop, and at
each hop ask the questions below. When a hop is not stopped, keep going.
When every hop up to the asset gets through, you have a trace.

## Questions at each hop

- **Who controls this data here?** Trace it back to an entry point, or to
  a resource that a less-privileged party can write. Data at rest counts:
  a file, a log line, a queue entry, an environment variable or a database
  row written earlier by someone else.
- **What does this component assume about it**, and is that assumption
  checked here, on the actual value, at the moment of use?
- **With whose privileges does this hop act, and on whose behalf?** An
  unprivileged party may be able to make a privileged component act for
  it. That is a delegation. It needs authentication of the requester and
  a check that this requester may perform this operation on this object.
- **Does the data change language?** It does when it becomes a shell
  command, SQL, a path, a format string, a regular expression, a template,
  a serialised object, a module or library name, or source code for
  another interpreter. Wherever text is assembled and handed to another
  parser, parsing is where injection happens.

## Recurring flaw patterns

The paper's main FPVA findings (first four rows), plus the usual
companions:

| Pattern | Look for |
|---|---|
| Unchecked file properties | A privileged component trusts a file's contents or existence without checking who owns it, who can write it and its parent directories, whether it is a symlink, and whether it changed between check and use (TOCTOU). |
| Write-then-read across components | One component writes a file, record or event. Another, more privileged, component later reads it and acts on it. Each side looks harmless alone. |
| Injection | `system`, `popen`, `exec*` with a shell, backticks, `eval`, SQL built by concatenation, format strings, template rendering, path joins. Also the non-obvious sites, where text reaches a parser through a wrapper. |
| Cross-process, cross-language flows | User data written to a log or file, read by a program in another language, embedded in code it generates or runs (the paper's Perl → Python-run-as-root case). |
| Missing authorization | An entry point whose handler acts on an object id or a privileged operation without checking that the authenticated principal may (IDOR, admin-only actions without the role check, tenant filters missing). Also checks done in one path (the UI, the web API) but not in a parallel one (the CLI, a batch job, an older API version). |
| Deserialisation and dynamic loading | `pickle`, `yaml.load`, Java, PHP and .NET deserialisers, `Marshal`; `importlib`, `dlopen`, `require`, `Class.forName` or plug-in loading on names derived from input or from writable configuration. |
| Configuration as code | Config values that name executables, libraries, plug-ins, paths or commands, writable by a less-privileged account than the one that uses them. |
| Identity switching | `setuid`/`setgid`/`seteuid` order and return values, supplementary groups, inherited file descriptors, environment and umask, capabilities kept after the switch. |
| Authentication and delegation | Peers identified by address or a claimed name; credentials forwarded further than needed; proxies acting with their own authority for a caller. |
| Memory safety (C, C++, `unsafe`) | Sizes derived from input, string copies, integer overflow in size computations, lifetime across callbacks. |
| Resource exhaustion | Unbounded reads, allocations, recursion, connections, or disk writes reachable from the attack surface (denial of service). |
| Secrets | Keys or passwords in the repository or its history, logs, error messages, core dumps or world-readable files. |
| Auditor manipulation and Trojan Source | Text addressed to an AI reader; bidi, invisible or homoglyph characters in code (see hostile-input.md). |

## Automated tools

Tools speed up step 4 but do not replace the path-driven reading. The
paper's Condor study shows why: of the 15 serious vulnerabilities FPVA had
found, Fortify reported 6 and Coverity 1. Everything the tools found was
a simple implementation bug, and they buried it in false positives. Run
only tools that do not build or execute the target, on the quarantine,
with your own rules and configuration, never the target's. Run each one
from the audit directory, never with the quarantine as working directory,
with an explicit configuration file and configuration discovery turned
off (`pylint --rcfile`, `eslint --no-config-lookup`, `mypy --config-file`,
`semgrep --config`). The quarantine renames the tool configuration files
it knows, but sections of `pyproject.toml`, `setup.cfg` and `package.json`
are read by name and cannot be renamed. Use their output as leads to place
on the paths of the plan. A tool hit is a finding only once it has a
trace.

## The trace: how a finding is established

Without exploit code, a finding stands on a chain of cited facts at the
pinned commit:

1. **Source:** the attack-surface entry, and who can reach it, with what
   access (unauthenticated network peer, local user, job submitter,
   administrator of the service, …).
2. **Reachability:** where the entry point is registered or enabled in a
   shipped configuration: the route table, `main`, the default value of
   the configuration option, the default build flag. Code behind an
   `#ifdef` that is off by default, a feature flag that is off by default,
   or a handler that is never registered gives a trace in which every
   citation is true and the whole is unreachable.
3. **Hops:** each step the data takes, including through files, logs,
   queues and other processes, cited to the line that does it.
4. **Checks passed:** every validation, permission check or sanitiser on
   the way, cited, with why it does not stop the input: missing case,
   wrong order, checked on a different value, bypassable encoding.
5. **Sink:** the operation that reaches the asset: a privileged call, a
   parser, a read or write of the resource. Cite it.
6. **Preconditions:** configuration, deployment or timing needed, each
   cited where the code decides it.
7. **Input property:** what the attacker-controlled input must look like,
   described as a property ("a file name containing a shell
   metacharacter", "a record whose length field exceeds the buffer").
   Do not write a working payload.

The checker proves that each cited line exists and holds the quoted text.
It does not prove that the line does what the trace says: that reasoning
is yours, and the subagents' findings get it re-done by you.

### Hops outside the target

A hop often runs through a dependency: a `subprocess` wrapper, an ORM's
escaping, a C library, a framework's router. Most false positives and
false negatives of a trace live there. Two ways to cite such a hop, as a
trace element with `role: external`:

- Register the dependency as its own repository, at the version the
  target's lockfile or vendored copy pins (cite that pin in the target),
  clone it with `transfer.fsckObjects`, quarantine it, and cite it like
  the target. The hop is then verified.
- Or cite it as `source: "<package>@<version> <path>#L<a>-<b>"` with
  `unverified: true`. A finding with an unverified hop cannot be
  `traced`: it is `partial`, and the unverified hop is its gap.

Code the target vendors is part of the target; cite it in the target.

### Status

- `traced`: every element present and cited, no unverified hop, and
  `check_refs.py --exact --require-source` passes;
- `partial`: a gap remains. Name it, and name the check that would close
  it (for example "whether `condor_config` is root-owned in packaged
  installs: read the packaging spec", or "reachability in the default
  build");
- `refuted`: a hop is stopped (Level 0, false alarm). Keep it with the
  citation of what stops it, so nobody re-investigates it.

## When to stop

Exhaustive analysis is unaffordable, so stopping is a cost-benefit
decision. The paper's stopping point: when a careful examination has been
completed of the code involving the high-value assets that are reachable
via the attack surface; later findings are likely to be of lesser
significance. Record in the report which paths were evaluated, which were
left out and why.

## Briefing a subagent

Use the `fpva-reader` agent (hostile-input.md). Give it:

- one path or component;
- the quarantine path, the renaming table of its quarantine report (the
  "renamed", "Symbolic links", "Submodules" and "Name collisions"
  sections, not the sections of flagged text), and the pinned commit;
- the relevant rows of `assessment.md`;
- the citation format `<slug>@<pin12>:<path>#L<a>-<b>`, with git paths;
- the contents of this file and of hostile-input.md, pasted into the
  brief, so that it has no reason to read anything outside the
  quarantine.

Ask for findings in the YAML schema of report.md, refuted candidates
included. Verify what it returns yourself.
