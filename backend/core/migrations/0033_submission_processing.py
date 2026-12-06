from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0032_grade_notification')]
    operations = [
        migrations.AddField(
            model_name='submissionversion', name='processing_status',
            field=models.CharField(choices=[('pending', 'Pending'), ('running', 'Running'),
                ('succeeded', 'Succeeded'), ('failed', 'Failed')], db_index=True, max_length=9, null=True),
        ),
        migrations.AddField(model_name='submissionversion', name='processing_started_at',
                            field=models.DateTimeField(null=True)),
        migrations.AddField(model_name='submissionversion', name='processing_finished_at',
                            field=models.DateTimeField(null=True)),
    ]
