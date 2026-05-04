## Context

This project is designed to run in a fully containerized environment using Docker.  
However, due to system-level permission restrictions on the development machine, Docker could not be executed locally.

To ensure full functionality and evaluation, an equivalent non-Docker setup is provided below.

# Running Without Docker

This is the practical path for a machine that cannot run Docker. It does not remove the containerized submission: `docker-compose.yml`, backend `Dockerfile`, frontend `Dockerfile`, and the PostgreSQL architecture remain the assessment-compliant target.

## Best No-Docker Option

Use the same backend and frontend directly on Windows, with a hosted PostgreSQL database URL:

1. Create a PostgreSQL database using any hosted provider.
2. Copy `.env.example` to `backend/.env`.
3. Replace `DATABASE_URL` with the hosted PostgreSQL connection string.
4. Run:

```powershell
scripts\run-backend.ps1
```

In another terminal:

```powershell
scripts\run-frontend.ps1
```

Open:

- Frontend: http://localhost:5173
- Backend docs: http://localhost:8000/docs

## Fallback Demo Mode

If you cannot run Docker or PostgreSQL at all, the scripts can use `.env.local.example`, which points at a local SQLite file. This is useful for demonstrating the video and ROI flow on your laptop, but the submitted assessment should still describe PostgreSQL as the production database.

```powershell
scripts\run-local.ps1
```

The backend creates `backend/local_face_stream.db` automatically.

If you are on Python 3.9, avoid `pip install sqlalchemy` by itself. Use:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The pinned `greenlet==3.1.1` package has Windows wheels for Python 3.9, so pip should not need Microsoft C++ Build Tools.

