
import re

from career_mobility.services.evidence_extractor import identify_section


# Important sections expected in a resume
REQUIRED_SECTIONS = {
    "summary": "Professional Summary",
    "skills": "Technical Skills",
    "project": "Projects",
    "education": "Education",
}

# Common weak phrases found in resumes
WEAK_PHRASES = [
    "hardworking",
    "good communication skills",
    "responsible for",
    "worked on",
    "knowledge of",
    "quick learner",
    "team player",
]


def analyze_resume(resume_text):

    if not resume_text or not resume_text.strip():
        return {
            "error": "Resume text is empty.",
        }

    lines = resume_text.splitlines()

    detected_sections = set()
    weak_phrases_found = []

    # Step 1: Identify available resume sections
    for line in lines:

        section = identify_section(line)

        if section:
            detected_sections.add(section)

    # Step 2: Find missing sections
    missing_sections = []

    for section, display_name in REQUIRED_SECTIONS.items():

        if section not in detected_sections:
            missing_sections.append(display_name)

    # Step 3: Identify weak phrases
    resume_lower = resume_text.lower()

    for phrase in WEAK_PHRASES:

        if phrase in resume_lower:
            weak_phrases_found.append(phrase)

    # Step 4: Count words
    word_count = len(re.findall(r"\b\w+\b", resume_text))

    # Step 5: Generate suggestions
    suggestions = []

    for section in missing_sections:
        suggestions.append(
            f"Consider adding a {section} section if relevant."
        )

    for phrase in weak_phrases_found:
        suggestions.append(
            f"Review the phrase '{phrase}' and replace it "
            "with a specific, factual description."
        )

    if word_count < 100:
        suggestions.append(
            "Your resume contains very little text. "
            "Consider adding relevant education, skills and projects."
        )

    if not suggestions:
        suggestions.append(
            "No basic structural issues were detected. "
            "Review your resume for accuracy and clarity."
        )

    return {
        "error": None,
        "word_count": word_count,
        "detected_sections": sorted(detected_sections),
        "missing_sections": missing_sections,
        "weak_phrases": weak_phrases_found,
        "suggestions": suggestions,
    }



def analyze_job_match(resume_text, job):

    if not resume_text or not resume_text.strip():
        return {
            "error": "Resume text is empty.",
        }

    # Get required skills from the job record.
    required_skills = [
        skill.strip()
        for skill in job.skills.split(",")
        if skill.strip()
    ]

    resume_lower = resume_text.lower()

    matched_skills = []
    missing_skills = []

    # Compare each required skill with the resume.
    for skill in required_skills:

        pattern = r"(?<!\w)" + re.escape(skill.lower()) + r"(?!\w)"

        if re.search(pattern, resume_lower):
            matched_skills.append(skill)
        else:
            missing_skills.append(skill)

    # Calculate the skill match percentage.
    total_skills = len(required_skills)

    if total_skills > 0:
        match_percentage = round(
            (len(matched_skills) / total_skills) * 100,
            2
        )
    else:
        match_percentage = 0

    # Generate improvement suggestions.
    suggestions = []

    for skill in missing_skills:
        suggestions.append(
            f"If you have experience with {skill}, "
            "consider adding relevant projects or evidence to your resume."
        )

    if not missing_skills:
        suggestions.append(
            "All listed job skills were found in your resume. "
            "Review your project descriptions to provide supporting evidence."
        )

    return {
        "error": None,
        "job_title": job.job_title,
        "total_required_skills": total_skills,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "match_percentage": match_percentage,
        "suggestions": suggestions,
    }
