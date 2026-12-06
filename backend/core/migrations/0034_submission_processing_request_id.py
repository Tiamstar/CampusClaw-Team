from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0033_submission_processing')]
    operations = [
        migrations.AddField(
            model_name='submissionversion', name='processing_request_id',
            field=models.CharField(blank=True, default='', max_length=64),
        ),
    ]
