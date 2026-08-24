# TradeSage-AI

Hosted, multi-user web front end for the options analytics engine in `../NYSE_DATA`.

**Status: not started.** The first task is a plan, not code.

## Start here

1. Open this folder in Claude Code.
2. Read `CLAUDE.md` — it carries the measured facts so they are not re-derived.
3. Paste the prompt in `docs/START_HERE.md`.

## The decision that gates everything

Do other users see **their own** positions, or are they **read-only viewers** of the owner's
book? Read-only is an auth problem. Own-book is a data-model change across a 40k-line
engine. Answer it before any architecture is chosen.

## Before trusting any hosting plan

Run `../NYSE_DATA/cloud_smoke.py` **on the VM**. It reports per-gate PASS/FAIL and only
claims authority for the network gate when it detects a cloud host. If the option-chain
capture is blocked from a datacenter IP, the plan fails there and nothing else matters.
