# Retail Intelligence Studio

AI-powered Business Intelligence & Predictive Analytics platform (Streamlit).
Upload data → clean → explore → predict → report, all in one place.

**Developed by [Safin Ahmed Sany](https://github.com/SAFIN-AHMED-SANY)**

## Features
- **Data Center:** CSV/Excel upload, **pictures to dataset (OCR)**, Google Sheets / link / SQL import, preprocessing with **undo**
- **AI Intelligence:** customer segmentation, churn prediction + **why customers churn**, customer value, sales analytics + **price what-if**, demand forecast, recommendations
- **Customer intelligence:** RFM segments with a ready "what to do" playbook, cohort retention heat-map, **Customer 360** (one customer on one screen), monthly **target tracking**
- **Dashboard Builder:** arrange charts, export/import layouts and **save dashboards in your account**
- **Executive dashboard:** KPI cards, trends, Bangladesh **map**, automatic **alerts** for unusual changes
- **AI Assistant:** ask in plain words - calculations and charts; optional Claude mode for open questions
- **Reports:** executive summary, interactive HTML report, Excel, PDF
- **English / বাংলা**, Light / Dark, sign-in with saved datasets, feedback button, demo data for Retail, Restaurant and E-commerce

## Run locally
```bash
python -m venv venv && venv\Scripts\activate      # Windows   (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
python -m streamlit run app.py
```
Optional: `pip install rapidocr-onnxruntime` (read tables from pictures), `pip install sqlalchemy psycopg2-binary` (PostgreSQL).

## Tests
```bash
python run_tests.py        # runs the tests in ri_tests/ (no pytest needed)
```

## Deploy
Step-by-step guide: **[DEPLOY.md](DEPLOY.md)** - Streamlit Community Cloud (free demo), Render (Docker + disk) or your own server with automatic HTTPS (`docker-compose.prod.yml`).
Quick local Docker run: `docker compose up -d --build` -> http://localhost:8501

Important settings for a public server: `RI_PUBLIC=1`, `RI_ADMIN_USER=<your username>` (register it first), optional `RI_ALLOW_SIGNUP=0`. See `.env.example`.

## Privacy
Passwords are stored as salted hashes. Datasets saved by a signed-in user stay on the server in `user_data/`. Claude mode (optional) sends only column names, summary statistics and 8 sample rows.

## Accounts, roles and e-mail
- The first account created becomes **admin**. Admins set roles in the sidebar (*Admin*): **admin**, **analyst** (upload, clean, analyse, share), **viewer** (look only).
- Datasets can be shared with the team (*My saved datasets → Share with team*); others open a read-only copy.
- Every sign-up shows a one-time **recovery code**. With e-mail set up, a 6-digit reset code can be e-mailed instead.
- **E-mail setup:** copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill the `SMTP_*` lines (Gmail needs an *App password*).
- **Scheduled reports:** Reports → *Email this report / schedule it*. They are sent either
  - inside the app: start it with `RI_SCHEDULER=1` (Docker: uncomment it in `docker-compose.yml`), or
  - by `python send_scheduled_reports.py` run every hour (Windows Task Scheduler or cron).
- The *Admin* panel shows an **audit log** (sign-ins, saved/shared/deleted datasets, role changes, e-mailed reports).
