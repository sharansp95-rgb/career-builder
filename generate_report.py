"""
generate_report.py — Creates project_report.pdf for CareerBuilder Minor Project.

Run with the backend venv Python so reportlab is available:
    backend/venv/Scripts/python.exe generate_report.py
"""

import os
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak,
    Table, TableStyle, HRFlowable, Preformatted,
)
from reportlab.platypus.tableofcontents import TableOfContents

# ── Colour palette ─────────────────────────────────────────────────────────────
DARK_BLUE   = colors.Color(0.12, 0.25, 0.55)
MID_BLUE    = colors.Color(0.20, 0.40, 0.75)
LIGHT_BLUE  = colors.Color(0.85, 0.90, 0.98)
CODE_BG     = colors.Color(0.94, 0.94, 0.94)
ALT_ROW     = colors.Color(0.93, 0.95, 0.99)
WHITE       = colors.white
BLACK       = colors.black
GREY        = colors.Color(0.4, 0.4, 0.4)
GREEN       = colors.Color(0.10, 0.55, 0.20)
ORANGE      = colors.Color(0.80, 0.40, 0.00)
RED_DARK    = colors.Color(0.65, 0.10, 0.10)

PAGE_W, PAGE_H = A4
MARGIN = 2.2 * cm

# ── Styles ─────────────────────────────────────────────────────────────────────
base = getSampleStyleSheet()

H1 = ParagraphStyle("H1",
    fontName="Helvetica-Bold", fontSize=20, leading=26,
    textColor=DARK_BLUE, spaceAfter=10, spaceBefore=18,
    borderPad=0)

H2 = ParagraphStyle("H2",
    fontName="Helvetica-Bold", fontSize=14, leading=18,
    textColor=DARK_BLUE, spaceAfter=6, spaceBefore=14)

H3 = ParagraphStyle("H3",
    fontName="Helvetica-Bold", fontSize=11, leading=15,
    textColor=MID_BLUE, spaceAfter=4, spaceBefore=10)

BODY = ParagraphStyle("BODY",
    fontName="Times-Roman", fontSize=10.5, leading=15,
    textColor=BLACK, spaceAfter=6, alignment=TA_JUSTIFY)

BODY_BOLD = ParagraphStyle("BODY_BOLD",
    fontName="Times-Bold", fontSize=10.5, leading=15,
    textColor=BLACK, spaceAfter=6)

BULLET = ParagraphStyle("BULLET",
    fontName="Times-Roman", fontSize=10.5, leading=15,
    textColor=BLACK, spaceAfter=3, leftIndent=16, bulletIndent=4)

CAPTION = ParagraphStyle("CAPTION",
    fontName="Helvetica", fontSize=8.5, leading=12,
    textColor=GREY, alignment=TA_CENTER, spaceAfter=4)

CODE_STYLE = ParagraphStyle("CODE",
    fontName="Courier", fontSize=8.5, leading=12,
    textColor=BLACK, leftIndent=4)

TITLE_MAIN = ParagraphStyle("TITLE_MAIN",
    fontName="Helvetica-Bold", fontSize=30, leading=36,
    textColor=DARK_BLUE, alignment=TA_CENTER, spaceAfter=8)

TITLE_SUB = ParagraphStyle("TITLE_SUB",
    fontName="Helvetica", fontSize=14, leading=20,
    textColor=MID_BLUE, alignment=TA_CENTER, spaceAfter=6)

TITLE_META = ParagraphStyle("TITLE_META",
    fontName="Times-Roman", fontSize=11, leading=16,
    textColor=BLACK, alignment=TA_CENTER, spaceAfter=4)

TOC_H1 = ParagraphStyle("TOC_H1",
    fontName="Helvetica-Bold", fontSize=11, leading=16, textColor=DARK_BLUE)
TOC_H2 = ParagraphStyle("TOC_H2",
    fontName="Times-Roman", fontSize=10, leading=15, textColor=BLACK,
    leftIndent=16)


# ── Helper utilities ───────────────────────────────────────────────────────────

