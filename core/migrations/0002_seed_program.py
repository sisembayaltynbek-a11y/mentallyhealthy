from django.db import migrations


PROGRAM_TITLE = '7-day womanization'
PROGRAM_DESCRIPTION = (
    'Қазақ тіліндегі 7 күндік өзін-өзі тану және жеке даму практикумы. '
    'Бағдарламада рөлдер мен қажеттіліктерді байқау, құндылықтарды бағалау, '
    'шектеуші ойларды зерттеу, тілектер мен мақсаттарды анықтау, қабілеттерді '
    'тану, өзін білдіру мен жеке шекараларды құрметтеу, тәжірибені қорытындылап '
    'келесі қадамдарды жоспарлау қамтылады. Жаттығуларға күнделік жазу, ой '
    'елегінен өткізу, зейін мен тынысқа назар аудару, өзін қолдау және болашаққа '
    'хат жазу кіреді; оларды өз қарқыныңмен орындауға болады. Бұл практикум '
    'психотерапияны немесе медициналық көмекті алмастырмайды; жайсыздық '
    'тудыратын жаттығуды тоқтатуға не өткізіп жіберуге болады.'
)


def seed_program(apps, schema_editor):
    Program = apps.get_model('core', 'Program')
    Program.objects.using(schema_editor.connection.alias).update_or_create(
        title=PROGRAM_TITLE,
        defaults={'description': PROGRAM_DESCRIPTION},
    )


def remove_program(apps, schema_editor):
    Program = apps.get_model('core', 'Program')
    Program.objects.using(schema_editor.connection.alias).filter(
        title=PROGRAM_TITLE,
        description=PROGRAM_DESCRIPTION,
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_program, remove_program),
    ]
