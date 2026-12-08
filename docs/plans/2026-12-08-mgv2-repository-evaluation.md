# Master Goal V2 unified design — repository evaluation (repository options A / B / C)

Status: PROPOSED / NON-BINDING

Nothing in this document is implemented, moved or decided until the owner decides O-REPO and the GPT integrator completes an architecture review; no Phase 5 or Phase 6 mutation starts before both.

This evaluation compares the three repository options the plan defines and offers one recommendation for the owner decision O-REPO; it decides nothing (deliverable "Repository evaluation A/B/C", plan-phase4-excerpt.md).

Companion documents: [architecture record](2026-12-08-mgv2-unified-design-architecture-record.md), [security model](2026-12-08-mgv2-security-model.md), [migration contracts](2026-12-08-mgv2-migration-contracts.md).

How to read: a source is named in parentheses: a repository path, an issue or PR number, or an input file resolved by the source key of the architecture record. "Requirements addendum" means `docs/plans/2026-11-17-sundayfamily-ai-edge-production-requirements.md`. The origin and state at this head of every input file cited here are given in the source key of the [architecture record](2026-12-08-mgv2-unified-design-architecture-record.md): `v2-roadmap-section15.md` is section 15 as proposed in PR #799, which is open and not merged at this head, so statements cited to it rest on a proposed section; `pr754-rust-ui-feasibility.md` is the body of PR #754, parked, proposal only; `plan-phase4-excerpt.md` is not a repository file. Scores and the recommendation are proposals, not facts.

## 1. Question and owner

| Item | Statement | Source |
|---|---|---|
| Question | Which repository structure hosts the unified design: repository option A reuse the MV3 extension, option B evolve A-Wiki-Conductor, option C a new private monorepo | plan-phase4-excerpt.md |
| Owner | O-REPO: an owner decision, listed as open | v2-roadmap-section15.md §15.6, §15.9 |
| Interim rule (D11) | Until that decision no repository is created, renamed, archived, transferred or made public; pilots are additive directories inside A-Wiki-Conductor; A-Wiki, SRM and the extension keep their authorities | plan-phase4-excerpt.md (D11) |
| Public and private (D12) | A-Wiki and A-Wiki-Conductor are public; SRM, the extension, the Sunday Estate webapp and hospital-related repositories are private; no private code, data, local paths, credentials or hospital information enters a public repo; SRM cannot be consolidated into a public repository without O3 | plan-phase4-excerpt.md (D12) |
| Roles that do not move | A-Wiki-Conductor stays the sole Work Order, claim, lease, provider admission, recovery and acceptance authority; A-Wiki stays the shared knowledge; SRM executes only | v2-roadmap-section15.md §15.1, a paragraph the roadmap marks as proposed; AGENTS.md, Product vocabulary and Development discipline, which support only the A-Wiki and work-order parts of this row; SRM's part: PROJECT-PLAN.md §19 |
| Sibling relation | A-Conductor remains a separate sibling Git repository, not an A-Wiki worktree by default | PROJECT-PLAN.md §16 |
| Recorded condition | No "SundayFamily" repository exists and the structure is undecided | v2-roadmap-section15.md §15.6 |

## 2. Options

Exactly the three options the plan defines; the wording is the plan's.

| Option | Name | What this evaluation could inspect | Source |
|---|---|---|---|
| Repository option A | Reuse `sunday-family-extension` | The plan's statement, and the only one used: "MV3 only, unsuitable as root". The extension was not inspected; research-facts.md records that no checkout was available to the research step | plan-phase4-excerpt.md; research-facts.md |
| Repository option B | Evolve A-Wiki-Conductor | Plan wording: lead coordinator; history kept; absorbs the extension. The plan's wording includes 'absorbs the extension'. This evaluation reads B as evolving A-Wiki-Conductor without moving the extension's code into it: the extension is private under D12 and, unlike SRM, has no O3 exception, so absorption into this public repository is not possible under D12 as written (plan-phase4-excerpt.md, D12). Proposed framing: which reading of B the owner chooses is part of O-REPO. | plan-phase4-excerpt.md (the wording); docs/work-orders/WO-P1-803-unified-design.md (the option name only) |
| Repository option C | New private monorepo | Plan wording only; nothing exists to inspect | plan-phase4-excerpt.md |

