# ◒ LoanScope

[![Verify LoanScope](https://github.com/Dhanushmcmsd/LoanScope/actions/workflows/check.yml/badge.svg)](https://github.com/Dhanushmcmsd/LoanScope/actions/workflows/check.yml)

A loan operations workspace for two fictional lenders in Bengaluru. Compare a branch analyst’s report with a company manager’s view, follow an access denial into the audit trail, and measure how a policy assistant handles missing evidence.

**React · TypeScript · FastAPI · PostgreSQL · optional Ollama**

## Start locally

Install Docker with Compose v2. Run from the repository root.

```sh
docker compose up --build
```

Open [the workspace](http://localhost:8000) or [interactive API documentation](http://localhost:8000/docs). Stop with `docker compose down`. The database volume retains the activity log.

## Two-minute walkthrough

1. Choose **Maya**. Her report has 24 Indiranagar loans. Filter to Review, click Next and open a loan. Totals cover the whole filtered result.
2. Click **Test a restricted loan**. The API denies Willow loan 2048. Open **Audit trail** to see the denial. A nonexistent ID gives the same response.
3. Sign out. **Dev** sees 48 Cedar loans across two branches. **Tara** sees only Willow and can open 2048.
4. In **Policy desk**, ask “What is required for early closure?” Expand the evidence. Then ask “How much is the early closure fee?” The manual mentions closure but gives no price.
5. Run **Evaluation** to compare retrieval hits, correct answers, unsupported claims and correct refusals per question.

## How the report works

The client sends a short-lived bearer token, a status and an optional cursor. FastAPI resolves the account from server memory. The ledger applies its company and optional branch predicates to both totals and rows. Detail lookups add the requested ID to the same predicates. Audit queries use the current actor.

Rows sort by descending immutable ID. Fetching seven rows for a six-row page detects whether another page exists. The next request seeks below the last displayed ID. A signature binds that ID to actor, company, branch and filter. The client stores previous cursors and resets them on filter changes. This avoids offset drift on new higher IDs. It does not provide snapshot consistency across edits.

## Policy assistant

Retrieve up to four candidates by inverse-frequency token overlap → rerank by Jaccard similarity → supply the best two matching passages to the answer stage. Only excerpts with an exact citation and matching sentence reach the UI. The manual is shared and fictional. No loan rows enter the prompt.

Default mode extracts a sentence when query coverage is high enough. For local model generation, make an Ollama server reachable from the container at host.docker.internal port 11434. Pull a model such as `ollama pull llama3.2:3b`, set `OLLAMA_MODEL=llama3.2:3b` in a local .env file and recreate the app with `docker compose up -d --force-recreate app`. Only use synthetic questions. The model is asked for cited quotes or an empty list. Failures surface as errors. Remove the setting and recreate to return to extractive mode.

| Measure | Local extractive run |
| --- | ---: |
| Gold passage in top two | 7/7 |
| Correct cited answers | 7/7 |
| Correct refusals | 3/3 |
| Unsupported claims before validation | 0 |

These are regression cases used during development, including one clarified policy sentence. They do not measure generalisation or live model performance. Exact quotations can still be irrelevant. The answer metric therefore checks the expected source separately. Add held-out paraphrases, conflicting policies and human relevance labels before drawing broader conclusions.

## Verification

```sh
python -m unittest test_core -v
python rag.py
docker compose exec app python -m unittest -v
```

The first two commands need only Python 3.11+ and default to SQLite and extractive mode. The last runs the HTTP and database tests against the Compose stack. Use a disposable demo database. The tests seed fictional records and write audit events.

## Boundaries

This is a local demonstration. Demo identities are selectable without passwords, sessions live in one process for 30 minutes and the database uses a local development account. Keep the service on loopback. For production, replace the selector with verified identity and membership, use shared session storage, a restricted database role and PostgreSQL row policies, log access in tamper-resistant storage, enforce request limits and review model data handling. No lending decisions are made.
