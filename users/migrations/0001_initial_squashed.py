import django.utils.timezone
from django.db import migrations, models

import users.managers


class Migration(migrations.Migration):

    replaces = [
        ('skills', '0001_initial'),
        ('skills', '0002_move_skill_state'),
        ('users', '0001_initial'),
        ('users', '0002_user_user_phone_unique_number'),
        ('users', '0003_move_skill_to_users'),
        ('users', '0004_alter_skill_options_alter_user_options_and_more'),
    ]

    initial = True

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('contenttypes', '0002_remove_content_type_name'),
    ]

    operations = [
        migrations.CreateModel(
            name='Skill',
            fields=[
                ('id', models.BigAutoField(auto_created=True,
                 primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(
                    max_length=124, unique=True, verbose_name='Название навыка')),
            ],
            options={
                'db_table': 'skills_skill',
                'ordering': ['name'],
                'constraints': [],
                'indexes': [],
                'verbose_name': 'навык',
                'verbose_name_plural': 'навыки',
            },
        ),
        migrations.CreateModel(
            name='User',
            fields=[
                ('id', models.BigAutoField(auto_created=True,
                 primary_key=True, serialize=False, verbose_name='ID')),
                ('password', models.CharField(max_length=128, verbose_name='password')),
                ('last_login', models.DateTimeField(
                    blank=True, null=True, verbose_name='last login')),
                ('is_superuser', models.BooleanField(default=False,
                 help_text=(
                     'Designates that this user has all permissions without '
                     'explicitly assigning them.'),
                 verbose_name='superuser status')),
                ('is_staff', models.BooleanField(default=False,
                 help_text='Designates whether the user can log into this admin site.',
                 verbose_name='staff status')),
                ('is_active', models.BooleanField(
                    default=True,
                    help_text=(
                        'Designates whether this user should be treated as active. '
                        'Unselect this instead of deleting accounts.'),
                    verbose_name='active')),
                ('date_joined', models.DateTimeField(
                    default=django.utils.timezone.now, verbose_name='date joined')),
                ('email', models.EmailField(
                    max_length=254, unique=True, verbose_name='Электронная почта')),
                ('name', models.CharField(max_length=124, verbose_name='Имя')),
                ('surname', models.CharField(max_length=124, verbose_name='Фамилия')),
                ('avatar', models.ImageField(upload_to='avatars/', verbose_name='Аватар')),
                ('phone', models.CharField(max_length=12, verbose_name='Телефон')),
                ('github_url', models.URLField(blank=True, verbose_name='Ссылка на GitHub')),
                ('about', models.TextField(blank=True, max_length=256, verbose_name='О себе')),
                ('groups', models.ManyToManyField(
                    blank=True,
                    help_text=(
                        'The groups this user belongs to. A user will get all permissions '
                        'granted to each of their groups.'),
                    related_name='user_set', related_query_name='user', to='auth.group',
                    verbose_name='groups')),
                ('skills', models.ManyToManyField(blank=True,
                 related_name='users', to='users.skill', verbose_name='Навыки')),
                ('user_permissions', models.ManyToManyField(
                    blank=True, help_text='Specific permissions for this user.',
                    related_name='user_set', related_query_name='user', to='auth.permission',
                    verbose_name='user permissions')),
            ],
            options={
                'verbose_name': 'пользователь',
                'verbose_name_plural': 'пользователи',
                'abstract': False,
                'constraints': [],
                'indexes': [],
                'ordering': ['-date_joined', 'email'],
            },
            managers=[
                ('objects', users.managers.UserManager()),
            ],
        ),
    ]