## 3. Criteria

Each paragraph says what evidence would bear on the criterion and which sources in the read set speak to it.

**History preservation.** Evidence: the commit history and release history of each candidate root, and the open pull requests and branches that must survive a move. Sources: the plan states that B keeps history (plan-phase4-excerpt.md); PROJECT-PLAN.md §22 records one public release, `v0.6.0`, at a 2026-08-28 checkpoint; the extension's history is known only from the requirements addendum §10.5 (remote `main` SHA, three feature branches, a last push the addendum records as observed on 2026-11-01); the repository was not inspected (requirements addendum §10.5; research-facts.md).

**Migration complexity.** Evidence: how many open issues, work orders, claims and cross-repository exact-SHA bindings point at the current repository identity. Sources: this lane's work order is bound to an issue identity schema (docs/work-orders/WO-P1-803-unified-design.md); the dependency table is keyed by issue and PR numbers (v2-roadmap-section15.md §15.6); PROJECT-GRAPH.yaml records `one_repo_per_lane` and `cross_repo_freeze_requires_exact_sha_set`.

**Security and public / private split (D12).** Evidence: which visibility each candidate root would need and what that would force onto code that is public today. Sources: D12 (plan-phase4-excerpt.md); the extension and SRM are private, and SRM cannot be consolidated into a public repository without O3 (plan-phase4-excerpt.md; v2-roadmap-section15.md §15.6); keys must never be stored in source-controlled configuration (PROJECT-PLAN.md §12).

**CI.** Evidence: the workflow definitions and the test and build entry points that a move would have to recreate. Sources: 245 flat test files run one pytest process per file (research-facts.md); the pytest configuration (pyproject.toml); the type-check, build and test scripts of the web subapp (web/sunday-family/package.json). The workflow definitions were not in the drafting lane's read set; the CI workflow was read for the dependency section of the security model (2026-12-08-mgv2-security-model.md).

**Maintainability.** Evidence: layout, module count and size, and how many ownership hotspots a move would create. Sources: the source tree is flat with one subpackage (research-facts.md); the largest modules are the Tk adapter at 6791 lines and one review-execution module at 2064 lines (research-facts.md); the global work-in-progress budget is three mutable lanes plus one review lane (PROJECT-GRAPH.yaml).

**Backward compatibility.** Evidence: what a move would change for users and for the sibling repository: package name, console scripts, contracts, data folder. Sources: package `a-wiki-conductor` version 0.7.0 with two console scripts (pyproject.toml); the naming decision keeps the Python package name and the data folder name (PROJECT-PLAN.md, naming decision); the binding contract with A-Wiki (PROJECT-PLAN.md §16).

## 4. Assessment

Scores are the drafting lane's judgement (proposed), not facts; every fact inside a cell is cited. Scale: Favourable, Workable, Unfavourable, Unknown.

