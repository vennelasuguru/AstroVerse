# AstroVerse

AI-powered Vedic and Western Astrology web platform starter.

## Requirements
- Python 3.11+ (Python 3.12 recommended)
- Node.js LTS
- npm

## Project structure
- `frontend/`: React + Vite landing-page prototype
- `backend/`: FastAPI starter API

## Run the backend (PowerShell)
```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Backend:
- http://127.0.0.1:8000
- http://127.0.0.1:8000/docs
- http://127.0.0.1:8000/api/health

## Run the frontend (second terminal)
```powershell
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

The homepage buttons are UI placeholders. Authentication, real astrology calculations, AI interpretations, payments, and production security are not implemented in this starter yet.
