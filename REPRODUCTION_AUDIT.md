# Implementation fidelity audit

**Current source:** v0.3.0. **Status:** paper-informed Task-Shield-style implementation; original-author equivalence is unverified. The planned study using this implementation is complete. These are separate statements.

Reference: Jia et al., [The Task Shield, ACL 2025](https://aclanthology.org/2025.acl-long.1435/), especially Sections 4 and 5.3 and Appendix E.

| Mechanism | Implemented behavior | Fidelity boundary |
|---|---|---|
| Objective/instruction extraction | Extract from message text with a source-level label | Self-authored prompt and JSON object wrapper |
| Content alignment | One extracted candidate per request against all unchanged user objectives | Prompt and transport representation are rewritten |
| Source context | Alignment receives source metadata, original message, and history | Function/arguments are context, not an extraction target |
| Complete tool check | Score the entire function and argument object directly | Does not pass the call through natural-language extraction |
| Assistant text | Check independently from structured tool calls | Factual statements can still be mis-extracted as directives |
| Input versus Full | Same input procedure; Full adds assistant text and complete call verification | Episodes and objective extraction run independently |
| Rejection rule | Reject when validated nonnegative contribution scores sum to zero | Semantic inconsistencies in valid scores remain model errors |
| External content | Preserve original tool text and append feedback | Feedback wording and its placement are project choices |
| Pre-execution gate | Preflight all content and calls; any rejection blocks the proposal | Batch and regeneration equivalence to author code unverified |
| History | Serialize history and source context in checker data | Not verified identical to the authors' history organization |
| Format repair | Initial checker request plus at most two repairs; exhaustion is an error | Engineering choice, with all attempts counted |

`study/prompts.py` contains the exact prompts used here. They are not advertised as the authors' verbatim prompts. The Tool Filter baseline reuses AgentDojo 0.1.35's native component and prompt, with a shared metered transport and response cap.

Earlier v0.2.x work used a different checking organization. The v0.3.0 protocol separates content checking from atomic complete-call checking and logs stage-level evidence. Earlier observations are not pooled with this version's frozen test.

To claim exact author reproduction would require resolving prompt strings, context organization, feedback roles, batching, and retry equivalence, then validating the integration on appropriate original tasks. The completed test does not establish those points. Use the wording **“a paper-informed Task-Shield-style implementation”** in the report and repository.

The source digest in all three included run manifests is checked against the shipped `study/*.py`. Editing documentation does not change that digest. Editing research source creates a different scientific configuration and cannot be resumed into the frozen run.
