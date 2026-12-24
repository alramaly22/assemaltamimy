import django.db.models.deletion
from django.db import migrations, models


def drop_training_12(apps, schema_editor):
    """'Training only' is sold as a 4-week plan only. Delete the 12-week row, or just hide it if it already has orders."""
    Package = apps.get_model("payments", "Package")
    for p in Package.objects.filter(code="training", weeks=12):
        if p.orders.exists():
            p.is_active = p.is_visible = False
            p.save(update_fields=["is_active", "is_visible"])
        else:
            p.delete()


class Migration(migrations.Migration):
    dependencies = [("payments", "0004_four_week_prices")]
    operations = [
        migrations.AddField(
            model_name="package", name="payment_link",
            field=models.URLField(
                blank=True, max_length=500, verbose_name="Fawaterk payment link",
                help_text="The Fawaterk payment link for this package (https). The 'Subscribe' button on the package page opens it. Empty = the button is disabled."),
        ),
        migrations.AlterField(
            model_name="formsubmission", name="order",
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE,
                                       related_name="submission", to="payments.order"),
        ),
        migrations.AddField(model_name="formsubmission", name="name", field=models.CharField(blank=True, max_length=150)),
        migrations.AddField(model_name="formsubmission", name="email", field=models.EmailField(blank=True, max_length=254)),
        migrations.AddField(model_name="formsubmission", name="package_label", field=models.CharField(blank=True, max_length=160)),
        migrations.AlterModelOptions(name="formsubmission", options={"ordering": ["-created_at"]}),
        migrations.RunPython(drop_training_12, migrations.RunPython.noop),
    ]
