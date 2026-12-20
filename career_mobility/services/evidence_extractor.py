import re

from career_mobility.models import (
    CandidateSkillEvidence,
    SkillEvidenceDetail,
)


# Recognised resume section headings

SECTION_HEADINGS = {
    "summary": [
        "summary",
        "professional summary",
        "profile",
        "career objective",
        "objective",
    ],
    "skills": [
        "skills",
        "technical skills",
        "key skills",
        "technical expertise",
    ],
    "project": [
        "projects",
        "academic projects",
        "personal projects",
        "project experience",
    ],
    "experience": [
        "experience",
        "work experience",
        "professional experience",
        "employment history",
        "internship",
    ],
    "certificate": [
        "certifications",
        "certificates",
        "professional certifications",
    ],
    "training": [
        "training",
        "courses",
        "professional training",
    ],
    "education": [
        "education",
        "academic details",
        "educational qualifications",
    ],
}



# Initial evidence confidence values.
# These are prototype values and can be calibrated during research.

SECTION_CONFIDENCE = {
    "summary": 0.25,
    "skills": 0.30,
    "project": 0.45,
    "experience": 0.45,
    "certificate": 0.35,
    "training": 0.35,
    "education": 0.25,
    "other": 0.25,
}




def identify_section(line):
    """
    Identify resume section headings, including headings
    followed by content on the same line.
    """

    normalized = re.sub(
        r"[^a-z0-9 ]",
        "",
        line.lower()
    ).strip()

    for section, headings in SECTION_HEADINGS.items():

        for heading in headings:

            if normalized == heading:
                return section

            # Recognise headings such as:
            # TRAINING: Python Full Stack Development
            # SKILLS: Python, Django, SQL
            pattern = (
                r"^"
                + re.escape(heading)
                + r"\s*:"
            )

            if re.search(pattern, line, re.IGNORECASE):
                return section

    return None



def skill_pattern(skill_name):
    """
    Create a case-insensitive pattern for a skill.
    """

    return re.compile(
        r"(?<![a-z0-9])"
        + re.escape(skill_name)
        + r"(?![a-z0-9])",
        re.IGNORECASE
    )




def extract_skill_evidence(candidate, resume_text, source_name=""):
    """
    Extract supporting evidence for a candidate's existing skill claims.

    The function:
    1. Reads the candidate's resume skill claims.
    2. Finds matching skills and aliases in resume lines.
    3. Identifies the resume section.
    4. Creates new evidence details or updates existing ones.
    5. Preserves existing evidence records.
    """

    if not resume_text:
        return {
            "processed_skills": 0,
            "evidence_details_created": 0,
            "evidence_details_updated": 0,
        }

    evidence_records = CandidateSkillEvidence.objects.filter(
        candidate=candidate,
        evidence_type="resume_claim"
    ).select_related("skill").prefetch_related("skill__aliases")

    lines = resume_text.splitlines()

    evidence_count = 0
    updated_count = 0
    processed_skills = 0

    for evidence in evidence_records:

        skill = evidence.skill

        skill_names = [skill.name]

        skill_names.extend(
            skill.aliases.values_list("alias", flat=True)
        )

        patterns = [
            skill_pattern(name)
            for name in skill_names
            if name
        ]

        processed_skills += 1

        # Reset the section for every skill.
        current_section = "other"

        for original_line in lines:

            line = original_line.strip()

            if not line:
                continue

            detected_section = identify_section(line)

            if detected_section:

                current_section = detected_section

                # Capture content after a heading colon.
                if ":" in line:
                    line = line.split(":", 1)[1].strip()
                else:
                    continue

                if not line:
                    continue

            matched = any(
                pattern.search(line)
                for pattern in patterns
            )

            if not matched:
                continue

            # Map resume sections to valid model choices.
            source_type_map = {
                "project": "project",
                "experience": "experience",
                "certificate": "certificate",
                "training": "other",
            }

            source_type = source_type_map.get(
                current_section,
                "resume"
            )

            confidence = SECTION_CONFIDENCE.get(
                current_section,
                SECTION_CONFIDENCE["other"]
            )

            # Update existing evidence instead of creating duplicates.
            existing_count = SkillEvidenceDetail.objects.filter(
                candidate_skill_evidence=evidence,
                evidence_text=line,
            ).update(
                source_type=source_type,
                section_name=current_section,
                confidence=confidence,
            )

            if existing_count > 0:
                updated_count += existing_count

            else:
                SkillEvidenceDetail.objects.create(
                    candidate_skill_evidence=evidence,
                    source_type=source_type,
                    section_name=current_section,
                    evidence_text=line,
                    confidence=confidence,
                )

                evidence_count += 1

    return {
        "processed_skills": processed_skills,
        "evidence_details_created": evidence_count,
        "evidence_details_updated": updated_count,
    }
