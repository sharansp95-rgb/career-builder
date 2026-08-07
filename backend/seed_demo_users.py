import sqlite3
from werkzeug.security import generate_password_hash

conn = sqlite3.connect("users.db")
conn.row_factory = sqlite3.Row

demo_users = [
    ("Demo Seeker", "demo.seeker@example.com", "Demo@1234", "job_seeker"),
    ("Demo Recruiter", "demo.recruiter@example.com", "Demo@1234", "recruiter"),
]

for name, email, pw, role in demo_users:
    h = generate_password_hash(pw, method="pbkdf2:sha256")
    existing = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
    if existing:
        conn.execute("UPDATE users SET name=?, password_hash=?, role=?, is_verified=1 WHERE email=?", (name, h, role, email))
        print(f"Updated {email}")
    else:
        conn.execute(
            "INSERT INTO users (name, email, password_hash, role, is_verified, verified) VALUES (?, ?, ?, ?, 1, 1)",
            (name, email, h, role),
        )
        print(f"Created {email}")

conn.commit()
conn.close()
