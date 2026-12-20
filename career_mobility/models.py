
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class Skill(models.Model):
    name = models.CharField(max_length=150, unique=True)
    category = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    source = models.CharField(max_length=100, default="Manual")
    external_id = models.CharField(max_length=150, blank=True)

    def __str__(self):
        return self.name


class SkillAlias(models.Model):
    skill = models.ForeignKey(
        Skill, on_delete=models.CASCADE, related_name="aliases"
    )
    alias = models.CharField(max_length=150)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["skill", "alias"],
                name="unique_skill_alias"
            )
        ]

    def __str__(self):
        return self.alias


class SkillRelation(models.Model):
    RELATION_TYPES = [
        ("related_to", "Related To"),
        ("transferable_to", "Transferable To"),
        ("prerequisite", "Prerequisite"),
        ("commonly_used_with", "Commonly Used With"),
        ("specializes_into", "Specializes Into"),
    ]

    source_skill = models.ForeignKey(
        Skill, on_delete=models.CASCADE, related_name="outgoing_relations"
    )
    target_skill = models.ForeignKey(
        Skill, on_delete=models.CASCADE, related_name="incoming_relations"
    )
    relation_type = models.CharField(
        max_length=30, choices=RELATION_TYPES
    )
    weight = models.FloatField(
        default=0.5,
        validators=[MinValueValidator(0), MaxValueValidator(1)]
    )
    source = models.CharField(max_length=150, default="Manual")

    def __str__(self):
        return f"{self.source_skill} -> {self.target_skill}"


class OccupationRole(models.Model):
    title = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)
    source = models.CharField(max_length=100, default="Manual")
    external_id = models.CharField(max_length=150, blank=True)

    def __str__(self):
        return self.title


class RoleSkillRequirement(models.Model):
    role = models.ForeignKey(
        OccupationRole, on_delete=models.CASCADE, related_name="requirements"
    )
    skill = models.ForeignKey(
        Skill, on_delete=models.CASCADE, related_name="role_requirements"
    )
    importance = models.FloatField(
        default=0.5,
        validators=[MinValueValidator(0), MaxValueValidator(1)]
    )
    is_required = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["role", "skill"],
                name="unique_role_skill_requirement"
            )
        ]


class CandidateSkillEvidence(models.Model):
    EVIDENCE_TYPES = [
        ("resume_claim", "Resume Claim"),
        ("project", "Project"),
        ("github", "GitHub"),
        ("assessment", "Assessment"),
        ("certificate", "Certificate"),
        ("recruiter_verified", "Recruiter Verified"),
    ]

    VERIFICATION_STATUS = [
        ("unreviewed", "Unreviewed"),
        ("supported", "Supported"),
        ("verified", "Verified"),
        ("disputed", "Disputed"),
    ]

    candidate = models.ForeignKey(
        "screening.Candidate",
        on_delete=models.CASCADE,
        related_name="skill_evidence"
    )
    skill = models.ForeignKey(
        Skill, on_delete=models.CASCADE, related_name="candidate_evidence"
    )
    evidence_type = models.CharField(
        max_length=30, choices=EVIDENCE_TYPES, default="resume_claim"
    )
    evidence_text = models.TextField(blank=True)
    evidence_source = models.CharField(max_length=255, blank=True)
    verification_status = models.CharField(
        max_length=20,
        choices=VERIFICATION_STATUS,
        default="unreviewed"
    )
    confidence = models.FloatField(
        default=0.25,
        validators=[MinValueValidator(0), MaxValueValidator(1)]
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["candidate", "skill", "evidence_type"],
                name="unique_candidate_skill_evidence"
            )
        ]

    def __str__(self):
        return f"{self.candidate} - {self.skill}"


