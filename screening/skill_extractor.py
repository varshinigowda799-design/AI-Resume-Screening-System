
import re

SKILL_DATABASE = {
    "Python": ["python"],
    "Java": ["java"],
    "JavaScript": ["javascript"],
    "C": ["c programming"],
    "C++": ["c++"],
    "HTML": ["html"],
    "CSS": ["css"],
    "Django": ["django"],
    "Flask": ["flask"],
    "React": ["react", "react.js"],
    "Node.js": ["node.js", "nodejs"],
    "SQL": ["sql"],
    "MySQL": ["mysql"],
    "Oracle": ["oracle"],
    "MongoDB": ["mongodb"],
    "Machine Learning": ["machine learning"],
    "Deep Learning": ["deep learning"],
    "Data Science": ["data science"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Git": ["git"],
    "AWS": ["aws"],
    "Power BI": ["power bi"],
    "Excel": ["excel"]
}


def extract_skills(resume_text):

    resume_text = (resume_text or "").lower()

    extracted_skills = []

    for skill, keywords in SKILL_DATABASE.items():

        for keyword in keywords:

            pattern = (
                r"(?<![a-z0-9])"
                + re.escape(keyword.lower())
                + r"(?![a-z0-9])"
            )

            if re.search(pattern, resume_text):

                extracted_skills.append(skill)
                break

    return extracted_skills
