# Executive Summary — PesaPap Mobile Money Growth & Retention (Track B)

## Big Idea
PesaPap's growth depends less on raw sign-up volume alone and more on converting first-time mobile-money users into recurring transactors across core payment products (`Send Money`, `Airtime`, `Bill Pay`, `Merchant Pay`, `Savings`) while eliminating early post-signup drop-off.

## Key Findings
* **Data Quality & Privacy Safeguards:** Across `4,000` generated users (`seed=77`) and `18,000` raw transaction records, our six-dimension audit and reusable cleaning pipeline (`src/cleaning.py`) removed duplicate/invalid entries, filtered temporal anomalies (`txn_date < signup_date`), dropped raw PII (`full_name`, `phone_number`), and replaced `user_id` with a salted SHA-256 `user_hash` aligned with Kenya's Data Protection Act, 2019.
* **Activation, Volume & Repeat Usage:** Out of `4,000` registered users, `[X,XXX]` (`[XX.X%]`) recorded completed transactions, generating `KES [XX,XXX,XXX.XX]` across `[XX,XXX]` completed transactions (`ATV: KES [X,XXX.XX]`, `ARPU per active user: KES [XX,XXX.XX]`, repeat user rate with `2+` completed transactions: `[XX.X%]`).
* **Channel & Product Drivers:** `[Top Channel]` leads completed KES volume (`KES [XX,XXX,XXX.XX]`), while `[Core Product]` drives transaction count and `[Higher-Ticket Product]` contributes larger average transaction sizes.
* **Cohort Retention & RFM Value:** Monthly cohort retention drops steepest between Month `0` and Month `1`, with `[Top RFM Segment]` (`Champions` / `Loyal`) accounting for `[XX.X%]` of completed transaction value while `[At Risk / Needs Attention]` users represent near-term reactivation upside.
* **Statistical Test (Chi-Square Across Acquisition Channels):** Testing repeat-transaction rate (`2+` completed transactions) across acquisition channels yielded `chi2 = [X.XXXX]` (`df = [X]`, `p = [X.XXXXXX]`, `Cramer's V = [X.XXXX]`), with a `[XX.X]` percentage-point spread between `[Highest Repeat Channel]` (`[XX.X%]`) and `[Lowest Repeat Channel]` (`[XX.X%]`).

## Recommendations
1. **Reallocate Acquisition Spend Toward High-Retention Channels:** Shift incremental budget toward channels with stronger repeat-transaction rates and active user volume (`[Target Channel]`), pairing spend with CPA/CAC tracking before full scale-up.
2. **Build a Day 1–14 Repeat-Action Onboarding Flow:** Trigger targeted in-app nudges or fee/airtime incentives after a user's first completed transaction to push single-transaction users across the `2+` repeat threshold where retention stabilises.
3. **Run Segment-Specific Retention & Win-Back Plays:** Protect `Champions` and `Loyal` users with frictionless repeat-payment shortcuts while launching lightweight reactivation prompts for `Needs attention` and `At risk` cohorts.

## Business Impact
* **Projected Lift:** Raising repeat-user conversion by `+5.0` percentage points among active users at current average active-user spend (`KES [XX,XXX.XX]`) represents `[XXX]` additional repeat transactors and `KES [X,XXX,XXX.XX]` in incremental completed volume across the cohort window.
* **Operational Value:** A documented SQLite + Python pipeline (`src/cleaning.py`, `sql/queries.sql`, `01_cleaning.ipynb`–`03_analysis.ipynb`) gives the growth team a repeatable weekly KPI, RFM, and cohort scorecard without exposing personal data.

## Limitations
* **Synthetic Data:** The dataset (`seed=77`) simulates realistic Kenyan mobile-money patterns and data anomalies rather than live production ledger data, so exact magnitudes should be validated against live PesaPap logs.
* **Missing Cost & Attribution Data:** Acquisition cost per channel (`CPA`), promotional spend, and multi-touch attribution are not included in the current tables, limiting full ROI/payback modeling.
* **Right-Censoring in Recent Cohorts:** Later signup cohorts have fewer observed calendar months (`month_offset`) than earlier cohorts, which can depress apparent multi-month retention for newer sign-ups.
* 