class MobilityRecommendation(models.Model):
    candidate = models.ForeignKey(
        "screening.Candidate",
        on_delete=models.CASCADE,
        related_name="mobility_recommendations"
    )
    target_role = models.ForeignKey(
        OccupationRole, on_delete=models.CASCADE
    )
    evidence_coverage = models.FloatField(default=0)
    relationship_coverage = models.FloatField(default=0)
    uncertainty_level = models.CharField(max_length=30, default="High")
    explanation = models.TextField(blank=True)
    algorithm_version = models.CharField(max_length=30, default="1.0")
    generated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.candidate} - {self.target_role}"


class MobilityPathStep(models.Model):
    recommendation = models.ForeignKey(
        MobilityRecommendation,
        on_delete=models.CASCADE,
        related_name="path_steps"
    )
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)
    step_number = models.PositiveIntegerField()
    reason = models.TextField(blank=True)
    priority = models.CharField(max_length=20, default="Medium")
    status = models.CharField(max_length=20, default="Pending")

    class Meta:
        ordering = ["step_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["recommendation", "step_number"],
                name="unique_mobility_path_step"
            )
        ]

    def __str__(self):
        return f"{self.recommendation} - Step {self.step_number}"


# ---------------------------------------------------------
# ADAPTIVE EVIDENCE-DRIVEN SKILL VERIFICATION (AESV)
# ---------------------------------------------------------


class SkillEvidenceDetail(models.Model):

    SOURCE_TYPES = [
        ("resume", "Resume"),
        ("project", "Project"),
        ("experience", "Work Experience"),
        ("certificate", "Certificate"),
        ("other", "Other"),
    ]

    candidate_skill_evidence = models.ForeignKey(
        CandidateSkillEvidence,
        on_delete=models.CASCADE,
        related_name="evidence_details"
    )

    source_type = models.CharField(
        max_length=20,
        choices=SOURCE_TYPES,
        default="resume"
    )

    section_name = models.CharField(
        max_length=100,
        blank=True
    )

    evidence_text = models.TextField()

    confidence = models.FloatField(
        default=0.25,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(1)
        ]
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"{self.candidate_skill_evidence.candidate} - "
            f"{self.candidate_skill_evidence.skill}"
        )


class SkillAssessment(models.Model):

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]

    candidate = models.ForeignKey(
        "screening.Candidate",
        on_delete=models.CASCADE,
        related_name="skill_assessments"
    )

    skill = models.ForeignKey(
        Skill,
        on_delete=models.CASCADE,
        related_name="assessments"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )

    total_questions = models.PositiveIntegerField(default=0)

    score = models.FloatField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100)
        ]
    )

    created_at = models.DateTimeField(auto_now_add=True)

    started_at = models.DateTimeField(
        null=True,
        blank=True
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return f"{self.candidate} - {self.skill} Assessment"


class AssessmentQuestion(models.Model):

    QUESTION_TYPES = [
        ("mcq", "Multiple Choice"),
        ("short_answer", "Short Answer"),
        ("code", "Coding Question"),
    ]

    DIFFICULTY_LEVELS = [
        ("beginner", "Beginner"),
        ("intermediate", "Intermediate"),
        ("advanced", "Advanced"),
    ]

    assessment = models.ForeignKey(
        SkillAssessment,
        on_delete=models.CASCADE,
        related_name="questions"
    )

    question_text = models.TextField()

    question_type = models.CharField(
        max_length=20,
        choices=QUESTION_TYPES,
        default="short_answer"
    )

    difficulty = models.CharField(
        max_length=20,
        choices=DIFFICULTY_LEVELS,
        default="beginner"
    )

    options = models.JSONField(
        default=list,
        blank=True
    )

    expected_answer = models.TextField(blank=True)

    evaluation_keywords = models.JSONField(
        default=list,
        blank=True
    )

    max_marks = models.PositiveIntegerField(default=10)

    order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(
                fields=["assessment", "order"],
                name="unique_assessment_question_order"
            )
        ]

    def __str__(self):
        return f"{self.assessment.skill} - Question {self.order}"


