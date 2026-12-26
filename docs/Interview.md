# What I brought from my internship

My work on conversational AI taught me to start with the decision a message should trigger. In collections, a classification error can send a reminder to someone who has already disputed a bill. These were my priorities for the assignment.

| Experience | Implementation decision here | What I would show |
|---|---|---|
| Hierarchical routing across 130+ intents | Resolve the email thread first. Then classify a much smaller set of payment intents. | “Paid” on one of two invoices from the same customer. |
| Golden datasets and deterministic checks alongside model evaluation | Separate expected actions from input text. Check state changes as well as extracted fields. | A damage complaint with a conditional promise must pause chasing. |
| Validating nested API inputs | Treat model JSON as untrusted. Check types, dates and amounts before writing state. | A malformed response goes to review. |
| Voice pipelines with repeated partial and final events | Give each message a stable identity. Replaying an event should have no second effect. | Process the same reply twice and inspect Activity. |
| Tracing asynchronous service failures | Keep the schedule, delivery attempts and reasons on disk. Make uncertain delivery visible. | Restart the app after the first reminder. |
| Working on token usage and response time | Use supplied templates for outgoing mail. Send only the latest reply and minimal invoice context to the model. | Walk through the model request and explain what is omitted. |

These are transferable engineering choices. My internship involved conversational systems. This assignment applies those lessons to invoice collection. I would only quote metrics I measured on this project.

## Opening for the walkthrough

I started with the cost of a wrong action. A customer saying “paid” is evidence to investigate. Only a person can confirm receipt. I applied that idea throughout the system by separating interpretation, invoice matching and permission to change state.

## What could break and what I changed

| Failure | Handling | Remaining boundary |
|---|---|---|
| Two invoices share a sender | Store each outgoing Message-ID and follow reply headers. Cross-check subject and body. | Missing headers require inbox inspection. One controlled address simulates all customers. |
| A customer writes “Paid” | Pause and require a human to verify the full amount. | No bank integration. A partial claim goes to review. |
| A reply mentions three invoices | Keep the evidence in the thread and request review. | Other invoices are not automatically updated. Pause them manually when necessary. |
| An acknowledgement quotes the original reminder | Prefer plain text and trim common quote markers. | Unusual quoting or HTML-only messages may need inspection. |
| The model times out or emits invalid JSON | Validate the response and put the invoice into Review. | Valid JSON can still be semantically wrong. Inspect the source text. |
| The worker restarts mid-send | Commit an attempt before SMTP. On restart flag uncertain attempts. | An operator must reconcile Sent before resuming. SMTP cannot guarantee exactly-once delivery here. |
| The inbox is unavailable | Block that poll cycle, including reminder sends. Show the error class. | A slow mailbox temporarily blocks the UI while the lock is held. |
| Two people click the same action | Require the current record version. Reject a stale update. | This is a local single-user app. |
| A date or sum is ambiguous | Retain the original message. Escalate recognized split payments and unclear commitments. | No automatic credit notes, tax accounting or allocation. |
| Examples silently disappear | The first parser read 32 rows because list indentation changed at 10. Accept variable spacing and assert 41 cases. | These supplied examples informed the rules. They cannot establish generalization. |

## Five-minute demo

1. Show two Sharma Traders rows. Start INV-101. Show the exact rendered reminder in Activity.
2. Simulate “Paid” on that thread. Show that INV-102 is unchanged. Reject the claim and show the new cycle.
3. Start INV-103 and use sample 3. Read the damage reason, then resolve it.
4. Use sample 14 on INV-114. Advance two calendar days to show expiry. Calendar jumps affect all demo rows.
5. End with the test output and one limitation. For a live demo use an actual email reply instead of the simulator.

## Questions I would expect

**Why no agent framework?** The next permitted action is known for each state. A small transition table is easier to test and explain.

**Why SQLite?** Forty-three invoices and one operator fit one local process. If I needed concurrent workers, I would introduce transactional job claims, bounded retries and separate mailbox ingestion.

**How would I compare Gemini and Groq?** Freeze examples and dates, record the chosen model IDs, measure end-to-end latency and rate-limit errors, and manually score invoice actions and date accuracy. A free-tier label does not establish which model is faster.

**What would I improve next?** Add a separate unmatched-mail queue, event-level allocation for partial payments and independent holdout examples. For Trident, ₹35,950 plus ₹1,31,660 equals the claimed ₹1,67,610. That is a candidate allocation a reviewer could check.
