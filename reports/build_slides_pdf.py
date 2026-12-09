from pathlib import Path
import sqlite3
import sys
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch, Rectangle
import numpy as np
import pandas as pd
from scipy import stats

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _load_metrics(repo_root: Path) -> dict:
    db_path = repo_root / "pesapap_capstone.db"
    proc_dir = repo_root / "data" / "processed"
    users = txns = None

    if db_path.exists():
        with sqlite3.connect(db_path) as conn:
            conn.execute("PRAGMA foreign_keys = ON;")
            tables = set(
                pd.read_sql("SELECT name FROM sqlite_master WHERE type='table'", conn)["name"]
            )
            if {"users", "transactions"}.issubset(tables):
                users = pd.read_sql("SELECT * FROM users", conn)
                txns = pd.read_sql("SELECT * FROM transactions", conn)

    if users is None or txns is None:
        u_path = proc_dir / "users_clean.csv"
        t_path = proc_dir / "transactions_clean.csv"
        if u_path.exists() and t_path.exists():
            users = pd.read_csv(u_path)
            txns = pd.read_csv(t_path)

    if users is None or txns is None or len(users) == 0 or len(txns) == 0:
        return {
            "reg_users": "4,000",
            "active_users": "Run 01-03",
            "activation_rate": "Run 01-03",
            "completed_txns": "Run 01-03",
            "total_volume": "KES --",
            "atv": "KES --",
            "arpu": "KES --",
            "repeat_rate": "Run 01-03",
            "chi2_text": "Run 03_analysis.ipynb for live chi2, p-value, and Cramer's V",
        }

    comp = txns[txns["status"] == "Completed"].copy()
    reg_n = len(users)
    act_n = int(comp["user_hash"].nunique())
    comp_n = len(comp)
    vol = float(comp["amount_kes"].sum())
    atv = vol / comp_n if comp_n else 0.0
    arpu = vol / act_n if act_n else 0.0

    txn_counts = comp.groupby("user_hash")["txn_id"].count()
    rep_n = int((txn_counts >= 2).sum())
    rep_rate = (rep_n / act_n * 100) if act_n else 0.0

    rep_map = (txn_counts >= 2).astype(int)
    ch_df = users[["user_hash", "acquisition_channel"]].copy()
    ch_df["is_repeat"] = ch_df["user_hash"].map(rep_map).fillna(0).astype(int)
    ct = pd.crosstab(ch_df["acquisition_channel"], ch_df["is_repeat"])
    if ct.shape[0] >= 2 and ct.shape[1] >= 2:
        chi2, p_val, dof, _ = stats.chi2_contingency(ct)
        n_obs = ct.to_numpy().sum()
        min_dim = min(ct.shape) - 1
        cramers_v = np.sqrt(chi2 / (n_obs * min_dim)) if (n_obs * min_dim) else 0.0
        rates = (ct[1] / ct.sum(axis=1) * 100)
        spread = rates.max() - rates.min()
        chi2_text = (
            f"chi2 = {chi2:.2f} (df={dof}), p = {p_val:.4f}, Cramer's V = {cramers_v:.3f} | "
            f"Channel repeat spread: {spread:.1f} pp ({rates.idxmin()} {rates.min():.1f}% to {rates.idxmax()} {rates.max():.1f}%)"
        )
    else:
        chi2_text = "Insufficient channel groups for chi-square test."

    return {
        "reg_users": f"{reg_n:,}",
        "active_users": f"{act_n:,}",
        "activation_rate": f"{act_n / reg_n * 100:.1f}%" if reg_n else "0.0%",
        "completed_txns": f"{comp_n:,}",
        "total_volume": f"KES {vol:,.0f}",
        "atv": f"KES {atv:,.0f}",
        "arpu": f"KES {arpu:,.0f}",
        "repeat_rate": f"{rep_rate:.1f}%",
        "chi2_text": chi2_text,
    }