class AssessmentResponse(models.Model):

    EVALUATION_STATUS = [
        ("pending", "Pending"),
        ("auto_evaluated", "Automatically Evaluated"),
        ("manual_review", "Requires Manual Review"),
    ]

    question = models.OneToOneField(
        AssessmentQuestion,
        on_delete=models.CASCADE,
        related_name="response"
    )

    response_text = models.TextField(blank=True)

    awarded_marks = models.FloatField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0)
        ]
    )

    evaluation_explanation = models.TextField(blank=True)

    evaluation_status = models.CharField(
        max_length=20,
        choices=EVALUATION_STATUS,
        default="pending"
    )

    submitted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return f"Response - Question {self.question.order}"


class SkillVerificationResult(models.Model):

    VERIFICATION_LEVELS = [
        ("not_assessed", "Not Assessed"),
        ("weak", "Weak Evidence"),
        ("moderate", "Moderate Evidence"),
        ("strong", "Strong Evidence"),
        ("manual_review", "Manual Review Required"),
    ]

    candidate_skill_evidence = models.OneToOneField(
        CandidateSkillEvidence,
        on_delete=models.CASCADE,
        related_name="verification_result"
    )

    resume_evidence_score = models.FloatField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100)
        ]
    )

    assessment_score = models.FloatField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100)
        ]
    )

    combined_confidence = models.FloatField(
        null=True,
        blank=True,
        default=None,
        validators=[
        MinValueValidator(0),
        MaxValueValidator(1)
        ]
    )

    verification_level = models.CharField(
        max_length=20,
        choices=VERIFICATION_LEVELS,
        default="not_assessed"
    )

    explanation = models.TextField(blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return (
            f"{self.candidate_skill_evidence.candidate} - "
            f"{self.candidate_skill_evidence.skill} Verification"
        )



# ---------------------------------------------------------
# AI MOCK INTERVIEW SYSTEM
# ---------------------------------------------------------

class MockInterviewSession(models.Model):

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]

    DIFFICULTY_LEVELS = [
        ("beginner", "Beginner"),
        ("intermediate", "Intermediate"),
        ("advanced", "Advanced"),
    ]

    candidate = models.ForeignKey(
        "screening.Candidate",
        on_delete=models.CASCADE,
        related_name="mock_interviews"
    )

    target_role = models.CharField(max_length=150)

    difficulty = models.CharField(
        max_length=20,
        choices=DIFFICULTY_LEVELS,
        default="beginner"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )

    total_questions = models.PositiveIntegerField(default=0)

    score = models.FloatField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100)
        ]
    )

    overall_feedback = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    started_at = models.DateTimeField(null=True, blank=True)

    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.candidate} - {self.target_role} Mock Interview"


class MockInterviewQuestion(models.Model):

    QUESTION_TYPES = [
        ("technical", "Technical"),
        ("behavioral", "Behavioral"),
        ("situational", "Situational"),
    ]

    interview = models.ForeignKey(
        MockInterviewSession,
        on_delete=models.CASCADE,
        related_name="questions"
    )

    question_text = models.TextField()

    question_type = models.CharField(
        max_length=20,
        choices=QUESTION_TYPES,
        default="technical"
    )

    expected_answer = models.TextField(blank=True)

    evaluation_keywords = models.JSONField(
        default=list,
        blank=True
    )

    max_marks = models.PositiveIntegerField(default=10)

    order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(
                fields=["interview", "order"],
                name="unique_mock_interview_question_order"
            )
        ]

    def __str__(self):
        return f"{self.interview.target_role} - Question {self.order}"


class MockInterviewAnswer(models.Model):

    EVALUATION_STATUS = [
        ("pending", "Pending"),
        ("evaluated", "Evaluated"),
        ("manual_review", "Manual Review"),
    ]

    question = models.OneToOneField(
        MockInterviewQuestion,
        on_delete=models.CASCADE,
        related_name="answer"
    )

    answer_text = models.TextField(blank=True)

    awarded_marks = models.FloatField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0)
        ]
    )

    feedback = models.TextField(blank=True)

    evaluation_status = models.CharField(
        max_length=20,
        choices=EVALUATION_STATUS,
        default="pending"
    )

    submitted_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Mock Interview Answer - Question {self.question.order}"
