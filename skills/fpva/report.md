# Findings schema and report

## YAML: `facts/_raw/<slug>-fpva.yaml`

Every mapping that carries `source` is checked by `ingest-repo`'s
`check_refs.py`. The path, lines and commit must exist, and any `quote`
must occur in the cited lines (± 3). Citations use the pinned commit
abbreviated to 12 hex digits.

```yaml
target: {slug: <slug>, pin: <40-hex sha>, scope: "<what is in and out>"}

components:     # step 1
  - {id: schedd, kind: daemon, started_by: master, runs_as: root,
     source: "<slug>@<pin12>:src/master/main.c#L120-134", quote: "…"}
interactions:
  - {id: I4, from: submit, to: schedd, channel: "TCP, ClassAd", carries: job description,
     source: "…", quote: "…"}
attack_surface:
  - {id: A1, entry: "schedd job submission port", reachable_by: "any authenticated user",
     parses: ClassAd, source: "…", quote: "…"}

resources:      # step 2
  - {id: R3, name: condor_config, owner: master, ops: [read], value: intermediate,
     why: "names executables started as root", source: "…"}

privileges:     # step 3
  - {component: schedd, account: root, drops_to: "job owner for file ops", source: "…", quote: "…"}
delegations:
  - {interaction: I4, acts_for: submitter, authn: "…", authz: "…", source: "…"}

findings:       # step 4
  - id: F1
    title: Admin-writable file names executables started as root
    status: traced            # traced | partial | refuted
    level: 3                  # FPVA: 0 false alarm, 1 no asset, 2 low-value, 3 high-value
    impact: root              # root | service-admin | other-user | data | dos | auditor-manipulation | trojan-source
    category: unchecked-file-properties
    path: [A2, I7, R3]        # ids from the plan
    attacker: "service administrator (non-root)"
    trace:
      - {role: source, text: "…", source: "…", quote: "…"}
      - {role: hop,    text: "…", source: "…", quote: "…"}
      - {role: check,  text: "ownership not checked; only existence", source: "…", quote: "…"}
      - {role: sink,   text: "…", source: "…", quote: "…"}
    preconditions: [{text: "…", source: "…"}]
    input_property: "a configuration line naming an arbitrary executable"
    gap: null                 # for partial: what is missing and the check that settles it
    fix: "check that the file and every parent directory are root-owned and not group/other-writable before use"
```

## Report: `fpva/<slug>/report.md`

1. **Scope and method.** Target, pinned commit, what was in and out of
   scope, who asked, and the FPVA steps. Then the caveat from
   hostile-input.md, plus: *findings are established by cited source-to-
   sink traces, not by exploitation; no exploit code was written or run.*
2. **System model.** The diagram with privileges, the attack-surface
   table and the high-value assets, cited.
3. **Findings**, as a work list in the order the owners should fix them:
   the paths to the most valuable assets first, and related findings
   together (a shared root cause gets one fix). For each finding:
   - where it is;
   - what an attacker in which position gains, i.e. the level and impact
     stated as a consequence ("a non-root service administrator runs any
     program as root"), not as a label;
   - the trace, compact, one line per element, each with its citation;
   - status, and for `partial`, the gap and the check that settles it;
   - the fix, precise enough to implement without redoing the analysis.

   Every `traced` or `partial` finding at Level 1 or above is to be fixed
   or explicitly accepted by the owner. None is reported as optional.
   `refuted` candidates go in an appendix with what stops them.
4. **Coverage.** Paths evaluated, paths left out with the stopping
   reason, tools run (with versions and your configuration), and what
   could not be determined statically.
5. **Disclosure.** The agreed channel and the status of each report.

The report holds unpublished vulnerabilities: keep it private until the
owners have released fixes, and apply `redact-publish` before any of it
leaves the machine.
