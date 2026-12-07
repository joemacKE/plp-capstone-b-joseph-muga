from pathlib import Path
import numpy as np
import pandas as pd


def generate_pesapap_data(seed: int = 77, n_users: int = 4000, n_txns: int = 18000, output_dir: str = "data/raw") -> None:
    rng = np.random.default_rng(seed)
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    counties = ["Nairobi", "Mombasa", "Kisumu", "Nakuru", "Eldoret"]
    channels = ["Referral", "Social", "Agent", "Search"]
    kyc_tiers = ["Tier 1 (Basic)", "Tier 2 (Verified)", "Tier 3 (Merchant)"]
    products = ["Send Money", "Airtime", "Bill Pay", "Merchant Pay", "Savings"]
    statuses = ["Completed", "Failed", "Pending"]

    first_names = ["Amina", "Brian", "Wanjiku", "Kevin", "Faith", "David", "Njeri", "Samuel", "Mercy", "Daniel"]
    last_names = ["Kamau", "Otieno", "Ochieng", "Mutua", "Chebet", "Wambui", "Kariuki", "Hassan", "Njoroge", "Akinyi"]

    signup_dates = pd.to_datetime("2026-01-01") + pd.to_timedelta(rng.integers(0, 120, n_users), unit="D")

    users = pd.DataFrame({
        "user_id": np.arange(1, n_users + 1),
        "full_name": [f"{rng.choice(first_names)} {rng.choice(last_names)}" for _ in range(n_users)],
        "phone_number": [f"+2547{rng.integers(10000000, 99999999)}" for _ in range(n_users)],
        "signup_date": signup_dates.strftime("%Y-%m-%d"),
        "county": rng.choice(counties, n_users, p=[0.36, 0.18, 0.16, 0.16, 0.14]),
        "acquisition_channel": rng.choice(channels, n_users, p=[0.28, 0.26, 0.25, 0.21]),
        "kyc_tier": rng.choice(kyc_tiers, n_users, p=[0.45, 0.42, 0.13]),
    })

    # Skew user activity slightly so RFM and cohort retention have realistic variation
    user_weights = rng.dirichlet(np.full(n_users, 1.2))
    sampled_users = rng.choice(np.arange(1, n_users + 1), size=n_txns, p=user_weights)

    txn_dates = pd.to_datetime("2026-01-10") + pd.to_timedelta(rng.integers(0, 155, n_txns), unit="D")
    amounts = np.round(rng.lognormal(mean=6.85, sigma=0.88, size=n_txns), 2)

    txns = pd.DataFrame({
        "txn_id": np.arange(100001, 100001 + n_txns),
        "user_id": sampled_users,
        "txn_date": txn_dates.strftime("%Y-%m-%d"),
        "product": rng.choice(products, n_txns, p=[0.34, 0.26, 0.18, 0.14, 0.08]),
        "amount_kes": amounts,
        "status": rng.choice(statuses, n_txns, p=[0.91, 0.06, 0.03]),
    })

    # Inject realistic data-quality issues to detect and log during cleaning:
    # 1. Whitespace/case variations in product and county
    dirty_prod_idx = rng.choice(n_txns, size=120, replace=False)
    txns.loc[dirty_prod_idx, "product"] = txns.loc[dirty_prod_idx, "product"].str.lower().map(lambda s: f"  {s} ")

    dirty_county_idx = rng.choice(n_users, size=80, replace=False)
    users.loc[dirty_county_idx, "county"] = users.loc[dirty_county_idx, "county"].str.upper()

    # 2. Missing amounts (NaN) and a few extreme/non-positive values
    nan_amt_idx = rng.choice(n_txns, size=45, replace=False)
    txns.loc[nan_amt_idx, "amount_kes"] = np.nan
    txns.loc[rng.choice(n_txns, size=10, replace=False), "amount_kes"] = -50.0

    # 3. Duplicate txn_ids
    dup_source = txns.iloc[:25].copy()
    txns = pd.concat([txns, dup_source], ignore_index=True)

    users.to_csv(out_path / "users.csv", index=False)
    txns.to_csv(out_path / "transactions.csv", index=False)
    print(f"Generated {len(users)} users and {len(txns)} transactions in '{out_path}/'.")


if __name__ == "__main__":
    generate_pesapap_data()