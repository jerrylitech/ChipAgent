# Context, ontology, skills and tools

The model only sees what the harness packs. This doc defines the four layers that make an
IC task intelligible to the agent: the **ontology** (what exists in a project), the
**context pack** (what this task needs now), the **skill registry** (how work is done), and
the **tool contract** (what the sandbox will execute).

## Ontology

Entities and relations, stored as versioned YAML next to the trace store:

```yaml
project: {id: prj-01, repo: git-ref, nodes: [工艺节点], foundry: 公开 PDK}
spec: {id: sp-12, project: prj-01, version: v3, hash: sha256:...}
design_stage: {id: st-rtl, project: prj-01, order: 3, depends_on: [st-spec]}
data_version: {id: dv-2026-12, spec: sp-12, funnel_release: r41}
flow_dep: {from: st-syn, to: st-sta, artifact: netlist, constraint: sdc-v2}
issue_record: {id: is-88, stage: st-sta, symptom: hold violation, fix: eco-14, trace: tr-901}
```

Relations: project 1-N spec; spec 1-N data_version; design_stage ordered with `depends_on`;
flow_dep carries artifact + constraint versions; issue_record links symptom → fix → trace.
Historical issues are first-class: retrieval ranks them by stage + symptom similarity, so
"we saw this hold violation before" is a lookup, not folklore.

## Context pack

Per task the harness assembles: spec excerpt (pinned hash), current design stage, pinned
data version, upstream flow_dep artifacts, top-k issue_records, and the task's correctness
criterion from `docs/ic-task-taxonomy.md`. The pack is hashed; the hash lands in the
trajectory (`docs/trajectory-schema.md`) so any result is reproducible against the exact
context the agent saw. Retrieval is RAG over ontology + trace store, never over raw logs.

## Skill registry

A skill = named procedure with a prompt template, a tool allowlist and a correctness
contract:

```yaml
skill: cov-close
inputs: [coverage_report, rtl_hash]
tools: [sim, coverage, lint]
contract: targeted bins closed AND no coverage regression
prompt_template: skills/cov-close.md
```

Skills are versioned like code; a skill change reruns the eval gate before promotion.

## Tool contract

MCP-style schema per tool: name, typed args, typed returns, timeout, license class
(`open` | `commercial-queued`). EDA binaries never run on the driver: the sandbox
(`rtlcodingagent/sandbox/server.py`) executes them and returns structured feedback (exit, stdout digest,
artifact hashes, coverage/STA summaries). Tool feedback is a trajectory segment, not a log
blob, which is what makes process rewards and credit assignment possible
(`docs/reward-design.md`).

## Honest gaps

Ontology ingestion from real project trackers is a contract, not a shipped connector; the
repo ships the schema and the packer/retrieval contracts, while the packer module, the
retrieval ranking and the tracker webhook are roadmap items tracked as harness issues.