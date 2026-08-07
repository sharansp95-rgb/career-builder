"""
model.py — BERT-based job recommendation using sentence-transformers.

Loads the SentenceTransformer model once at startup, pre-computes embeddings
for the static job list, and ranks jobs/candidates via cosine similarity.
"""

from __future__ import annotations

import logging
import re
import time

import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

log = logging.getLogger(__name__)

_MODEL_NAME = "all-MiniLM-L6-v2"
MODEL: SentenceTransformer | None = None

# Cached embeddings for the static job list (populated at Flask startup)
_static_job_embeddings: np.ndarray | None = None
_static_jobs: list[dict] | None = None

# spaCy NLP singleton (en_core_web_sm)
_NLP = None

# ── Skill synonym normalisation ────────────────────────────────────────────────

SYNONYMS: dict[str, str] = {
    "nodejs": "node.js",
    "node js": "node.js",
    "reactjs": "react",
    "react js": "react",
    "vuejs": "vue",
    "vue js": "vue",
    "ml": "machine learning",
    "ai": "artificial intelligence",
    "dl": "deep learning",
    "nlp": "natural language processing",
    "postgres": "postgresql",
    "mongo": "mongodb",
    "k8s": "kubernetes",
    "tf": "tensorflow",
    "js": "javascript",
    "ts": "typescript",
    "py": "python",
}


def normalize_text(text: str) -> str:
    """Lowercase the text and expand common tech abbreviations/synonyms.

    Uses a single-pass combined regex so that canonical forms (e.g. "node.js")
    cannot be re-matched by a shorter alias (e.g. "js") in the same call.
    """
    text = text.lower()
    # Longest aliases first so "nodejs" wins over "js" when both could match
    ordered = sorted(SYNONYMS.keys(), key=len, reverse=True)
    pattern = re.compile(
        r"\b(" + "|".join(re.escape(a) for a in ordered) + r")\b"
    )
    return pattern.sub(lambda m: SYNONYMS[m.group(0)], text)


_SKILLS: list[str] = [
    "python", "java", "c", "c++", "c#", "go", "golang", "rust", "scala", "ruby",
    "php", "javascript", "typescript", "dart", "kotlin", "swift", "objective-c",
    "r", "matlab", "shell scripting", "bash", "powershell",
    "html", "css", "sass", "less", "tailwind", "bootstrap", "material ui",
    "react", "next.js", "redux", "zustand", "vue", "nuxt.js", "angular", "svelte",
    "jquery", "webpack", "vite", "babel", "storybook", "figma", "ui/ux",
    "node.js", "express", "nestjs", "fastify", "flask", "django", "fastapi",
    "spring boot", "spring", "hibernate", "maven", "gradle", "laravel", "rails",
    "asp.net", ".net", "microservices", "rest api", "graphql", "grpc", "websocket",
    "socket.io", "api gateway", "oauth", "jwt", "saml",
    "sql", "mysql", "postgresql", "mongodb", "redis", "sqlite", "oracle", "pl/sql",
    "sql server", "mariadb", "cassandra", "dynamodb", "cosmos db", "firebase",
    "firestore", "elasticsearch", "opensearch", "neo4j", "snowflake", "bigquery",
    "redshift", "clickhouse", "supabase", "database design", "data modeling",
    "aws", "amazon web services", "ec2", "s3", "lambda", "rds", "cloudfront",
    "route 53", "eks", "ecs", "fargate", "cloudwatch", "iam", "sqs", "sns",
    "azure", "azure devops", "azure functions", "aks", "app service", "cosmos db",
    "azure pipelines", "azure monitor", "arm templates", "bicep",
    "gcp", "google cloud", "cloud run", "cloud functions", "gke", "app engine",
    "pub/sub", "dataflow", "cloud composer", "vertex ai", "cloud storage",
    "docker", "kubernetes", "helm", "istio", "terraform", "ansible", "jenkins",
    "github actions", "gitlab ci", "circleci", "argocd", "flux", "prometheus",
    "grafana", "datadog", "new relic", "splunk", "elk stack", "nginx", "apache",
    "linux", "unix", "git", "github", "gitlab", "bitbucket", "ci/cd", "devops",
    "devsecops", "site reliability engineering", "sre", "observability",
    "machine learning", "deep learning", "natural language processing",
    "artificial intelligence", "computer vision", "generative ai", "llm",
    "large language models", "rag", "prompt engineering", "tensorflow", "pytorch",
    "keras", "scikit-learn", "xgboost", "lightgbm", "opencv", "spacy", "nltk",
    "transformers", "hugging face", "langchain", "llamaindex", "openai", "mlflow",
    "kubeflow", "airflow", "pandas", "numpy", "scipy", "matplotlib", "seaborn",
    "plotly", "power bi", "tableau", "excel", "etl", "data engineering",
    "data analysis", "data science", "statistics", "a/b testing",
    "react native", "flutter", "android", "ios", "xcode", "jetpack compose",
    "swiftui", "firebase cloud messaging", "mobile app development",
    "testing", "unit testing", "integration testing", "jest", "vitest", "cypress",
    "playwright", "selenium", "junit", "pytest", "postman", "swagger",
    "openapi", "agile", "scrum", "jira", "confluence", "system design",
    "data structures", "algorithms", "object oriented programming",
    "functional programming", "blockchain", "solidity", "web3", "cybersecurity",
    "penetration testing", "owasp", "security", "networking",
]


