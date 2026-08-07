"""
seed_jobs.py — Adds Indeed + Internshala curated static jobs to jobs.json.
Idempotent: skips jobs that already exist by title+company match.
Run: python seed_jobs.py
"""
import json
import os
from urllib.parse import quote

_PATH = os.path.join(os.path.dirname(__file__), "jobs.json")

INDEED_JOBS = [
    {
        "title": "Java Developer",
        "company": "HCL Technologies",
        "location": "Noida",
        "description": (
            "HCL Technologies is hiring a Java Developer with strong hands-on experience "
            "in Java 11+, Spring Boot, microservices, REST APIs, and SQL. The role involves "
            "designing scalable backend services, writing unit tests with JUnit, and "
            "collaborating with cross-functional Agile teams."
        ),
        "source": "Indeed",
    },
    {
        "title": "Python Developer",
        "company": "Tech Mahindra",
        "location": "Pune",
        "description": (
            "Tech Mahindra is looking for a Python Developer experienced in Django or Flask, "
            "REST API development, PostgreSQL, and Docker. You will build backend services "
            "for enterprise clients, write clean testable code, and participate in CI/CD pipelines."
        ),
        "source": "Indeed",
    },
    {
        "title": "Data Analyst",
        "company": "Mphasis",
        "location": "Bangalore",
        "description": (
            "Mphasis seeks a Data Analyst with expertise in Python, pandas, SQL, and "
            "data visualisation tools like Tableau or Power BI. You will analyse large datasets, "
            "produce business insights, and automate reporting workflows using Python scripts."
        ),
        "source": "Indeed",
    },
    {
        "title": "QA Engineer",
        "company": "Mindtree",
        "location": "Hyderabad",
        "description": (
            "Mindtree is hiring a QA Engineer skilled in Selenium, Python or Java, REST API "
            "testing, and CI/CD integration. You will write automated test suites, maintain "
            "regression packs, and ensure release quality across web and mobile platforms."
        ),
        "source": "Indeed",
    },
    {
        "title": "DevOps Engineer",
        "company": "HCL Technologies",
        "location": "Bangalore",
        "description": (
            "HCL Technologies needs a DevOps Engineer with deep experience in Docker, "
            "Kubernetes, AWS, Terraform, and Jenkins. The role covers infrastructure-as-code, "
            "CI/CD pipeline management, and cloud cost optimisation for large-scale systems."
        ),
        "source": "Indeed",
    },
    {
        "title": "Android Developer",
        "company": "Tech Mahindra",
        "location": "Chennai",
        "description": (
            "Tech Mahindra requires an Android Developer proficient in Kotlin, Android SDK, "
            "REST APIs, Firebase, and MVVM architecture. You will build and ship consumer apps "
            "on the Google Play Store and work with product managers on feature delivery."
        ),
        "source": "Indeed",
    },
    {
        "title": "Java Spring Boot Developer",
        "company": "Wipro",
        "location": "Bangalore",
        "description": (
            "Wipro is seeking a Java Spring Boot Developer to design and develop microservices "
            "using Spring Boot, Hibernate, PostgreSQL, and Kafka. You will work with distributed "
            "systems, implement security best practices, and contribute to architecture reviews."
        ),
        "source": "Indeed",
    },
    {
        "title": "Python Data Engineer",
        "company": "Mphasis",
        "location": "Mumbai",
        "description": (
            "Mphasis is hiring a Python Data Engineer to build ETL pipelines using Apache Spark, "
            "AWS Glue, and Python. The role involves working with large-scale data warehouses, "
            "optimising SQL queries on Redshift, and maintaining data quality standards."
        ),
        "source": "Indeed",
    },
]

