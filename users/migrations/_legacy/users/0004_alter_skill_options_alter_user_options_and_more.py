from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("skills", "0002_move_skill_state"),
        ('users', '0003_move_skill_to_users'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='skill',
            options={'ordering': ['name'], 'verbose_name': 'навык',
                     'verbose_name_plural': 'навыки'},
        ),
        migrations.AlterModelOptions(
            name='user',
            options={'ordering': ['-date_joined', 'email'],
                     'verbose_name': 'пользователь', 'verbose_name_plural': 'пользователи'},
        ),
        migrations.RemoveConstraint(
            model_name='skill',
            name='skill_name_unique_lower',
        ),
        migrations.RemoveConstraint(
            model_name='user',
            name='user_email_unique_lower',
        ),
        migrations.RemoveConstraint(
            model_name='user',
            name='user_phone_unique_number',
        ),
        migrations.AlterField(
            model_name='skill',
            name='name',
            field=models.CharField(max_length=124, unique=True, verbose_name='Название навыка'),
        ),
        migrations.AlterField(
            model_name='user',
            name='email',
            field=models.EmailField(max_length=254, unique=True, verbose_name='Электронная почта'),
        ),
    ]
