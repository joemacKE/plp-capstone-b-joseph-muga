from pathlib import Path
import sqlite3
import sys
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _load_clean_tables(repo_root: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    db_path = repo_root / "pesapap_capstone.db"
    proc_dir = repo_root / "data" / "processed"

    if db_path.exists():
        with sqlite3.connect(db_path) as conn:
            conn.execute("PRAGMA foreign_keys = ON;")
            has_tables = (
                pd.read_sql(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('users', 'transactions')",
                    conn,
                )["name"].nunique()
                == 2
            )
            if has_tables:
                users = pd.read_sql("SELECT * FROM users", conn)
                txns = pd.read_sql("SELECT * FROM transactions", conn)
                return users, txns

    users_clean_path = proc_dir / "users_clean.csv"
    txns_clean_path = proc_dir / "transactions_clean.csv"

    if not (users_clean_path.exists() and txns_clean_path.exists()):
        from data.generate_data import generate_pesapap_data
        from src.cleaning import clean_pesapap_data

        raw_dir = repo_root / "data" / "raw"
        if not ((raw_dir / "users.csv").exists() and (raw_dir / "transactions.csv").exists()):
            generate_pesapap_data(output_dir=str(raw_dir))

        raw_users = pd.read_csv(raw_dir / "users.csv")
        raw_txns = pd.read_csv(raw_dir / "transactions.csv")
        users, txns, _ = clean_pesapap_data(raw_users, raw_txns)
        proc_dir.mkdir(parents=True, exist_ok=True)
        users.to_csv(users_clean_path, index=False)
        txns.to_csv(txns_clean_path, index=False)
        return users, txns

    return pd.read_csv(users_clean_path), pd.read_csv(txns_clean_path)


def build_stakeholder_workbook(repo_root: Path = REPO_ROOT) -> Path:
    out_path = repo_root / "reports" / "stakeholder_summary.xlsx"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    users, txns = _load_clean_tables(repo_root)
    txns["txn_dt"] = pd.to_datetime(txns["txn_date"])
    completed = txns[txns["status"] == "Completed"].copy()

    # 1. KPI Scorecard
    reg_users = len(users)
    active_users = int(completed["user_hash"].nunique())
    completed_txns = len(completed)
    total_volume_kes = round(float(completed["amount_kes"].sum()), 2)
    atv_kes = round(float(completed["amount_kes"].mean()), 2) if completed_txns else 0.0
    arpu_kes = round(total_volume_kes / active_users, 2) if active_users else 0.0
    txn_counts = completed.groupby("user_hash")["txn_id"].count()
    repeat_users = int((txn_counts >= 2).sum())
    repeat_rate_pct = round(repeat_users / active_users * 100, 2) if active_users else 0.0

    kpi_df = pd.DataFrame([
        {"Metric": "Registered Users", "Value": reg_users, "Notes": "Unique pseudonymised users in clean users table"},
        {"Metric": "Active Transacting Users", "Value": active_users, "Notes": "Users with >= 1 Completed transaction"},
        {"Metric": "Activation Rate (%)", "Value": round(active_users / reg_users * 100, 2) if reg_users else 0.0, "Notes": "Active Users / Registered Users * 100"},
        {"Metric": "Completed Transactions", "Value": completed_txns, "Notes": "Valid transactions with status = Completed"},
        {"Metric": "Total Completed Volume (KES)", "Value": total_volume_kes, "Notes": "Sum of amount_kes across Completed transactions"},
        {"Metric": "Average Transaction Value (KES)", "Value": atv_kes, "Notes": "Mean amount_kes per Completed transaction"},
        {"Metric": "ARPU per Active User (KES)", "Value": arpu_kes, "Notes": "Completed Volume / Active Transacting Users"},
        {"Metric": "Repeat User Rate (%)", "Value": repeat_rate_pct, "Notes": "Active users with >= 2 Completed transactions"},
    ])

    # 2. Channel Summary
    user_repeat_map = (txn_counts >= 2).astype(int)
    users_enriched = users.copy()
    users_enriched["is_active"] = users_enriched["user_hash"].isin(completed["user_hash"]).astype(int)
    users_enriched["is_repeat"] = users_enriched["user_hash"].map(user_repeat_map).fillna(0).astype(int)

    comp_with_user = completed.merge(
        users_enriched[["user_hash", "acquisition_channel", "county", "kyc_tier"]],
        on="user_hash",
        how="left",
    )

    channel_df = users_enriched.groupby("acquisition_channel", as_index=False).agg(
        registered_users=("user_hash", "count"),
        active_users=("is_active", "sum"),
        repeat_users=("is_repeat", "sum"),
    )
    ch_vol = comp_with_user.groupby("acquisition_channel", as_index=False).agg(
        completed_txns=("txn_id", "count"),
        completed_volume_kes=("amount_kes", "sum"),
        avg_txn_kes=("amount_kes", "mean"),
    )
    channel_df = channel_df.merge(ch_vol, on="acquisition_channel", how="left").fillna(0)
    channel_df["activation_rate_pct"] = (channel_df["active_users"] / channel_df["registered_users"] * 100).round(2)
    channel_df["repeat_rate_pct"] = np.where(
        channel_df["active_users"] > 0,
        (channel_df["repeat_users"] / channel_df["active_users"] * 100).round(2),
        0.0,
    )
    channel_df["completed_volume_kes"] = channel_df["completed_volume_kes"].round(2)
    channel_df["avg_txn_kes"] = channel_df["avg_txn_kes"].round(2)
    channel_df = channel_df.sort_values("completed_volume_kes", ascending=False)

    # 3. Product Summary
    product_df = txns.groupby("product", as_index=False).agg(
        total_attempts=("txn_id", "count"),
        completed_txns=("status", lambda s: int((s == "Completed").sum())),
        completed_volume_kes=(
            "amount_kes",
            lambda s: round(float(s[txns.loc[s.index, "status"] == "Completed"].sum()), 2),
        ),
        avg_completed_kes=(
            "amount_kes",
            lambda s: round(float(s[txns.loc[s.index, "status"] == "Completed"].mean()), 2)
            if (txns.loc[s.index, "status"] == "Completed").any()
            else 0.0,
        ),
    )
    product_df["completion_rate_pct"] = (product_df["completed_txns"] / product_df["total_attempts"] * 100).round(2)
    product_df = product_df.sort_values("completed_volume_kes", ascending=False)

    # 4. RFM Segment Summary
    snapshot = completed["txn_dt"].max() + pd.Timedelta(days=1)
    rfm = (
        completed.groupby("user_hash")
        .agg(
            recency_days=("txn_dt", lambda s: (snapshot - s.max()).days),
            frequency=("txn_id", "count"),
            monetary_kes=("amount_kes", "sum"),
        )
        .reset_index()
    )
    rfm["R"] = pd.qcut(rfm["recency_days"], q=4, labels=[4, 3, 2, 1]).astype(int)
    rfm["F"] = pd.qcut(rfm["frequency"].rank(method="first"), q=4, labels=[1, 2, 3, 4]).astype(int)
    rfm["M"] = pd.qcut(rfm["monetary_kes"].rank(method="first"), q=4, labels=[1, 2, 3, 4]).astype(int)
    rfm["rfm_total"] = rfm["R"] + rfm["F"] + rfm["M"]
    rfm["segment"] = pd.cut(
        rfm["rfm_total"],
        bins=[2, 5, 8, 10, 12],
        labels=["At risk", "Needs attention", "Loyal", "Champions"],
    )

    rfm_summary = (
        rfm.groupby("segment", observed=False, as_index=False)
        .agg(
            users=("user_hash", "count"),
            avg_recency_days=("recency_days", "mean"),
            avg_frequency=("frequency", "mean"),
            total_volume_kes=("monetary_kes", "sum"),
        )
    )
    rfm_summary["avg_recency_days"] = rfm_summary["avg_recency_days"].round(1)
    rfm_summary["avg_frequency"] = rfm_summary["avg_frequency"].round(2)
    rfm_summary["total_volume_kes"] = rfm_summary["total_volume_kes"].round(2)
    rfm_summary["volume_share_pct"] = (
        rfm_summary["total_volume_kes"] / rfm_summary["total_volume_kes"].sum() * 100
    ).round(2)

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        sheets = {
            "KPI_Scorecard": kpi_df,
            "Channel_Summary": channel_df,
            "Product_Summary": product_df,
            "RFM_Segments": rfm_summary,
        }
        for sheet_name, df in sheets.items():
            df.to_excel(writer, sheet_name=sheet_name, index=False)
            ws = writer.sheets[sheet_name]
            ws.auto_filter.ref = ws.dimensions
            ws.freeze_panes = "A2"
            for col in ws.columns:
                max_len = max(len(str(cell.value or "")) for cell in col) + 3
                ws.column_dimensions[col[0].column_letter].width = min(max_len, 42)

    return out_path


if __name__ == "__main__":
    path = build_stakeholder_workbook()
    print(f"Saved stakeholder Excel summary to: {path}")