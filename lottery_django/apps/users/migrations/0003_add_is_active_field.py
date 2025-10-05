# Generated manually on 2025-10-01

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0002_alter_user_level'),
    ]

    operations = [
        # 添加 is_active 字段（AbstractUser的标准字段）
        migrations.AddField(
            model_name='user',
            name='is_active',
            field=models.BooleanField(
                default=True,
                help_text='Designates whether this user should be treated as active. Unselect this instead of deleting accounts.',
                verbose_name='active'
            ),
        ),
    ]

