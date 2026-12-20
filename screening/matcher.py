
import re


def normalize_skills(skills):
    """Convert skill text into a normalized set."""

    if not skills:
        return set()

    return {
        skill.strip().lower()
        for skill in re.split(r"[,;\n|]", str(skills))
        if skill.strip()
    }


def calculate_match(candidate_skills, job_skills):
    """
    Existing skill matching function.
    Kept for compatibility with your current project.
    """

    candidate = normalize_skills(candidate_skills)
    job = normalize_skills(job_skills)

    if not job:
        return 0

    matched = candidate.intersection(job)

    return round((len(matched) / len(job)) * 100)


def get_experience_score(candidate, job):
    """Compare candidate experience with job requirements."""

    candidate_exp = getattr(candidate, "experience", None)

    job_text = (
        str(getattr(job, "description", "") or "")
        + " "
        + str(getattr(job, "job_title", "") or "")
    ).lower()

    required_match = re.search(
        r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)",
        job_text
    )

    if required_match is None or candidate_exp in (None, ""):
        return None

    candidate_match = re.search(
        r"\d+(?:\.\d+)?",
        str(candidate_exp)
    )

    if candidate_match is None:
        return None

    candidate_years = float(candidate_match.group())
    required_years = float(required_match.group(1))

    if required_years == 0:
        return 100

    return round(min(candidate_years / required_years, 1) * 100, 2)


def get_education_score(candidate, job):
    """Check education only when a degree requirement is mentioned."""

    education = (
        str(getattr(candidate, "qualification", "") or "")
        + " "
        + str(getattr(candidate, "education", "") or "")
    ).lower()

    job_text = (
        str(getattr(job, "description", "") or "")
        + " "
        + str(getattr(job, "job_title", "") or "")
    ).lower()

    requirements = [
        "bca", "mca", "b.tech", "m.tech",
        "b.e", "bachelor", "master"
    ]

    required = [
        degree for degree in requirements
        if degree in job_text
    ]

    if not required or not education.strip():
        return None

    if any(degree in education for degree in required):
        return 100

    return 0


def get_project_score(resume_text, job_skills):
    """Find job skills inside a recognizable resume project section."""

    if not resume_text:
        return None

    match = re.search(
        r"(?:projects?|academic projects?)(.*?)(?="
        r"\neducation|\nexperience|\nskills|"
        r"\ncertifications?|$)",
        resume_text,
        re.IGNORECASE | re.DOTALL
    )

    if not match:
        return None

    project_text = match.group(1).lower()
    required_skills = normalize_skills(job_skills)

    if not required_skills:
        return None

    matched = [
        skill for skill in required_skills
        if skill in project_text
    ]

    return round(len(matched) / len(required_skills) * 100, 2)


def get_evidence_score(resume_text, candidate_skills):
    """Check whether profile skills appear in the resume text."""

    skills = normalize_skills(candidate_skills)

    if not resume_text or not skills:
        return None

    resume_text = resume_text.lower()

    supported = [
        skill for skill in skills
        if re.search(
            r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])",
            resume_text
        )
    ]

    return round(len(supported) / len(skills) * 100, 2)


def advanced_resume_match(candidate, job, resume_text=""):
    """
    Advanced explainable resume matching.

    Missing information is excluded from the score
    instead of being automatically treated as zero.
    """

    candidate_skills = normalize_skills(
        getattr(candidate, "skills", "")
    )

    job_skills = normalize_skills(
        getattr(job, "skills", "")
    )

    matched_skills = sorted(candidate_skills & job_skills)
    missing_skills = sorted(job_skills - candidate_skills)

    skill_score = (
        round(len(matched_skills) / len(job_skills) * 100, 2)
        if job_skills else None
    )

    experience_score = get_experience_score(candidate, job)

    education_score = get_education_score(candidate, job)

    project_score = get_project_score(
        resume_text,
        job.skills
    )

    evidence_score = get_evidence_score(
        resume_text,
        candidate.skills
    )

    weights = {
        "skills": 40,
        "experience": 20,
        "education": 10,
        "projects": 15,
        "evidence": 15,
    }

    scores = {
        "skills": skill_score,
        "experience": experience_score,
        "education": education_score,
        "projects": project_score,
        "evidence": evidence_score,
    }

    available_weight = sum(
        weights[name]
        for name, score in scores.items()
        if score is not None
    )

    if available_weight == 0:
        overall_score = 0
    else:
        overall_score = sum(
            score * weights[name]
            for name, score in scores.items()
            if score is not None
        ) / available_weight

    overall_score = round(overall_score, 2)

    if overall_score >= 80:
        recommendation = "Strong Match"
    elif overall_score >= 65:
        recommendation = "Review"
    else:
        recommendation = "Further Review"


