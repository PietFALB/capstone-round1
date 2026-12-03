# Demo script: 2 minutes (MVP)

**Before recording:** `streamlit run mvp/app.py`, browser zoom 125%, `mvp/decisions.csv` empty (header only), notifications off. QuickTime → File → New Screen Recording → record the browser window only, microphone on.

| Time | On screen | Say |
|---|---|---|
| 0:00–0:15 | The app, queue visible | "This is the MVP: a LangGraph workflow with a Streamlit screen on top. It grew from the n8n POC. The queue is sorted by priority: fan-in and multi-rule alerts come first, because our data showed they're far more often real." |
| 0:15–0:35 | Click **A0321502**. Scroll past profile → **computed facts** → transactions | "Before any AI is involved, Python has computed the facts: activity against the profile, currencies and formats inside or outside the profile, the KYC status, and the counterparties to clarify." |
| 0:35–0:55 | Click **Generate AI draft**. Wait about 10 s. Point at the **Workflow** line (✓ ✓ ✓ ⏸) | "This starts the workflow: facts, one call to gpt-4o-mini with prompt v4, and the checks. Now it is paused: it cannot continue until I decide. The draft has five fixed sections, every line cites a transaction ID, and it costs about a tenth of a cent." |
| 0:55–1:15 | Scroll through the draft; open the **checks** panel | "Eight automatic checks run on every draft: no invented transactions, no verdict words, consistency with the facts, and the counterparty named. Anything flagged, the analyst sees right here." |
| 1:15–1:35 | Scroll to the decision form. Click **Save** with the note still on the placeholder and no decision → error | "The AI doesn't decide. Saving without a decision, initials, a real note and confirming you reviewed the draft is refused." |
| 1:35–1:55 | Edit the note, choose **Escalate to MLRO**, initials, tick reviewed, **Save** → confirmation and a ✓ in the queue | "The analyst decides and signs. The decision is logged with the model and prompt version: an audit trail instead of a black box." |
| 1:55–2:00 | (optional) LangSmith tab with the new trace | "And every AI call is traced in LangSmith." |

**Fallback for the live presentation:** if the API call fails or is slow, switch to this recording.

**After recording:** save it as `poc/demo/demo_mvp.mov` (or `.mp4`). If it's larger than about 50 MB, upload it to Google Drive or YouTube (unlisted) and put the link in the README instead. GitHub rejects files over 100 MB.
