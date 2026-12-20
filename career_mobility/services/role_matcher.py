
from career_mobility.models import RoleSkillRequirement, CandidateSkillEvidence


def recommend_roles(candidate, limit=5):
    evidence_records = CandidateSkillEvidence.objects.filter(
        candidate=candidate
    ).select_related("skill")

    candidate_skills = {
        evidence.skill_id: evidence.confidence
        for evidence in evidence_records
        if evidence.verification_status != "disputed"
    }

    requirements = RoleSkillRequirement.objects.select_related(
        "role", "skill"
    )

    role_data = {}

    for requirement in requirements:
        role_id = requirement.role_id

        if role_id not in role_data:
            role_data[role_id] = {
                "role": requirement.role,
                "total_weight": 0,
                "matched_weight": 0,
                "evidence_quality": 0,
                "matched_skills": [],
                "missing_skills": [],
            }

        item = role_data[role_id]
        weight = requirement.importance
        item["total_weight"] += weight

        if requirement.skill_id in candidate_skills:
            confidence = candidate_skills[requirement.skill_id]

            item["matched_weight"] += weight
            item["evidence_quality"] += weight * confidence
            item["matched_skills"].append(requirement.skill.name)
        else:
            item["missing_skills"].append(requirement.skill.name)

    recommendations = []

    for item in role_data.values():
        if item["total_weight"] == 0:
            continue

        coverage = (
            item["matched_weight"] / item["total_weight"]
        ) * 100

        quality = 0
        if item["matched_weight"] > 0:
            quality = (
                item["evidence_quality"] / item["matched_weight"]
            ) * 100

        recommendations.append({
            "role": item["role"],
            "evidence_coverage": round(coverage, 2),
            "evidence_quality": round(quality, 2),
            "matched_skills": item["matched_skills"],
            "missing_skills": item["missing_skills"],
        })

    recommendations.sort(
        key=lambda item: item["evidence_coverage"],
        reverse=True
    )

    return recommendations[:limit]