import re

from career_mobility.models import (
    Skill,
    SkillAlias,
    SkillRelation,
    CandidateSkillEvidence,
)


def normalize_skills(skills):
    """Convert skill text into a normalized set."""

    if not skills:
        return set()

    return {
        skill.strip().lower()
        for skill in re.split(r"[,;\n|]", str(skills))
        if skill.strip()
    }


def contains_skill(text, skill):
    """Check for a complete skill name, not a substring."""

    if not text or not skill:
        return False

    pattern = (
        r"(?<![a-z0-9])"
        + re.escape(skill.lower())
        + r"(?![a-z0-9])"
    )

    return bool(re.search(pattern, text.lower()))


def get_skill_catalog():
    """Load canonical skills and their aliases."""

    skills = list(Skill.objects.prefetch_related("aliases"))

    name_map = {}
    alias_map = {}

    for skill in skills:
        key = skill.name.strip().lower()

        # Keep the first record when capitalization duplicates exist.
        name_map.setdefault(key, skill)

    for skill in skills:
        canonical = name_map[skill.name.strip().lower()]

        for alias in skill.aliases.all():
            alias_map[alias.alias.strip().lower()] = canonical

    return name_map, alias_map


def resolve_skill(skill_name, name_map, alias_map):
    """Resolve a skill name or alias to its canonical database skill."""

    key = skill_name.strip().lower()

    return name_map.get(key) or alias_map.get(key)


def calculate_match(candidate_skills, job_skills):
    """Existing matching function kept for compatibility."""

    candidate = normalize_skills(candidate_skills)
    job = normalize_skills(job_skills)

    if not job:
        return 0

    matched = candidate.intersection(job)

    return round(len(matched) / len(job) * 100)


def get_experience_score(candidate, job):
    """Compare candidate experience with job requirements."""

    candidate_exp = getattr(candidate, "experience", None)

    job_text = (
        str(getattr(job, "description", "") or "")
        + " "
        + str(getattr(job, "job_title", "") or "")
    ).lower()

    required_match = re.search(
        r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)",
        job_text
    )

    if required_match is None or candidate_exp in (None, ""):
        return None

    candidate_match = re.search(
        r"\d+(?:\.\d+)?",
        str(candidate_exp)
    )

    if candidate_match is None:
        return None

    candidate_years = float(candidate_match.group())
    required_years = float(required_match.group(1))

    if required_years == 0:
        return 100

    return round(
        min(candidate_years / required_years, 1) * 100,
        2
    )


def get_education_score(candidate, job):
    """Check education only when a degree requirement is mentioned."""

    education = (
        str(getattr(candidate, "qualification", "") or "")
        + " "
        + str(getattr(candidate, "education", "") or "")
    ).lower()

    job_text = (
        str(getattr(job, "description", "") or "")
        + " "
        + str(getattr(job, "job_title", "") or "")
    ).lower()

    requirements = [
        "bca", "mca", "b.tech", "m.tech",
        "b.e", "bachelor", "master"
    ]

    required = [
        degree for degree in requirements
        if contains_skill(job_text, degree)
    ]

    if not required or not education.strip():
        return None

    if any(contains_skill(education, degree) for degree in required):
        return 100

    return 0


def get_project_score(resume_text, job_skills):
    """Find job skills inside a recognizable resume project section."""

    if not resume_text:
        return None

    match = re.search(
        r"(?:projects?|academic projects?)(.*?)(?="
        r"\neducation|\nexperience|\nskills|"
        r"\ncertifications?|$)",
        resume_text,
        re.IGNORECASE | re.DOTALL
    )

    if not match:
        return None

    project_text = match.group(1)
    required_skills = normalize_skills(job_skills)

    if not required_skills:
        return None

    matched = [
        skill for skill in required_skills
        if contains_skill(project_text, skill)
    ]

    return round(len(matched) / len(required_skills) * 100, 2)


def get_evidence_score(resume_text, candidate_skills):
    """Check whether profile skills appear in the resume text."""

    skills = normalize_skills(candidate_skills)

    if not resume_text or not skills:
        return None

    supported = [
        skill for skill in skills
        if contains_skill(resume_text, skill)
    ]

    return round(len(supported) / len(skills) * 100, 2)