def _get_spacy_nlp():
    """Lazily load and cache the spaCy en_core_web_sm model."""
    global _NLP
    if _NLP is None:
        import spacy
        _NLP = spacy.load("en_core_web_sm")
    return _NLP


def extract_skills(text: str) -> list[str]:
    """
    Extract known tech skills from raw resume/job text using spaCy NER.

    Algorithm:
        1. Normalise the text (lowercase + synonym expansion).
        2. Run spaCy NER — collect entity spans (ORG/PRODUCT map to tech tools)
           and individual non-stop tokens as candidate skill terms.
        3. Always include the full normalised text so multi-word skills
           (e.g. "machine learning") that span multiple tokens are not missed.
        4. For each skill in _SKILLS, check candidate spans via whole-word regex.
        5. Return matched skills in title-case, sorted alphabetically.

    Args:
        text: Raw string from a resume PDF or job description.

    Returns:
        Sorted list of matched skill strings in display format.
    """
    normalised = normalize_text(text)
    nlp = _get_spacy_nlp()
    doc = nlp(normalised)

    # Seed candidates with the full text (ensures multi-word skills are caught)
    candidate_spans: set[str] = {normalised}
    for ent in doc.ents:
        candidate_spans.add(ent.text.lower().strip())
    for token in doc:
        if not token.is_stop and not token.is_punct and len(token.text) > 1:
            candidate_spans.add(token.text.lower().strip())
            candidate_spans.add(token.lemma_.lower().strip())

    found: set[str] = set()
    for skill in _SKILLS:
        pattern = re.escape(skill).replace(r"\.", r"[.\s]+")
        regex = re.compile(rf"(?<![a-z0-9]){pattern}(?![a-z0-9])")
        if any(regex.search(span) for span in candidate_spans):
            found.add(skill)
    return [skill.upper() if len(skill) <= 3 else skill.title() for skill in sorted(found)]


def is_likely_resume(text: str) -> tuple[bool, str]:
    """Check if the extracted PDF text is likely a resume.

    Returns:
        (True, "")  if the text passes all checks.
        (False, reason)  where reason is a human-readable explanation of what failed.
    """
    if len(text) < 200:
        return False, "The document is too short to be a resume (minimum 200 characters)."
    if len(text) > 15000:
        return False, "The document is too long to be a resume (maximum 15,000 characters)."

    text_lower = text.lower()

    section_keywords = [
        'experience', 'education', 'skills', 'objective', 'summary',
        'employment', 'qualification', 'projects', 'certifications',
        'work history', 'academic',
    ]
    matched_sections = [kw for kw in section_keywords if kw in text_lower]
    if len(matched_sections) < 2:
        return False, (
            "The document does not contain enough resume sections "
            "(e.g. Experience, Education, Skills). Please upload your actual resume/CV."
        )

    first_500 = text_lower[:500]
    report_keywords = [
        'abstract', 'chapter', 'table of contents', 'introduction',
        'conclusion', 'references', 'university', 'submitted', 'department',
    ]
    report_count = sum(1 for kw in report_keywords if kw in first_500)
    if report_count >= 3:
        return False, (
            "The document appears to be an academic report or paper, not a resume. "
            "Please upload your personal resume/CV."
        )

    skills = extract_skills(text)
    if len(skills) < 3:
        return False, (
            f"Only {len(skills)} recognisable technical skill(s) were found in the document. "
            "A resume should contain at least 3 skills from our vocabulary "
            "(e.g. Python, React, SQL). Please upload a resume that lists your technical skills."
        )

    return True, ""


def calculate_skill_score(resume_skills: list[str], job_skills: list[str]) -> float:
    """Return the fraction of job-required skills covered by the resume."""
    if not job_skills:
        return 0.0
    resume_set = set(s.lower().strip() for s in resume_skills)
    job_set = set(s.lower().strip() for s in job_skills)
    matched = resume_set.intersection(job_set)
    return len(matched) / len(job_set)


