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
â”œâ”€â”€ backend/
â”‚   â”œâ”€â”€ app/
â”‚   â”‚   â”œâ”€â”€ api/           # API routers
â”‚   â”‚   â”œâ”€â”€ core/          # Configuration
â”‚   â”‚   â”œâ”€â”€ database/      # Database setup
â”‚   â”‚   â”œâ”€â”€ models/        # SQLAlchemy models
â”‚   â”‚   â”œâ”€â”€ schemas/       # Pydantic schemas
â”‚   â”‚   â”œâ”€â”€ services/      # Business logic
â”‚   â”‚   â””â”€â”€ main.py        # FastAPI app
â”‚   â””â”€â”€ tests/
â”œâ”€â”€ frontend/
â”‚   â”œâ”€â”€ src/
â”‚   â”œâ”€â”€ index.html
â”‚   â””â”€â”€ package.json
â”œâ”€â”€ ai_engine/             # AI provider integrations
â”œâ”€â”€ storage/
â”‚   â”œâ”€â”€ uploads/           # Resume uploads
â”‚   â””â”€â”€ generated/         # Generated documents
â”œâ”€â”€ docs/
â””â”€â”€ README.md
```

### License

This project is licensed under the MIT License.
