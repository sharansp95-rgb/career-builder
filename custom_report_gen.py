import os
import json
import reportlab
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, HRFlowable

def escape(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def generate():
    output_path = os.path.abspath("project_report.pdf")
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=72, leftMargin=72,
        topMargin=72, bottomMargin=72
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleStyle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=24, spaceAfter=20, textColor=colors.darkblue)
    h1_style = ParagraphStyle("H1Style", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=18, spaceBefore=15, spaceAfter=10, textColor=colors.darkblue)
    h2_style = ParagraphStyle("H2Style", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=14, spaceBefore=10, spaceAfter=5, textColor=colors.darkcyan)
    normal_style = ParagraphStyle("NormalStyle", parent=styles["Normal"], fontName="Helvetica", fontSize=11, spaceAfter=8, leading=14)
    code_style = ParagraphStyle("CodeStyle", parent=styles["Code"], fontName="Courier", fontSize=10, spaceAfter=8, backColor=colors.whitesmoke, leftIndent=10)
    bullet_style = ParagraphStyle("BulletStyle", parent=styles["Normal"], fontName="Helvetica", fontSize=11, spaceAfter=6, leftIndent=20, bulletIndent=10, leading=14)

    story = []

    # 1. Title Page
    story.append(Spacer(1, 100))
    story.append(Paragraph("CareerBuilder - AI Job Matching Platform", title_style))
    story.append(Spacer(1, 20))
    story.append(Paragraph("<b>Name:</b> Sharan S P & Harshad", normal_style))
    story.append(Paragraph("<b>College Name:</b> CMR Institute of Technology, Bengaluru", normal_style))
    story.append(Paragraph("<b>Course:</b> Web Technology - Minor Project", normal_style))
    story.append(Paragraph("<b>Semester:</b> 6th Sem", normal_style))
    story.append(Paragraph("<b>Date:</b> May 2026", normal_style))
    story.append(PageBreak())

    # 2. Table of Contents
    story.append(Paragraph("2. Table of Contents", h1_style))
    toc = [
        "1. Title Page",
        "2. Table of Contents",
        "3. Project Overview",
        "4. Tech Stack",
        "5. Project Structure",
        "6. Features",
        "7. How It Works",
        "8. Pages / Routes",
        "9. Database Schema",
        "10. Setup & Installation",
        "11. Screenshots / UI Description",
        "12. Conclusion"
    ]
    for item in toc:
        story.append(Paragraph(item, normal_style))
    story.append(PageBreak())

    # 3. Project Overview
    story.append(Paragraph("3. Project Overview", h1_style))
    story.append(Paragraph(escape("CareerBuilder is a modern, AI-powered dual-sided platform tailored for tech professionals in India. It redefines the hiring process by matching job seekers with ideal roles using semantic text analysis and machine learning, moving beyond traditional keyword-based applicant tracking systems."), normal_style))
    story.append(Paragraph("<b>Target Users:</b> Job seekers looking for tailored role recommendations and recruiters searching for semantically matched candidates.", normal_style))
    story.append(Spacer(1, 10))

    # 4. Tech Stack
    story.append(Paragraph("4. Tech Stack", h1_style))
    story.append(Paragraph("<b>Frontend:</b> Next.js 16 (App Router), React 19, Tailwind CSS v4, Framer Motion, @dnd-kit/core, Recharts", normal_style))
    story.append(Paragraph("<b>Backend:</b> Python 3.12, Flask, SQLite3", normal_style))
    story.append(Paragraph("<b>Machine Learning / AI:</b> Sentence-Transformers (all-MiniLM-L6-v2), Scikit-learn, spaCy, PyPDF2, Groq API (Llama 3 / Gemma / Mixtral)", normal_style))
    story.append(Paragraph("<b>Authentication & Tools:</b> JWT Auth, Google OAuth SSO, PyJWT, Axios, pytest, Jest", normal_style))
    story.append(Spacer(1, 10))

    # 5. Project Structure
    story.append(Paragraph("5. Project Structure", h1_style))
    structure = [
        "<b>/backend/</b> - Flask API Backend.",
        "<b>/backend/app.py</b> - Main application routes.",
        "<b>/backend/auth.py</b> - Auth, JWT, DB migrations.",
        "<b>/backend/model.py</b> - AI matching & BERT model logic.",
        "<b>/backend/scraper.py</b> - Live job scraping utilities.",
        "<b>/src/</b> - Next.js Frontend.",
        "<b>/src/app/</b> - Application Routes (dashboard, recruiter, jobs, etc.).",
        "<b>/src/components/</b> - Reusable UI (Chatbot, Navbar, JobCard).",
        "<b>/src/lib/</b> - Utilities & API proxies.",
        "<b>package.json</b> - Frontend dependencies and scripts.",
        "<b>requirements.txt</b> - Backend dependencies."
    ]
    for item in structure:
        story.append(Paragraph("• " + item, bullet_style))
    story.append(Spacer(1, 10))

    # 6. Features
    story.append(Paragraph("6. Features", h1_style))
    features = [
        "<b>Smart Resume Parsing:</b> Upload a PDF resume and extract experience and skills.",
        "<b>AI-Driven Job Matching:</b> Highly accurate job recommendations ranked (0-100) based on semantic similarity.",
        "<b>Application Tracker (Kanban):</b> Organize job search with a drag-and-drop Kanban board.",
        "<b>Skill Gap Analysis:</b> Interactive data visualization highlighting missing skills.",
        "<b>CareerBot Assistant:</b> Integrated AI Chatbot powered by Groq to answer career questions.",
        "<b>AI Candidate Sourcing:</b> Recruiters can rank the platform's database by semantic relevance.",
        "<b>One-Click Shortlisting:</b> Automated emails and notifications for candidates."
    ]
    for f in features:
        story.append(Paragraph("• " + f, bullet_style))
    story.append(Spacer(1, 10))

    # 7. How It Works
    story.append(Paragraph("7. How It Works", h1_style))
    story.append(Paragraph(escape("The architecture follows a decoupled client-server model. The Next.js frontend calls the Flask API for all operations. Authentication is handled using secure HttpOnly JWT cookies. The ML matching engine encodes resumes and job descriptions using BERT embeddings. A hybrid scoring model combines semantic cosine similarity (30%) with a skill coverage fraction (70%) for extreme accuracy. The database uses SQLite in WAL mode for performant concurrency."), normal_style))
    story.append(Spacer(1, 10))

    # 8. Pages / Routes
    story.append(Paragraph("8. Pages / Routes", h1_style))
    routes = [
        "<b>/</b> - Landing page with hero section.",
        "<b>/login</b> - Email/password login and Google OAuth.",
        "<b>/register</b> - User registration flow.",
        "<b>/dashboard</b> - Job seeker dashboard with recommended roles.",
        "<b>/tracker</b> - Kanban board for job applications.",
        "<b>/skill-gap</b> - Visualization of skill overlap vs. requirements.",
        "<b>/recruiter</b> - Recruiter dashboard to rank candidates.",
        "<b>/api/recommend</b> - Backend route to fetch AI match scores.",
        "<b>/api/chat</b> - Backend route to interface with Groq LLM."
    ]
    for r in routes:
        story.append(Paragraph("• " + r, bullet_style))
    story.append(Spacer(1, 10))

    # 9. Database Schema
    story.append(Paragraph("9. Database Schema", h1_style))
    schema = [
        "<b>users</b> - id, name, email, password_hash, role, etc.",
        "<b>resumes</b> - id, user_id, resume_text, skills_json, uploaded_at.",
        "<b>kanban_cards</b> - id, user_id, job_id, company, title, status.",
        "<b>notifications</b> - id, user_id, message, is_read.",
        "<b>ai_conversations</b> - id, user_id, role, content (for Chatbot context).",
        "<b>recommendation_cache</b> - id, user_id, cache_key, result_json."
    ]
    for s in schema:
        story.append(Paragraph("• " + escape(s), bullet_style))
    story.append(Spacer(1, 10))

    # 10. Setup & Installation
    story.append(Paragraph("10. Setup & Installation", h1_style))
    story.append(Paragraph("<b>Backend:</b>", h2_style))
    story.append(Paragraph(escape("1. cd backend && python -m venv venv && source venv/bin/activate"), code_style))
    story.append(Paragraph(escape("2. pip install -r requirements.txt"), code_style))
    story.append(Paragraph(escape("3. python -m spacy download en_core_web_sm"), code_style))
    story.append(Paragraph(escape("4. Configure .env with GROQ_API_KEY and JWT_SECRET"), code_style))
    story.append(Paragraph(escape("5. flask run --port=5000"), code_style))
    story.append(Paragraph("<b>Frontend:</b>", h2_style))
    story.append(Paragraph(escape("1. npm install"), code_style))
    story.append(Paragraph(escape("2. Set NEXT_PUBLIC_API_URL=http://localhost:5000/api in .env.local"), code_style))
    story.append(Paragraph(escape("3. npm run dev"), code_style))
    story.append(Spacer(1, 10))

    # 11. Screenshots / UI Description
    story.append(Paragraph("11. Screenshots / UI Description", h1_style))
    story.append(Paragraph("<b>Landing Page:</b> Modern hero section with animated elements (Framer Motion) and a clear call to action.", normal_style))
    story.append(Paragraph("<b>Dashboard:</b> Grid of JobCards showing match scores in color-coded rings (Green for >70%), alongside skill badges.", normal_style))
    story.append(Paragraph("<b>Kanban Tracker:</b> A multi-column drag-and-drop interface powered by @dnd-kit to move cards between 'Saved', 'Applied', and 'Interview'.", normal_style))
    story.append(Paragraph("<b>Skill Gap:</b> Responsive Recharts bar charts mapping out candidate skills against job requirements.", normal_style))
    story.append(Paragraph("<b>CareerBot:</b> A floating chat widget with a scrollable history, resembling modern AI assistant UIs.", normal_style))
    story.append(Spacer(1, 10))

    # 12. Conclusion
    story.append(Paragraph("12. Conclusion", h1_style))
    story.append(Paragraph(escape("The CareerBuilder project successfully integrates transformer-based NLP directly into a robust web application. It proves that a hybrid matching model significantly outperforms keyword-based filtering. The application features a scalable design, proper security measures (HttpOnly cookies), and a dynamic, responsive UI, making it a comprehensive solution to modern hiring challenges."), normal_style))

    # Page Numbering
    def add_page_number(canvas, doc):
        page_num = canvas.getPageNumber()
        text = f"Page {page_num}"
        canvas.drawRightString(A4[0] - 72, 40, text)

    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    print(f"Absolute path: {output_path}")

if __name__ == '__main__':
    generate()
