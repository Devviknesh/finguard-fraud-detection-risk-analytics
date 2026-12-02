# FinGuard — Five-Minute Live Demonstration Script

## Minute 0:00 – 0:45 | Context & Landing Page
- Open the public Landing Page (`/`).
- Introduce FinGuard's tagline and explain that all 520 customers and 10,606 transactions are synthetic INR banking data across 90 days.
- Point out the sample explainable risk card and synthetic-data disclaimer.

## Minute 0:45 – 1:45 | Executive Dashboard & Transaction Monitoring
- Click **Launch Dashboard** → sign in via one-click **Risk Analyst (Demo)**.
- Walk through the 6 dynamic KPI cards (noting that *Flagged Exposure Value* is monitored exposure, not claimed prevented loss).
- Show the daily trend chart, risk distribution donut, and channel breakdown.
- Navigate to **Transaction Monitoring**, filter by `CRITICAL`, and click a transaction to show the **Transaction Detail** page (customer baseline comparison, factor points, and ML Isolation Forest badge).

## Minute 1:45 – 3:00 | Live Transaction Simulator (Highlight Moment)
- Open **Transaction Simulator**.
- Click **Normal Transaction** → submit → show `0/100 LOW` score with no alert generated.
- Click **Critical-Risk Takeover** → submit → show `CRITICAL` score (e.g., `85–95/100`), exact rule contributions (`+25`, `+15`, `+10`, `+10`, `+10`), ML anomaly signal, and automatic Fraud Alert creation.

## Minute 3:00 – 4:00 | Fraud Investigation & ML Governance
- Click **Investigate** on the newly created alert to jump into **Fraud Alerts**.
- Change status to `CONFIRMED_FRAUD`, add a resolution reason + investigation note, and save.
- Open **Risk & ML Analytics** to show chronological test-split metrics (Rule Engine vs Isolation Forest precision, recall, FPR, and confusion matrices) and documented model limitations.

## Minute 4:00 – 5:00 | Segregation of Duties & Audit Trail
- Sign out and click **Auditor (Demo)**.
- Open **Audit Logs** to prove that `TRANSACTION_SIMULATED`, `FRAUD_ALERT_CREATED`, `ALERT_STATUS_UPDATED`, and `INVESTIGATION_NOTE_ADDED` were recorded with IST timestamps and state diffs.
- Open **Fraud Alerts** or **Transaction Simulator** as Auditor to show the server-enforced read-only boundary, and export a CSV report from **Reports**.
