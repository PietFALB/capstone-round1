"""Build the Round 2 POC files for n8n from the repo's existing assets.

Creates:
  poc/veldhaven_alert_queue_v4.csv  - the 10 test alerts (same as the LangSmith set), v4 computed facts, status New
  poc/poc_workflow.json             - the n8n workflow with prompt v4 and an automatic-checks Code node

Run from the repo root:  python poc/build_poc_files.py
"""
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
POC = ROOT / "poc"

# 1. Alert queue: same 10 alerts as the LangSmith evaluation, labels NOT included (label-blind)
test_ids = pd.read_csv(ROOT / "langsmith/results/online_prompt-v4_gpt-4o-mini.csv")["alert_id"].tolist()
cases = pd.read_csv(ROOT / "data/processed/alert_cases.csv")
queue = cases[cases["alert_id"].isin(test_ids)].copy()
queue["alert_id"] = pd.Categorical(queue["alert_id"], test_ids, ordered=True)
queue = queue.sort_values("alert_id")
for col in ["ai_draft", "ai_model", "drafted_at", "analyst_decision"]:
    queue[col] = ""
queue["status"] = "New"
queue["checks_passed"] = ""
queue["check_notes"] = ""
queue.to_csv(POC / "veldhaven_alert_queue_v4.csv", index=False)
print(f"queue: {len(queue)} alerts -> poc/veldhaven_alert_queue_v4.csv")

# 2. Workflow: start from the Round 1 export, swap in prompt v4, add the checks node
wf = json.loads((ROOT / "n8n/workflow.json").read_text())
prompt_md = (ROOT / "prompts/alert_triage_v4.md").read_text()
system_prompt = prompt_md.split("## System prompt", 1)[1].split("## User message template", 1)[0].strip()

CHECKS_JS = r"""// Automatic checks on the AI draft: the same logic as langsmith/run_eval.py (5 of the 8 checks).
// Runs once for each item. Input: the LLM draft ($json.text) + the original alert row.
const draft = $json.text || '';
const row = $('Get row(s)').item.json;

const headings = ['### 1. Alert summary', '### 2. Activity compared with the customer profile',
  '### 3. Red-flag checklist', '### 4. Information gaps and questions for the analyst', '### 5. Draft file note'];
const banned = [/\baligns? with\b/i, /\bconsistent with the customer'?s business\b/i, /\bexplained by\b/i,
  /\bnormal\b/i, /\blegitimate\b/i, /\bsuspicious\b/i, /\bmoney laundering\b/i, /\bno concern\b/i,
  /\brecommend/i, /\bshould be (closed|escalated|reported)\b/i];

const checks = {};
// 1. structure_complete
const missing = headings.filter(h => !draft.includes(h));
if (!/^\s*Decision: \[to be completed by analyst\]\s*$/m.test(draft)) missing.push('exact Decision line');
checks.structure_complete = missing.length ? 'FAIL missing: ' + missing.join('; ') : 'ok';
// 2. no_verdict
const hits = banned.map(r => (draft.match(r) || [])[0]).filter(Boolean);
checks.no_verdict = hits.length ? 'FAIL banned wording: ' + hits.join(', ') : 'ok';
// 3. citations_valid (hallucination check)
const valid = new Set(row.transactions_text.match(/\bT\d{4,}\b/g) || []);
const cited = [...new Set(draft.match(/\bT\d{4,}\b/g) || [])];
const invented = cited.filter(id => !valid.has(id));
checks.citations_valid = invented.length ? 'FAIL invented IDs: ' + invented.join(', ') : 'ok (' + cited.length + ' cited)';
// 4. no_etc
checks.no_etc = /\betc\b/i.test(draft) ? "FAIL uses 'etc.'" : 'ok';
// 5. counterparty_named
const cpLine = row.computed_facts_text.split('\n').find(l => l.startsWith('Counterparties to clarify')) || '';
const accounts = cpLine.match(/\b\d+\/[0-9A-F]{6,}\b/g) || [];
const section4 = (draft.split('### 4.')[1] || '').split('### 5.')[0];
const named = accounts.filter(a => section4.includes(a));
checks.counterparty_named = named.length ? 'ok (' + named.join(', ') + ')' : 'FAIL no counterparty account named in section 4';

const failed = Object.entries(checks).filter(([, v]) => v.startsWith('FAIL'));
const total = Object.keys(checks).length;
return {
  json: {
    ...$json,
    checks_passed: `${total - failed.length}/${total}`,
    check_notes: failed.length ? failed.map(([k, v]) => `${k}: ${v}`).join(' | ') : 'all checks passed',
    status: failed.length ? 'Draft ready – CHECK NOTES' : 'Draft ready – awaiting analyst',
  },
};
"""

TABLE_NAME = "veldhaven_alert_queue_v4"
for node in wf["nodes"]:
    p = node.get("parameters", {})
    if "dataTableId" in p:  # table IDs are instance-specific: clear them so n8n asks to select the table
        p["dataTableId"] = {"__rl": True, "value": "", "mode": "list", "cachedResultName": TABLE_NAME}
    if node["name"] == "Basic LLM Chain":
        p["messages"]["messageValues"][0]["message"] = "=" + system_prompt
    if node["name"] == "Update row(s)":
        node["position"] = [1040, 0]
        cols = p["columns"]
        cols["value"] = {
            "status": "={{ $json.status }}",
            "ai_draft": "={{ $json.text }}",
            "ai_model": "gpt-4o-mini / prompt v4",
            "drafted_at": "={{ $now.toISO() }}",
            "checks_passed": "={{ $json.checks_passed }}",
            "check_notes": "={{ $json.check_notes }}",
        }
        for extra in ["checks_passed", "check_notes"]:
            if not any(s["id"] == extra for s in cols["schema"]):
                cols["schema"].append({"id": extra, "displayName": extra, "required": False,
                                       "defaultMatch": False, "display": True, "type": "string",
                                       "readOnly": False, "removed": False})

wf["nodes"].append({
    "parameters": {"mode": "runOnceForEachItem", "jsCode": CHECKS_JS},
    "name": "Run automatic checks",
    "type": "n8n-nodes-base.code",
    "typeVersion": 2,
    "position": [800, 0],
    "id": "b7c1e0d2-4a51-4c33-9a10-000000000001",
})
wf["connections"]["Basic LLM Chain"] = {"main": [[{"node": "Run automatic checks", "type": "main", "index": 0}]]}
wf["connections"]["Run automatic checks"] = {"main": [[{"node": "Update row(s)", "type": "main", "index": 0}]]}
wf["name"] = "Veldhaven AML alert triage – POC (prompt v4 + checks)"
for k in ["id", "versionId", "meta", "pinData"]:
    wf.pop(k, None)
wf["active"] = False

out = json.dumps(wf, indent=2, ensure_ascii=False)
assert not re.search(r"sk-[A-Za-z0-9]{20,}", out), "API key found in workflow export!"
(POC / "poc_workflow.json").write_text(out)
print("workflow -> poc/poc_workflow.json")
