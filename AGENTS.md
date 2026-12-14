# RAHA Project Instructions

## Scope and isolation

- Work only inside `C:\AI-Research\RAHA` on the local Windows laptop.
- Unrelated external applications, repositories, infrastructure, credentials, configurations, and every production, staging, or development resource are strictly out of scope. Do not connect to or reuse any of them.
- Do not deploy remotely, use Codespaces, access customer data, or make external LLM/API calls for Phase 1.
- Use only synthetic data and local mock services.

## Phase 2.1 OpenAI inference exception

- OpenAI inference is permitted only after explicit user approval for the specific request. Until then, use the deterministic offline mock provider only.
- Use only synthetic research inputs and the dedicated `RAHA_OPENAI_API_KEY` from the local, ignored `.env`. Never use `OPENAI_API_KEY`, ambient credentials, or credentials from any other project.
- Use the official OpenAI Python SDK Responses API, disable response storage where supported, apply bounded retries, timeouts, and output-token limits, and keep secrets out of logs, errors, notebooks, tests, and source control.
- The LLM provider is reasoning-only. It must not import, call, or be granted access to enterprise execution, service invocation, production resources, or unrelated infrastructure.

## Environment and Git

- Use `C:\AI-Research\RAHA\.venv\Scripts\python.exe` and Python 3.12 for all project commands. Do not use a shared environment.
- Keep secrets out of source control; `.env` is ignored.
- The only permitted Git remote is the repository's configured RAHA research remote. Verify it before remote operations.
- Never push without explicit user approval.

## Research integrity

- Keep experiments reproducible, document assumptions and limitations, and distinguish simulated results from measured results.
- Do not fabricate evaluations, benchmark values, citations, or claims.
- Preserve auditability: models and experiments should have deterministic inputs and observable outputs.

## Delivery sequence

- Implement in phases; retain compatible tests and update the research plan and development log when a phase changes.
- Phase 1 is local-only research foundation and trusted service-discovery baseline. Phase 2.1 authorizes only the local provider implementation and offline demonstrations; a live inference request still requires explicit user approval.