def _draw_slide(
    pdf: PdfPages,
    slide_num: int,
    total_slides: int,
    title: str,
    subtitle: str,
    bullets: list[str],
    footer_note: str,
) -> None:
    fig = plt.figure(figsize=(13.333, 7.5), dpi=150)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Background and top accent bar
    fig.patch.set_facecolor("#F8FAFC")
    ax.add_patch(Rectangle((0, 0.91), 1, 0.09, facecolor="#0F172A", edgecolor="none"))
    ax.add_patch(Rectangle((0, 0.902), 1, 0.008, facecolor="#10B981", edgecolor="none"))

    # Header text
    ax.text(0.05, 0.955, "PESAPAP CAPSTONE (TRACK B)", color="#34D399", fontsize=10, fontweight="bold", va="center")
    ax.text(0.95, 0.955, f"Slide {slide_num} / {total_slides}", color="#CBD5E1", fontsize=10, ha="right", va="center")

    ax.text(0.05, 0.835, title, color="#0F172A", fontsize=24, fontweight="bold", va="center")
    ax.text(0.05, 0.782, subtitle, color="#475569", fontsize=13, va="center")

    # Content card
    ax.add_patch(
        FancyBboxPatch(
            (0.05, 0.14),
            0.90,
            0.59,
            boxstyle="round,pad=0.015,rounding_size=0.02",
            facecolor="#FFFFFF",
            edgecolor="#E2E8F0",
            linewidth=1.2,
        )
    )

    y_pos = 0.67
    for b in bullets:
        ax.text(0.08, y_pos, "•", color="#10B981", fontsize=16, fontweight="bold", va="top")
        words = b.split()
        lines = []
        current = ""
        for w in words:
            candidate = f"{current} {w}".strip()
            if len(candidate) > 96:
                lines.append(current)
                current = w
            else:
                current = candidate
        if current:
            lines.append(current)

        for idx, line in enumerate(lines):
            ax.text(0.105, y_pos - idx * 0.036, line, color="#1E293B", fontsize=13.5, va="top")
        y_pos -= (len(lines) * 0.036 + 0.028)
        if y_pos < 0.17:
            break

    # Footer
    ax.plot([0.05, 0.95], [0.095, 0.095], color="#CBD5E1", linewidth=0.8)
    ax.text(0.05, 0.055, footer_note, color="#64748B", fontsize=9.5, va="center")
    ax.text(0.95, 0.055, "Joseph Muga | PLP Data Analytics", color="#64748B", fontsize=9.5, ha="right", va="center")

    pdf.savefig(fig)
    plt.close(fig)


