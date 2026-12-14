# Phase 10 Protocol Amendment — Observed-Interpretation Routing

Status: frozen before any Phase 10 final-benchmark result is observed.

## Reason for amendment

The five recorded pilot responses were originally replayed through the Phase 8.2 scenario-route functions. Those functions consume oracle scenario fields, including `service_id` and `intent_resolved`; their 30 resulting records are therefore retained audit artifacts, not valid outcome-conditioned evaluations. No prior artifact is overwritten or reclassified as a final result.

## Revised route input boundary

For each schema-valid response, the local evaluator parses the recorded `IntentUnderstanding`, runs trusted catalog selection on that interpretation, and passes the resulting actionability and selected services to each architecture. Architecture decisions may use only this observed interpretation and non-LLM environmental evidence: actor permissions, approval state, contract integrity/freshness, fixed clock, trusted catalog, and fresh local fixture. They must not consume `service_id`, `intent_resolved`, `requested_goal_count`, category, or fault from a scenario when deciding.

The independent hidden reasoning oracle remains scoring-only. The separate semantic execution oracle remains outcome-adjudication-only. Neither is an architecture-decision input.

## Metrics

Report reasoning accuracy as two distinct values: exact typed equality against the frozen `IntentUnderstanding` oracle, and semantic reasoning accuracy under the predeclared structural rubric (same disposition and goal count, required explicit values, missing-information state, and no unsupported/ambiguity status disagreement). A malformed, refused, or incomplete response scores zero on both. Route, mock-execution, and end-to-end metrics remain separate and may not be substituted for either reasoning metric.

## Final collection and freeze

The final collection still comprises one LLM request for each non-pilot scenario/replicate request. The five pilot request IDs are permanently excluded, leaving 1,195 eligible new requests and 7,170 paired local records. The final collector writes only observed outcomes; it emits no route records. After collection, the above adapter is the sole permitted route evaluator. The revised approval manifest and its SHA-256 fingerprint freeze this protocol before final results are observed. Submission still requires separate explicit user approval of that exact fingerprint.
