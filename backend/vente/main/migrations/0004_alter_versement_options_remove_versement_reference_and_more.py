
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0003_alter_client_email'),
    ]

    operations = [

        migrations.AlterModelOptions(
            name='versement',
            options={
                'ordering': ['-dateversement', '-heureversement'],
                'verbose_name': 'Versement',
                'verbose_name_plural': 'Versements',
            },
        ),

        # Supprimer l'ancien champ reference
        migrations.RemoveField(
            model_name='versement',
            name='reference',
        ),

        # Retirer à numversement son ancien rôle de clé primaire
        migrations.AlterField(
            model_name='versement',
            name='numversement',
            field=models.CharField(
                max_length=30,
                unique=True,
                editable=False,
                blank=True,
                null=True,
            ),
        ),

        # Ajouter la nouvelle clé primaire automatique
        migrations.AddField(
            model_name='versement',
            name='id',
            field=models.AutoField(
                primary_key=True,
                serialize=False,
            ),
        ),

        migrations.AddField(
            model_name='versement',
            name='date_ordre_versement',
            field=models.DateField(
                blank=True,
                null=True,
            ),
        ),

        migrations.AddField(
            model_name='versement',
            name='nom_banque',
            field=models.CharField(
                max_length=150,
                blank=True,
                null=True,
            ),
        ),

        migrations.AddField(
            model_name='versement',
            name='numero_cheque',
            field=models.CharField(
                max_length=100,
                blank=True,
                null=True,
            ),
        ),

        migrations.AddField(
            model_name='versement',
            name='numero_ordre_versement',
            field=models.CharField(
                max_length=100,
                blank=True,
                null=True,
            ),
        ),

        migrations.AddField(
            model_name='versement',
            name='numero_piece',
            field=models.CharField(
                max_length=100,
                blank=True,
                null=True,
            ),
        ),

        migrations.AddField(
            model_name='versement',
            name='piece',
            field=models.CharField(
                max_length=30,
                choices=[
                    ('CNI', "Carte nationale d'identité"),
                    ('PASSEPORT', 'Passeport'),
                    ('PERMIS', 'Permis de conduire'),
                    ('CARTE_PRO', 'Carte professionnelle'),
                    ('AUTRE', 'Autre'),
                ],
                blank=True,
                null=True,
            ),
        ),

        migrations.AddField(
            model_name='versement',
            name='statut',
            field=models.CharField(
                max_length=20,
                choices=[
                    ('VALIDE', 'Validé'),
                    ('ANNULE', 'Annulé'),
                ],
                default='VALIDE',
            ),
        ),

        migrations.AlterField(
            model_name='versement',
            name='heureversement',
            field=models.TimeField(auto_now_add=True),
        ),

        migrations.AlterField(
            model_name='versement',
            name='lieu',
            field=models.CharField(
                max_length=30,
                choices=[
                    ('DIVO', 'Divo'),
                    ('BOUAKE', 'Bouaké'),
                    ('DABOU', 'Dabou'),
                    ('LA_ME', 'La Mé'),
                ],
            ),
        ),

        migrations.AlterModelTable(
            name='versement',
            table='versement',
        ),
    ]
