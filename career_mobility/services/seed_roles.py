
from career_mobility.models import Skill, OccupationRole, RoleSkillRequirement


ROLE_DATA = {
    "Python Developer": {
        "Python": 1.0,
        "Django": 0.9,
        "SQL": 0.8,
        "Git": 0.6,
        "REST API": 0.8,
    },

    "Backend Developer": {
        "Python": 0.8,
        "Django": 0.9,
        "SQL": 0.9,
        "MySQL": 0.8,
        "Git": 0.6,
        "REST API": 1.0,
    },

    "Full Stack Developer": {
        "HTML": 0.8,
        "CSS": 0.8,
        "JavaScript": 1.0,
        "React": 0.9,
        "Node.js": 0.8,
        "SQL": 0.7,
        "Git": 0.6,
    },

    "Data Analyst": {
        "Python": 0.8,
        "SQL": 1.0,
        "Excel": 0.9,
        "Power BI": 0.9,
        "Pandas": 0.8,
        "NumPy": 0.7,
    },

    "Machine Learning Engineer": {
        "Python": 1.0,
        "Machine Learning": 1.0,
        "Deep Learning": 0.9,
        "Pandas": 0.8,
        "NumPy": 0.8,
        "SQL": 0.6,
    },
}


def seed_roles():

    for role_name, skill_data in ROLE_DATA.items():

        role, _ = OccupationRole.objects.get_or_create(
            title=role_name
        )

        for skill_name, importance in skill_data.items():

            skill, _ = Skill.objects.get_or_create(
                name=skill_name
            )

            RoleSkillRequirement.objects.update_or_create(
                role=role,
                skill=skill,
                defaults={
                    "importance": importance,
                    "is_required": importance >= 0.9,
                }
            )

    print("Career roles and skill requirements added successfully!")
