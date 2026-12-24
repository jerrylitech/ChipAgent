# Context, ontology, memory, MCP, skills and tools

The model only sees what the harness packs. This doc defines the layers that make an
IC task intelligible to the agent: the **ontology** (what exists in a project), the
**context pack** (what this task needs now), **memory** (what persists across turns and
tasks), the **skill registry** (how work is done), the **MCP gateway** (how tools are
exposed), and the **tool contract** (what the sandbox will execute).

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

## Memory

### Dynamic memory

Dynamic memory is split into five stores with separate write rules:

| store | scope | contents | write / read rule |
| --- | --- | --- | --- |
| Context pack | per task | spec excerpt, stage, pinned data version, upstream artifacts | rebuilt per task; hash lands in trajectory |
| Turn scratchpad | per turn | tool results, failing assertions, open hypotheses | append only; cleared after episode |
| Issue memory | per issue family | symptom, root cause, engineer-signed correction, trace id | engineer signoff before reuse |
| Semantic registry | per release | ontology + skill registry + tool schemas | hash pinned per release |
| Memory guard | deny by default | proprietary RTL and licensed library content | redaction + schema check before write |

Every score records the context hash; issue-memory reuse requires an engineer-signed
correction. Proprietary RTL and licensed content are denied before any write.

### Static memory

Static memory holds versioned, hash-pinned specifications and blocking
checklists the RTL agent is allowed to read, never learned traffic context.
Checklists are part of static memory, not a separate store.
Agents retrieve it per stage, and every trajectory records the registry hash
in its context snapshot. Spec changes are versioned like code and rerun the
eval gate before promotion.

Pinned specs (agent-facing only): `docs/ic-task-taxonomy.md`,
`docs/context-ontology.md`, `docs/data-spec.md`, `docs/safety-playbook.md`.
Internal training, eval and topology docs (`docs/reward-design.md`,
`docs/eval-signoff.md`, `docs/distributed.md`) stay out of the agent context.
Blocking checklists are bound to stages:

| Checklist | Stage | Blocking rule |
|---|---|---|
| `interface-contract` | rollout | module ports match the task skeleton before submission |
| `tool-contract` | rollout | tool names and typed arguments match the sandbox schema |
| `dual-sim-signoff` | eval | Icarus and Verilator agree before promotion |
| `functional-signoff` | eval | declared functional bins close without regression |
| `ppa-signoff` | eval | PPA stays inside the declared envelope when enabled |
| `failure-report` | eval | failed run reports attribution and trace id |

The dashboard Memory section renders static memory (counts, spec table and
checklist table) and the dynamic memory stores. Tools (execution table and
tool-call contract) sit alongside memory.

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
The registry includes internal skills (`cov-close`, `tool-contract`) and open-source
RTL/EDA workflow skills referenced from `phamcuong21478/rtl-skills` (Apache-2.0):
`varch`, `vdesign`, `vfill`, `vexplain`, `vdoc`, `vsynth`, `vtestgen`, `vtestrun`,
`vdebug` and `vflow`. The open-source skills are prompt/workflow references, not runtime
dependencies; every call still goes through the sandbox tool contract.

## MCP gateway

Tool exposure follows the Model Context Protocol shape: each server declares tools,
typed input/output schema, transport and scopes. The gateway rules are:

- **Transport**: stdio for local sandbox tools; HTTP for the internal trace store.
- **Authorization**: per-server scopes; deny-by-default tool allowlist.
- **Schema pinning**: MCP tool descriptor and JSON schema hash pinned per release.
- **Mirror**: each MCP descriptor is mirrored to an OpenAI tool schema for the agent loop.
- **Audit**: every call records server, tool, scope, arguments digest, result status and
  trace id; free-form shell calls stay at zero.
- **Failure handling**: timeout and denial return a structured result with a span.

## Tool contract

MCP-style schema per tool: name, typed args, typed returns, timeout, license class
(`open` | `commercial-queued`). EDA binaries never run on the driver: the sandbox
(`rtlcodingagent/sandbox/server.py`) executes them and returns structured feedback (exit, stdout digest,
artifact hashes, coverage/STA summaries). Tool feedback is a trajectory segment, not a log
blob, which is what makes process rewards and credit assignment possible
(`docs/reward-design.md`).

## Known gaps

Ontology ingestion from real project trackers is a contract, not a shipped connector; the
repo ships the schema and the packer/retrieval contracts, while the packer module, the
retrieval ranking and the tracker webhook are roadmap items tracked as harness issues.