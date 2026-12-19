import pdfplumber
import re
import spacy

# Load spaCy model
nlp = spacy.load("en_core_web_sm")

# Skill List
SKILLS = [

"python",

"java",

"c",

"c++",

"django",

"html",

"css",

"javascript",

"mysql",

"sql",

"excel",

"word",

"typing",

"communication",

"leadership",

"problem solving",

"time management",

"cloud computing",

"machine learning",

"deep learning",

"artificial intelligence",

"tensorflow",

"keras",

"pandas",

"numpy",

"git",

"github"

]


# Extract Resume Text
def extract_text(file_path):

    text = ""

    with pdfplumber.open(file_path) as pdf:

        for page in pdf.pages:

            page_text = page.extract_text()

            if page_text:
                text += page_text + "\n"

    return text


# Extract Email
def extract_email(text):

    emails = re.findall(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        text
    )

    if emails:
        return emails[0]

    return ""


# Extract Phone Number
def extract_phone(text):

    phones = re.findall(
        r"\b\d{10}\b",
        text
    )

    if phones:
        return phones[0]

    return ""


# Extract Candidate Name
def extract_name(text):

    lines = text.split("\n")

    for line in lines:

        line = line.strip()

        if line.isupper():

            if len(line.split()) <= 4:

                if "CURRICULUM" not in line:

                    return line.title()

    return "Unknown"

# Extract Skills
def extract_skills(text):

    text = text.lower()

    found_skills = []

    for skill in SKILLS:

        if skill in text:

            found_skills.append(skill.title())

    return list(set(found_skills))


# Main Resume Parser
def parse_resume(file_path):

    text = extract_text(file_path)

    return {

        "name": extract_name(text),

        "email": extract_email(text),

        "phone": extract_phone(text),

        "skills": extract_skills(text),

        "text": text,

    }