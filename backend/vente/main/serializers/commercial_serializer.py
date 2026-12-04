
from rest_framework import serializers

from main.models import (
    CategorieProduit,
    Utilisateur,
    Personnel,
    Client,
    Produit,
    Contrat,
    Versement,
    Livraison,
    BonLivraison,
    Stock,
)


# =====================================================
# 1. CATEGORIE PRODUIT
# =====================================================

class CategorieProduitSerializer(serializers.ModelSerializer):

    class Meta:
        model = CategorieProduit
        fields = "__all__"


# =====================================================
# 2. UTILISATEUR
# =====================================================

class UtilisateurSerializer(serializers.ModelSerializer):

    username = serializers.CharField(
        source="user.username",
        read_only=True
    )

    class Meta:
        model = Utilisateur
        fields = "__all__"


# =====================================================
# 3. PERSONNEL
# =====================================================

class PersonnelSerializer(serializers.ModelSerializer):

    class Meta:
        model = Personnel
        fields = "__all__"


# =====================================================
# 4. CLIENT
# =====================================================

class ClientSerializer(serializers.ModelSerializer):

    class Meta:
        model = Client
        fields = "__all__"


# =====================================================
# 5. PRODUIT
# =====================================================

class ProduitSerializer(serializers.ModelSerializer):

    stock_faible = serializers.ReadOnlyField()

    class Meta:
        model = Produit
        fields = "__all__"


# =====================================================
# 6. CONTRAT
# =====================================================

class ContratSerializer(serializers.ModelSerializer):

    cumul_versement = serializers.ReadOnlyField()
    reste_a_payer = serializers.ReadOnlyField()

    cumul_livraison = serializers.ReadOnlyField()
    reste_a_livrer = serializers.ReadOnlyField()

    honore = serializers.ReadOnlyField()

    class Meta:
        model = Contrat

        fields = "__all__"

        read_only_fields = (
            "datecontrat",
            "montant_total",
            "volant_securite",
            "remise",
            "utilisateur",
            "cumul_versement",
            "reste_a_payer",
            "cumul_livraison",
            "reste_a_livrer",
            "honore",
        )


# =====================================================
# 7. VERSEMENT
# =====================================================

class VersementSerializer(serializers.ModelSerializer):

    class Meta:
        model = Versement
        fields = "__all__"

        read_only_fields = (
            "dateversement",
        )

    def validate(self, attrs):

        instance = self.instance

        contrat = attrs.get(
            "contrat",
            instance.contrat if instance else None
        )

        montant = attrs.get(
            "montant_verse",
            instance.montant_verse if instance else None
        )

        if contrat and montant is not None:

            deja_verse = contrat.cumul_versement

            if instance:
                deja_verse -= instance.montant_verse

            if deja_verse + montant > contrat.montant_total:
                raise serializers.ValidationError({
                    "montant_verse": (
                        "Le montant dépasse le reste à payer du contrat."
                    )
                })

        return attrs


# =====================================================
# 8. LIVRAISON
# =====================================================

class LivraisonSerializer(serializers.ModelSerializer):

    class Meta:
        model = Livraison
        fields = "__all__"

        read_only_fields = (
            "datelivraison",
        )

    def validate(self, attrs):

        instance = self.instance

        contrat = attrs.get(
            "contrat",
            instance.contrat if instance else None
        )

        statut = attrs.get(
            "statut",
            instance.statut if instance else "EN_PREPARATION"
        )

        quantite = attrs.get(
            "quantite_livree",
            instance.quantite_livree if instance else 0
        )

        if contrat and statut == "LIVREE":

            deja_livre = contrat.cumul_livraison

            if instance and instance.statut == "LIVREE":
                deja_livre -= instance.quantite_livree

            if deja_livre + quantite > contrat.quantite:
                raise serializers.ValidationError({
                    "quantite_livree": (
                        "La quantité dépasse la quantité commandée."
                    )
                })

        return attrs


# =====================================================
# 9. BON DE LIVRAISON
# =====================================================

class BonLivraisonSerializer(serializers.ModelSerializer):

    class Meta:
        model = BonLivraison
        fields = "__all__"

        read_only_fields = (
            "date_emission",
        )


# =====================================================
# 10. STOCK
# =====================================================

class StockSerializer(serializers.ModelSerializer):

    nom_produit = serializers.CharField(
        source="produit.designationprod",
        read_only=True
    )

    class Meta:
        model = Stock
        fields = "__all__"

        read_only_fields = (
            "date_stock",
        )

    def validate(self, attrs):

        type_stock = attrs.get(
            "type_stock",
            self.instance.type_stock if self.instance else None
        )

        quantite = attrs.get(
            "quantite",
            self.instance.quantite if self.instance else None
        )

        produit = attrs.get(
            "produit",
            self.instance.produit if self.instance else None
        )

        # Vérification du stock disponible pour une sortie
        if type_stock == "SORTIE" and produit and quantite:

            stock_disponible = produit.stockdisponible

            # Lors d'une modification, on rétablit virtuellement
            # l'effet de l'ancien enregistrement.
            if self.instance:
                ancien = self.instance

                if ancien.produit_id == produit.pk:
                    if ancien.type_stock == "ENTREE":
                        stock_disponible -= ancien.quantite
                    else:
                        stock_disponible += ancien.quantite

            if stock_disponible < quantite:
                raise serializers.ValidationError({
                    "quantite": "Stock insuffisant pour cette sortie."
                })

        return attrs
