# CareerBuilder

An AI-powered job matching platform for Indian tech professionals. Upload a resume, get BERT-ranked job recommendations, track applications, and chat with an AI career advisor — all in one place.

---

## Overview

CareerBuilder is a full-stack web application built as a minor project. It supports two user roles:

- **Job seekers** — upload a resume (PDF), receive ranked job recommendations with match scores, bookmark jobs, track applications with a Kanban board, identify skill gaps, and chat with CareerBot.
- **Recruiters** — search candidates by job description, rank them using a BERT-based hybrid scoring model, shortlist candidates (which sends in-app notifications), and view analytics.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS v4 |
| Backend | Flask 3.1 (Blueprint architecture), Python 3.9+ |
| Database | SQLite 3 with WAL mode, automated migrations |
| AI / ML | `sentence-transformers` (all-MiniLM-L6-v2), spaCy (en_core_web_sm), scikit-learn |
| Auth | NextAuth v5 + JWT (HttpOnly cookies) + Google OAuth 2.0 |
| Chatbot | Groq API — Llama 3.1, Gemma2, Mixtral (model fallback chain) |
| PDF parsing | PyPDF2 |
| Job scraping | requests + BeautifulSoup (LinkedIn guest API, Indeed RSS, Internshala) |
| Rate limiting | flask-limiter |
| UI animations | Framer Motion |
| Charts | Recharts |
| Drag-and-drop | @dnd-kit |

---

## Features

### Job Seeker
- Resume upload (PDF, max 5 MB) with spaCy skill extraction and BERT validation
- Hybrid job ranking: 70% skill overlap + 30% cosine similarity
- Paginated job listings with source badges (LinkedIn, Indeed, Internshala, Static)
- Bookmark and unbookmark jobs (persisted in DB)
- Application tracker with drag-and-drop Kanban board (Applied → Interview → Offer → Rejected)
- Skill gap analysis: compares extracted skills against top job requirements
- In-app notifications when shortlisted by a recruiter (click-to-reveal recruiter email)
- Resume version history (last 3 versions kept)
- Profile editing (name, phone, LinkedIn URL)
- CareerBot — AI chat assistant with resume context injection (Groq/Llama 3)

### Recruiter
- Search candidates by job description (free-text)
- BERT-based candidate ranking: 90% skill overlap + 10% cosine similarity
- Shortlist candidates with custom job title, required skills, and recruiter contact
- Recent searches history
- Shortlisted candidates list with re-view option
- Analytics dashboard: top skills bar chart, role distribution pie chart (Recharts)
- CareerBot — AI assistant tuned for hiring workflows

### Auth
- Email/password registration with email verification (SMTP)
- Google OAuth 2.0 single sign-on
- Password reset with single-use tokens (SHA-256 hashed, 15-minute expiry)
- Role selection flow after first login
- JWT stored in HttpOnly cookies (never localStorage)
- Route protection via Next.js middleware + Flask `@require_auth` / `@require_role` decorators

---

## Project Structure

```
minor project/
├── backend/                    # Flask API
│   ├── app.py                  # Application factory — registers blueprints, shared helpers
│   ├── auth.py                 # DB schema, JWT, auth helpers, email, Google OAuth
│   ├── model.py                # BERT embeddings, skill extraction (spaCy), resume validation
│   ├── scraper.py              # Job scrapers: LinkedIn, Indeed India RSS, Internshala
│   ├── routes/
│   │   ├── auth_routes.py      # /api/auth/* — login, register, OAuth, password reset
│   │   ├── job_routes.py       # /api/upload, /api/recommend, /api/bookmarks, /api/tracker
│   │   ├── recruiter_routes.py # /api/recruit_candidates, /api/shortlist, /api/recruiter/*
│   │   └── user_routes.py      # /api/user/profile, /api/get_notifications, /api/chat
│   ├── jobs.json               # Static job dataset (60 jobs, used when SCRAPER_ENABLED=false)
│   ├── requirements.txt
│   ├── .env.example            # Template — copy to .env and fill in secrets
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_api.py
│   │   ├── test_auth.py
│   │   └── test_model.py
│   └── users.db                # SQLite database (auto-created on first run)
│
├── src/                        # Next.js frontend
│   ├── app/                    # App Router pages
│   │   ├── page.tsx            # Landing page with live stats
│   │   ├── login/page.tsx
│   │   ├── register/page.tsx
│   │   ├── select-role/page.tsx
│   │   ├── dashboard/page.tsx  # Job seeker home
│   │   ├── upload/page.tsx     # Resume upload
│   │   ├── jobs/page.tsx       # Job listings with pagination
│   │   ├── skill-gap/page.tsx
│   │   ├── tracker/page.tsx    # Kanban board
│   │   ├── notifications/page.tsx
│   │   ├── profile/page.tsx
│   │   ├── recruiter/page.tsx  # Recruiter dashboard
│   │   ├── forgot-password/
│   │   ├── reset-password/
│   │   ├── verify-email/
│   │   └── unauthorized/
│   ├── components/
│   │   ├── Chatbot.tsx         # CareerBot with resume context injection
│   │   ├── Navbar.tsx
│   │   ├── JobCard.tsx
│   │   ├── AuthGuard.tsx       # Client-side role guard
│   │   ├── AuthSync.tsx        # Syncs NextAuth session → Flask JWT cookie
│   │   ├── Onboarding.tsx
│   │   ├── Skeleton.tsx
│   │   └── Toast.tsx
│   ├── lib/
│   │   ├── api.ts              # Axios instance (baseURL from NEXT_PUBLIC_API_URL)
│   │   ├── auth.ts             # NextAuth helpers
│   │   ├── bookmarks.ts
│   │   ├── tracker.ts
│   │   ├── job-meta.ts
│   │   └── theme.tsx
│   ├── middleware.ts            # Next.js route protection + role-based redirects
│   └── auth.ts                 # NextAuth config (Google provider, JWT callbacks)
│
├── .env.local.example          # Frontend env template
├── docker-compose.yml
├── Dockerfile
├── package.json
└── README.md
```