def build_slides_pdf(repo_root: Path = REPO_ROOT) -> Path:
    out_path = repo_root / "reports" / "slides.pdf"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    m = _load_metrics(repo_root)

    slides = [
        (
            "PesaPap Mobile Money Growth & Retention",
            "Track B Capstone Presentation — Prepared for Head of Growth & Product Retention",
            [
                "Presenter: Joseph Muga — PLP Data Analytics Capstone (Track B: Fintech & Mobile Money).",
                "Presentation cadence: 7-minute analytical story, 3-minute live code walk-through, 5-minute Q&A.",
                "Objective: Turn mobile-money user and transaction data into clear channel, product, and retention decisions.",
            ],
            "Slide 1 | Title & Track B Context",
        ),
        (
            "Project Brief & Five Analytical Questions",
            "Aligning analytics directly with PesaPap growth and retention decisions",
            [
                "Business problem: Sign-ups do not automatically become recurring transactors; early drop-off points need clarity.",
                "Decisions informed: Reallocating acquisition spend, improving Day 1-14 onboarding, and targeting RFM segments.",
                "Q1-Q2: Which channels & cohorts retain best over time, and where does churn concentrate?",
                "Q3-Q4: Which payment products & RFM value segments drive repeat activity and KES volume?",
                "Q5: Do repeat-transaction rates differ significantly across acquisition channels (alpha = 0.05)?",
            ],
            "Slide 2 | Project Brief & Analytical Questions",
        ),
        (
            "Data Architecture, Quality Audit & Privacy",
            "Reproducible synthetic generation (seed=77) with Kenya Data Protection Act, 2019 safeguards",
            [
                "Dataset scale: 4,000 users and 18,000 raw transactions across Kenyan counties and 5 mobile products.",
                "Six-dimension audit: Checked completeness, uniqueness, validity, accuracy/keys, consistency, and timeliness.",
                "Cleaning rules: Removed duplicates & non-positive amounts; filtered pre-signup transactions (txn_date >= signup_date).",
                "Privacy & pseudonymisation: Dropped full_name and phone_number; replaced user_id with salted SHA-256 user_hash.",
            ],
            "Slide 3 | Data Architecture, Quality Audit & Privacy",
        ),
        (
            "Executive KPI Scorecard",
            "Core mobile-money activation, volume, value, and repeat-usage metrics",
            [
                f"Registered users: {m['reg_users']}  |  Active transacting users: {m['active_users']}  |  Activation rate: {m['activation_rate']}",
                f"Completed transactions: {m['completed_txns']}  |  Total completed volume: {m['total_volume']}",
                f"Average transaction value (ATV): {m['atv']}  |  ARPU (active user): {m['arpu']}",
                f"Repeat user rate (2+ completed transactions): {m['repeat_rate']} — key bridge to sustained retention.",
            ],
            "Slide 4 | Executive KPI Scorecard",
        ),
        (
            "Channel & Product Performance",
            "Comparing completed KES volume, transaction counts, and completion rates",
            [
                "Acquisition channels: Compare Referral, Social, Agent, and Search on active reach, repeat rate, and volume.",
                "Product mix: Send Money, Airtime, Bill Pay, Merchant Pay, and Savings play distinct frequency vs. ticket roles.",
                "Completion rate lens: Separate transaction attempts from completed KES value to spot friction points.",
                "See notebooks/02_eda.ipynb, sql/queries.sql, and reports/stakeholder_summary.xlsx for full breakdowns.",
            ],
            "Slide 5 | Channel & Product Performance",
        ),
        (
            "Monthly Cohort Retention & Churn",
            "Tracking signup cohorts across calendar months since signup",
            [
                "Cohort design: Users grouped by signup month and tracked across month_offset = 0, 1, 2, ... for completed activity.",
                "Churn concentration: Steepest drop-off occurs after initial onboarding (Month 0 to Month 1), making early habits critical.",
                "Recent cohort note: Newer signup cohorts have shorter observation windows; interpret later offsets carefully.",
            ],
            "Slide 6 | Monthly Cohort Retention & Churn",
        ),
        (
            "RFM Customer Value Segmentation",
            "Scoring Recency, Frequency, and Monetary value into four actionable segments",
            [
                "RFM quartiles (1-4): Recency (days since last completed txn), Frequency (ranked txns), Monetary (total KES).",
                "Segments: Champions, Loyal, Needs attention, and At risk — each mapped to a distinct retention play.",
                "Value concentration: High-RFM users anchor core KES volume while mid/at-risk tiers hold reactivation upside.",
            ],
            "Slide 7 | RFM Customer Value Segmentation",
        ),
        (
            "Statistical Hypothesis Test (Channel Repeat Rate)",
            "Chi-square test of independence with effect size and practical context",
            [
                "H0 vs. H1: Repeat-transaction rate (2+ completed txns) is independent of acquisition channel vs. varies by channel.",
                f"Test result: {m['chi2_text']}",
                "Practical takeaway: Combine p-value and Cramer's V with channel volume and acquisition cost before shifting spend.",
            ],
            "Slide 8 | Statistical Hypothesis Test",
        ),
        (
            "Recommendations, Business Impact & Limitations",
            "Prioritised next actions paired with quantified upside and honest caveats",
            [
                "1. Shift budget toward high-retention channels and validate unit economics with channel CPA data.",
                "2. Launch Day 1-14 repeat-action nudges after first completed transaction to lift 2+ txn conversion.",
                "3. Run tailored loyalty vs. win-back campaigns across Champions/Loyal and Needs attention/At risk tiers.",
                "Limitations: Synthetic seed=77 data, no live CPA/cost table yet, and right-censoring on recent cohorts.",
            ],
            "Slide 9 | Recommendations, Impact & Limitations",
        ),
        (
            "Live Code & SQL Walk-Through Cue Card",
            "3-minute technical walk-through map for panel review & Q&A",
            [
                "src/cleaning.py: Reusable cleaning function, salted SHA-256 pseudonymisation, PII removal, and cleaning log.",
                "notebooks/01_cleaning.ipynb -> 02_eda.ipynb -> 03_analysis.ipynb: Full reproducible pipeline into SQLite.",
                "sql/queries.sql: Commented queries featuring JOIN, GROUP BY ... HAVING, CTEs, and window functions.",
                "reports/: executive_summary.md, stakeholder_summary.xlsx, slides.pdf, and dashboard/visual report.",
            ],
            "Slide 10 | Live Code & SQL Walk-Through Cue Card",
        ),
    ]

    with PdfPages(out_path) as pdf:
        for idx, (t, sub, bul, foot) in enumerate(slides, start=1):
            _draw_slide(pdf, idx, len(slides), t, sub, bul, foot)

    return out_path


if __name__ == "__main__":
    created = build_slides_pdf()
    print(f"Saved 10-slide presentation PDF to: {created}")