
import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('recruiters', '0004_remove_old_company_name'),
    ]

    operations = [
        migrations.CreateModel(
            name='Company',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True,
                    primary_key=True,
                    serialize=False,
                    verbose_name='ID'
                )),
                ('company_name', models.CharField(
                    max_length=100,
                    unique=True
                )),
            ],
        ),

        migrations.RenameField(
            model_name='recruiter',
            old_name='recruiter_name',
            new_name='name',
        ),

        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.RemoveField(
                    model_name='recruiter',
                    name='company_name',
                ),
            ],
        ),

        migrations.AlterField(
            model_name='job',
            name='recruiter',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='jobs',
                to='recruiters.recruiter'
            ),
        ),

        migrations.AlterField(
            model_name='recruiter',
            name='password',
            field=models.CharField(max_length=255),
        ),

        migrations.AlterField(
            model_name='recruiter',
            name='phone',
            field=models.CharField(
                max_length=10,
                validators=[
                    django.core.validators.RegexValidator(
                        message='Phone number must contain exactly 10 digits.',
                        regex='^\\d{10}$'
                    )
                ]
            ),
        ),

        migrations.RemoveField(
            model_name='job',
            name='company',
        ),

        migrations.AddField(
            model_name='recruiter',
            name='company',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='recruiters',
                to='recruiters.company'
            ),
        ),

        migrations.AddField(
            model_name='job',
            name='company',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='jobs',
                to='recruiters.company'
            ),
        ),
    ]
