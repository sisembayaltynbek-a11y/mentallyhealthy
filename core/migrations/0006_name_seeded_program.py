from django.db import migrations


OLD_TITLE = '7-day womanization'
PROGRAM_TITLE = 'Өзгеріске қадам'
PROGRAM_DESCRIPTION = (
    'Қазақ тіліндегі 7 күндік практикум: өзіңді тану, құндылықтарың мен күшті '
    'жақтарыңды байқау, қалауларыңды анықтау және келесі қадамдарыңды жоспарлау. '
    'Әр күнде ойлануға арналған сұрақтар мен өз қарқыныңмен орындауға болатын '
    'шағын тәжірибе бар. Бұл практикум психотерапияны немесе медициналық көмекті '
    'алмастырмайды; жайсыздық тудыратын жаттығуды тоқтатуға не өткізіп жіберуге болады.'
)


def rename_seeded_program(apps, schema_editor):
    Program = apps.get_model('core', 'Program')
    Program.objects.using(schema_editor.connection.alias).filter(
        title=OLD_TITLE,
    ).update(title=PROGRAM_TITLE, description=PROGRAM_DESCRIPTION)


def restore_seeded_program(apps, schema_editor):
    Program = apps.get_model('core', 'Program')
    Program.objects.using(schema_editor.connection.alias).filter(
        title=PROGRAM_TITLE,
        description=PROGRAM_DESCRIPTION,
    ).update(title=OLD_TITLE)


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0005_programdayprogress'),
    ]

    operations = [
        migrations.RunPython(rename_seeded_program, restore_seeded_program),
    ]
