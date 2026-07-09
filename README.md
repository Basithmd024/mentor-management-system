# Mentor Management System

A full-stack web application for managing mentor-student relationships in educational institutions. Built with FastAPI (Python) on the backend and a modular vanilla frontend with separate dashboards for Admin, Mentor, Student, and Parent roles.

## What it does

- **Role-based access control** — Admin, Mentor, Student, and Parent each get their own dashboard
- **JWT authentication** via secure HttpOnly cookies (not localStorage)
- **CSRF protection** using the Double Submit Cookie pattern
- **Rate limiting** on login endpoint (5 requests/min per IP) to prevent brute-force attacks
- **CORS hardening** with strict origin policies
- Mentor-student assignment and tracking
- Student performance monitoring
- Parent access to student progress

## Tech used

### Backend
- Python + FastAPI
- SQLAlchemy ORM + Alembic (migrations)
- SQLite (dev) / PostgreSQL (prod)
- JWT (python-jose) + Passlib + bcrypt for auth
- SlowAPI for rate limiting
- Gunicorn for production deployment
- Docker support (Dockerfile + docker-compose)

### Frontend
- Vanilla HTML/CSS/JavaScript
- Modular structure: admin-module, mentor-module, student-module, parent-module
- Responsive login page

## Setup

### Backend
```bash
cd backend
cp .env.example .env
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

### Frontend
Open `frontend/login.html` in your browser, or serve the `frontend/` directory with any static server.

## Project Structure

```
Mentor_Mangement_System/
├── backend/
│   ├── app/           # FastAPI application (routes, models, auth)
│   ├── alembic/       # Database migrations
│   ├── tests/         # Test suite
│   ├── requirements.txt
│   └── Dockerfile.prod
├── frontend/
│   ├── admin-module/   # Admin dashboard
│   ├── mentor-module/  # Mentor dashboard
│   ├── student-module/ # Student dashboard
│   ├── parent-module/  # Parent dashboard
│   └── login.html      # Login page
├── docker-compose.yml
└── render.yaml         # Render deployment config
```

## Notes

- Set `ENV=development` in `.env` for local development (HTTP cookies)
- Set `ENV=production` and `FRONTEND_ORIGIN` for deployment (requires HTTPS)
