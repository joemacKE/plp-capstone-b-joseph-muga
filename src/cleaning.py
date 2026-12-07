import hashlib
from pathlib import Path
from typing import Tuple
import pandas as pd


def pseudonymise_id(raw_id: int, salt: str = "pesapap_capstone_2026") -> str:
    """Return a deterministic 16-character salted SHA-256 pseudonymous token."""
    payload = f"{salt}:{int(raw_id)}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]


def clean_pesapap_data(
    users_df: pd.DataFrame,
    txns_df: pd.DataFrame,
    salt: str = "pesapap_capstone_2026",
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Clean raw PesaPap users and transactions tables, pseudonymise user identifiers,
    drop raw PII, and return (clean_users, clean_txns, cleaning_log_df).
    """
    log_entries = []

    def log_step(table: str, step: str, rows_before: int, rows_after: int, details: str) -> None:
        log_entries.append({
            "table": table,
            "step": step,
            "rows_before": rows_before,
            "rows_after": rows_after,
            "rows_affected": rows_before - rows_after,
            "details": details,
        })

    users = users_df.copy()
    txns = txns_df.copy()

    # --- 1. USERS TABLE CLEANING & PRIVACY ---
    n0 = len(users)
    users = users.drop_duplicates(subset=["user_id"], keep="first")
    log_step("users", "Deduplicate user_id", n0, len(users), "Removed duplicate user_id rows")

    n1 = len(users)
    users["county"] = users["county"].astype(str).str.strip().str.title()
    users["acquisition_channel"] = users["acquisition_channel"].astype(str).str.strip().str.title()
    users["kyc_tier"] = users["kyc_tier"].astype(str).str.strip()
    log_step("users", "Standardise string fields", n1, len(users), "Trimmed whitespace and normalised county/channel casing")

    n2 = len(users)
    users["signup_date"] = pd.to_datetime(users["signup_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    users = users.dropna(subset=["signup_date"])
    log_step("users", "Validate signup_date", n2, len(users), "Parsed signup_date to YYYY-MM-DD and dropped invalid dates")

    n3 = len(users)
    users["user_hash"] = users["user_id"].apply(lambda x: pseudonymise_id(x, salt=salt))
    pii_cols = [c for c in ["full_name", "phone_number", "user_id"] if c in users.columns]
    users = users.drop(columns=pii_cols)
    users = users[["user_hash", "signup_date", "county", "acquisition_channel", "kyc_tier"]]
    log_step(
        "users",
        "Pseudonymise ID & drop PII",
        n3,
        len(users),
        f"Replaced user_id with salted SHA-256 user_hash; dropped PII columns: {pii_cols}",
    )

    # --- 2. TRANSACTIONS TABLE CLEANING & VALIDATION ---
    t0 = len(txns)
    txns = txns.drop_duplicates(subset=["txn_id"], keep="first")
    log_step("transactions", "Deduplicate txn_id", t0, len(txns), "Removed duplicate transaction IDs")

    t1 = len(txns)
    txns["product"] = txns["product"].astype(str).str.strip().str.title()
    txns["status"] = txns["status"].astype(str).str.strip().str.title()
    log_step("transactions", "Standardise product & status", t1, len(txns), "Trimmed whitespace and normalised product/status casing")

    t2 = len(txns)
    txns["amount_kes"] = pd.to_numeric(txns["amount_kes"], errors="coerce")
    txns = txns.dropna(subset=["amount_kes"])
    txns = txns[txns["amount_kes"] > 0].copy()
    log_step(
        "transactions",
        "Remove null/non-positive amounts",
        t2,
        len(txns),
        "Dropped rows with missing or <= 0 KES amounts",
    )

    t3 = len(txns)
    txns["txn_date"] = pd.to_datetime(txns["txn_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    txns = txns.dropna(subset=["txn_date"])
    log_step("transactions", "Validate txn_date", t3, len(txns), "Parsed txn_date to YYYY-MM-DD")

    t4 = len(txns)
    txns["user_hash"] = txns["user_id"].apply(lambda x: pseudonymise_id(x, salt=salt))
    txns = txns.drop(columns=["user_id"])
    log_step(
        "transactions",
        "Pseudonymise user_id",
        t4,
        len(txns),
        "Mapped user_id to salted SHA-256 user_hash and dropped raw user_id",
    )

    # Referential integrity & temporal consistency check (txn_date >= signup_date)
    t5 = len(txns)
    txns = txns.merge(users[["user_hash", "signup_date"]], on="user_hash", how="inner")
    txns = txns[txns["txn_date"] >= txns["signup_date"]].copy()
    txns = txns[["txn_id", "user_hash", "txn_date", "product", "amount_kes", "status"]]
    log_step(
        "transactions",
        "Enforce referential & temporal validity",
        t5,
        len(txns),
        "Kept transactions matching valid users where txn_date >= signup_date",
    )

    cleaning_log_df = pd.DataFrame(log_entries)
    return users, txns, cleaning_log_df


if __name__ == "__main__":
    raw_dir = Path("data/raw")
    proc_dir = Path("data/processed")
    proc_dir.mkdir(parents=True, exist_ok=True)

    raw_users = pd.read_csv(raw_dir / "users.csv")
    raw_txns = pd.read_csv(raw_dir / "transactions.csv")

    clean_users, clean_txns, cleaning_log = clean_pesapap_data(raw_users, raw_txns)
    clean_users.to_csv(proc_dir / "users_clean.csv", index=False)
    clean_txns.to_csv(proc_dir / "transactions_clean.csv", index=False)
    cleaning_log.to_csv(proc_dir / "cleaning_log.csv", index=False)

    print("Cleaning complete:")
    print(cleaning_log.to_string(index=False))