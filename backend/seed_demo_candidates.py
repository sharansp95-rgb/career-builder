import sqlite3, json
from werkzeug.security import generate_password_hash

conn = sqlite3.connect("users.db")
conn.row_factory = sqlite3.Row

candidates = [
    ("Ananya Rao", "ananya.rao@example.com",
     "Full Stack Developer with 2 years experience building React and Node.js applications. Worked with MongoDB, Express, TypeScript, and Docker for containerized deployments. Familiar with REST APIs and Git workflows.",
     ["react", "node.js", "mongodb", "typescript", "docker", "express", "rest api", "git"]),
    ("Vikram Nair", "vikram.nair@example.com",
     "Data Scientist skilled in Python, scikit-learn, pandas, and machine learning pipelines. Experience with SQL databases and building predictive models for business analytics.",
     ["python", "scikit-learn", "pandas", "machine learning", "sql", "numpy"]),
    ("Priya Iyer", "priya.iyer@example.com",
     "DevOps engineer with experience in Kubernetes, Docker, CI/CD pipelines, and AWS cloud infrastructure. Strong background in Linux administration and monitoring tools.",
     ["kubernetes", "docker", "ci/cd", "aws", "linux", "devops"]),
]

for name, email, resume_text, skills in candidates:
    existing = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
    if existing:
        user_id = existing["id"]
        print(f"{email} already exists")
    else:
        h = generate_password_hash("Demo@1234", method="pbkdf2:sha256")
        conn.execute(
            "INSERT INTO users (name, email, password_hash, role, is_verified, verified) VALUES (?, ?, ?, 'job_seeker', 1, 1)",
            (name, email, h),
        )
        conn.commit()
        user_id = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()["id"]
        print(f"Created {email} id={user_id}")

    has_resume = conn.execute("SELECT id FROM resumes WHERE user_id=?", (user_id,)).fetchone()
    if not has_resume:
        conn.execute(
            "INSERT INTO resumes (user_id, resume_text, skills, file_name) VALUES (?, ?, ?, ?)",
            (user_id, resume_text, json.dumps(skills), f"{name.split()[0].lower()}_resume.pdf"),
        )
        conn.commit()
        print(f"  seeded resume for {email}")

conn.close()
