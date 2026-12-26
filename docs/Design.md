# Four diagrams for the walkthrough

## 1. The collection loop

```mermaid
flowchart TD
 A[Import CSV] --> B[Start invoice]
 B --> C[Send due step]
 C --> D{Reply before next check?}
 D -->|Yes| E[Match thread and classify]
 E --> F{Actionable?}
 F -->|No| G{More steps?}
 D -->|No| G
 G -->|Yes| C
 G -->|No| H[Human review after grace period]
 F -->|Promise| I[Monitor date]
 I -->|Overdue| H
 F -->|Claim or dispute| H
```

Start the timer when chasing begins. The first reminder goes out immediately. The next two use offsets of three and seven days from that same start. Acknowledgements leave the schedule intact. After a final grace period, distinguish silence from a reply that never resolved the bill.

## 2. Who decides what happens?

```mermaid
flowchart TD
 A[Latest reply] --> B{Known sender and thread?}
 B -->|Conflict| C[Review]
 B -->|Yes| D[Gemini or local rules]
 D --> E{Valid fields?}
 E -->|No| C
 E -->|Yes| F[Python transition rules]
 F --> G[State and audit record]
```

The model sees the message, date and amount. It cannot pick a database row, send mail or confirm payment. A claimed payment pauses the sequence. An operator checks the ledger. The local rules make the demo repeatable without credentials.

## 3. Components and persistence

```mermaid
flowchart TD
 UI[Browser] --> API[FastAPI]
 API --> W[Workflow functions]
 T[Polling loop] --> R[IMAP reader]
 R --> W
 T --> S[Due step check]
 S --> W
 W --> DB[(SQLite)]
 W --> M[SMTP or demo outbox]
 W --> L[Extractor]
```

The original design separated an API and a worker sharing PostgreSQL. Here they run inside one process with SQLite and serialized writes. This saves setup time for 43 rows. The reader runs before scheduled sends. A committed delivery attempt survives a crash. At higher volume I would separate workers and use database leases and a delivery reconciliation job.

## 4. Invoice states

```mermaid
stateDiagram-v2
 [*] --> Ready
 Ready --> Chasing: Start
 Chasing --> Promised: Dated commitment
 Promised --> Overdue: Date passed
 Chasing --> Disputed: Complaint
 Chasing --> Verification: Claimed payment
 Promised --> Verification: Claimed payment
 Verification --> Paid: Human confirms full amount
 Verification --> Chasing: Not received
 Disputed --> Chasing: Resolved
 Disputed --> Closed: Close
 Chasing --> Silence: Final window elapsed
 Silence --> Chasing: Resume
 Overdue --> Chasing: Resume
 Silence --> Closed: Note
 Overdue --> Closed: Note
 Chasing --> Review: Uncertain
 Review --> Chasing: Resume
 Review --> Closed: Note
```

Each arrow means an event plus an allowed action. Resume begins a fresh cycle. A duplicate response cannot repeat the transition. A later conflicting message stays visible to the operator. Paid and closed records never reopen automatically.
