
from career_mobility.models import (
    CandidateSkillEvidence,
    SkillAssessment,
    AssessmentResponse,
    SkillVerificationResult,
)


# Prototype thresholds. These should be calibrated
# using real assessment and human-review data.
STRONG_THRESHOLD = 80
MODERATE_THRESHOLD = 60

RESUME_WEIGHT = 0.35
ASSESSMENT_WEIGHT = 0.65


def calculate_resume_evidence_score(candidate_skill_evidence):
    """
    Calculate the resume evidence score using the
    strongest available evidence detail.

    Repeated matching lines do not increase the score.
    """

    details = list(
        candidate_skill_evidence.evidence_details.all()
    )

    if details:
        strongest_detail = max(
            details,
            key=lambda detail: detail.confidence
        )

        score = round(
            strongest_detail.confidence * 100,
            2
        )

        explanation = (
            f"Strongest resume evidence was found in the "
            f"'{strongest_detail.section_name}' section. "
            f"Evidence type: {strongest_detail.source_type}."
        )

        return score, explanation

    # Fallback when no detailed evidence was extracted.
    score = round(
        candidate_skill_evidence.confidence * 100,
        2
    )

    explanation = (
        "No detailed resume evidence was extracted. "
        "The existing skill claim confidence was used."
    )

    return score, explanation


def get_latest_completed_assessment(candidate, skill):
    """
    Return the latest completed assessment for a candidate
    and skill.
    """

    return SkillAssessment.objects.filter(
        candidate=candidate,
        skill=skill,
        status="completed"
    ).order_by(
        "-completed_at",
        "-created_at"
    ).first()


def evaluate_assessment(assessment):
    """
    Validate an assessment before using its score.

    Missing responses, unmarked answers or manual-review
    responses must not be treated as automatically verified.
    """

    if assessment is None:
        return {
            "status": "not_assessed",
            "score": None,
            "explanation": (
                "No completed practical assessment is available."
            ),
        }

    questions = assessment.questions.all()

    total_questions = questions.count()

    if total_questions == 0:
        return {
            "status": "manual_review",
            "score": None,
            "explanation": (
                "The completed assessment has no questions. "
                "Manual review is required."
            ),
        }

    responses = AssessmentResponse.objects.filter(
        question__assessment=assessment
    )

    if responses.count() != total_questions:
        return {
            "status": "manual_review",
            "score": None,
            "explanation": (
                "Some assessment questions do not have responses. "
                "Manual review is required."
            ),
        }

    if responses.filter(
        evaluation_status="manual_review"
    ).exists():
        return {
            "status": "manual_review",
            "score": None,
            "explanation": (
                "One or more answers require manual evaluation."
            ),
        }

    if responses.filter(
        awarded_marks__isnull=True
    ).exists():
        return {
            "status": "manual_review",
            "score": None,
            "explanation": (
                "Some assessment answers have not been evaluated."
            ),
        }

    if assessment.score is None:
        return {
            "status": "manual_review",
            "score": None,
            "explanation": (
                "Assessment score is missing. "
                "Manual review is required."
            ),
        }

    return {
        "status": "completed",
        "score": round(assessment.score, 2),
        "explanation": (
            "The practical assessment is completed "
            "and all responses have been evaluated."
        ),
    }


def determine_verification_level(score):
    """
    Assign an evidence level using the prototype thresholds.
    """

    if score >= STRONG_THRESHOLD:
        return "strong"

    if score >= MODERATE_THRESHOLD:
        return "moderate"

    return "weak"


def calculate_skill_verification(candidate_skill_evidence):
    """
    Calculate and save the evidence-based verification result.

    If the practical assessment is unavailable, no combined
    score is calculated.
    """

    candidate = candidate_skill_evidence.candidate
    skill = candidate_skill_evidence.skill

    resume_score, resume_explanation = (
        calculate_resume_evidence_score(
            candidate_skill_evidence
        )
    )

    assessment = get_latest_completed_assessment(
        candidate,
        skill
    )

    assessment_result = evaluate_assessment(assessment)

    assessment_score = assessment_result["score"]

    combined_confidence = None

    explanation_parts = [
        resume_explanation,
        assessment_result["explanation"],
    ]

    # A disputed skill claim must never be automatically verified.
    if candidate_skill_evidence.verification_status == "disputed":

        verification_level = "manual_review"

        explanation_parts.append(
            "This skill claim has been disputed. "
            "Recruiter review is required."
        )

    elif assessment_result["status"] == "manual_review":

        verification_level = "manual_review"

        explanation_parts.append(
            "A combined confidence score was not calculated "
            "because assessment evaluation is incomplete."
        )

    elif assessment_result["status"] == "not_assessed":

        verification_level = "not_assessed"

        explanation_parts.append(
            "Only provisional resume evidence is available. "
            "A combined confidence score is not available "
            "until a practical assessment is completed."
        )

    else:

        # Both resume evidence and assessment are available.
        combined_score = (
            (RESUME_WEIGHT * resume_score)
            + (ASSESSMENT_WEIGHT * assessment_score)
        )

        combined_confidence = round(
            combined_score / 100,
            4
        )

        verification_level = determine_verification_level(
            combined_score
        )

        explanation_parts.append(
            f"Combined score: {combined_score:.2f}/100. "
            f"Resume contribution: {RESUME_WEIGHT * 100:.0f}%. "
            f"Assessment contribution: "
            f"{ASSESSMENT_WEIGHT * 100:.0f}%."
        )

    explanation = " ".join(explanation_parts)

    result, created = SkillVerificationResult.objects.update_or_create(
        candidate_skill_evidence=candidate_skill_evidence,
        defaults={
            "resume_evidence_score": resume_score,
            "assessment_score": assessment_score,
            "combined_confidence": combined_confidence,
            "verification_level": verification_level,
            "explanation": explanation,
        }
    )

    return result
