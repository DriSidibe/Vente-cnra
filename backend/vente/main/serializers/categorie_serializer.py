
from rest_framework import serializers
from main.models import Categorie, Produit


class CategorieSerializer(serializers.ModelSerializer):
    nombreProduits = serializers.SerializerMethodField()
    quantiteTotale = serializers.SerializerMethodField()

    class Meta:
        model = Categorie
        fields = [
            'id',
            'nom',
            'description',
            'nombreProduits',
            'quantiteTotale',
            'date_creation',
            'actif',
        ]
        read_only_fields = [
            'id',
            'nombreProduits',
            'quantiteTotale',
            'date_creation',
        ]

    def validate_nom(self, value):
        nom = value.strip()

        if not nom:
            raise serializers.ValidationError(
                "Le nom de la catégorie est obligatoire."
            )

        doublon = Categorie.objects.filter(nom__iexact=nom)

        if self.instance:
            doublon = doublon.exclude(pk=self.instance.pk)

        if doublon.exists():
            raise serializers.ValidationError(
                "Cette catégorie existe déjà."
            )

        return nom

    def get_nombreProduits(self, obj):
        return Produit.objects.filter(categorie=obj.nom).count()

    def get_quantiteTotale(self, obj):
        produits = Produit.objects.filter(categorie=obj.nom)

        return sum(
            produit.quantite or 0
            for produit in produits.only('quantite')
        )
