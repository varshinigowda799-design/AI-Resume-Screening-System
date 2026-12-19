import re

SKILLS = [

"python",
"java",
"c",
"c++",
"django",
"flask",
"mysql",
"sql",
"html",
"css",
"javascript",
"react",
"nodejs",
"bootstrap",
"machine learning",
"deep learning",
"artificial intelligence",
"data science",
"tensorflow",
"keras",
"pandas",
"numpy",
"git",
"github",
"rest api",
"api",
"excel",
"power bi",
"communication",
"leadership",
"problem solving",
"cloud computing"

]


def extract_job_skills(job_description):

    job_description = job_description.lower()

    found = []

    for skill in SKILLS:

        if skill in job_description:

            found.append(skill)

    return list(set(found))