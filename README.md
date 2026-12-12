# Family Finance Manager and FinSight AI

This repository contains two separate personal-finance applications:

1. **Family Finance Manager** (`fd-manager.html`) is a browser-based tracker
   for family finances, fixed deposits, and assets. It currently runs locally.
2. **FinSight AI** (`app.py`) is a Streamlit transaction-analysis dashboard
   with an optional Gemini-powered analyst. Its Python source modules are
   missing from this checkout, so it cannot currently be launched.

The applications are independent and do not share or synchronize data.

## Family Finance Manager

The standalone HTML app needs no backend, build step, or JavaScript packages.

### Features

- **Home dashboard:** summaries of fixed-deposit principal, asset value,
  current-month income and expenses, net savings, upcoming FD maturities, and
  recent entries.
- **Fixed deposits:** record holder, bank, principal, start date, tenure,
  interest rate, notes, and an advice PDF or image. See maturity dates,
  estimated maturity amounts, matured deposits, and deposits maturing within
  90 days.
- **Personal assets:** record asset category, owner, purchase date and value,
  current value, location, and notes. View aggregate purchase/current values
  and the change between purchase and current value.
- **Income:** record source, category, recipient, date, amount, and notes.
  Review month/year totals and filter or search entries.
- **Expenses:** record description, category, payer, date, amount, payment
  method, and notes. Review month/year totals and filter or search entries.
- Create, view, edit, and delete records in each module.

### Run locally

Clone the repository, then start a local static web server from its directory:

```bash
git clone https://github.com/khakhrani-tanisha1234/Family_Finance_Manager.git
cd Family_Finance_Manager
python -m http.server 8000
```

Open <http://localhost:8000/fd-manager.html> in your browser. On Windows, use
`py -m http.server 8000` if `python` is not available. You can also open
`fd-manager.html` directly, but using a local server gives the browser a
consistent origin for storing data.

No packages need to be installed to run the HTML app.

### Data and limitations

- Entries and attached FD advice files are stored in browser `localStorage`;
  they are not sent to a server and are not shared with FinSight AI.
- Data is tied to the browser profile and device. It is not synchronized or
  backed up and may be deleted when browser storage is cleared.
- Browser storage is limited. Large attached files may exceed its capacity and
  prevent a record from being saved.
- Estimated FD maturity values use a simple-interest estimate, not a bank
  quote. Verify actual maturity values with the financial institution.
- Do not use this app as the only copy of important financial records.

## FinSight AI

The Streamlit app is designed to analyze transaction CSV files and includes:

- CSV upload and sample-data loading, plus manual transaction entry.
- Transaction cleanup, date/amount validation, duplicate removal, category
  assignment, and a data-quality report.
- Sign-convention handling for income and expenses, with support for optional
  transaction type and category columns.
- A dashboard with income, expense, cash-flow, savings-rate, and transaction
  metrics; category, merchant, and time-based charts; and unusual-transaction
  detection.
- Monthly category budgets, budget status, and spending recommendations.
- A finance Q&A tab that answers from the transaction data using Python
  analysis tools. Gemini is optional; without its API key, the app is intended
  to use a rule-based agent.
- Download of cleaned transaction data as CSV and editable category rules in
  `category_rules.json`.

Amounts are displayed in US dollars in this app; budgets are monthly. The
analysis is informational and is not financial advice.

### FinSight AI setup status

`app.py` imports modules from `src/` (including the ETL, analytics,
categorizer, charts, and agent modules), but the `src/` directory is absent
from this repository checkout. Therefore, the following commands will not
work until those source files are restored:

```bash
python -m venv .venv
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The `requirements.txt` file is for FinSight AI only; it is not needed for
Family Finance Manager. After restoring `src/`, set `GEMINI_API_KEY` to enable
Gemini, or run without it to use the rule-based mode.
