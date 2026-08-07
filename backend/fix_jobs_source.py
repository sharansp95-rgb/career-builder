"""
fix_jobs_source.py — One-time migration: add source and applyUrl to jobs.json entries.
Run once: python fix_jobs_source.py
"""
import json
import os
from urllib.parse import quote

_PATH = os.path.join(os.path.dirname(__file__), "jobs.json")

with open(_PATH, "r", encoding="utf-8") as fh:
    jobs = json.load(fh)

updated = 0
for job in jobs:
    changed = False

    if not job.get("source"):
        job["source"] = "LinkedIn"
        changed = True

    if not job.get("applyUrl"):
        title = job.get("title", "")
        company = job.get("company", "")
        location = job.get("location", "India")
        job["applyUrl"] = (
            "https://www.linkedin.com/jobs/search/"
            f"?keywords={quote(title + ' ' + company)}"
            f"&location={quote(location)}"
        )
        changed = True

    if not job.get("url"):
        job["url"] = job["applyUrl"]
        changed = True

    if changed:
        updated += 1

with open(_PATH, "w", encoding="utf-8") as fh:
    json.dump(jobs, fh, indent=2, ensure_ascii=False)

print(f"Updated {updated} jobs with source and applyUrl")
for job in jobs:
    print(f"  [{job['id']}] {job['company']} | {job['title']} | source={job['source']} | applyUrl={job['applyUrl']}")
