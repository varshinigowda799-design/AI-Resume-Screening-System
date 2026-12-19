
def calculate_score(resume_text, job_skills):

    resume_text = (resume_text or "").lower()

    skills = [
        skill.strip().lower()
        for skill in (job_skills or "").split(",")
        if skill.strip()
    ]

    if not skills:
        return 0

    matched = 0

    for skill in skills:
        if skill in resume_text:
            matched += 1

    score = round((matched / len(skills)) * 100)

    return score