| Criterion | Repository option A — reuse the MV3 extension | Repository option B — evolve A-Wiki-Conductor | Repository option C — new private monorepo |
|---|---|---|---|
| History preservation | Unknown, and weak for this repository: the plan records "MV3 only, unsuitable as root" (plan-phase4-excerpt.md); the extension was not inspected (research-facts.md); this repository's history would have to be re-homed into an extension repository (Proposed reasoning) | Favourable: the plan states "history kept" (plan-phase4-excerpt.md) | Unfavourable: a new repository starts with an empty history unless older histories are grafted or archived read-only, which is itself an owner decision (Proposed reasoning) |
| Migration complexity | Unfavourable: the control plane, the web subapp and the issue-bound work orders would all move (Proposed reasoning) | Favourable on the reading of B in §2: nothing has to move now; D11 already names pilots as additive directories inside A-Wiki-Conductor (plan-phase4-excerpt.md) | Unfavourable: every issue-bound work order and every exact-SHA cross-repository binding would need re-pointing (v2-roadmap-section15.md §15.6; PROJECT-GRAPH.yaml) |
| Security and public / private split | Unfavourable: the extension is private and this repository is public (D12, plan-phase4-excerpt.md); a private root either forces public code into private visibility or stops being one repository (Proposed reasoning) | Favourable on the reading of B that does not absorb the extension into this public repository; the plan's wording for B does not say how a private extension is absorbed under D12 — an open point for the owner (Proposed reasoning on D12; plan-phase4-excerpt.md, D12) | Unfavourable by default: a private monorepo would hold code that is public today, and D12 gives no rule for withdrawing public code (Proposed reasoning on D12) |
| CI | Unknown: the extension's CI was not inspected (research-facts.md) | Favourable: the per-file test loop (research-facts.md), the pytest configuration (pyproject.toml) and the web build and test scripts (web/sunday-family/package.json) stay in place | Unfavourable: workflows must be recreated and the exact-head evidence chain restarts (Proposed reasoning; gate 4 of docs/work-orders/WO-P1-803-unified-design.md) |
| Maintainability | Unfavourable: the plan finds an MV3 extension unsuitable as root (plan-phase4-excerpt.md) | Workable: a flat layout of mostly single-purpose modules with one subpackage (research-facts.md); the boundaries are only proposed (architecture record §2, §3) | Unknown: one tree is simpler on paper, but the cost is paid before any benefit (Proposed reasoning) |
| Backward compatibility | Unfavourable: the package name and console scripts would move (pyproject.toml) | Favourable: package name, console scripts and contracts stay (pyproject.toml; PROJECT-PLAN.md, naming decision) | Workable only if the old repository stays as an archive or redirect (Proposed reasoning) |

## 5. Recommendation

Proposed: recommend repository option B, evolve A-Wiki-Conductor as read in §2, to the owner for O-REPO. This is the evaluation's one recommendation; the owner decides.

Reasoning:
- It is the only option that keeps the public history and the D12 split without an additional owner decision (plan-phase4-excerpt.md, D11 and D12).
- It is the only option where nothing has to move now: pilots are additive directories inside A-Wiki-Conductor (D11), and the package name, console scripts, tests and contracts stay in place (pyproject.toml; research-facts.md). The absorption named in the plan's wording for B is a later, separately gated step (§2).
- Absorbing the extension; proposed framing: which reading of B the owner chooses is part of O-REPO; D11 keeps the extension's authority until then (plan-phase4-excerpt.md, D11, D12).

**What would change this answer**
- An inspection of the extension showing a root-grade structure, together with an owner decision that the "MV3 only" constraint no longer applies.
- An owner requirement that SRM, or the extension, live in one tree with the control plane: D12 gives an O3 route for SRM only, so SRM would need O3 and the extension would need an owner change to D12; otherwise C would become the candidate (plan-phase4-excerpt.md, D12).
- An owner decision that "absorbs the extension" means moving its code into this repository: D12 forbids that as written and would need an owner change (plan-phase4-excerpt.md, D12).
- A decision to withdraw this repository from public visibility: B depends on it staying public (plan-phase4-excerpt.md, D12).
- Measured evidence that cross-repository exact-SHA freezes cost more than a migration (PROJECT-GRAPH.yaml); no source in the read set shows this.
- A GPT architecture review finding that additive directories cannot keep the authorities single (architecture record §1).

## 6. What the recommendation does not authorise

- Creating, renaming, archiving, transferring or making public any repository; that is O-REPO and D11 (plan-phase4-excerpt.md).
- Any change of visibility, or consolidating SRM into a public repository; that needs O3 (plan-phase4-excerpt.md, D12).
- Absorbing the extension, or any change to its authority or to SRM's (plan-phase4-excerpt.md, D11).
- Any claim, scope, merge, release or acceptance authority; these stay with the existing Work Order, claim and integrator gates (PROJECT-GRAPH.yaml; v2-roadmap-section15.md §15.9, O1).
- Any Phase 5 or Phase 6 mutation, any Rust pilot, or any change to the Tk application (plan-phase4-excerpt.md).
- Any mutation of A-Wiki's own files; explicit authority is required for A-Wiki mutations (AGENTS.md, Safety), and the binding contract between the two repositories is PROJECT-PLAN.md §16.
- Initializing or publishing any GitHub repository without an explicit repository and visibility decision (AGENTS.md, Safety).
- Reading the scores in §4 as measurements: they are judgements and carry no evidence weight (this document, §4).