def esc(text: str) -> str:
    """Escape XML special characters for Paragraph markup."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def hr(thickness=0.8, color=MID_BLUE):
    return HRFlowable(width="100%", thickness=thickness, color=color,
                      spaceAfter=6, spaceBefore=4)


def section_header(number: str, title: str) -> list:
    """Return [HRFlowable, Paragraph(title)] for a numbered section heading."""
    return [
        hr(1.2, DARK_BLUE),
        Paragraph(f"{number}.  {title}", H1),
    ]


def sub_header(title: str) -> Paragraph:
    return Paragraph(title, H2)


def sub_sub_header(title: str) -> Paragraph:
    return Paragraph(title, H3)


def para(text: str) -> Paragraph:
    return Paragraph(esc(text), BODY)


def bpara(text: str) -> Paragraph:
    return Paragraph(f"<b>{esc(text)}</b>", BODY_BOLD)


def bullet(text: str) -> Paragraph:
    return Paragraph(f"&#x2022;  {esc(text)}", BULLET)


def code_block(code_text: str, caption: str = "") -> list:
    """Wrap a preformatted code snippet in a grey-background table cell."""
    pre = Preformatted(code_text, CODE_STYLE)
    tbl = Table([[pre]], colWidths=[PAGE_W - 2 * MARGIN])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
        ("BOX",        (0, 0), (-1, -1), 0.6, GREY),
        ("LEFTPADDING",  (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING",   (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 6),
    ]))
    items: list = [tbl]
    if caption:
        items.append(Paragraph(caption, CAPTION))
    items.append(Spacer(1, 4))
    return items


def data_table(headers: list, rows: list, col_widths=None) -> Table:
    """Build a styled table with a blue header row and alternating body rows."""
    usable = PAGE_W - 2 * MARGIN
    if col_widths is None:
        w = usable / len(headers)
        col_widths = [w] * len(headers)

    hdr_cells = [Paragraph(f"<b>{esc(h)}</b>",
                  ParagraphStyle("TH", fontName="Helvetica-Bold", fontSize=9.5,
                                 textColor=WHITE, leading=13)) for h in headers]
    table_data = [hdr_cells]
    for i, row in enumerate(rows):
        bg = ALT_ROW if i % 2 == 0 else WHITE
        styled_row = []
        for cell in row:
            styled_row.append(Paragraph(esc(str(cell)),
                ParagraphStyle("TD", fontName="Times-Roman", fontSize=9.5,
                               leading=13, textColor=BLACK)))
        table_data.append(styled_row)

    tbl = Table(table_data, colWidths=col_widths)
    style_cmds = [
        ("BACKGROUND",  (0, 0), (-1, 0),  DARK_BLUE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [ALT_ROW, WHITE]),
        ("GRID",        (0, 0), (-1, -1), 0.4, colors.Color(0.7, 0.7, 0.8)),
        ("TOPPADDING",  (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING",(0, 0), (-1, -1), 7),
        ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
    ]
    tbl.setStyle(TableStyle(style_cmds))
    return tbl


# ── Page footer ────────────────────────────────────────────────────────────────

def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GREY)
    canvas.drawString(MARGIN, 1.2 * cm, "CareerBuilder — Minor Project Report")
    canvas.drawRightString(PAGE_W - MARGIN, 1.2 * cm, f"Page {doc.page}")
    canvas.setStrokeColor(GREY)
    canvas.setLineWidth(0.4)
    canvas.line(MARGIN, 1.5 * cm, PAGE_W - MARGIN, 1.5 * cm)
    canvas.restoreState()


def _first_page(canvas, doc):
    """Title page has no footer."""
    pass


# ── Document assembly ──────────────────────────────────────────────────────────

def build_story() -> list:
    story = []

    # =========================================================================
    # SECTION 0 — TITLE PAGE
    # =========================================================================
    story.append(Spacer(1, 3.5 * cm))

    # Top accent bar via a thin table
    accent = Table([[""]], colWidths=[PAGE_W - 2 * MARGIN], rowHeights=[6])
    accent.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), DARK_BLUE)]))
    story.append(accent)
    story.append(Spacer(1, 0.6 * cm))

    story.append(Paragraph("CareerBuilder", TITLE_MAIN))
    story.append(Paragraph(
        "AI-Powered Job Matching Platform", TITLE_SUB))
    story.append(Spacer(1, 0.4 * cm))

    accent2 = Table([[""]], colWidths=[PAGE_W - 2 * MARGIN], rowHeights=[3])
    accent2.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), MID_BLUE)]))
    story.append(accent2)

    story.append(Spacer(1, 1.8 * cm))
    story.append(Paragraph("Minor Project Report", TITLE_META))
    story.append(Paragraph("B.Tech Computer Science &amp; Engineering — 6th Semester", TITLE_META))
    story.append(Spacer(1, 1.4 * cm))

    story.append(Paragraph("Submitted By", TITLE_META))
    story.append(Spacer(1, 0.2 * cm))
    team_data = [
        ["Sharan S P", "1CR22CS139"],
        ["Harshad", "1CR22CS073"],
    ]
    team_tbl = Table(team_data, colWidths=[9 * cm, 5 * cm])
    team_tbl.setStyle(TableStyle([
        ("FONTNAME",     (0, 0), (-1, -1), "Times-Roman"),
        ("FONTSIZE",     (0, 0), (-1, -1), 12),
        ("ALIGN",        (0, 0), (-1, -1), "CENTER"),
        ("TEXTCOLOR",    (0, 0), (-1, -1), DARK_BLUE),
        ("TOPPADDING",   (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 4),
    ]))
    story.append(team_tbl)

    story.append(Spacer(1, 1.6 * cm))
    story.append(Paragraph("Department of Computer Science &amp; Engineering", TITLE_META))
    story.append(Paragraph("CMR Institute of Technology, Bengaluru", TITLE_META))
    story.append(Paragraph("Academic Year: 2024 – 2025", TITLE_META))

    story.append(PageBreak())

    # =========================================================================
    # SECTION 1 — ABSTRACT
    # =========================================================================
    story += section_header("1", "Abstract")
    story.append(para(
        "CareerBuilder is a full-stack, AI-powered job matching and career "
        "management platform built for Indian tech professionals. The system "
        "combines transformer-based semantic embeddings (BERT via the "
        "all-MiniLM-L6-v2 model) with spaCy NER skill extraction and a hybrid "
        "scoring algorithm to surface personalised job recommendations with a "
        "precision far beyond keyword matching."
    ))
    story.append(para(
        "The platform exposes a Flask 3.1 REST API consumed by a Next.js 16 "
        "React frontend. Core features include resume upload and parsing, "
        "AI-scored job recommendations, a drag-and-drop Kanban application "
        "tracker, an AI career chatbot (CareerBot) powered by the Groq LLM API "
        "with a four-model fallback chain, skill-gap analysis with recharts "
        "visualisations, a recruiter portal for candidate ranking, Google OAuth "
        "SSO, JWT authentication, and an email-based verification flow."
    ))
    story.append(para(
        "The project demonstrates production-ready architecture and design "
        "patterns including rate limiting, response compression, WAL-mode SQLite "
        "persistence, and comprehensive automated test coverage (86 pytest "
        "tests, 39 Jest tests). A database upgrade to PostgreSQL and proper "
        "CI/CD secrets management are the principal steps required before "
        "actual production deployment."
    ))
    story.append(Spacer(1, 0.3 * cm))

    # =========================================================================
    # SECTION 2 — TABLE OF CONTENTS
    # =========================================================================
    story += section_header("2", "Table of Contents")
    toc_entries = [
        ("1", "Abstract"),
        ("2", "Table of Contents"),
        ("3", "Introduction"),
        ("4", "Technology Stack"),
        ("5", "System Architecture"),
        ("6", "Features Overview"),
        ("7", "Database Design"),
        ("8", "API Documentation"),
        ("9", "Frontend Components"),
        ("10", "Code Snippets"),
        ("11", "Performance Benchmarks"),
        ("12", "How to Run"),
        ("13", "Conclusion"),
    ]
    for num, title in toc_entries:
        story.append(Paragraph(
            f"Section {num} — {title}",
            ParagraphStyle("TOC", fontName="Times-Roman", fontSize=10.5,
                           leading=17, leftIndent=20, textColor=DARK_BLUE)))

    story.append(PageBreak())

    # =========================================================================
    # SECTION 3 — INTRODUCTION
    # =========================================================================
    story += section_header("3", "Introduction")
    story.append(sub_header("3.1  Problem Statement"))
    story.append(para(
        "The Indian tech job market is highly competitive. Job seekers waste "
        "significant time sifting through hundreds of poorly matched listings, "
        "while recruiters struggle to surface qualified candidates from large "
        "applicant pools. Traditional keyword-matching approaches fail to capture "
        "semantic similarity between a candidate's profile and job descriptions — "
        "a Python developer with deep NumPy expertise is undervalued by systems "
        "that simply count the word 'Python'."
    ))

    story.append(sub_header("3.2  Objectives"))
    for obj in [
        "Build a BERT-based semantic matching engine that understands the meaning "
        "of resume text, not just keywords.",
        "Provide personalised, ranked job recommendations with transparent "
        "match scores and skill gap analysis.",
        "Enable recruiters to rank candidates for a specific role using the same "
        "AI engine.",
        "Offer an AI career chatbot (CareerBot) to answer career and resume "
        "questions in real time.",
        "Implement a full application lifecycle tracker (Kanban board) within "
        "the same platform.",
        "Achieve solid automated test coverage and structured logging suitable "
        "for a production-adjacent deployment.",
    ]:
        story.append(bullet(obj))

    story.append(sub_header("3.3  Scope"))
    story.append(para(
        "The project covers end-to-end implementation of the matching engine, "
        "REST API, React frontend, authentication subsystem, and auxiliary "
        "features. It is scoped to a static curated job database (~300 roles) "
        "and an optional live scraping layer for Indeed/Naukri listings. "
        "Payments, mobile apps, and multi-tenant SaaS infrastructure are "
        "explicitly out of scope."
    ))
    story.append(PageBreak())

    # =========================================================================
    # SECTION 4 — TECHNOLOGY STACK
    # =========================================================================
    story += section_header("4", "Technology Stack")

    story.append(sub_header("4.1  Backend"))
    headers4b = ["Library / Tool", "Version", "Purpose"]
    rows4b = [
        ["Python", "3.12", "Primary backend language"],
        ["Flask", "3.1", "REST API framework"],
        ["sentence-transformers", "3.x", "BERT embedding (all-MiniLM-L6-v2)"],
        ["spaCy + en_core_web_sm", "3.8", "Named Entity Recognition for skill extraction"],
        ["scikit-learn", "1.x", "Cosine similarity computation"],
        ["NumPy", "2.x", "Vector arithmetic"],
        ["PyPDF2", "3.x", "PDF resume text extraction"],
        ["PyJWT", "2.x", "JWT creation and verification (HS256, 7-day expiry)"],
        ["google-auth", "2.x", "Google OAuth server-side token verification"],
        ["Flask-Limiter", "3.x", "Rate limiting (per-IP, per-endpoint)"],
        ["Flask-CORS", "4.x", "Cross-origin resource sharing"],
        ["Flask-Compress", "1.x", "Gzip/Brotli response compression"],
        ["Groq Python SDK", "0.x", "LLM API calls for CareerBot"],
        ["SQLite (WAL mode)", "3.x", "Persistent storage (6 tables)"],
        ["python-dotenv", "1.x", "Environment variable loading"],
    ]
    story.append(data_table(headers4b, rows4b, [7*cm, 2.5*cm, 8.2*cm]))
    story.append(Spacer(1, 0.3 * cm))

    story.append(sub_header("4.2  Frontend"))
    headers4f = ["Library / Tool", "Version", "Purpose"]
    rows4f = [
        ["Next.js", "16.2.3", "React meta-framework (App Router)"],
        ["React", "19.2.4", "UI component library"],
        ["TypeScript", "5.x", "Type-safe JavaScript"],
        ["Tailwind CSS", "4.x", "Utility-first CSS framework"],
        ["Framer Motion", "12.x", "Declarative UI animations"],
        ["@dnd-kit", "6.x / 10.x", "Drag-and-drop Kanban board"],
        ["Recharts", "3.x", "Skill gap bar/radar charts"],
        ["Axios", "1.x", "HTTP client with auth interceptor"],
        ["next-auth", "5.0-beta", "Session helpers (complementary to custom JWT)"],
        ["lucide-react", "1.x", "SVG icon library"],
    ]
    story.append(data_table(headers4f, rows4f, [5*cm, 2.8*cm, 9.9*cm]))
    story.append(Spacer(1, 0.3 * cm))

    story.append(sub_header("4.3  Testing & Tooling"))
    rows4t = [
        ["pytest + pytest-cov", "86 backend tests with SQLite in-memory fixtures"],
        ["Jest + ts-jest", "39 frontend tests using @testing-library/react"],
        ["@testing-library/react", "Component-level rendering and interaction tests"],
        ["eslint", "Static analysis on the Next.js frontend"],
        ["cross-env", "Cross-platform environment variable injection for dev server"],
    ]
    story.append(data_table(["Tool", "Purpose"], rows4t, [5*cm, 12.7*cm]))
    story.append(PageBreak())

    # =========================================================================
    # SECTION 5 — SYSTEM ARCHITECTURE
    # =========================================================================
    story += section_header("5", "System Architecture")

    story.append(sub_header("5.1  High-Level Overview"))
    story.append(para(
        "The system follows a classic client-server architecture. The React "
        "frontend runs in the browser and communicates exclusively through the "
        "Flask REST API over HTTP. All business logic, ML inference, and data "
        "persistence live in the backend. There is no server-side rendering of "
        "application data — Next.js is used purely as a client-side SPA builder."
    ))

    arch_rows = [
        ["Browser (React 19 / Next.js 16)",
         "SPA rendering, routing, state management, drag-and-drop, charts"],
        ["Axios HTTP Client",
         "Intercepts every request to attach the JWT (cookie or Bearer header)"],
        ["Flask REST API (port 5000)",
         "25+ endpoints — auth, jobs, upload, recommend, chat, kanban, recruiter"],
        ["ML Engine (model.py)",
         "BERT embedding, spaCy NER, cosine similarity, hybrid scoring"],
        ["Groq LLM API",
         "CareerBot responses via 4-model fallback chain"],
        ["SQLite (WAL mode)",
         "Users, resumes, kanban, notifications, AI conversations, cache"],
        ["Google OAuth",
         "SSO token verification via google-auth library"],
    ]
    story.append(Spacer(1, 0.2 * cm))
    arch_tbl = data_table(["Layer", "Responsibilities"], arch_rows, [6*cm, 11.7*cm])
    story.append(arch_tbl)
    story.append(Spacer(1, 0.4 * cm))

    story.append(sub_header("5.2  Request Lifecycle"))
    for step in [
        "User authenticates (email/password or Google OAuth) — server issues "
        "a signed JWT stored in an HttpOnly cookie.",
        "Frontend Axios interceptor reads the cookie and attaches it as a "
        "Bearer token for every subsequent API call.",
        "The require_auth decorator on protected Flask routes decodes and "
        "validates the JWT, injecting user context into request.user_id.",
        "Resume upload parses the PDF with PyPDF2, extracts skills via spaCy "
        "NER, stores in SQLite, and triggers BERT embedding.",
        "Job recommendation queries the pre-computed embedding matrix, runs "
        "hybrid scoring (70% skill + 30% BERT cosine), and returns ranked jobs.",
        "The CareerBot endpoint forwards the conversation history to Groq, "
        "tries up to four models, and streams the response.",
    ]:
        story.append(bullet(step))

    story.append(sub_header("5.3  ML Pipeline"))
    story.append(para(
        "At Flask startup, all job descriptions are encoded into 384-dimensional "
        "vectors by all-MiniLM-L6-v2 and cached in memory. On each recommendation "
        "request the resume text is similarly encoded (approx. 13 ms on CPU). "
        "Cosine similarity is computed against the cached job matrix via "
        "sklearn.metrics.pairwise.cosine_similarity in a single vectorised call. "
        "The final match score blends 70% skill overlap (Jaccard-like fraction of "
        "job-required skills matched by the resume) with 30% semantic similarity."
    ))
    story.append(PageBreak())

    # =========================================================================
    # SECTION 6 — FEATURES
    # =========================================================================
    story += section_header("6", "Features Overview")

    features = [
        ("Resume Upload & Parsing",
         "Candidates upload a PDF resume. PyPDF2 extracts raw text; spaCy NER "
         "combined with a curated 55-skill lexicon identifies tech skills. "
         "Results are stored in the resumes table."),
        ("AI Job Recommendations",
         "BERT semantic embeddings + skill-overlap scoring rank the full job "
         "pool. Each recommendation card shows the match score (0-100%), "
         "matched skills, and missing skills with colour-coded severity rings."),
        ("Skill Gap Analysis",
         "A dedicated page visualises matched vs. missing skills for each "
         "recommended job using a Recharts bar chart, helping candidates "
         "prioritise upskilling."),
        ("CareerBot (AI Chatbot)",
         "A floating chat widget powered by the Groq API with a four-model "
         "fallback chain. Conversation history is persisted in the "
         "ai_conversations table for context-aware follow-ups."),
        ("Kanban Application Tracker",
         "A drag-and-drop board (@dnd-kit) with five swimlanes: Saved, Applied, "
         "Interviewing, Offered, Rejected. Cards are persisted in the "
         "kanban_cards table."),
        ("Recruiter Portal",
         "Recruiters post job requirements; the ML engine ranks all candidates "
         "with an uploaded resume using a 90/10 skill/semantic weighting tuned "
         "for hiring precision."),
        ("Authentication",
         "Email/password registration with email verification (SMTP), "
         "Google OAuth SSO, JWT HttpOnly cookies, and a password-reset flow "
         "with 15-minute expiry tokens."),
        ("Live Job Scraping",
         "Optional scraper (scraper.py) fetches fresh listings from Indeed and "
         "Naukri using BeautifulSoup; results are cached in scraped_jobs.json "
         "keyed by search keyword."),
        ("Notifications",
         "Server-side push of alerts (new match, application update) stored in "
         "the notifications table and surfaced via the /api/notifications "
         "endpoint."),
        ("Rate Limiting & Compression",
         "Flask-Limiter protects sensitive endpoints; Flask-Compress applies "
         "Gzip/Brotli to JSON responses, reducing payload size by ~70%."),
    ]

    for title, desc in features:
        story.append(sub_sub_header(title))
        story.append(para(desc))

    story.append(PageBreak())

    # =========================================================================
    # SECTION 7 — DATABASE DESIGN
    # =========================================================================
    story += section_header("7", "Database Design")
    story.append(para(
        "CareerBuilder uses SQLite 3 with WAL (Write-Ahead Logging) mode for "
        "concurrent read performance. The schema consists of six tables:"
    ))

    db_tables = [
        ("users",
         "id, name, email (UNIQUE), password_hash, google_id, role, "
         "is_verified, verified, created_at",
         "Core account table. role is NULL until the user chooses "
         "'job_seeker' or 'recruiter' via the role-selection screen."),
        ("resumes",
         "id, user_id (FK users), resume_text, skills_json, uploaded_at",
         "Stores extracted plain text and the JSON array of identified "
         "skills for each uploaded PDF."),
        ("kanban_cards",
         "id, user_id (FK users), job_id, company, title, status, "
         "applied_date, notes, created_at",
         "One row per tracked job application. status is one of: saved, "
         "applied, interviewing, offered, rejected."),
        ("notifications",
         "id, user_id (FK users), message, is_read, created_at",
         "Server-generated alerts delivered to the candidate's notification "
         "centre."),
        ("ai_conversations",
         "id, user_id (FK users), role ('user'/'assistant'), "
         "content, created_at",
         "Conversation history for CareerBot, used to maintain multi-turn "
         "context across sessions."),
        ("recommendation_cache",
         "id, user_id (FK users), cache_key, result_json, created_at",
         "Caches the ranked job list to avoid re-running the ML pipeline "
         "for unchanged resumes."),
    ]

    story.append(Spacer(1, 0.2 * cm))
    for tname, columns, purpose in db_tables:
        story.append(sub_sub_header(f"Table: {tname}"))
        tbl = data_table(
            ["Column(s)", "Purpose"],
            [[columns, purpose]],
            [7.5 * cm, 10.2 * cm]
        )
        story.append(tbl)
        story.append(Spacer(1, 0.15 * cm))

    story.append(Spacer(1, 0.3 * cm))
    story.append(sub_header("7.1  Migration Strategy"))
    story.append(para(
        "The migrate_db() function in auth.py applies schema changes at Flask "
        "startup using ALTER TABLE ... ADD COLUMN IF NOT EXISTS where supported, "
        "with a try/except fallback for older SQLite versions. This allows the "
        "application to self-migrate an existing database without a separate "
        "migration runner."
    ))
    story.append(PageBreak())

    # =========================================================================
    # SECTION 8 — API DOCUMENTATION
    # =========================================================================
    story += section_header("8", "API Documentation")
    story.append(para(
        "All endpoints return JSON. Authenticated endpoints require a valid JWT "
        "in the auth_token HttpOnly cookie or an Authorization: Bearer <token> "
        "header. Rate limits are noted per endpoint."
    ))

    api_sections = [
        ("Authentication Endpoints", [
            ("POST", "/api/register",
             "Register a new user. Rate limit: 5/min. "
             "Body: {name, email, password}. Returns JWT cookie."),
            ("POST", "/api/login",
             "Email/password login. Rate limit: 10/min. "
             "Returns JWT cookie + user profile."),
            ("POST", "/api/logout",
             "Clears the auth_token cookie."),
            ("POST", "/api/google-login",
             "Google OAuth SSO. Body: {token} (Google ID token). "
             "Returns JWT cookie."),
            ("POST", "/api/request-password-reset",
             "Sends a password-reset email with a 15-minute token."),
            ("POST", "/api/reset-password",
             "Validates the reset token and updates the password hash."),
            ("GET",  "/api/verify-email/<token>",
             "Confirms the user's email address via a link sent during "
             "registration."),
            ("POST", "/api/set-role",
             "Sets the authenticated user's role to 'job_seeker' or "
             "'recruiter'. Auth required."),
            ("GET",  "/api/me",
             "Returns the current user's profile. Auth required."),
        ]),
        ("Resume & Recommendation Endpoints", [
            ("POST", "/api/upload",
             "Uploads a PDF resume. Parses text, extracts skills, stores "
             "in resumes table. Auth required. Rate limit: 10/hour."),
            ("GET",  "/api/recommend",
             "Returns ranked job recommendations for the authenticated "
             "user's latest resume. Uses hybrid BERT + skill scoring. "
             "Auth required. Rate limit: 30/min."),
            ("GET",  "/api/skills",
             "Returns the extracted skill list from the user's latest "
             "resume. Auth required."),
        ]),
        ("Kanban / Tracker Endpoints", [
            ("GET",  "/api/kanban",
             "Returns all kanban cards for the authenticated user."),
            ("POST", "/api/kanban",
             "Adds a new card. Body: {job_id, company, title, status}."),
            ("PUT",  "/api/kanban/<card_id>",
             "Moves a card to a new swimlane. Body: {status}."),
            ("DELETE", "/api/kanban/<card_id>",
             "Removes a card from the board."),
        ]),
        ("AI Chat Endpoint", [
            ("POST", "/api/chat",
             "Sends a message to CareerBot. Body: {message}. "
             "Returns {reply}. Auth required. Rate limit: 20/min. "
             "Uses Groq API with 4-model fallback."),
        ]),
        ("Recruiter Endpoints", [
            ("POST", "/api/recruiter/rank-candidates",
             "Ranks all candidates for a given job description. "
             "Auth required (role: recruiter). Body: {job_description}."),
            ("GET",  "/api/recruiter/candidates",
             "Lists all candidates with uploaded resumes. Auth required "
             "(role: recruiter)."),
        ]),
        ("Notification & Utility Endpoints", [
            ("GET",  "/api/notifications",
             "Returns unread notifications for the authenticated user."),
            ("POST", "/api/notifications/<id>/read",
             "Marks a notification as read."),
            ("GET",  "/api/jobs",
             "Returns the full static job listing (no auth required)."),
            ("GET",  "/api/health",
             "Health check endpoint. Returns {status: ok}."),
        ]),
    ]

    for section_name, endpoints in api_sections:
        story.append(sub_header(section_name))
        ep_rows = [[m, p, d] for m, p, d in endpoints]
        story.append(data_table(
            ["Method", "Endpoint", "Description"],
            ep_rows,
            [1.8 * cm, 5.5 * cm, 10.4 * cm]
        ))
        story.append(Spacer(1, 0.25 * cm))

    story.append(PageBreak())

    # =========================================================================
    # SECTION 9 — FRONTEND COMPONENTS
    # =========================================================================
    story += section_header("9", "Frontend Components")

    story.append(sub_header("9.1  Page Structure (Next.js App Router)"))
    pages = [
        ("/", "Landing page with hero section, feature highlights, and CTA."),
        ("/login", "Email/password login form with Google OAuth button."),
        ("/register", "Registration form with client-side validation."),
        ("/select-role", "Role-selection screen (job_seeker / recruiter)."),
        ("/upload", "Resume PDF upload with drag-and-drop zone."),
        ("/dashboard", "Main candidate dashboard with recommendation cards, "
         "match scores, and skill gap chart."),
        ("/jobs", "Browse full job listings with search/filter."),
        ("/tracker", "Kanban drag-and-drop application tracker."),
        ("/skill-gap", "Skill gap analysis page with recharts visualisations."),
        ("/profile", "User profile and resume management."),
        ("/recruiter", "Recruiter portal: candidate ranking and job postings."),
        ("/notifications", "Notification centre."),
        ("/forgot-password", "Initiates the password-reset email flow."),
        ("/reset-password", "Token-validated password reset form."),
        ("/verify-email", "Email verification confirmation page."),
        ("/unauthorized", "Shown when a user accesses a restricted route."),
    ]
    story.append(data_table(["Route", "Description"], pages, [4*cm, 13.7*cm]))
    story.append(Spacer(1, 0.4 * cm))

    story.append(sub_header("9.2  Key Reusable Components"))
    components = [
        ("JobCard.tsx",
         "Renders a single recommendation card with match-score ring (colour "
         "coded: green >=70%, orange 40-69%, red <40%), matched/missing skills "
         "badges, bookmark toggle, and company review tooltip."),
        ("Chatbot.tsx",
         "Floating chat widget with open/close toggle, scrollable message "
         "history, and Enter-to-send input. Calls /api/chat via Axios. "
         "Persists conversation across navigations."),
        ("AuthGuard.tsx",
         "HOC that reads the user session, redirects unauthenticated users "
         "to /login, and enforces role-based access (job_seeker / recruiter)."),
        ("Navbar.tsx",
         "Responsive navigation bar with role-aware links, notification "
         "badge, and logout button."),
        ("AuthSync.tsx",
         "Client component that syncs the NextAuth session with the custom "
         "JWT cookie on page load."),
        ("Toast.tsx",
         "Lightweight toast notification system used across the application "
         "for success/error feedback."),
    ]
    for name, desc in components:
        story.append(sub_sub_header(name))
        story.append(para(desc))

    story.append(sub_header("9.3  State Management"))
    story.append(para(
        "The application uses React's built-in useState and useEffect hooks "
        "for local component state. There is no global state library (Redux, "
        "Zustand) — shared data is fetched per-page on mount via Axios and "
        "cached in component state. The Axios instance in lib/api.ts is "
        "configured with the base URL from the environment and attaches "
        "credentials (withCredentials: true) to every request so the HttpOnly "
        "cookie is forwarded automatically."
    ))
    story.append(PageBreak())

    # =========================================================================
    # SECTION 10 — CODE SNIPPETS
    # =========================================================================
    story += section_header("10", "Code Snippets")

    # ── Snippet 1 ──
    story.append(sub_header("10.1  spaCy NER Skill Extraction (model.py)"))
    story.append(para(
        "The extract_skills function first normalises the input (lowercasing "
        "and synonym expansion), then passes it through the en_core_web_sm "
        "spaCy model. Entity spans and individual non-stop tokens are collected "
        "as candidates and matched against a 55-term skill lexicon via "
        "whole-word regular expressions."
    ))
    snippet1 = (
        "def extract_skills(text: str) -> list[str]:\n"
        "    normalised = normalize_text(text)\n"
        "    nlp = _get_spacy_nlp()        # lazy-loads en_core_web_sm once\n"
        "    doc = nlp(normalised)\n"
        "\n"
        "    candidate_spans: set[str] = {normalised}   # multi-word catch-all\n"
        "    for ent in doc.ents:\n"
        "        candidate_spans.add(ent.text.lower().strip())\n"
        "    for token in doc:\n"
        "        if not token.is_stop and not token.is_punct and len(token.text) > 1:\n"
        "            candidate_spans.add(token.text.lower().strip())\n"
        "            candidate_spans.add(token.lemma_.lower().strip())\n"
        "\n"
        "    found: set[str] = set()\n"
        "    for skill in _SKILLS:\n"
        "        pattern = re.escape(skill).replace(r'\\\\.',  r'[.\\\\s]+')\n"
        "        regex   = re.compile(rf'(?<![a-z0-9]){pattern}(?![a-z0-9])')\n"
        "        if any(regex.search(span) for span in candidate_spans):\n"
        "            found.add(skill)\n"
        "    return [\n"
        "        skill.upper() if len(skill) <= 3 else skill.title()\n"
        "        for skill in sorted(found)\n"
        "    ]"
    )
    story += code_block(snippet1, "Listing 1: extract_skills() — backend/model.py")

    # ── Snippet 2 ──
    story.append(sub_header("10.2  Hybrid Scoring Algorithm (model.py)"))
    story.append(para(
        "calculate_match_score combines a lexical skill-coverage fraction "
        "(70% weight) with BERT cosine similarity (30% weight), returning "
        "an integer percentage score that is displayed on each job card."
    ))
    snippet2 = (
        "def calculate_match_score(\n"
        "    resume_skills: list[str],\n"
        "    job_skills: list[str],\n"
        "    resume_embedding: np.ndarray,\n"
        "    job_embedding: np.ndarray,\n"
        ") -> int:\n"
        "    \"\"\"Hybrid score: 70% skill overlap + 30% BERT cosine -> 0-100.\"\"\"\n"
        "    if job_skills:\n"
        "        resume_set = {s.lower().strip() for s in resume_skills}\n"
        "        job_set    = {s.lower().strip() for s in job_skills}\n"
        "        skill_score = len(resume_set & job_set) / len(job_set)\n"
        "    else:\n"
        "        skill_score = 0.0\n"
        "\n"
        "    r = np.array(resume_embedding).reshape(1, -1)\n"
        "    j = np.array(job_embedding).reshape(1, -1)\n"
        "    bert_score = max(0.0, float(cosine_similarity(r, j)[0][0]))\n"
        "\n"
        "    hybrid = (0.70 * skill_score) + (0.30 * bert_score)\n"
        "    return round(hybrid * 100)"
    )
    story += code_block(snippet2, "Listing 2: calculate_match_score() — backend/model.py")

    # ── Snippet 3 ──
    story.append(sub_header("10.3  JWT require_auth Decorator (auth.py)"))
    story.append(para(
        "require_auth is a Flask decorator that checks for a valid JWT in "
        "the HttpOnly cookie (primary) or the Authorization Bearer header "
        "(fallback for API clients). Decoded claims are attached directly to "
        "the Flask request object for downstream handlers."
    ))
    snippet3 = (
        "def require_auth(f: Callable) -> Callable:\n"
        "    @wraps(f)\n"
        "    def decorated(*args, **kwargs):\n"
        "        token = request.cookies.get('auth_token', '')\n"
        "        if not token:\n"
        "            auth_header = request.headers.get('Authorization', '')\n"
        "            token = auth_header.replace('Bearer ', '').strip()\n"
        "        if not token:\n"
        "            return jsonify({'error': 'Unauthorized'}), 401\n"
        "        try:\n"
        "            payload = jwt.decode(token, _JWT_SECRET,\n"
        "                                  algorithms=[_JWT_ALGO])\n"
        "            request.user_id    = payload['user_id']\n"
        "            request.user_email = payload.get('email', '')\n"
        "            request.user_role  = payload.get('role')\n"
        "        except jwt.ExpiredSignatureError:\n"
        "            return jsonify({'error': 'Token expired'}), 401\n"
        "        except jwt.InvalidTokenError:\n"
        "            return jsonify({'error': 'Invalid token'}), 401\n"
        "        return f(*args, **kwargs)\n"
        "    return decorated"
    )
    story += code_block(snippet3, "Listing 3: require_auth decorator — backend/auth.py")

    # ── Snippet 4 ──
    story.append(sub_header("10.4  Groq Multi-Model Fallback — /api/chat (app.py)"))
    story.append(para(
        "CareerBot cycles through four Groq models in sequence. If the "
        "preferred model returns a rate-limit error or fails, the next model "
        "in the fallback chain is tried automatically, guaranteeing high "
        "availability for the chat feature."
    ))
    snippet4 = (
        "_GROQ_MODELS = [\n"
        "    'llama-3.1-8b-instant',   # preferred: fastest\n"
        "    'gemma2-9b-it',\n"
        "    'llama3-8b-8192',\n"
        "    'mixtral-8x7b-32768',\n"
        "]\n"
        "\n"
        "# Inside the /api/chat route handler:\n"
        "last_err = None\n"
        "for model_id in _GROQ_MODELS:\n"
        "    try:\n"
        "        from groq import Groq\n"
        "        client = Groq(api_key=_GROQ_KEY)\n"
        "        resp = client.chat.completions.create(\n"
        "            model=model_id,\n"
        "            messages=[{'role': 'system', 'content': _CHAT_SYSTEM_PROMPT}]\n"
        "                     + history\n"
        "                     + [{'role': 'user', 'content': user_msg}],\n"
        "            max_tokens=512,\n"
        "        )\n"
        "        reply = resp.choices[0].message.content\n"
        "        break                              # success — exit fallback loop\n"
        "    except Exception as exc:\n"
        "        last_err = exc\n"
        "        log.warning('Groq model %s failed: %s', model_id, exc)\n"
        "else:\n"
        "    return jsonify({'error': str(last_err)}), 503"
    )
    story += code_block(snippet4, "Listing 4: Groq 4-model fallback — backend/app.py")

    # ── Snippet 5 ──
    story.append(sub_header("10.5  CareerBot React Component — sendMessage (Chatbot.tsx)"))
    story.append(para(
        "The sendMessage function in Chatbot.tsx appends the user message "
        "optimistically, calls the Flask /api/chat endpoint via Axios, and "
        "appends the bot reply. The scrollIntoView call ensures the newest "
        "message is always visible."
    ))
    snippet5 = (
        "const sendMessage = async () => {\n"
        "  if (!input.trim() || loading) return;\n"
        "  const userMsg: Message = { role: 'user', content: input.trim() };\n"
        "  setMessages(prev => [...prev, userMsg]);\n"
        "  setInput('');\n"
        "  setLoading(true);\n"
        "  try {\n"
        "    const res = await api.post('/api/chat', { message: userMsg.content });\n"
        "    const reply = res.data?.data?.reply ?? 'Sorry, no response.';\n"
        "    setMessages(prev => [...prev, { role: 'assistant', content: reply }]);\n"
        "  } catch {\n"
        "    setMessages(prev => [\n"
        "      ...prev,\n"
        "      { role: 'assistant', content: 'Error — please try again.' },\n"
        "    ]);\n"
        "  } finally {\n"
        "    setLoading(false);\n"
        "    setTimeout(() => bottomRef.current?.scrollIntoView(\n"
        "      { behavior: 'smooth' }), 50);\n"
        "  }\n"
        "};"
    )
    story += code_block(snippet5, "Listing 5: sendMessage() — src/components/Chatbot.tsx")
    story.append(PageBreak())

    # =========================================================================
    # SECTION 11 — PERFORMANCE BENCHMARKS
    # =========================================================================
    story += section_header("11", "Performance Benchmarks")
    story.append(para(
        "Benchmarks were run using benchmark.py in the backend directory on a "
        "development laptop (Intel Core i5, 16 GB RAM, CPU-only inference) "
        "with 5 iterations per operation. Pre-computed job embeddings are "
        "excluded from per-request timings as they are a one-time startup cost."
    ))

    bench_rows = [
        ["BERT resume embedding",
         "all-MiniLM-L6-v2, single resume text, CPU",
         "~13 ms"],
        ["Job ranking — 300 jobs",
         "Cosine similarity (vectorised) + skill scoring",
         "~7 ms"],
        ["Job ranking — 10,000 jobs",
         "Same pipeline scaled to 10 K entries",
         "~7,700 ms"],
        ["PDF resume parsing",
         "PyPDF2, 1-page in-memory PDF",
         "~2 ms"],
        ["spaCy NER (per text)",
         "en_core_web_sm, single resume string",
         "~8 ms"],
        ["API response (end-to-end)",
         "/api/recommend with cached embeddings",
         "~30 ms"],
    ]
    story.append(Spacer(1, 0.2 * cm))
    story.append(data_table(
        ["Operation", "Notes", "Avg Time"],
        bench_rows,
        [4.5 * cm, 8.5 * cm, 2.5 * cm]
    ))
    story.append(Spacer(1, 0.3 * cm))
    story.append(para(
        "Key observation: the skill-scoring inner loop (extract_skills called "
        "per job) dominates at scale. For the current static 300-job pool this "
        "is negligible (~7 ms). For 10 K jobs the loop cost is ~7.7 seconds. "
        "The practical mitigation is pre-computing job skill arrays at startup, "
        "which the production init_job_embeddings() function already does for "
        "BERT vectors — extending it to cache skill arrays would bring 10 K "
        "ranking to under 200 ms."
    ))
    story.append(PageBreak())

    # =========================================================================
    # SECTION 12 — HOW TO RUN
    # =========================================================================
    story += section_header("12", "How to Run")

    story.append(sub_header("12.1  Prerequisites"))
    for req in [
        "Python 3.12+ with pip",
        "Node.js 20+ with npm",
        "Git",
        "A Groq API key (free tier at console.groq.com)",
        "Optional: Google OAuth client credentials for SSO",
    ]:
        story.append(bullet(req))

    story.append(sub_header("12.2  Backend Setup"))
    backend_steps = (
        "# 1. Create and activate a virtual environment\n"
        "cd backend\n"
        "python -m venv venv\n"
        "venv\\Scripts\\activate          # Windows\n"
        "# source venv/bin/activate      # macOS / Linux\n"
        "\n"
        "# 2. Install Python dependencies\n"
        "pip install -r requirements.txt\n"
        "\n"
        "# 3. Download the spaCy language model\n"
        "python -m spacy download en_core_web_sm\n"
        "\n"
        "# 4. Configure environment variables\n"
        "cp .env.example .env\n"
        "# Edit .env and fill in GROQ_API_KEY, JWT_SECRET, etc.\n"
        "\n"
        "# 5. Start the Flask development server\n"
        "python app.py"
    )
    story += code_block(backend_steps, "Backend setup commands")

    story.append(sub_header("12.3  Frontend Setup"))
    frontend_steps = (
        "# From the project root (one level above backend/)\n"
        "npm install\n"
        "\n"
        "# Create the Next.js environment file\n"
        "# NEXT_PUBLIC_API_URL=http://localhost:5000\n"
        "# AUTH_SECRET=<any random string>\n"
        "\n"
        "# Start the Next.js development server\n"
        "npm run dev\n"
        "\n"
        "# The app is available at http://localhost:3000"
    )
    story += code_block(frontend_steps, "Frontend setup commands")

    story.append(sub_header("12.4  Running Tests"))
    test_steps = (
        "# Backend tests (from backend/ with venv active)\n"
        "pytest tests/ -v --tb=short\n"
        "\n"
        "# Frontend tests (from project root)\n"
        "npm test -- --watchAll=false"
    )
    story += code_block(test_steps, "Test execution commands")

    story.append(sub_header("12.5  Environment Variables Reference"))
    env_rows = [
        ["GROQ_API_KEY", "Required", "API key for CareerBot LLM calls (Groq)"],
        ["JWT_SECRET", "Required", ">=32-char secret for JWT signing"],
        ["GOOGLE_CLIENT_ID", "Optional", "Enables Google OAuth SSO"],
        ["SMTP_USER", "Optional", "Gmail address for verification emails"],
        ["SMTP_PASS", "Optional", "Gmail App Password (not your login password)"],
        ["FRONTEND_URL", "Optional", "CORS origin; defaults to http://localhost:3000"],
        ["SCRAPER_ENABLED", "Optional", "Set 'true' to enable live job scraping"],
    ]
    story.append(data_table(
        ["Variable", "Required", "Description"],
        env_rows,
        [4.5 * cm, 2.2 * cm, 11.0 * cm]
    ))
    story.append(PageBreak())

    # =========================================================================
    # SECTION 13 — CONCLUSION
    # =========================================================================
    story += section_header("13", "Conclusion")
    story.append(para(
        "CareerBuilder successfully demonstrates how transformer-based NLP can "
        "be integrated into a real-world web application to deliver measurably "
        "better job matching than keyword search. The hybrid scoring model — "
        "combining BERT semantic embeddings with structured skill-overlap scoring "
        "— produces intuitive, explainable match scores that guide both candidates "
        "and recruiters."
    ))
    story.append(para(
        "The project satisfies all five of its original objectives: a working "
        "BERT recommendation engine, a role-based recruiter portal, an AI "
        "chatbot with LLM fallback resilience, a Kanban application tracker, "
        "and solid automated test coverage. The architecture follows industry "
        "best practices (JWT auth, rate limiting, WAL SQLite, CI-friendly env "
        "vars) and is production-ready in design, requiring only a database "
        "upgrade to PostgreSQL and CI/CD secret injection for actual deployment."
    ))
    story.append(para(
        "The key technical insight gained is that spaCy NER improves skill "
        "extraction recall over pure regex by surfacing entity spans that raw "
        "pattern matching would miss, while synonym normalisation prevents "
        "duplicate matches. Benchmarks confirm that the ML pipeline introduces "
        "only ~20-30 ms of latency for the production-sized job pool, well "
        "within acceptable response-time budgets."
    ))

    story.append(sub_header("Future Work"))
    future = [
        "Migrate SQLite to PostgreSQL for concurrent write scalability.",
        "Add vector search (pgvector / Faiss) to replace the in-memory cosine "
        "similarity loop for pools beyond 10 K jobs.",
        "Fine-tune the all-MiniLM-L6-v2 model on Indian tech job descriptions "
        "to improve domain-specific ranking.",
        "Implement real-time job scraping with a Celery + Redis task queue.",
        "Build a mobile companion app (React Native) consuming the existing "
        "REST API.",
        "Add CI/CD pipeline (GitHub Actions) with automated deployment to a "
        "cloud provider.",
    ]
    for f in future:
        story.append(bullet(f))

    story.append(Spacer(1, 0.6 * cm))
    story.append(hr(1.0, DARK_BLUE))
    story.append(Paragraph(
        "CareerBuilder Minor Project  |  B.Tech CSE 6th Semester  |  2024 - 2025",
        ParagraphStyle("FOOTER_END", fontName="Helvetica", fontSize=9,
                       leading=14, textColor=GREY, alignment=TA_CENTER,
                       spaceBefore=8)
    ))

    return story


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    output_path = os.path.join(os.path.dirname(__file__), "project_report.pdf")
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=2.0 * cm,
        title="CareerBuilder — Minor Project Report",
        author="Sharan S P, Harshad",
        subject="AI-Powered Job Matching Platform",
    )

    story = build_story()

    doc.build(
        story,
        onFirstPage=_first_page,
        onLaterPages=_footer,
    )
    print(f"PDF saved to: {output_path}")
    print(f"File size:    {os.path.getsize(output_path) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
