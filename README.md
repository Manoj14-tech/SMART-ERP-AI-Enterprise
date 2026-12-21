# SMART ERP AI — Enterprise Platform Starter (Option C)

A modular enterprise ERP starter with a React interface, FastAPI API, PostgreSQL,
JWT login, role-based authorization, AI copilot, forecasting baseline, document
text extraction, purchase approvals, audit trail, and Docker Compose.

## Included modules
- Login/logout and JWT authentication; Argon2 password hashing.
- PostgreSQL persistence and demo seed data.
- Executive dashboard, inventory, sales/CRM, finance, HR, suppliers/customers.
- Role-checked API endpoints.
- AI Business Copilot (optional OpenAI API integration).
- 30-day historical-average sales baseline (explicitly illustrative).
- PDF/TXT upload and text extraction.
- Purchase request approval/rejection workflow.
- Admin audit log.
- Browser speech recognition input where supported.
- Docker Compose for local multi-service startup.

## Run with Docker (recommended)
1. Install Docker Desktop.
2. Copy `backend/.env.example` to `backend/.env`.
3. Set a strong unique `JWT_SECRET` and `ADMIN_PASSWORD`; optionally set `OPENAI_API_KEY`
   and a model name available to your API account in `OPENAI_MODEL`.
4. From this folder run:

   ```bash
   docker compose up --build
   ```

5. Open `http://localhost:5173`. API docs: `http://localhost:8000/docs`.
6. Sign in with the `ADMIN_EMAIL` and `ADMIN_PASSWORD` configured in `backend/.env`.

The compose file provides a local Postgres password for development. Change it before
any shared or deployed environment and use secrets management.

## Run manually
Start PostgreSQL and create a database/user matching `DATABASE_URL`, then:

Backend terminal:
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# Copy .env.example to .env and edit it
uvicorn app.main:app --reload
```

Frontend terminal:
```bash
cd frontend
npm install
npm run dev
```

Set `VITE_API_URL` if the API is not at `http://localhost:8000`.

## Demo roles
Admin, Finance, HR, Inventory, Sales, Manager, Viewer. Create additional accounts
with the Admin-only `POST /api/users` endpoint (see `/docs`).

## Important scope and production hardening
This is a substantial learning/demo foundation, not a certified production ERP:
- Add Alembic migrations; current startup uses `create_all` for convenience.
- Add account lockout/rate limiting, password reset, MFA, email verification, session
  revocation, secure HttpOnly cookies/CSRF strategy, and centralized secrets.
- Configure HTTPS, restrictive CORS, backups, monitoring, retention and restore tests.
- Add tenant isolation if serving multiple companies.
- Validate uploads with malware scanning, content inspection, storage quotas and access
  policies; current demo extracts PDF/TXT text and stores extracted text in DB.
- AI receives only a role-filtered summary in the current copilot endpoint. Review data
  handling and API terms before sending any company data to an external AI service.
- Forecasting is a simple historical daily-average baseline, not a trained or validated
  ML model. Add time-series history, backtesting, confidence intervals and monitoring.
- Voice uses browser speech recognition and depends on browser support and permissions.
- Workflow actions require authenticated role checks; add maker-checker rules and
  notifications before connecting to real purchasing or finance systems.
- Payroll, attendance, customer churn, supplier scoring, full document Q&A/RAG,
  automated invoice posting, and ERP connectors are extension points, not fully
  implemented business modules in this starter.