def calculate_match_score(
    resume_skills: list[str],
    job_skills: list[str],
    resume_embedding: np.ndarray,
    job_embedding: np.ndarray,
) -> int:
    """Hybrid score: 70% skill overlap + 30% BERT cosine similarity → int 0-100."""
    skill_score = calculate_skill_score(resume_skills, job_skills)
    r = np.array(resume_embedding).reshape(1, -1)
    j = np.array(job_embedding).reshape(1, -1)
    bert_score = max(0.0, float(cosine_similarity(r, j)[0][0]))
    hybrid = (0.70 * skill_score) + (0.30 * bert_score)
    return round(hybrid * 100)


# ── Model loading ──────────────────────────────────────────────────────────────

def load_model() -> SentenceTransformer:
    """Lazily load and return the SentenceTransformer singleton."""
    global MODEL
    if MODEL is None:
        log.info("Loading BERT model: %s …", _MODEL_NAME)
        MODEL = SentenceTransformer(_MODEL_NAME)
        log.info("BERT model loaded.")
    return MODEL


def init_job_embeddings(jobs: list[dict]) -> None:
    """
    Pre-compute and cache BERT embeddings for the static job list.

    Call this once at Flask startup so recommendation requests reuse the
    cached embeddings instead of re-encoding on every HTTP call.

    Args:
        jobs: List of job dicts; each must have a ``description`` key.
    """
    global _static_job_embeddings, _static_jobs
    model = load_model()
    descriptions = [job["description"] for job in jobs]
    log.info("Pre-computing embeddings for %d static jobs …", len(jobs))
    _static_job_embeddings = model.encode(descriptions, convert_to_numpy=True, show_progress_bar=False)
    _static_jobs = jobs
    log.info("Static job embeddings ready.")


# ── Source interleaving ────────────────────────────────────────────────────────

