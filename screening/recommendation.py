def recommend_candidate(match_score, ats_score):
    """
    Returns recommendation based on AI Match Score and ATS Score
    """

    final_score = (match_score + ats_score) / 2

    if final_score >= 90:
        return "⭐⭐⭐⭐⭐ Highly Recommended"

    elif final_score >= 80:
        return "⭐⭐⭐⭐ Recommended"

    elif final_score >= 70:
        return "⭐⭐⭐ Good Candidate"

    elif final_score >= 60:
        return "⭐⭐ Consider"

    else:
        return "❌ Not Recommended"