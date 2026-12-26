# Delivery plan · IST · 25–26 December 2026

## Tonight · allow three to four focused hours

1. First 30 minutes — run the tests, start the offline UI and request mailbox credentials immediately. Use two accounts you control.
2. Next 60 minutes — set up Gemini and exercise the live email round trip with one invoice. Confirm message headers, reply recognition and the Activity entry. This is the biggest deadline risk.
3. Next 60 minutes — test paid, dispute, promise expiry and silence in demo mode. Restart mid-cycle. Run the 41-case check. Record any mismatches.
4. Last 30–60 minutes — fix blockers and commit a known working version. Leave a short list of unverified cases.

Tonight’s exit criterion is a real reply changing the correct row and a person completing the action. If access is delayed, finish every offline check and reserve tomorrow’s first hour for the live path.

## Tomorrow · assume a 7 PM start

| Time | Outcome |
|---|---|
| 6–7 PM if available | Extra buffer for email setup and testing on a second machine |
| 7–8 PM | Repeat live delivery and reply. Check a second invoice from the same sender. |
| 8–8:40 PM | Fix only demonstrated failures. Repeat tests. |
| 8:40–9:10 PM | Fresh install from clean checkout. Verify ignored secrets and README. |
| 9:10–9:30 PM | Rehearse the four diagrams and five-minute demo. |
| 9:30–10 PM | Submit the repo link and verify reviewer access. Keep the remaining time as buffer. |

Freeze scope after tonight. Defer React, distributed workers, automatic split-payment allocation and cloud hosting.
