# plp-capstone-b-joseph-muga

### Data Documentation — PesaPap Mobile Money Capstone (Track B)

## Data Source, Licence & Access
* **Source:** Synthetic mobile-money generator script (`data/generate_data.py`), extending the PesaPap digital-payments scenario for Kenya (`Nairobi`, `Mombasa`, `Kisumu`, `Nakuru`, `Eldoret`) across mobile-money products (`Send Money`, `Airtime`, `Bill Pay`, `Merchant Pay`, `Savings`).
* **Licence:** Educational / Capstone synthetic dataset (MIT / open academic use within PLP Data Analytics Capstone).
* **Date Accessed / Generated:** December 7, 2026 (reproducible deterministically via NumPy seed `77`).
* **Row Count & Date Coverage:** `4,000` user records and `18,000` raw transaction records (exceeding the `5,000`-row minimum) spanning `2026-01-01` through mid-2026.

## Tables, Grain & Key Fields
1. **`users` (`data/raw/users.csv` -> cleaned `users` table in SQLite):**
   * **Grain:** One row per registered user account.
   * **Raw / Intermediate Fields:** `user_id`, `full_name`, `phone_number`, `signup_date`, `county`, `acquisition_channel`, `kyc_tier`.
2. **`transactions` (`data/raw/transactions.csv` -> cleaned `transactions` table in SQLite):**
   * **Grain:** One row per recorded mobile-money transaction attempt/event.
   * **Raw / Intermediate Fields:** `txn_id`, `user_id`, `txn_date`, `product`, `amount_kes`, `status`, `channel_rail`.

## Ethics and Privacy Statement
In line with responsible data handling and Kenya's **Data Protection Act, 2019** principles (data minimisation, purpose limitation, and safeguards against re-identification):

* **Personal & Sensitive Fields Identified:** Direct and indirect personal identifiers in the raw extract include `full_name`, `phone_number` (MSISDN), raw sequential `user_id`, and granular `signup_date` / `txn_date` combined with location (`county`) and transaction history.
* **What Is Removed or Pseudonymised:**
  * Direct identifiers (`full_name` and `phone_number`) are **dropped** during the cleaning step (`src/cleaning.py`) and never written to SQLite or exported reports.
  * Raw `user_id` is replaced by a deterministic, keyed/salted SHA-256 pseudonymous identifier (`user_hash`, e.g., first 16 hex characters of SHA-256 over a project salt + `user_id`) so longitudinal user behaviour and cohort retention remain joinable across tables without exposing sequential IDs.
  * Granular timestamps are aggregated to `DATE` (`YYYY-MM-DD`) and monthly cohorts (`YYYY-MM`), while geography stays at the broad **county** level.
* **How Published Outputs Avoid Identifying Individuals:** All tables, charts, SQL query outputs, Excel summaries (`reports/stakeholder_summary.xlsx`), executive summary, and slides report **aggregated group statistics** (counts, sums, averages, retention rates, and segments). No row-level user records or single-person breakdowns are published.

# PesaPap Mobile Money Growth & Retention Analytics (Capstone — Track B)

## Business Problem & Project Brief
* **Stakeholder:** Head of Growth & Product Retention, PesaPap (Kenyan digital-payments platform).
* **Business Problem:** Rapid customer acquisition across multiple channels has not translated evenly into sustained repeat mobile-money usage, and early user churn drivers remain unclear.
* **Decision Informed:** Where to reallocate acquisition budget across channels (`Referral`, `Social`, `Agent`, `Search`), which product categories to promote for repeat engagement, and which lifecycle cohorts/segments to target with retention nudges.
* **Analytical Questions:**
  1. Which acquisition channels deliver the highest activation rate, repeat usage, and average revenue per active user (ARPU)?
  2. How does monthly cohort retention evolve over time, and where is user churn concentrated?
  3. Which payment products (`Send Money`, `Airtime`, `Bill Pay`, `Merchant Pay`, `Savings`) drive repeat transactions versus one-off activity?
  4. How are active users distributed across RFM value segments (`Champions`, `Loyal`, `Needs attention`, `At risk`), and what share of transaction volume does each segment generate?
  5. Is there a statistically significant difference in repeat-transaction activation across acquisition channels ($\alpha = 0.05$)?
* **Success Criteria:** A reproducible repository that executes cleanly from raw data generation through SQLite loading, SQL querying, statistical testing, and stakeholder reporting with zero raw PII exposed.

## Key Findings
*(Will be populated with final headline numbers after running `notebooks/02_eda.ipynb` and `notebooks/03_analysis.ipynb` on Day 3.)*
* **Data Quality & Privacy:** Raw data audited across all six quality dimensions; direct PII (`full_name`, `phone_number`) removed, `user_id` pseudonymised via salted SHA-256 (`user_hash`), and invalid/pre-signup records logged and filtered.
* **Channel & Product Drivers:** `[Pending Day 3 SQL & EDA outputs]`
* **Cohort Retention & RFM Value:** `[Pending Day 3 Cohort & RFM outputs]`
* **Statistical Test Result:** `[Pending Day 3 Chi-Square / Hypothesis Test output]`

## Tools & Stack
* **Language & Data Processing:** Python 3, `pandas`, `numpy`
* **Statistical Testing:** `scipy.stats`
* **Database & Querying:** SQLite (`sqlite3`), SQL (`JOIN`, `GROUP BY ... HAVING`, CTEs, window functions)
* **Visualisation & Reporting:** `matplotlib`, `seaborn`, Jupyter, Looker Studio, Microsoft Excel (`openpyxl`)

## Repository Structure
```text
plp-capstone-b-joseph-muga/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── README.md
│   └── generate_data.py
├── src/
│   └── cleaning.py
├── notebooks/
│   ├── 01_cleaning.ipynb
│   ├── 02_eda.ipynb
│   └── 03_analysis.ipynb
├── sql/
│   └── queries.sql
└── reports/
    ├── executive_summary.md
    ├── visual_report.pdf
    ├── slides.pdf
    └── stakeholder_summary.xlsx