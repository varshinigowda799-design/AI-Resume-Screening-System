
from career_mobility.models import (
    Skill,
    SkillAssessment,
    AssessmentQuestion,
)


QUESTION_BANK = {
    "python": [
        # BEGINNER
        {
            "question": "Which keyword is used to define a function in Python?",
            "type": "mcq",
            "difficulty": "beginner",
            "options": ["function", "def", "define", "fun"],
            "answer": "def",
        },
        {
            "question": "What is the difference between a list and a tuple?",
            "type": "short_answer",
            "difficulty": "beginner",
            "keywords": ["mutable", "immutable"],
            "answer": "A list is mutable, while a tuple is immutable.",
        },

        # INTERMEDIATE
        {
            "question": "What is the purpose of exception handling?",
            "type": "short_answer",
            "difficulty": "intermediate",
            "keywords": ["try", "except", "error"],
            "answer": "Exception handling manages runtime errors.",
        },
        {
            "question": "What is the output of len([10, 20, 30])?",
            "type": "mcq",
            "difficulty": "intermediate",
            "options": ["2", "3", "4", "30"],
            "answer": "3",
        },

        # ADVANCED
        {
            "question": "Write a Python function to find the second largest unique number in a list.",
            "type": "code",
            "difficulty": "advanced",
            "keywords": ["sorted", "set", "second"],
            "answer": "A function that returns the second largest unique number.",
        },
        {
            "question": "Explain Python decorators and how they work.",
            "type": "short_answer",
            "difficulty": "advanced",
            "keywords": ["wrapper", "function", "decorator"],
            "answer": "Decorators modify or extend function behaviour.",
        },
    ],

    "django": [
        {
            "question": "What does ORM stand for in Django?",
            "type": "mcq",
            "difficulty": "beginner",
            "options": [
                "Object Relational Mapping",
                "Online Resource Management",
                "Object Runtime Method",
                "Open Record Model",
            ],
            "answer": "Object Relational Mapping",
        },
        {
            "question": "What is the purpose of Django models?",
            "type": "short_answer",
            "difficulty": "intermediate",
            "keywords": ["database", "table", "field"],
            "answer": "Models define database structure.",
        },
        {
            "question": "Explain Django middleware and its request-response cycle.",
            "type": "short_answer",
            "difficulty": "advanced",
            "keywords": ["request", "response", "middleware"],
            "answer": "Middleware processes requests and responses.",
        },
    ],

    "sql": [
        {
            "question": "Which SQL command retrieves data?",
            "type": "mcq",
            "difficulty": "beginner",
            "options": ["INSERT", "UPDATE", "SELECT", "DELETE"],
            "answer": "SELECT",
        },
        {
            "question": "What is the purpose of a JOIN?",
            "type": "short_answer",
            "difficulty": "intermediate",
            "keywords": ["tables", "combine", "related"],
            "answer": "JOIN combines related records from tables.",
        },
        {
            "question": "Explain the difference between a clustered and non-clustered index.",
            "type": "short_answer",
            "difficulty": "advanced",
            "keywords": ["index", "storage", "lookup"],
            "answer": "Indexes improve database data retrieval.",
        },
    ],

    "javascript": [
        {
            "question": "Which keyword declares a block-scoped variable that can be reassigned?",
            "type": "mcq",
            "difficulty": "beginner",
            "options": ["var", "let", "const", "static"],
            "answer": "let",
        },
        {
            "question": "What is a JavaScript closure?",
            "type": "short_answer",
            "difficulty": "intermediate",
            "keywords": ["function", "scope", "variable"],
            "answer": "A closure retains access to its outer scope.",
        },
        {
            "question": "Explain the JavaScript event loop.",
            "type": "short_answer",
            "difficulty": "advanced",
            "keywords": ["call stack", "queue", "event loop"],
            "answer": "The event loop coordinates asynchronous execution.",
        },
    ],

    "html": [
        {
            "question": "Which HTML tag creates a hyperlink?",
            "type": "mcq",
            "difficulty": "beginner",
            "options": ["<p>", "<a>", "<div>", "<img>"],
            "answer": "<a>",
        },
    ],

    "css": [
        {
            "question": "Which CSS property changes text color?",
            "type": "mcq",
            "difficulty": "beginner",
            "options": ["background", "font-size", "color", "border"],
            "answer": "color",
        },
    ],

    "react": [
        {
            "question": "Which React hook manages component state?",
            "type": "mcq",
            "difficulty": "beginner",
            "options": ["useEffect", "useState", "useRef", "useMemo"],
            "answer": "useState",
        },
    ],
}


def get_questions_for_skill(skill_name, difficulty=None):
    skill_key = skill_name.lower().strip()

    questions = QUESTION_BANK.get(skill_key, [])

    if difficulty:
        questions = [
            question for question in questions
            if question["difficulty"] == difficulty
        ]

    return questions


def create_skill_assessment(candidate, skill_name, difficulty="beginner"):

    allowed_difficulties = [
        "beginner",
        "intermediate",
        "advanced",
    ]

    if difficulty not in allowed_difficulties:
        return None, "Invalid assessment difficulty."

    skill = Skill.objects.filter(
        name__iexact=skill_name
    ).first()

    if not skill:
        return None, "Skill not found."

    questions = get_questions_for_skill(
        skill.name,
        difficulty
    )

    if not questions:
        return None, (
            "No questions available for this skill and difficulty."
        )

    assessment = SkillAssessment.objects.create(
        candidate=candidate,
        skill=skill,
        status="in_progress",
        total_questions=len(questions),
    )

    for index, question in enumerate(questions, start=1):

        AssessmentQuestion.objects.create(
            assessment=assessment,
            question_text=question["question"],
            question_type=question["type"],
            difficulty=question["difficulty"],
            options=question.get("options", []),
            expected_answer=question["answer"],
            evaluation_keywords=question.get("keywords", []),
            max_marks=10,
            order=index,
        )

    return assessment, "Assessment created successfully."
