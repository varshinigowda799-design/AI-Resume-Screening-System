
def calculate_match(candidate_skills, job_skills):

    candidate = {
        skill.strip().lower()
        for skill in (candidate_skills or "").split(",")
        if skill.strip()
    }

    job = {
        skill.strip().lower()
        for skill in (job_skills or "").split(",")
        if skill.strip()
    }

    if not job:
        return 0

    matched = candidate.intersection(job)

    score = round((len(matched) / len(job)) * 100)

    return score