---

## Getting Started

### Prerequisites

- Node.js 20+
- Python 3.9+
- A Gmail account with an App Password (for email verification)
- A Google Cloud project with OAuth 2.0 credentials (optional — needed for Google login)
- A Groq API key (optional — needed for CareerBot)

---

### Backend Setup

```bash
cd backend

# Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Download the spaCy NLP model
python -m spacy download en_core_web_sm

# Configure environment
cp .env.example .env
# Edit .env and fill in JWT_SECRET, SMTP credentials, GOOGLE_CLIENT_ID, GROQ_API_KEY

# Start the backend (runs on port 5001)
python app.py
```

Expected startup output:
```
=== CareerBuilder Backend Started ===
  BERT model loaded: all-MiniLM-L6-v2 (CPU, 384-dim)
  Job embeddings precomputed: 60 jobs
  Scraper mode: STATIC (jobs.json)
  Database: users.db (10 tables)
  CORS origin: http://localhost:3000
=====================================
```

---

### Frontend Setup

```bash
# From the project root (not backend/)
cp .env.local.example .env.local
# Edit .env.local — set NEXTAUTH_SECRET, GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET

# Install dependencies
npm install

# Start the dev server (runs on port 3000)
npm run dev
```

Open `http://localhost:3000`.

---

### Docker (optional)

```bash
# Build and start both services
docker-compose up --build
```

The compose file starts Flask on port 5001 and Next.js on port 3000.

---

## Environment Variables

### Backend (`backend/.env`)

