"""FinSight AI – Intelligent Financial Analyst (Streamlit, runs locally, no database)."""
from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from src import agent, analytics as an, charts
from src.categorizer import Categorizer, load_rules, save_rules
from src.config import APP_NAME, APP_TAGLINE, DEFAULT_BUDGETS, DEFAULT_CATEGORIES, SAMPLE_PATH
from src.etl import CONVENTIONS, ETLError, clean_transactions, read_csv
from src.tools import FinancialToolkit

st.set_page_config(page_title=f"{APP_NAME} – {APP_TAGLINE}", page_icon="💹", layout="wide")

CSS = """
<style>
.block-container {padding-top: 1.6rem; max-width: 1300px;}
.hero {background: linear-gradient(120deg,#4F46E5 0%,#7C3AED 100%); color:#fff; padding: 1.2rem 1.6rem;
       border-radius: 16px; margin-bottom: 1rem;}
.hero h1 {margin:0; font-size: 1.8rem; color:#fff;} .hero p {margin:.2rem 0 0; opacity:.9;}
.kpi {background:#fff; border:1px solid #E2E8F0; border-radius:14px; padding: .9rem 1.1rem;
      box-shadow: 0 1px 2px rgba(15,23,42,.04);}
.kpi .l {font-size:.78rem; color:#64748B; text-transform:uppercase; letter-spacing:.04em;}
.kpi .v {font-size:1.65rem; font-weight:700; color:#0F172A; margin-top:.1rem;}
.kpi .s {font-size:.8rem; color:#64748B;}
.pos {color:#059669 !important;} .neg {color:#DC2626 !important;}
div[data-testid="stTabs"] button {font-weight:600;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ----------------------------------------------------------------- helpers
def kpi_card(col, label: str, value: str, sub: str = "", cls: str = "") -> None:
    col.markdown(f'<div class="kpi"><div class="l">{label}</div><div class="v {cls}">{value}</div>'
                 f'<div class="s">{sub}&nbsp;</div></div>', unsafe_allow_html=True)


def money(x: float) -> str:
    return f"${x:,.2f}"


def init_state() -> None:
    st.session_state.setdefault("manual", [])
    st.session_state.setdefault("chat", [])
    for c, v in DEFAULT_BUDGETS.items():
        st.session_state.setdefault(f"budget_{c}", v)


init_state()

st.markdown(f'<div class="hero"><h1>💹 {APP_NAME}</h1><p>{APP_TAGLINE} · upload transactions, '
            'track budgets, spot unusual spending and ask questions in plain English.</p></div>', unsafe_allow_html=True)

# ----------------------------------------------------------------- sidebar: data
rules = load_rules()
categorizer = Categorizer(rules)
raw_parts: list[pd.DataFrame] = []
load_error: str | None = None

with st.sidebar:
    st.header("1 · Data")
    source = st.radio("Source", ["Sample data", "Upload CSV", "Manual entries only"], label_visibility="collapsed")
    if source == "Sample data":
        try:
            raw_parts.append(read_csv(str(SAMPLE_PATH)))
        except (ETLError, FileNotFoundError, OSError) as exc:
            load_error = f"Sample file problem: {exc}"
    elif source == "Upload CSV":
        up = st.file_uploader("CSV with date, description, amount", type=["csv"])
        if up is not None:
            try:
                raw_parts.append(read_csv(up))
            except ETLError as exc:
                load_error = str(exc)
            except Exception as exc:
                load_error = f"Could not read this file: {exc}"
    conv_label = st.selectbox("Amount sign convention", list(CONVENTIONS), help="How to tell income from expenses when the file has no 'type' column.")
    dedupe = st.checkbox("Remove duplicate transactions", value=True)
    if st.session_state["manual"]:
        raw_parts.append(pd.DataFrame(st.session_state["manual"]))
        st.caption(f"➕ {len(st.session_state['manual'])} manual entr{'y' if len(st.session_state['manual']) == 1 else 'ies'} included")

# ----------------------------------------------------------------- ETL
df = pd.DataFrame()
report: dict = {}
if raw_parts and not load_error:
    try:
        df, report = clean_transactions(pd.concat(raw_parts, ignore_index=True), categorizer,
                                        CONVENTIONS[conv_label], dedupe)
    except ETLError as exc:
        load_error = str(exc)
    except Exception as exc:
        load_error = f"Unexpected problem while cleaning the data: {exc}"

# ----------------------------------------------------------------- sidebar: filter + budgets
months = an.months_available(df) if not df.empty else []
with st.sidebar:
    st.header("2 · View")
    month_choice = st.selectbox("Month", ["All time"] + months[::-1], disabled=df.empty)
    sel_month = None if month_choice == "All time" else month_choice
    st.header("3 · Monthly budgets")
    cats_for_budget = list(dict.fromkeys(list(rules) + DEFAULT_CATEGORIES +
                                         (sorted(df.loc[df["type"] == "Expense", "category"].unique()) if not df.empty else [])))
    for c in cats_for_budget:
        st.number_input(f"{c} ($)", min_value=0.0, step=25.0, key=f"budget_{c}", help="0 = no budget")
    st.header("AI agent")
    if agent.llm_available():
        st.success("LLM agent active", icon="🤖")
    else:
        st.info("Rule-based agent active. Set GEMINI_API_KEY to enable the Gemini agent.", icon="🧮")

budgets = {c: float(st.session_state.get(f"budget_{c}", 0) or 0) for c in cats_for_budget}

if load_error:
    st.error(f"⚠️ {load_error}")

# ----------------------------------------------------------------- tabs
tab_dash, tab_ai, tab_budget, tab_data, tab_rules = st.tabs(
    ["📊 Dashboard", "🤖 AI Analyst", "💰 Budgets", "🧾 Data & Add Entries", "⚙️ Category Rules"])


# ============================ Data & add entries (always available)
with tab_data:
    st.subheader("Add a transaction")
    with st.form("add_tx", clear_on_submit=True):
        c1, c2, c3, c4, c5 = st.columns([1.1, 2.2, 1, 1, 1.3])
        d = c1.date_input("Date", value=date.today())
        desc = c2.text_input("Description", placeholder="e.g. Starbucks Coffee")
        amt = c3.number_input("Amount ($)", min_value=0.0, step=1.0, format="%.2f")
        ttype = c4.selectbox("Type", ["Expense", "Income"])
        cat = c5.selectbox("Category", ["Auto (rules)"] + cats_for_budget)
        if st.form_submit_button("➕ Add transaction", type="primary"):
            if not desc.strip():
                st.warning("Please enter a description.")
            elif amt <= 0:
                st.warning("Amount must be greater than 0.")
            else:
                st.session_state["manual"].append({
                    "date": d.isoformat(), "description": desc.strip(), "amount": amt, "type": ttype,
                    "category": "" if cat.startswith("Auto") else cat})
                st.rerun()
    if st.session_state["manual"]:
        st.caption("Manual entries (kept in this session only)")
        st.dataframe(pd.DataFrame(st.session_state["manual"]), width="stretch", hide_index=True)
        if st.button("Clear manual entries"):
            st.session_state["manual"] = []
            st.rerun()

    st.divider()
    if not df.empty:
        st.subheader("Data quality report")
        r = report
        q1, q2, q3, q4, q5 = st.columns(5)
        q1.metric("Rows read", r["rows_in"])
        q2.metric("Clean rows", r["rows_out"])
        q3.metric("Duplicates removed", r["duplicates_removed"])
        q4.metric("Invalid rows dropped", r["dropped_bad_date"] + r["dropped_bad_amount"] + r["dropped_zero_amount"])
        q5.metric("Blank descriptions filled", r["filled_description"])
        st.caption(f"Date range {r['date_start']} → {r['date_end']} · sign convention: {r['convention']}"
                   + (f" · {r['transfers_excluded']} card-payment transfer(s) excluded" if r.get("transfers_excluded") else ""))
        st.subheader("Cleaned transactions")
        f1, f2 = st.columns(2)
        fc = f1.multiselect("Category", sorted(df["category"].unique()))
        ft = f2.multiselect("Type", ["Income", "Expense"])
        view = df.copy()
        if fc:
            view = view[view["category"].isin(fc)]
        if ft:
            view = view[view["type"].isin(ft)]
        st.dataframe(view[["date", "description", "merchant", "category", "type", "amount"]], width="stretch", hide_index=True,
                     column_config={"date": st.column_config.DateColumn("Date"), "amount": st.column_config.NumberColumn("Amount", format="$%.2f")})
        st.download_button("⬇️ Download cleaned CSV", view.to_csv(index=False).encode(), "cleaned_transactions.csv", "text/csv")
    else:
        st.info("No data loaded yet. Choose **Sample data**, **Upload CSV** in the sidebar, or add entries above.")
        st.download_button("⬇️ Download CSV template", "date,description,amount\n2026-01-15,Starbucks Coffee,-5.40\n2026-01-31,Salary,3000.00\n",
                           "template.csv", "text/csv")


# ============================ Category rules
with tab_rules:
    st.subheader("Keyword rules")
    st.caption("Stored in `category_rules.json`. A transaction gets the category of the longest keyword found in its description; "
               "anything unmatched is **Other**. Separate keywords with commas.")
    new_rules: dict[str, list[str]] = {}
    for c in rules:
        txt = st.text_area(c, ", ".join(rules[c]), key=f"rules_{c}", height=90)
        new_rules[c] = [k.strip() for k in txt.split(",") if k.strip()]
    if st.button("💾 Save rules", type="primary"):
        save_rules(new_rules)
        st.success("Rules saved. Transactions re-categorized.")
        st.rerun()
    if not df.empty:
        other = df[(df["category"] == "Other") & (df["type"] == "Expense")]
        if len(other):
            st.markdown(f"**{len(other)} uncategorized expenses** (add keywords above to fix):")
            st.dataframe(other[["date", "description", "amount"]].tail(15), width="stretch", hide_index=True)

# ----------------------------------------------------------------- stop if no data
if df.empty:
    with tab_dash:
        st.info("👋 Load data to begin: pick **Sample data** in the sidebar for an instant demo, or upload your own CSV.")
    with tab_ai:
        st.info("The AI Analyst needs data first.")
    with tab_budget:
        st.info("Budgets need data first.")
    st.stop()

scope_df = an.filter_month(df, sel_month)
scope_label = sel_month or "All time"
k = an.kpis(scope_df)
bm = sel_month or months[-1]
bstatus = an.budget_status(df, budgets, bm)

# ============================ Dashboard
with tab_dash:
    cols = st.columns(5)
    kpi_card(cols[0], "Total income", money(k["total_income"]), scope_label)
    kpi_card(cols[1], "Total spend", money(k["total_expenses"]), f"{money(k['avg_daily_spend'])}/day avg")
    kpi_card(cols[2], "Net cash flow", money(k["net_cash_flow"]), "income − expenses", "pos" if k["net_cash_flow"] >= 0 else "neg")
    sr = k["savings_rate_pct"]
    kpi_card(cols[3], "Savings rate", f"{sr}%" if sr is not None else "n/a", "of income", "" if sr is None else ("pos" if sr >= 20 else "neg" if sr < 0 else ""))
    kpi_card(cols[4], "Transactions", f"{k['transactions']:,}", scope_label)
    st.write("")

    over = bstatus[bstatus["status"] == "Over budget"]
    near = bstatus[bstatus["status"] == "Near limit"]
    for _, r in over.iterrows():
        st.warning(f"**{r['category']}** is over budget for {bm}: {money(r['spent'])} spent vs {money(r['budget'])} (over by {money(r['spent'] - r['budget'])}).", icon="🚨")
    for _, r in near.iterrows():
        st.info(f"**{r['category']}** is at {r['pct_used']}% of its {bm} budget ({money(r['spent'])} of {money(r['budget'])}).", icon="⚠️")
    if over.empty and near.empty and (bstatus["status"] != "No budget").any():
        st.success(f"All budgeted categories are within limits for {bm}.", icon="✅")

    if k["total_expenses"] == 0:
        st.info("No expenses in this period.")
    else:
        cats = an.spend_by_category(scope_df)
        c1, c2 = st.columns(2)
        c1.plotly_chart(charts.category_bar(cats, budgets if sel_month else None), width="stretch")
        c2.plotly_chart(charts.income_vs_expense(an.monthly_summary(df)), width="stretch")
        c3, c4 = st.columns(2)
        c3.plotly_chart(charts.spend_over_time(an.daily_spend(scope_df)), width="stretch")
        c4.plotly_chart(charts.merchants_bar(an.top_merchants(scope_df, 5)), width="stretch")

        t1, t2 = st.columns(2)
        with t1:
            st.subheader("Highest expenses")
            st.dataframe(an.top_expenses(scope_df, 8), width="stretch", hide_index=True,
                         column_config={"date": st.column_config.DateColumn("Date"), "amount": st.column_config.NumberColumn("Amount", format="$%.2f")})
        with t2:
            st.subheader("Unusual transactions")
            anomalies = an.detect_anomalies(df)
            anomalies = anomalies[anomalies["date"].dt.strftime("%Y-%m").eq(sel_month)] if sel_month else anomalies
            if anomalies.empty:
                st.success("No unusual transactions detected in this period.")
            else:
                st.dataframe(anomalies[["date", "description", "amount", "reason"]], width="stretch", hide_index=True,
                             column_config={"date": st.column_config.DateColumn("Date"), "amount": st.column_config.NumberColumn("Amount", format="$%.2f")})
            st.caption("Method: robust z-score (median/MAD) within each category; recurring charges are excluded.")

        st.subheader("Recommendations")
        for tip in an.recommendations(df, budgets):
            st.markdown(f"- {tip}")

# ============================ Budgets
with tab_budget:
    st.subheader(f"Budget vs actual · {bm}")
    st.caption("Set budgets in the sidebar. They are monthly; with 'All time' selected, the latest month is shown.")
    shown = bstatus.copy()
    if (shown["status"] != "No budget").any():
        st.plotly_chart(charts.budget_bars(shown), width="stretch")
    st.dataframe(shown, width="stretch", hide_index=True, column_config={
        "category": "Category", "budget": st.column_config.NumberColumn("Budget", format="$%.2f"),
        "spent": st.column_config.NumberColumn("Spent", format="$%.2f"),
        "remaining": st.column_config.NumberColumn("Remaining", format="$%.2f"),
        "pct_used": st.column_config.ProgressColumn("% used", format="%.0f%%", min_value=0, max_value=100),
        "status": "Status"})

# ============================ AI analyst
toolkit = FinancialToolkit(df, budgets)
with tab_ai:
    st.subheader("Ask about your finances")
    st.caption("Answers are computed with Python analysis functions on your data. Figures are never invented.")
    suggestions = ["What is my total spending?", "Which category do I spend the most on?", "Show unusual transactions",
                   "Am I over budget this month?", "Top merchants", "Where can I cut costs?"]
    sc = st.columns(3)
    for i, s in enumerate(suggestions):
        if sc[i % 3].button(s, key=f"sugg_{i}", width="stretch"):
            st.session_state["pending_q"] = s
    for m in st.session_state["chat"]:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m.get("meta"):
                st.caption(m["meta"])
    question = st.chat_input("e.g. How much did I spend on food in October?") or st.session_state.pop("pending_q", None)
    if question:
        with st.chat_message("user"):
            st.markdown(question)
        with st.spinner("Analyzing your data..."):
            reply = agent.ask(question, st.session_state["chat"], toolkit)
        meta = f"Mode: {reply.mode}" + (f" · Tools used: {', '.join(dict.fromkeys(reply.tools_used))}" if reply.tools_used else "")
        with st.chat_message("assistant"):
            st.markdown(reply.text)
            st.caption(meta)
        st.session_state["chat"] += [{"role": "user", "content": question},
                                     {"role": "assistant", "content": reply.text, "meta": meta}]
    if st.session_state["chat"] and st.button("Clear chat"):
        st.session_state["chat"] = []
        st.rerun()
