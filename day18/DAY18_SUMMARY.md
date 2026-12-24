# Day 18 — The React Front End: Usable and Accessible

## Objectives Completed
1. **Drill Analysis**:
   - **Redrawing the Ask page for a first-time user — what they must see before trusting an answer**:
     - **Clear scope & permission framing**: A brief one-line cue explaining that answers only draw from company policy documents *that signed-in user* can read (no outside web search or private finance/HR leakage), plus a reminder not to paste personal sensitive details.
     - **Trustworthiness disclosure**: Visible guidance before the answer (`Answers are written by software from your documents and can be wrong. Check the source before acting.`), paired directly with numbered inline citations (`[1]`) and clickable/readable **Sources** (`Document Title: Section`) so the user can verify the authority, effective scope, and exact section before acting.
     - **Honest states & escalation**: Distinct `"Answer"`, `"Not found"` (with a pointer to the **Helpdesk** tab), `"Limited answer"` (degraded mode), and `"Not allowed"` headings, plus feedback controls (`Yes` / `No`).
   - **Designing the `"the AI is unavailable"` (`degraded`) screen**:
     - Header/status badge in words: **Limited answer — AI writer unavailable right now**.
     - Reassurance + fallback value: Explicitly explain that the language model could not be reached, **do not hide the search results**, and display the top matching readable excerpts (`[1]`, `[2]`, ...) along with their document titles and section names (`Sources`) so the employee can still read the raw policy clause directly.
     - Clear next action: Suggest opening **Helpdesk** if they still need assistance, with a clean retry / ask-another-question form still accessible above.

2. **Lab 18 (`python -m scripts.lab start 18`) & Rebuilt `web/src/styles.css`**:
   - Authored [`web/src/styles.css`](web/src/styles.css) tailored to `web/src/App.tsx`:
     - Defined all required 6-digit hex CSS variables (`--ink: #182026`, `--muted: #525e68`, `--paper: #ffffff`, `--page: #f4f6f8`, `--brand: #0f4c5c`, `--on-brand: #ffffff`, `--good: #166534`, `--bad: #991b1b`, `--line: #d3dce3`), all exceeding WCAG 4.5:1 contrast across `PAIRS`.
     - System sans-serif font stack, `box-sizing: border-box`, visible `3px` `:focus-visible` keyboard outlines (`--on-brand` inside the dark header bar, `--brand` elsewhere), distinct `nav button[aria-current="page"]` active state, wrapped layout and `overflow-wrap: anywhere` + `table-layout: fixed` for clean rendering at `360px` width without horizontal scroll, and no gradients or decorative clutter.

3. **Build, UI Checks, Verification & Break-It Test**:
   - `npm run typecheck` (`tsc --noEmit`): passed (`0` errors).
   - `npm run build` (`node build.mjs`): built `dist/main.js` (`198.5kb`) and `dist/main.css` (`2.5kb`) in `839ms`.
   - `python -m scripts.ui_check`: `UI checks passed.`.
   - `python -m scripts.lab check 18`: `3 passed in 0.29s`.
   - Full suite `python -m pytest` (with rebuilt `web/src/styles.css` & `web/dist/`): `136 passed in 83.06s`.
   - **Break-it-on-purpose** (`--muted: #a8b3bd`): `pytest tests/test_web.py` -> `1 failed, 2 passed in 0.83s` (`test_the_page_passes_the_ui_checks` reported `low contrast muted on paper: 2.1` and `low contrast muted on page: 2.0`).
   - *Note on optional Playwright check*: `playwright` is not installed in `.venv` (`playwright_installed: False`), so `scripts.browser_check` was not run.
   - Restored [`day01/`](../day01/) cleanly via `python -m scripts.lab restore 18` and rebuilt `web/dist`.