| Variable | Required | Description |
|---|---|---|
| `JWT_SECRET` | Yes | Random 32+ char secret for JWT signing |
| `GOOGLE_CLIENT_ID` | For Google login | OAuth 2.0 client ID from Google Cloud Console |
| `SMTP_SERVER` | For email | SMTP host (default: smtp.gmail.com) |
| `SMTP_PORT` | For email | SMTP port (default: 587) |
| `SMTP_USER` | For email | Gmail address |
| `SMTP_PASS` | For email | Gmail App Password (not your Gmail password) |
| `GROQ_API_KEY` | For CareerBot | Groq API key — free tier at console.groq.com |
| `FRONTEND_URL` | Yes | Frontend origin for CORS and email links (default: http://localhost:3000) |
| `SCRAPER_ENABLED` | No | Set `true` to enable live job scraping (default: false) |
| `FLASK_ENV` | No | Set `production` to enable production cookie flags (default: development) |

### Frontend (`.env.local`)

| Variable | Required | Description |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | Yes | Flask backend URL (default: http://localhost:5001) |
| `NEXTAUTH_SECRET` | Yes | Random secret for NextAuth session encryption |
| `NEXTAUTH_URL` | Yes | Frontend URL (default: http://localhost:3000) |
| `GOOGLE_CLIENT_ID` | For Google login | Same OAuth client ID as backend |
| `GOOGLE_CLIENT_SECRET` | For Google login | OAuth client secret from Google Cloud Console |

---

## Architecture

### Matching Algorithm

**Job recommendations (job seeker uploads resume):**

```
match_score = 0.70 × skill_overlap + 0.30 × cosine_similarity(resume_embedding, job_embedding)
```

- `skill_overlap` = Jaccard similarity between extracted resume skills and job required skills
- `cosine_similarity` = BERT embeddings via `all-MiniLM-L6-v2` (384-dim)

**Candidate ranking (recruiter searches by job description):**

```
match_score = 0.90 × skill_overlap + 0.10 × cosine_similarity(jd_embedding, resume_embedding)
```

### BERT Embedding Strategy

Job embeddings are pre-computed at startup and cached in memory. Resume embeddings are computed on upload and stored in the database. This means the `/api/recommend` endpoint is fast — no embedding computation at request time for jobs.

### Authentication Flow

1. User registers → verification email sent via SMTP
2. User clicks link → email verified → redirected to role selection
3. On login → Flask issues JWT in `auth_token` HttpOnly cookie
4. `AuthSync.tsx` keeps NextAuth session and Flask JWT in sync
5. Next.js `middleware.ts` redirects based on role before page renders
6. Flask `@require_auth` / `@require_role` decorators protect all API routes

---

## API Reference

### Auth (`/api/auth/`)

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Register with email + password |
| POST | `/api/auth/login` | Login — sets `auth_token` HttpOnly cookie |
| POST | `/api/auth/logout` | Clear auth cookie |
| POST | `/api/auth/google` | Google OAuth login/register |
| GET | `/api/auth/me` | Get current user from cookie |
| POST | `/api/auth/send-verification` | Resend verification email |
| GET | `/api/auth/verify-email` | Verify email from link token |
| POST | `/api/auth/forgot-password` | Send password reset email |
| POST | `/api/auth/reset-password` | Reset password with token (single-use) |
| PATCH | `/api/auth/select-role` | Set role after first login |

### Jobs (`/api/`)

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/upload` | Upload PDF resume — extracts skills, returns recommendations |
| GET | `/api/recommend` | Get cached recommendations for logged-in user |
| GET | `/api/bookmarks` | List bookmarked jobs |
| POST | `/api/bookmarks` | Bookmark a job |
| DELETE | `/api/bookmarks/<id>` | Remove a bookmark |
| GET | `/api/tracker` | Get Kanban cards |
| POST | `/api/tracker` | Create a Kanban card |
| PATCH | `/api/tracker/<id>` | Move card to new column |
| DELETE | `/api/tracker/<id>` | Delete a Kanban card |

### Recruiter (`/api/`)

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/recruit_candidates` | Rank all candidates by job description |
| POST | `/api/shortlist` | Shortlist a candidate (sends notification) |
| GET | `/api/recruiter/recent-searches` | Last 10 searches |
| GET | `/api/recruiter/shortlisted` | All shortlisted candidates |

### User (`/api/`)

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/user/profile` | Get profile + resume + version history |
| PATCH | `/api/user/profile` | Update name, phone, LinkedIn URL |
| GET | `/api/get_notifications` | List notifications (job seeker only) |
| PATCH | `/api/notifications/<id>/read` | Mark notification as read |
| POST | `/api/chat` | CareerBot — send message, get AI reply |

### Utility

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/api/stats` | Live counts: jobs, users, companies, avg match score |

---

## Database Schema

SQLite database at `backend/users.db`, created automatically on first run.

| Table | Purpose |
|---|---|
| `users` | Accounts: name, email, hashed password, role, verification status |
| `resumes` | Latest resume text, extracted skills, file name per user |
| `resume_versions` | Up to 3 historical resume uploads per user |
| `recommendation_cache` | Cached ranked job list per user |
| `bookmarks` | User ↔ job bookmark pairs |
| `kanban_cards` | Application tracker cards with column, notes, dates |
| `notifications` | Shortlist notifications from recruiters |
| `recent_searches` | Recruiter's last 10 job description searches |
| `ai_conversations` | CareerBot conversation history |
| `used_tokens` | SHA-256 hashed single-use password reset tokens (15-min TTL) |

---

## Running Tests

### Backend

```bash
cd backend
source venv/bin/activate
pytest tests/ -v
```

### Frontend

```bash
npm test
```

Tests use Jest + React Testing Library. Component tests live alongside their files in `src/components/`.

---

## Live Job Scraping

By default, `SCRAPER_ENABLED=false` and the app uses the bundled `backend/jobs.json` (60 curated Indian tech jobs). To enable live scraping:

1. Set `SCRAPER_ENABLED=true` in `backend/.env`
2. The scraper fetches from three sources on `/api/upload` or `/api/recommend`:
   - **LinkedIn** — public guest jobs API (no login required)
   - **Indeed India** — RSS feed
   - **Internshala** — public jobs page

Results are cached in `backend/scraped_jobs.json`. Each source fails independently — a blocked source never cancels the others.

---

## License

MIT
