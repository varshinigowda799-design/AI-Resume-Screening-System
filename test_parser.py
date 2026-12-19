from screening.parser import parse_resume

resume = parse_resume("media/resumes/Resume.v-1.pdf")

print("Name :", resume["name"])
print("Email :", resume["email"])
print("Phone :", resume["phone"])
print("Skills :", resume["skills"])
print("Text :")
print(resume["text"])