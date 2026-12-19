def calculate_ats_score(resume_text):

    score = 0

    if len(resume_text) > 500:
        score += 30

    if "python" in resume_text.lower():
        score += 20

    if "django" in resume_text.lower():
        score += 20

    if "sql" in resume_text.lower():
        score += 15

    if "project" in resume_text.lower():
        score += 15

    return min(score, 100)