def get_skill_evidence(candidate, skill, resume_text=""):
    """Return evidence snippets supporting a candidate skill."""

    evidence = []

    records = CandidateSkillEvidence.objects.filter(
        candidate=candidate,
        skill=skill,
    ).exclude(
        verification_status="disputed"
    ).prefetch_related("evidence_details")

    for record in records:
        for detail in record.evidence_details.all():
            if detail.evidence_text:
                evidence.append({
                    "skill": skill.name,
                    "section": detail.section_name or detail.source_type,
                    "text": detail.evidence_text,
                    "confidence": detail.confidence,
                })

        if record.evidence_text:
            evidence.append({
                "skill": skill.name,
                "section": record.get_evidence_type_display(),
                "text": record.evidence_text,
                "confidence": record.confidence,
            })

    # Fallback: find a matching sentence in the resume.
    if not evidence and resume_text:
        for line in resume_text.splitlines():
            if contains_skill(line, skill.name):
                evidence.append({
                    "skill": skill.name,
                    "section": "Resume",
                    "text": line.strip(),
                    "confidence": None,
                })

    return evidence


def advanced_resume_match(candidate, job, resume_text=""):
    """
    Explainable resume matching with:
    - Canonical skill matching
    - Skill aliases
    - Related skill identification
    - Resume evidence
    - Candidate feedback

    Related skills do not receive full direct-match credit.
    """

    candidate_skills = normalize_skills(
        getattr(candidate, "skills", "")
    )

    job_skills = normalize_skills(
        getattr(job, "skills", "")
    )

    name_map, alias_map = get_skill_catalog()

    candidate_records = {}
    required_records = {}

    for skill_name in candidate_skills:
        record = resolve_skill(skill_name, name_map, alias_map)

        if record:
            candidate_records.setdefault(record.id, record)

    for skill_name in job_skills:
        record = resolve_skill(skill_name, name_map, alias_map)

        if record:
            required_records.setdefault(record.id, record)

    matched_skills = []
    missing_skills = []
    related_skills = []
    skill_evidence = []

    matched_required_ids = set()

    # Direct matches using canonical skills and aliases.
    for required_name in sorted(job_skills):

        required_record = resolve_skill(
            required_name, name_map, alias_map
        )

        direct_match = False

        if required_record:
            if required_record.id in candidate_records:
                direct_match = True

        else:
            direct_match = required_name in candidate_skills

        if direct_match:
            matched_skills.append(required_name)

            if required_record:
                matched_required_ids.add(required_record.id)

                evidence = get_skill_evidence(
                    candidate,
                    required_record,
                    resume_text
                )

                skill_evidence.extend(evidence)

        else:
            missing_skills.append(required_name)

    # Related skills are shown separately.
    if candidate_records and required_records:

        relations = SkillRelation.objects.filter(
            source_skill_id__in=list(candidate_records.keys()),
            target_skill_id__in=list(required_records.keys()),
        ).select_related(
            "source_skill",
            "target_skill"
        )

        for relation in relations:

            if relation.target_skill_id in matched_required_ids:
                continue

            related_skills.append({
                "candidate_skill": relation.source_skill.name,
                "required_skill": relation.target_skill.name,
                "relation_type": relation.get_relation_type_display(),
                "weight": relation.weight,
            })

    # Direct skill coverage only.
    skill_score = (
        round(
            len(matched_skills) / len(job_skills) * 100,
            2
        )
        if job_skills else None
    )

    experience_score = get_experience_score(candidate, job)

    education_score = get_education_score(candidate, job)

    project_score = get_project_score(
        resume_text,
        job.skills
    )

    evidence_score = get_evidence_score(
        resume_text,
        candidate.skills
    )

    weights = {
        "skills": 40,
        "experience": 20,
        "education": 10,
        "projects": 15,
        "evidence": 15,
    }

    scores = {
        "skills": skill_score,
        "experience": experience_score,
        "education": education_score,
        "projects": project_score,
        "evidence": evidence_score,
    }

    available_weight = sum(
        weights[name]
        for name, score in scores.items()
        if score is not None
    )

    if available_weight == 0:
        overall_score = 0
    else:
        overall_score = sum(
            score * weights[name]
            for name, score in scores.items()
            if score is not None
        ) / available_weight

    overall_score = round(overall_score, 2)

    if overall_score >= 80:
        recommendation = "Strong Match"
    elif overall_score >= 65:
        recommendation = "Review"
    else:
        recommendation = "Further Review"

    # Explain requirements that are not clearly demonstrated.
    candidate_feedback = []

    for skill in missing_skills:
        candidate_feedback.append(
            f"The job requires {skill}, but this skill was not "
            "clearly identified in the submitted resume or profile. "
            "Consider adding relevant project or experience evidence "
            "if you have this skill."
        )

    if not resume_text:
        candidate_feedback.append(
            "Resume text could not be evaluated for supporting evidence."
        )

    return {
        "overall_score": overall_score,
        "recommendation": recommendation,
        "factor_scores": scores,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "related_skills": related_skills,
        "skill_evidence": skill_evidence,
        "candidate_feedback": candidate_feedback,
        "unknown_factors": [
            name for name, score in scores.items()
            if score is None
        ],
        "available_weight": available_weight,
    }
