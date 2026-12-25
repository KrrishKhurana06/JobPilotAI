# JobPilot AI

## AI-Powered Job Application Assistant

JobPilot AI is a personal AI-powered job application assistant that helps you discover, track, and apply for relevant internships, entry-level jobs, and freelance opportunities.

### Features

- **Job Discovery**: Search opportunities from multiple job sources
- **AI-Powered Matching**: Semantic matching against your master resume and preferences
- **Resume Generation**: Generate job-specific resume versions automatically
- **Cover Letters**: Create personalized cover letters for each application
- **Application Tracking**: Track applications, email replies, and follow-ups
- **HR Outreach**: Contact HR professionals through email

### Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python 3.12, FastAPI, SQLAlchemy, Alembic |
| Database | SQLite (with PostgreSQL migration path) |
| AI Engine | Ollama, Sentence Transformers |
| Document Processing | pypdf, python-docx, Jinja2 |

### Quick Start

#### Backend
```bash
# Activate virtual environment
source .venv/bin/activate  # Linux/Mac
# or
.\.venv\Scripts\activate  # Windows

# Install dependencies (already done)
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Run the server
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload
```

#### Frontend
```bash
cd frontend
npm install
npm run dev
```

### API Documentation

Visit `http://localhost:8000/docs` for the interactive API documentation.

### Environment Variables

Copy `.env.example` to `.env` and configure:

```bash
cp .env.example .env
```

Key variables:
- `SECRET_KEY`: Your secret key for JWT tokens
- `DATABASE_URL`: Database connection string
- `OLLAMA_BASE_URL`: URL for Ollama server (default: http://localhost:11434)

### Project Structure

```
JobPilotAI/
├── backend/
│   ├── app/
│   │   ├── api/           # API routers
│   │   ├── core/          # Configuration
│   │   ├── database/      # Database setup
│   │   ├── models/        # SQLAlchemy models
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── services/      # Business logic
│   │   └── main.py        # FastAPI app
│   └── tests/
├── frontend/
│   ├── src/
│   ├── index.html
│   └── package.json
├── ai_engine/             # AI provider integrations
├── storage/
│   ├── uploads/           # Resume uploads
│   └── generated/         # Generated documents
├── docs/
└── README.md
```

### License

This project is licensed under the MIT License.

