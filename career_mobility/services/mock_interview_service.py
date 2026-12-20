
from career_mobility.models import (
    CandidateSkillEvidence,
    MockInterviewSession,
    MockInterviewQuestion,
)


# Questions are selected according to the candidate's
# resume skills and selected difficulty.

QUESTION_BANK = {
    "python": {
        "beginner": [
            {
                "question": "What is Python, and what are its main features?",
                "keywords": ["programming", "interpreted", "readable"],
            },
            {
                "question": "What is the difference between a list and a tuple?",
                "keywords": ["mutable", "immutable", "elements"],
            },
        ],
        "intermediate": [
            {
                "question": "Explain the difference between a list comprehension and a normal for loop.",
                "keywords": ["iteration", "expression", "list"],
            },
            {
                "question": "What is exception handling in Python?",
                "keywords": ["try", "except", "error"],
            },
        ],
        "advanced": [
            {
                "question": "Explain decorators in Python and describe a practical use case.",
                "keywords": ["function", "wrapper", "decorator"],
            },
            {
                "question": "Explain generators and how yield differs from return.",
                "keywords": ["yield", "iterator", "memory"],
            },
        ],
    },

    "django": {
        "beginner": [
            {
                "question": "What is Django, and why is it used?",
                "keywords": ["framework", "python", "web"],
            },
            {
                "question": "What is a Django model?",
                "keywords": ["database", "table", "model"],
            },
        ],
        "intermediate": [
            {
                "question": "Explain the Django MVT architecture.",
                "keywords": ["model", "view", "template"],
            },
            {
                "question": "What is the purpose of Django ORM?",
                "keywords": ["database", "query", "object"],
            },
        ],
        "advanced": [
            {
                "question": "How would you optimize a slow Django application?",
                "keywords": ["query", "cache", "database"],
            },
            {
                "question": "Explain Django authentication and permission handling.",
                "keywords": ["authentication", "permission", "user"],
            },
        ],
    },

    "sql": {
        "beginner": [
            {
                "question": "What is SQL?",
                "keywords": ["database", "query", "structured"],
            },
            {
                "question": "What is the difference between WHERE and ORDER BY?",
                "keywords": ["filter", "sort", "records"],
            },
        ],
        "intermediate": [
            {
                "question": "Explain the difference between INNER JOIN and LEFT JOIN.",
                "keywords": ["matching", "records", "tables"],
            },
            {
                "question": "What is a database index?",
                "keywords": ["index", "search", "performance"],
            },
        ],
        "advanced": [
            {
                "question": "What are database transactions and ACID properties?",
                "keywords": ["atomicity", "consistency", "isolation", "durability"],
            },
            {
                "question": "How would you optimize a slow SQL query?",
                "keywords": ["index", "execution", "query"],
            },
        ],
    },

    "javascript": {
        "beginner": [
            {
                "question": "What is JavaScript used for in web development?",
                "keywords": ["web", "interactive", "browser"],
            },
            {
                "question": "What is the difference between let and const?",
                "keywords": ["variable", "reassign", "scope"],
            },
        ],
        "intermediate": [
            {
                "question": "What is a JavaScript closure?",
                "keywords": ["function", "scope", "variable"],
            },
            {
                "question": "Explain promises in JavaScript.",
                "keywords": ["asynchronous", "resolve", "reject"],
            },
        ],
        "advanced": [
            {
                "question": "Explain the JavaScript event loop.",
                "keywords": ["call stack", "queue", "asynchronous"],
            },
            {
                "question": "What is event delegation?",
                "keywords": ["event", "parent", "bubbling"],
            },
        ],
    },

    "react": {
        "beginner": [
            {
                "question": "What is React?",
                "keywords": ["library", "component", "interface"],
            },
        ],
        "intermediate": [
            {
                "question": "What are React hooks?",
                "keywords": ["state", "effect", "component"],
            },
        ],
        "advanced": [
            {
                "question": "How do you optimize the performance of a React application?",
                "keywords": ["memoization", "rendering", "performance"],
            },
        ],
    },
}


BEHAVIORAL_QUESTIONS = [
    {
        "question": "Tell me about yourself and your technical background.",
        "keywords": ["education", "skills", "project", "experience"],
    },
    {
        "question": "Describe a challenging project you worked on and how you handled it.",
        "keywords": ["problem", "solution", "team", "result"],
    },
]

SITUATIONAL_QUESTIONS = [
    {
        "question": "What would you do if you could not solve a technical problem before a deadline?",
        "keywords": ["analyze", "research", "help", "solution"],
    },
]


def create_mock_interview(candidate, target_role, difficulty):

    allowed_difficulties = [
        "beginner",
        "intermediate",
        "advanced",
    ]

    if difficulty not in allowed_difficulties:
        return None, "Please select a valid difficulty."

    if not target_role or not target_role.strip():
        return None, "Please enter a job role."

    # Get skills extracted from the candidate's resume.
    evidence_records = CandidateSkillEvidence.objects.filter(
        candidate=candidate,
        evidence_type="resume_claim",
    ).select_related("skill")

    candidate_skills = {
        item.skill.name.lower()
        for item in evidence_records
    }

    # Select technical questions matching resume skills.
    selected_questions = []

    for skill_name, difficulty_questions in QUESTION_BANK.items():

        if skill_name in candidate_skills:

            questions = difficulty_questions.get(difficulty, [])

            for item in questions:
                selected_questions.append({
                    "question": item["question"],
                    "question_type": "technical",
                    "keywords": item["keywords"],
                })

    # Add behavioral and situational questions.
    for item in BEHAVIORAL_QUESTIONS:
        selected_questions.append({
            "question": item["question"],
            "question_type": "behavioral",
            "keywords": item["keywords"],
        })

    for item in SITUATIONAL_QUESTIONS:
        selected_questions.append({
            "question": item["question"],
            "question_type": "situational",
            "keywords": item["keywords"],
        })

    if not selected_questions:
        return None, (
            "No questions are available. Please upload a resume "
            "containing supported technical skills."
        )

    # Create interview session.
    interview = MockInterviewSession.objects.create(
        candidate=candidate,
        target_role=target_role.strip(),
        difficulty=difficulty,
        status="in_progress",
        total_questions=len(selected_questions),
    )

    # Save questions.
    for index, item in enumerate(selected_questions, start=1):

        MockInterviewQuestion.objects.create(
            interview=interview,
            question_text=item["question"],
            question_type=item["question_type"],
            evaluation_keywords=item["keywords"],
            max_marks=10,
            order=index,
        )

    return interview, "Mock interview created successfully."
