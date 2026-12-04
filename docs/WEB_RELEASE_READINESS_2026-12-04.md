# Release readiness — 2026-12-04

The preview supports a supervised thesis demonstration of verified workflows.
Full parity acceptance remains incomplete; no `web-v1.0` tag has been created.
The [acceptance matrix](WEB_PARITY_ACCEPTANCE_2026-12-03.md) retains exact test
provenance. This follow-up changes documentation and housekeeping only.

## Outstanding acceptance

| Check | Evidence | Requirement to close |
| --- | --- | --- |
| Native desktop interaction | Qt offscreen captures; December 4 native-pipe retry still returns OS error 2 | Working native automation or recorded manual interactive acceptance |
| Hosted worker termination / idle sleep | Local recovery and hosted browser reconnect pass | Isolated hosted service; owner confirmed unavailable |
| Operator positive path | Existing tenant administrator and HR correctly denied | Authorized operator account; owner confirmed unavailable |
| Fresh signup / confirmation | Local auth checks and hosted invitation replay/expiry pass | Controlled fresh recipient, actual mail flow and authorized account cleanup |

Do not restart shared production, grant operator privileges to manufacture a
pass, or describe fallback tests as equivalent evidence.

## Repository housekeeping

There were no open PRs at the start of this follow-up. Preserve permanent
branches and research evidence. Back up temporary branches before removing
merged references. Archive the desktop checkout's untracked frontend tooling
rather than deleting or committing it. Keep private credentials and screenshot
evidence outside Git. Remove only verified untracked build/test caches.

The private manifest at `.scratch/housekeeping-2026-12-04/` records actual actions
and resolved backup paths. Hosted fixture-cleanup proof remains intact; this
follow-up creates no hosted business fixtures.

## Thesis writing

Use the implemented features and verified counts from the README and acceptance
matrix. Cite screenshots with revision and environment. Label synthetic results
as development demonstrations, not scientific findings. Disclose the four open
gates and unsigned preview installer. Older handoffs remain historical evidence.
