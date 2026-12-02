
from rest_framework import serializers

from main.models import (
    CategorieProduit,
    Utilisateur,
    Personnel,
    Client,
    Produit,
    Contrat,
    LigneContrat,
    Versement,
    Livraison,
    LigneLivraison,
    BonLivraison,
    MouvementStock,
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

    class Meta:
        model = Produit
        fields = "__all__"


# =====================================================
# 6. CONTRAT
# =====================================================

class ContratSerializer(serializers.ModelSerializer):

    cumul_versement = serializers.ReadOnlyField()

    class Meta:
        model = Contrat
        fields = "__all__"


# =====================================================
# 7. LIGNE DE CONTRAT
# =====================================================

class LigneContratSerializer(serializers.ModelSerializer):

    class Meta:
        model = LigneContrat
        fields = "__all__"


# =====================================================
# 8. VERSEMENT
# =====================================================

class VersementSerializer(serializers.ModelSerializer):

    class Meta:
        model = Versement
        fields = "__all__"


# =====================================================
# 9. LIVRAISON
# =====================================================

class LivraisonSerializer(serializers.ModelSerializer):

    class Meta:
        model = Livraison
        fields = "__all__"


# =====================================================
# 10. LIGNE DE LIVRAISON
# =====================================================

class LigneLivraisonSerializer(serializers.ModelSerializer):

    class Meta:
        model = LigneLivraison
        fields = "__all__"


# =====================================================
# 11. BON DE LIVRAISON
# =====================================================

class BonLivraisonSerializer(serializers.ModelSerializer):

    class Meta:
        model = BonLivraison
        fields = "__all__"


# =====================================================
# 12. MOUVEMENT DE STOCK
# =====================================================

class MouvementStockSerializer(serializers.ModelSerializer):

    class Meta:
        model = MouvementStock
        fields = "__all__"