INTERNSHALA_JOBS = [
    {
        "title": "Frontend Developer",
        "company": "Ola",
        "location": "Bangalore",
        "description": (
            "Ola is hiring a Frontend Developer to build responsive web interfaces using "
            "React, TypeScript, and Tailwind CSS. You will collaborate with designers on "
            "pixel-perfect implementations, optimise page load performance, and write "
            "unit tests using Jest and React Testing Library."
        ),
        "source": "Internshala",
    },
    {
        "title": "React Developer Intern",
        "company": "Meesho",
        "location": "Bangalore",
        "description": (
            "Meesho offers a React Developer Internship for candidates with solid "
            "knowledge of React hooks, component design, REST API integration, and "
            "Git workflows. You will work directly on the seller dashboard and "
            "contribute to A/B testing experiments."
        ),
        "source": "Internshala",
    },
    {
        "title": "Machine Learning Engineer",
        "company": "Byju's",
        "location": "Bangalore",
        "description": (
            "Byju's is looking for a Machine Learning Engineer with experience in "
            "Python, TensorFlow or PyTorch, scikit-learn, and NLP techniques. You will "
            "build recommendation models for personalised learning paths, evaluate "
            "model metrics, and deploy models using Flask APIs."
        ),
        "source": "Internshala",
    },
    {
        "title": "Full Stack Developer",
        "company": "Freshworks",
        "location": "Chennai",
        "description": (
            "Freshworks is hiring a Full Stack Developer with experience in Node.js, "
            "React, MongoDB, and REST APIs. You will own end-to-end feature development "
            "for the CRM product, write integration tests, and contribute to code reviews "
            "in a fast-paced startup environment."
        ),
        "source": "Internshala",
    },
    {
        "title": "Mobile App Developer",
        "company": "Nykaa",
        "location": "Mumbai",
        "description": (
            "Nykaa is seeking a Mobile App Developer experienced in React Native or Flutter, "
            "REST APIs, Firebase, and app store deployment. You will build cross-platform "
            "mobile features for the Nykaa shopping app and collaborate with UX designers."
        ),
        "source": "Internshala",
    },
    {
        "title": "React Native Developer",
        "company": "Flipkart",
        "location": "Bangalore",
        "description": (
            "Flipkart is hiring a React Native Developer to build and maintain mobile "
            "features for millions of users. Strong knowledge of React Native, Redux, "
            "TypeScript, REST APIs, and performance profiling is required. Experience "
            "with Android and iOS release pipelines is a plus."
        ),
        "source": "Internshala",
    },
]


def _make_apply_url(job: dict) -> str:
    title = job["title"]
    company = job["company"]
    location = job["location"]
    source = job["source"]
    if source == "Indeed":
        return f"https://in.indeed.com/jobs?q={quote(title + ' ' + company)}&l={quote(location)}"
    if source == "Internshala":
        slug = title.lower().replace(" ", "-")
        return f"https://internshala.com/jobs/{slug}-jobs/"
    return f"https://www.linkedin.com/jobs/search/?keywords={quote(title + ' ' + company)}&location={quote(location)}"


def main() -> None:
    with open(_PATH, "r", encoding="utf-8") as fh:
        jobs: list[dict] = json.load(fh)

    existing_keys = {
        (j["title"].lower().strip(), j["company"].lower().strip())
        for j in jobs
    }

    next_id = max((j.get("id", 0) for j in jobs), default=0) + 1
    added_indeed = 0
    added_internshala = 0

    for new_job in INDEED_JOBS + INTERNSHALA_JOBS:
        key = (new_job["title"].lower().strip(), new_job["company"].lower().strip())
        if key in existing_keys:
            continue
        apply_url = _make_apply_url(new_job)
        jobs.append({
            "id": next_id,
            "title": new_job["title"],
            "company": new_job["company"],
            "location": new_job["location"],
            "description": new_job["description"],
            "source": new_job["source"],
            "applyUrl": apply_url,
            "url": apply_url,
        })
        existing_keys.add(key)
        if new_job["source"] == "Indeed":
            added_indeed += 1
        else:
            added_internshala += 1
        next_id += 1

    with open(_PATH, "w", encoding="utf-8") as fh:
        json.dump(jobs, fh, indent=2, ensure_ascii=False)

    print(f"Added {added_indeed} Indeed jobs, {added_internshala} Internshala jobs to jobs.json")
    print(f"Total jobs now: {len(jobs)}")

    by_source: dict[str, int] = {}
    for j in jobs:
        s = j.get("source", "unknown")
        by_source[s] = by_source.get(s, 0) + 1
    for src, count in sorted(by_source.items()):
        print(f"  {src}: {count} jobs")


if __name__ == "__main__":
    main()
