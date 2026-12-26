from django.db import migrations


def mark_every_article_due(apps, schema_editor):
    """Matching rules changed, so compare every article again.

    A scan row only records when an article was last compared. Suggestions and the
    owner's decisions are separate rows and stay.
    """
    apps.get_model("core", "LinkSuggestionScan").objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0022_link_suggestions"),
    ]

    operations = [
        migrations.RunPython(mark_every_article_due, migrations.RunPython.noop),
    ]
