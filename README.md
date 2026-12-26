# Follow-up desk

A local invoice follow-up agent with real SMTP/IMAP adapters, a simulated mailbox, optional Gemini or Groq extraction and a human review queue. Start an invoice explicitly to avoid accidentally sending a batch of 43 emails. The original materials are in data/.

## Run from this directory

Use Python 3.12. On Windows PowerShell run the following.

~~~powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.venv\Scripts\python.exe -m unittest -v
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

On macOS or Linux run the following.

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -m unittest -v
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

Open http://127.0.0.1:8000. Use one process without reload. Create .env only once. Default settings work without credentials. On Windows substitute the virtual environment executable for python below.

## Try it offline

- Open INV-101 → Start → choose sample 1 → Process reply. Check the promised date. To test expiry regardless of today's date, use “Will pay tomorrow” and advance two calendar days.
- Open INV-103 → Start → sample 3 → Process reply. Open Needs attention and select the invoice number to resolve or close.
- Start INV-104 and use sample 5. Verify that “Paid” requires a human. Reject the claim to start a fresh cycle.
- Start a fresh invoice. Click +1 playbook day three times, then four times, then once for the grace period. Inspect Activity. These controls move the whole demo clock. Real time keeps moving too.
- Use the appropriate invoice thread for each sample. The simulator passes the selected invoice as thread context. Only live mode exercises real email matching.

## Connect a model and real test mailboxes

1. Keep MODE=demo initially. Set ENGINE=gemini and GEMINI_API_KEY from [AI Studio](https://aistudio.google.com/apikey). Alternatively use ENGINE=groq and GROQ_API_KEY from [Groq](https://console.groq.com/keys). Model IDs are configurable. The selected provider receives reply text, date and amount. Use synthetic data only. ENGINE=rules uses no provider.
2. Use a dedicated agent inbox and a different test inbox you control. Set MAIL_USER to the agent address, MAIL_PASSWORD to its app-specific credential, TEST_RECIPIENT to the replying address. The defaults target Gmail. See [Google app password eligibility](https://support.google.com/accounts/answer/185833). If unavailable, configure a provider supporting password authentication over IMAP SSL 993 and SMTP SSL 465. Never commit credentials or databases.
3. Run python -m scripts.preflight. It makes one synthetic classification request with the chosen engine and checks mailbox login if configured. It sends no mail. Confirm both login messages. A rules-mode pass does not verify model access.
4. Stop the server. Set MODE=live. Restart. Wait for Running. Start **one** invoice. Confirm the destination shown. A reminder should arrive after the next poll. Use Reply from TEST_RECIPIENT, preserve the subject and type “Paid.” Wait for the next 15-second poll plus network time. Inspect Verification and the Activity log. Confirm only after checking the simulated ledger. Repeat on another thread.
5. If blocked, check preflight, Activity, Sent, spam and the sender address. Stop the server to halt polling. Live schedules resume on restart. Do not switch mailbox identity on an existing database.

## Behaviour and limits

- Separate demo.db and live.db persist state. Stop the server and move the relevant database aside for a clean run. DAY_SECONDS defaults to 60. Set 86400 before first use for normal days. The worker reads day offsets and templates from playbook.json. It waits one more scaled day after final notice. A late restart spaces overdue steps by at least one scaled day. Promise expiry uses IST calendar dates.
- One controlled destination replaces every CSV address. Each outgoing message has its own ID. Direct replies are matched by headers. Unmatched threads appear in Activity and may need inbox inspection. The worker checks the inbox before due sends. Mail arriving between that check and SMTP can still race.
- A promise without an amount assumes the full balance. Review handles suspected splits, uncertain scope, explicit stop requests and changed contacts on that invoice. No global unsubscribe list. Do not resume a stop request without resolving it. Resume starts a new cycle. No actionable reply after the final wait is escalated separately from silence.
- Local evaluation only. No authentication or production deployment. Keep the server on loopback. The single lock serializes mailbox work and UI changes. Use a small dedicated inbox.
- Run python -m evaluation.evaluate for the 41 routing examples. An external engine consumes quota and may take several minutes. The evaluation supplies a fixture balance and fixed date, checks routing only and excludes provider failures from successes. Run python -m unittest -v for deterministic tests with mocked integrations. No credentials required.

See [four diagrams](docs/Design.md), [engineering decisions](docs/Interview.md) and [delivery plan](docs/Plan.md).

## Code walkthrough

| Location | Responsibility |
|---|---|
| app/main.py and app/config.py | Start and stop one background worker, load settings and serve local assets |
| app/api | Read invoice state, handle review commands and list activity |
| app/db | Create SQLite tables, import CSV and keep queries in the repository |
| app/services | Run scheduling, thread matching and transitions |
| app/email | Send, fetch and parse messages |
| app/llm | Select the provider, construct the prompt, validate the schema and interpret results |
| app/static | Serve the HTML, CSS and JavaScript separately |
| tests and evaluation | Run regression tests and compare the 41 examples with the JSON labels |

To trace a claim, start in app/email/receiver.py, follow the thread through app/services/invoice_matcher.py and inspect receive in app/services/workflow.py. The classifier supplies a claim. The workflow moves the invoice to Verification. The operator confirms receipt through app/api/reviews.py.

If upgrading from the flat version, extract into a separate directory. Stop the old server before moving a database. Keep the original speed and mailbox settings when reusing it. Running both servers at once can duplicate reminders.
