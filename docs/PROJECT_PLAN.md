# Project plan — TradeOps_Web

_Drafted 2026-08-23. The readable version is an artifact; this is the working copy so a
fresh session sees it. Keep them in step if either changes._

## The question that gates everything

**Do other users see their OWN positions, or are they read-only viewers of the owner's book?**

| Answer | Consequence | Rough effort |
|---|---|---|
| Read-only viewers | No data-model change. Auth + reverse proxy is most of the work. | ~1 week |
| Their own book | `user_id` on every table; every query in a 40k-line engine assumes one owner. | ~20× |

Nothing else can be designed until this is answered. It decides the database, the framework,
and whether this is a front-end project or a rewrite.

## Measured — do not re-test

- Finnhub price lane vs real closes: **0.000%** mean AND max difference
- DB **4.70 GB** of 200 GB free; +2–3 GB/yr → ~78 years of headroom
- Engine memory **392 MB** of 12 GB
- **All** dependencies ARM-ready; OpenBB is pure Python
- Vault is machine-bound (`user|hostname`); `KEYVAULT_PASSPHRASE` is the override

**Unknown, and decisive:** is a *datacenter* IP blocked for the option-chain capture?
Only the VM can answer it.

## Phases — each gated, ordered by what can kill the project

| # | Phase | Exit gate | Owner |
|---|---|---|---|
| 0 | Create the VM, run `cloud_smoke.py` on it | **chains blocked → stop here** | YOU |
| 1 | Copy DB, set env, run one nightly capture | a cloud night must match a laptop night | ME |
| 2 | One page end to end: login → real data → logout, over HTTPS | auth works before any feature | ME |
| 3 | Port the pages you actually use | each page reads live data, no mock | ME |
| 4 | Move bot + nightly job; laptop stops being infrastructure | two weeks of unattended nights | YOU |

## Split

**Needs you** — the multi-user decision (before anything); the Oracle account (identity/card
verification, even though free); running the smoke test on the VM; naming the users and their
access; optionally a domain; optionally Anthropic credits (Groq covers the rest free).

**Mine** — the web app, auth, templates and sessions; the read-only data layer over the
engine; deploy scripts, systemd units, Caddy + HTTPS; the DB copy and night-vs-night diff;
isolation checks and tests.

Your total involvement: one decision, one signup, one command, one review per phase.

## What would stop this

- **FATAL** — chain capture blocked from a datacenter IP. Tested in Phase 0 so it costs an
  hour, not a fortnight.
- **LIKELY** — Oracle "Out of Capacity" on the free ARM tier. Annoying, not fatal; retry or
  change region.
- **WATCH** — if the answer is own-book multi-user, this is a different project. Better known
  before building than after.

## Throughout

The live bot, dashboard and nightly capture keep running untouched. This project uses a
separate interpreter and opens the production DB read-only — see the ISOLATION section of
`CLAUDE.md`, and run `verify_isolation.py` at the start of every session.
