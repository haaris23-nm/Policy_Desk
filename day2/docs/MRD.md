# Market Requirements Document: PolicyDesk

> **Status:** No live staff interviews have been conducted yet in this workspace. All workplace counts, time-savings estimates, and pilot targets below are marked **[ASSUMED]**; baseline figures observed directly in the repository are marked **[MEASURED]**.

## Problem and Current Workarounds
Employees waste time hunting through scattered policy folders or interrupting HR, IT, and Finance in chat to confirm routine company rules (for example, leave allowances or vendor payment approval limits). Because answers come from memory or outdated copies, two staff members asking the same question can receive conflicting guidance, while helpdesk staff repeatedly answer identical policy lookups.

## Users
| User | Primary Goal | Current Pain |
| --- | --- | --- |
| **Employee** | Get a fast, trustworthy answer backed by the exact policy source before acting | Must skim full documents or wait on a colleague's reply |
| **Support Agent** | Spend time on real exceptions instead of repetitive Q&A and misrouted tickets | Answers the same policy questions daily and manually re-routes unclear requests |
| **Administrator** | Enforce department access boundaries, control AI spend, and maintain an audit trail | Lacks visibility into who asked what, what documents were exposed, and how much it costs |

## Alternatives Considered (Including Doing Nothing)
| Option | Strengths | Weaknesses |
| --- | --- | --- |
| **Do nothing** | Zero build or hosting cost (`0` **[ASSUMED]**) | Lost employee productivity and inconsistent answers persist |
| **Static FAQ / folder search** | Low cost, deterministic results | Staff still read long files; no department-aware answers or ticket handoff |
| **Off-the-shelf SaaS assistant** | Fast initial setup | Ongoing per-seat licensing cost, vendor lock-in, and external data residency |
| **Build PolicyDesk** | Enforces tenant/department access before search; controllable cost and data handling | Requires engineering maintenance, evaluation discipline, and model operating spend |

## Product Intent
Give signed-in staff concise, cited answers drawn strictly from documents they are authorized to read, and let them confirm and submit a pre-routed helpdesk ticket when no policy answers their question.

## What Success Looks Like (Pilot Targets)
- **Answer quality:** At least `60%` **[ASSUMED]** of pilot questions receive a correct answer with a valid document and section citation (against a current seeded demo corpus of `8` documents and `5` users **[MEASURED]**).
- **Ticket deflection:** Repeat policy questions sent to support drop by `30%` **[ASSUMED]** after `1` month **[ASSUMED]** of pilot use.
- **Access isolation:** `0` **[MEASURED in baseline tests / ASSUMED target in pilot]** answers leak content from a department or organisation the asking user is not allowed to read.
- **Triage routing:** Unanswered questions are drafted into tickets and routed with at least `0.75` macro F1 **[ASSUMED target]** (baseline triage model measured at `0.771` macro F1 on `40` holdout rows **[MEASURED]**).

## Stop Conditions (When to Halt or Pivot)
- Fewer than `40%` **[ASSUMED]** of pilot questions get a correct cited answer after `2` **[ASSUMED]** rounds of retrieval and prompt fixes.
- `1` or more **[ASSUMED]** cross-department or cross-tenant access leaks occur that cannot be fixed and covered by a regression test.
- Monthly AI and hosting running cost exceeds the estimated dollar value of staff hours saved over `1` month **[ASSUMED]**.

## Interview Findings & Discovery Guide
- **Findings so far:** `0` live staff interviews completed **[MEASURED]**; product scope and targets above currently rely on workspace assumptions until validated with `5` staff interviews **[ASSUMED]**.
- **Questions for `5` staff interviews **[ASSUMED sample size]**:**
  1. Tell me about the last time you needed a company rule—where did you look first, and whom did you ask?
  2. Roughly how many minutes **[ASSUMED metric]** did it take, and what convinced you the answer was still current?
  3. What would make you distrust an automated policy answer even if it showed a document title?
  4. Which internal documents should never be visible outside your own department?
  5. When no rule covers your situation, what makes raising a helpdesk ticket easy versus frustrating?
