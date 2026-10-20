from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('projects', '0001_initial'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='project',
            options={'ordering': ['-created_at', 'name'],
                     'verbose_name': 'проект', 'verbose_name_plural': 'проекты'},
        ),
        migrations.RemoveConstraint(
            model_name='project',
            name='project_status_valid',
        ),
        migrations.AlterField(
            model_name='project',
            name='status',
            field=models.CharField(choices=[('open', 'Открыт'), ('closed', 'Закрыт')],
                                   default='open', max_length=6, verbose_name='Статус'),
        ),
    ]
