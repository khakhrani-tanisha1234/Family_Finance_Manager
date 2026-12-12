# Family Finance Manager

A lightweight, browser-based family finance tracker. The app is implemented in
`fd-manager.html` and runs locally without a backend, build step, or JavaScript
dependencies.

## Features

- Track fixed deposits, including maturity dates, estimated maturity amounts,
  maturity alerts, and attached advice documents.
- Record personal assets with purchase and current values.
- Track income and expenses by category, month, and family member.
- View monthly and yearly totals, net savings, recent entries, and dashboard
  summaries.
- Search, filter, view, edit, and delete entries.

## Run locally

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

## Data and privacy

Entries are saved in the browser's `localStorage`; they are not sent to a
server. Data is specific to the browser profile and device, is not synchronized
or backed up, and may be deleted if browser storage is cleared. FD advice files
are stored in the same browser storage, which has limited capacity; large files
may prevent saving an entry. Do not rely on this app as the only copy of
important financial records.

## Repository note

The repository also contains `app.py` and `requirements.txt` for a Streamlit
app, but `app.py` imports modules from `src/`, which is not present in this
checkout. As a result, `streamlit run app.py` will fail until those modules are
added. The Streamlit dependencies are not needed for `fd-manager.html`.