def _interleave_by_source(scored_jobs: list[dict], count: int) -> list[dict]:
    """
    Select `count` jobs with source diversity from an already-scored job list.

    Algorithm:
        1. Group jobs into per-source buckets; sort each bucket by score desc.
        2. Round-robin pick the top job from each source in turn
           (order: LinkedIn → Indeed → Internshala → any others).
        3. No single source may occupy more than count // 2 slots.
        4. After round-robin exhausts or every source hits its cap, fill
           remaining slots with the highest-scoring leftover jobs from any source.

    This preserves match quality (best job per source always picked first)
    while preventing any one source from monopolising results.
    """
    from collections import defaultdict

    SOURCE_ORDER = ["LinkedIn", "Indeed", "Internshala"]

    buckets: dict[str, list[dict]] = defaultdict(list)
    for job in scored_jobs:
        src = job.get("source") or "other"
        if src not in SOURCE_ORDER:
            SOURCE_ORDER.append(src)
        buckets[src].append(job)
    for b in buckets.values():
        b.sort(key=lambda x: x["matchScore"], reverse=True)

    active = [s for s in SOURCE_ORDER if s in buckets and buckets[s]]
    per_source_cap = max(1, count // 2)
    source_counts: dict[str, int] = defaultdict(int)
    result: list[dict] = []

    # Round-robin phase
    while len(result) < count:
        progress = False
        for src in active:
            if len(result) >= count:
                break
            if not buckets[src] or source_counts[src] >= per_source_cap:
                continue
            result.append(buckets[src].pop(0))
            source_counts[src] += 1
            progress = True
        if not progress:
            break

    # Fill-up phase: highest-scoring leftovers from any source
    if len(result) < count:
        leftovers = sorted(
            (j for b in buckets.values() for j in b),
            key=lambda x: x["matchScore"],
            reverse=True,
        )
        result.extend(leftovers[: count - len(result)])

    return result


# ── Ranking ────────────────────────────────────────────────────────────────────

def rank_jobs(
    resume_text: str,
    jobs: list[dict] | None = None,
    count: int = 5,
    resume_skills: list[str] | None = None,
) -> list[dict]:
    """
    Rank jobs by cosine similarity between resume and job description embeddings.

    Algorithm:
        1. Encode ``resume_text`` with the BERT model.
        2. Compute cosine similarity against pre-cached (or freshly encoded) job embeddings.
        3. Take the top-``count`` results; attach matchScore (0-100) and missingSkills.

    Args:
        resume_text:   Raw resume text or comma-joined skill list.
        jobs:          Job pool to rank. Uses pre-cached static jobs when None.
        count:         Number of top results to return (clamped to pool size).
        resume_skills: Skills already extracted from the resume (avoids re-extraction).

    Returns:
        List of job dicts sorted by descending matchScore, each enriched with
        ``matchScore`` (int 0-100) and ``missingSkills`` (list[str]).
    """
    model = load_model()

    if jobs is None:
        if _static_jobs is None or _static_job_embeddings is None:
            raise RuntimeError("Static job embeddings not initialised — call init_job_embeddings() first.")
        job_pool = _static_jobs
        job_embs = _static_job_embeddings
    else:
        descriptions = [job["description"] for job in jobs]
        job_embs = model.encode(descriptions, convert_to_numpy=True, show_progress_bar=False)
        job_pool = jobs

    t_emb = time.perf_counter()
    resume_emb = model.encode([resume_text], convert_to_numpy=True, show_progress_bar=False)
    log.info("[BENCH] resume_bert_embed: %.3fs", time.perf_counter() - t_emb)

    count = min(count, len(job_pool))
    user_skills = resume_skills if resume_skills else extract_skills(resume_text)
    user_lower = set(s.lower().strip() for s in user_skills)

    t_rank = time.perf_counter()
    results: list[dict] = []
    for idx, job in enumerate(job_pool):
        job_text = " ".join(filter(None, [
            job.get("title", ""),
            job.get("description", ""),
            job.get("requirements", ""),
        ]))
        job_skills = extract_skills(job_text)
        job_lower_map = {s.lower().strip(): s for s in job_skills}
        job_lower_set = set(job_lower_map)

        matched_lower = user_lower & job_lower_set
        results.append({
            **job,
            "matchScore": calculate_match_score(
                user_skills, job_skills, resume_emb[0], job_embs[idx]
            ),
            "matchedSkills": sorted(job_lower_map[k] for k in matched_lower),
            "missingSkills": sorted(
                v for k, v in job_lower_map.items() if k not in user_lower
            ),
        })

    results.sort(key=lambda x: x["matchScore"], reverse=True)
    log.info("[BENCH] job_ranking (n=%d): %.3fs", len(job_pool), time.perf_counter() - t_rank)

    final = _interleave_by_source(results, count)
    by_source = {}
    for j in final:
        s = j.get("source", "other")
        by_source[s] = by_source.get(s, 0) + 1
    log.info("[DIVERSITY] source distribution: %s", by_source)
    return final


def rank_candidates(job_query: str, candidates: list[dict], count: int = 10) -> list[dict]:
    """
    Rank candidates against a job description using BERT cosine similarity.

    Algorithm:
        1. Encode each candidate's ``resume_text`` with BERT.
        2. Encode the ``job_query`` and compute cosine similarity.
        3. Return the top-``count`` candidates sorted by descending matchScore.

    Args:
        job_query:  Job title + requirements text entered by recruiter.
        candidates: List of candidate dicts, each with a ``resume_text`` field.
        count:      Maximum number of results (clamped to candidate pool size).

    Returns:
        List of candidate dicts enriched with ``matchScore``, ``matchedSkills``,
        and ``missingSkills``.
    """
    model = load_model()

    if not candidates:
        return []

    candidate_texts = [c.get("resume_text", "") for c in candidates]
    candidate_embs = model.encode(candidate_texts, convert_to_numpy=True, show_progress_bar=False)

    query_emb = model.encode([job_query], convert_to_numpy=True, show_progress_bar=False)
    count = min(count, len(candidates))

    job_skills = extract_skills(job_query)
    job_lower_map = {s.lower().strip(): s for s in job_skills}
    job_lower_set = set(job_lower_map)

    results: list[dict] = []
    for idx, candidate in enumerate(candidates):
        candidate_copy = candidate.copy()
        candidate_skills = extract_skills(candidate.get("resume_text", ""))
        candidate_lower = set(s.lower().strip() for s in candidate_skills)

        matched_lower = candidate_lower & job_lower_set
        candidate_copy["matchedSkills"] = sorted(job_lower_map[k] for k in matched_lower)
        candidate_copy["missingSkills"] = sorted(
            v for k, v in job_lower_map.items() if k not in candidate_lower
        )

        # Score = fraction of required skills the candidate covers.
        # BERT similarity between a short skill query and a full resume document is
        # unreliable and drags the score far below the intuitive skill-coverage number,
        # so skill overlap is the primary signal (90%) with BERT as a tiebreaker (10%).
        skill_score = len(matched_lower) / len(job_lower_set) if job_lower_set else 0.0
        r = candidate_embs[idx].reshape(1, -1)
        q = query_emb[0].reshape(1, -1)
        bert_score = max(0.0, float(cosine_similarity(r, q)[0][0]))
        candidate_copy["matchScore"] = round((0.90 * skill_score + 0.10 * bert_score) * 100)

        results.append(candidate_copy)

    results.sort(key=lambda x: x["matchScore"], reverse=True)
    return results[:count]
