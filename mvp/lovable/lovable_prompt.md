# Lovable prompt: Veldhaven AML analyst workspace (UX prototype)


---

Build a single-page web app: **"Veldhaven AML – Alert review workspace"**, a UX prototype of the screen a level-1 AML analyst at a Dutch bank uses to review transaction-monitoring alerts with an AI-drafted write-up. Use the attached `alerts_demo.json` as the only data source. Load it as a static file bundled with the app: no backend, no database, no login, no API calls, no AI calls. All data is synthetic.

**Core principle (must be visible in the design): the AI drafts, the human decides.** The AI never closes, escalates or scores an alert. Nothing is saved without an analyst's decision.

**Layout (desktop, 3 columns):**

1. **Left: alert queue (about 22% width).**
   - One row per alert, in the order given in the JSON (already sorted by priority). Each row shows `alert_id`, `alert_date`, the `rules_triggered` as small chips (R1–R4), and a priority badge: "high" = orange "Fan-in", "medium" = amber "3+ rules", "normal" = no badge.
   - Show a small status dot: "Draft ready" (grey) or "Decided" (green, after the analyst saves a decision in this session).
   - A counter at the top: "10 alerts · X decided".

2. **Middle: case and AI draft (about 50% width), with tabs:**
   - **"AI draft"** (default): render `ai_draft` as Markdown (it has `### 1.` to `### 5.` sections and a table). Above it, a thin banner: "AI-generated draft · gpt-4o-mini / prompt v4 · review before use".
   - **"Computed facts"**: `computed_facts_text`, line by line, in a clean list. Highlight words "INSIDE" in green and "OUTSIDE" and "ISSUES FOUND" in orange.
   - **"Customer profile"**: `profile_text`.
   - **"Transactions"**: parse `transactions_text`. It is a pipe-separated table with a header row: show it as a sortable table.

3. **Right: checks and decision (about 28% width).**
   - **"Automatic checks"** card: list the 8 items from `checks`, each with a ✓ (passed) or ⚠ (failed) icon plus its `label`. Failed checks show their `note` underneath in small text. Summary at the top: "7 of 8 checks passed". If any check failed, show an orange notice: "Read the flagged points before you rely on the draft."
   - **"Decision"** card:
     - File note: a textarea pre-filled with section 5 of the draft (the text after `### 5. Draft file note`, up to but excluding the line `Decision: [to be completed by analyst]`).
     - Decision: radio buttons "Close: no further action", "Escalate to MLRO", "More information needed". Nothing is preselected.
     - Analyst initials: a text input.
     - Checkbox: "I have reviewed the AI draft and the evidence".
     - A **Save decision** button, disabled until all of these hold: a decision is chosen, the initials are filled in, the note is at least 30 characters, the note no longer contains "[to be completed", and the checkbox is ticked. Under the disabled button, list in grey what is still missing.
     - On save: mark the alert "Decided" in the queue, show a toast "Decision saved and logged", and keep the decisions in React state for this session (no persistence needed). Add a small "Decision log" drawer listing alert_id, decision, initials and timestamp.

**Workflow line** (top of the middle column, for the selected alert): five steps in a row, matching the MVP's LangGraph workflow: "Facts ✓ → AI draft ✓ → Checks ✓ → Analyst decides ⏸ → Logged ○". After the analyst saves, the last two become ✓. The paused step is highlighted in orange with the word "waiting".

**Header:** the app name on the left. On the right, a muted label "Prototype · synthetic data" and a button "How it works" that opens a modal with four steps: 1 Python computes the facts → 2 AI drafts the write-up → 3 8 automatic checks verify it → 4 the analyst decides and signs.

**Visual style:** calm, professional, compliance-tool feel, not flashy.
- Background `#F7F5F2`, cards white with a subtle border `#E2DCD5`, text `#1B2430`, muted text `#4A5260`.
- One accent colour, orange `#D9822B`, only for priority and warnings. Green `#2F7D5B` only for "passed" and "decided".
- Font: Inter. Rounded corners 12px, generous spacing, no gradients.
- Every colour also carries a word or icon, never colour alone.

**Do not:**
- add any feature that recommends, predicts or scores ("risk score", "likely laundering", auto-close and the like)
- add an AI chat
- call external APIs
- show any field called `is_true_positive` or similar (it isn't in the data, and must not be invented)

---

## Follow-up prompts (use if needed)

- "Make the queue keyboard-navigable: ↑/↓ moves between alerts, Enter opens."
- "Add a filter row above the queue: All / Needs attention (any failed check) / Decided."
- "In the AI draft tab, when I hover a transaction ID like [T4435640], highlight that row in the Transactions tab and show a tooltip with its amount and counterparty."
- "Add an empty state when all 10 alerts are decided: 'Queue clear – 10 decisions logged.'"
