import openpyxl
from django.http import HttpResponse
from screening.models import Application


def export_excel(request):

    workbook = openpyxl.Workbook()

    sheet = workbook.active

    sheet.title = "Applications"

    headers = [
        "Candidate",
        "Job",
        "AI Score",
        "ATS Score",
        "Recommendation",
        "Status",
    ]

    for col, header in enumerate(headers, start=1):
        sheet.cell(row=1, column=col).value = header

    applications = Application.objects.all()

    row = 2

    for app in applications:

        sheet.cell(row=row, column=1).value = app.candidate.full_name
        sheet.cell(row=row, column=2).value = app.job.job_title
        sheet.cell(row=row, column=3).value = app.match_score
        sheet.cell(row=row, column=4).value = app.ats_score
        sheet.cell(row=row, column=5).value = app.recommendation
        sheet.cell(row=row, column=6).value = app.status

        row += 1

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    response["Content-Disposition"] = (
        'attachment; filename="Applications_Report.xlsx"'
    )

    workbook.save(response)

    return response