# 💹 FinSight AI – Intelligent Financial Analyst

Local Streamlit app: upload (or type in) transactions → clean them → analyze → chat with an AI analyst.
No database, no cloud needed.

## Run
```bash
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Optional Gemini agent (PowerShell): set your key in the terminal before starting the app:
```powershell
$env:GEMINI_API_KEY = "your-gemini-api-key"
.\.venv\Scripts\python.exe -m streamlit run app.py
```
The model defaults to `gemini-2.5-flash`; override it with `FINSIGHT_MODEL`. Without a Gemini key, the rule-based agent answers using the same analysis functions.

## Input
CSV with `date, description, amount` (aliases such as "Transaction Date", "Details", "Debit/Credit" columns are mapped).
Optional `type` (Income/Expense) and `category` columns. Sign convention (negative = expense, or positive = expense for credit cards) is auto-detected or selectable.
You can also add transactions with the form in **Data & Add Entries**.

## Editable rules
`category_rules.json` maps categories → keywords (edit the file or use the **Category Rules** tab). Longest matching keyword wins; unmatched → *Other*.

## Layout
```
app.py              UI            src/etl.py         extract/clean/transform
src/categorizer.py  rules         src/analytics.py   KPIs, anomalies, budgets, advice
src/tools.py        agent tools   src/agent.py       LLM + rule-based agent
src/charts.py       Plotly        src/generate_sample.py  sample data
```

## Notes / limitations
- Amounts assume US number format (`1,234.56`). Budgets are monthly and kept per session.
- Anomalies: robust z-score (median/MAD) per category; recurring charges excluded.
- Card-payment lines ("Payment Thank You", autopay) are excluded as transfers.
- Not financial advice.
