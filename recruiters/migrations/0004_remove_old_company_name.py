from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('recruiters', '0003_job_processed_skills'),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
                ALTER TABLE recruiters_recruiter
                DROP COLUMN company_name
            """,
            reverse_sql="""
                ALTER TABLE recruiters_recruiter
                ADD COLUMN company_name VARCHAR(200) NOT NULL
            """
        ),
    ]