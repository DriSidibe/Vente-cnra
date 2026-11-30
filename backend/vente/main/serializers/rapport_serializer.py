
from rest_framework import serializers
from main.models import Vente, LigneVente


class LigneRapportSerializer(serializers.ModelSerializer):

    produit_nom = serializers.CharField(
        source='produit.nom',
        read_only=True
    )

    class Meta:
        model = LigneVente
        fields = [
            'id',
            'produit',
            'produit_nom',
            'quantite',
            'prix_unitaire',
            'sous_total',
        ]


class RapportSerializer(serializers.ModelSerializer):

    lignes = LigneRapportSerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = Vente
        fields = [
            'id',
            'client',
            'date_vente',
            'montant_total',
            'paiement',
            'statut',
            'lignes',
        ]
