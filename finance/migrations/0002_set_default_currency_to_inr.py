from django.db import migrations, models


def update_existing_profile_currency(apps, schema_editor):
    Profile = apps.get_model('finance', 'Profile')
    Profile.objects.filter(currency_preference='$').update(currency_preference='₹')


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='profile',
            name='currency_preference',
            field=models.CharField(default='₹', max_length=3),
        ),
        migrations.RunPython(
            update_existing_profile_currency,
            migrations.RunPython.noop,
        ),
    ]
