
from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework import serializers

from main.models import (
    ProfilUtilisateur,
    Client,
    CategorieProduit,
    Produit,
    DetailProduit,
    Contrat,
    Versement,
    Livraison,
    Stock,
)


Utilisateur = get_user_model()


# ==========================================================
# 1. UTILISATEUR
# ==========================================================

class UtilisateurSerializer(serializers.ModelSerializer):
    """
    L'utilisateur représente également le personnel du CNRA.
    Il n'existe donc pas de modèle Personnel séparé.
    """

    password = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=False
    )

    class Meta:
        model = Utilisateur
        fields = "__all__"
        extra_kwargs = {
            "password": {"write_only": True, "required": False},
        }

    def create(self, validated_data):
        password = validated_data.pop("password", None)

        utilisateur = Utilisateur(**validated_data)

        if password:
            utilisateur.set_password(password)
        else:
            utilisateur.set_unusable_password()

        utilisateur.save()
        return utilisateur

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)

        for attribut, valeur in validated_data.items():
            setattr(instance, attribut, valeur)

        if password:
            instance.set_password(password)

        instance.save()
        return instance


# ==========================================================
# 2. PROFIL UTILISATEUR
# ==========================================================

class ProfilUtilisateurSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProfilUtilisateur
        fields = "__all__"

        read_only_fields = (
            "api_key",
            "date_expiration_cle_api",
        )


# ==========================================================
# 3. CLIENT
# ==========================================================

class ClientSerializer(serializers.ModelSerializer):

    class Meta:
        model = Client
        fields = "__all__"



# ==========================================================
# 4. CATEGORIE PRODUIT
# ==========================================================

class CategorieProduitSerializer(serializers.ModelSerializer):

    class Meta:
        model = CategorieProduit
        fields = "__all__"


# ==========================================================
# 5. PRODUIT
# ==========================================================

class ProduitSerializer(serializers.ModelSerializer):

    stock_faible = serializers.SerializerMethodField()

    class Meta:
        model = Produit
        fields = "__all__"

    def get_stock_faible(self, obj):
        """
        Indique si le stock disponible a atteint
        ou est inférieur au seuil d'alerte.
        """
        return obj.stock_disponible <= obj.seuil_alerte


# ==========================================================
# 6. DETAIL PRODUIT
# ==========================================================

class DetailProduitSerializer(serializers.ModelSerializer):

    class Meta:
        model = DetailProduit
        fields = "__all__"




# ==========================================================
# 8. CONTRAT
# ==========================================================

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
            "num_contrat",
            "montant_total",
            "utilisateur",
        )

    def validate(self, attrs):
        """
        Vérifications complémentaires avant l'enregistrement
        du contrat.
        """

        instance = self.instance

        detail = attrs.get(
            "detail_produit",
            instance.detail_produit if instance else None
        )

        type_vente = attrs.get(
            "type_vente",
            instance.type_vente if instance else None
        )

        quantite = attrs.get(
            "quantite",
            instance.quantite if instance else None
        )

        prix_unitaire = attrs.get(
            "prix_unitaire",
            instance.prix_unitaire if instance else None
        )

        if quantite is not None and quantite <= 0:
            raise serializers.ValidationError({
                "quantite": "La quantité doit être supérieure à zéro."
            })

        if prix_unitaire is not None and prix_unitaire <= 0:
            raise serializers.ValidationError({
                "prix_unitaire": "Le prix unitaire doit être supérieur à zéro."
            })

        if detail and type_vente and prix_unitaire is not None:
            if type_vente == "LOCAL":
                prix_attendu = detail.prix_unitaire_local

            elif type_vente == "EXTERNE":
                prix_attendu = detail.prix_unitaire_externe

            else:
                raise serializers.ValidationError({
                    "type_vente": "Le type de vente est invalide."
                })

            if prix_unitaire != prix_attendu:
                raise serializers.ValidationError({
                    "prix_unitaire": (
                        "Le prix unitaire ne correspond pas au tarif "
                        "du produit sélectionné."
                    )
                })

        if quantite is not None and prix_unitaire is not None:
            pourcentage_securite = attrs.get(
                "pourcentage_securite",
                instance.pourcentage_securite if instance else Decimal("0.00")
            )

            frais_timbre = attrs.get(
                "frais_timbre",
                instance.frais_timbre if instance else Decimal("0.00")
            )

            montant_ht = prix_unitaire * quantite
            remise = montant_ht * pourcentage_securite / 100

            attrs["montant_total"] = (
                montant_ht - remise + frais_timbre
            ).quantize(Decimal("0.01"))

        return attrs

    def create(self, validated_data):
        numeros = Contrat.objects.filter(
            num_contrat__regex=r"^CONT-[0-9]+$"
        ).values_list("num_contrat", flat=True)

        dernier_numero = max(
            (int(numero.split("-")[1]) for numero in numeros),
            default=0
        )

        validated_data["num_contrat"] = f"CONT-{dernier_numero + 1}"

        return super().create(validated_data)


# ==========================================================
# 9. VERSEMENT
# ==========================================================

class VersementSerializer(serializers.ModelSerializer):

    class Meta:
        model = Versement
        fields = "__all__"

        read_only_fields = (
            "num_versement",
            "date_heure_versement",
        )

    def validate(self, attrs):
        """
        Empêche un versement de dépasser le montant restant
        à payer du contrat.
        """

        instance = self.instance

        contrat = attrs.get(
            "contrat",
            instance.contrat if instance else None
        )

        montant = attrs.get(
            "montant_verse",
            instance.montant_verse if instance else None
        )

        statut = attrs.get(
            "statut",
            instance.statut if instance else "VALIDE"
        )

        if montant is not None and montant <= 0:
            raise serializers.ValidationError({
                "montant_verse": "Le montant doit être supérieur à zéro."
            })

        if contrat and montant is not None and statut == "VALIDE":

            deja_verse = contrat.cumul_versement

            # En cas de modification, on retire l'ancien versement
            # du calcul s'il était déjà validé.
            if instance and instance.statut == "VALIDE":
                deja_verse -= instance.montant_verse

            if deja_verse + montant > contrat.montant_total:
                raise serializers.ValidationError({
                    "montant_verse": (
                        "Le montant dépasse le reste à payer du contrat."
                    )
                })

        return attrs


# ==========================================================
# 10. LIVRAISON
# ==========================================================

class LivraisonSerializer(serializers.ModelSerializer):

    class Meta:
        model = Livraison
        fields = "__all__"

        read_only_fields = (
            "num_livraison",
            "date_heure_livraison",
        )

    def validate(self, attrs):
        """
        Vérifie que la quantité livrée ne dépasse pas
        la quantité prévue dans le contrat.
        """

        instance = self.instance

        contrat = attrs.get(
            "contrat",
            instance.contrat if instance else None
        )

        quantite = attrs.get(
            "quantite_livree",
            instance.quantite_livree if instance else None
        )

        if quantite is not None and quantite <= 0:
            raise serializers.ValidationError({
                "quantite_livree": (
                    "La quantité livrée doit être supérieure à zéro."
                )
            })

        if contrat and quantite is not None:

            deja_livre = contrat.cumul_livraison

            # En cas de modification, on retire l'ancienne quantité.
            if instance:
                deja_livre -= instance.quantite_livree

            if deja_livre + quantite > contrat.quantite:
                raise serializers.ValidationError({
                    "quantite_livree": (
                        "La quantité dépasse la quantité prévue au contrat."
                    )
                })

        return attrs


# ==========================================================
# 11. STOCK
# ==========================================================

class StockSerializer(serializers.ModelSerializer):

    nom_produit = serializers.CharField(
        source="produit.designation",
        read_only=True
    )

    class Meta:
        model = Stock
        fields = "__all__"

        read_only_fields = (
            "num_stock",
            "date_mouvement",
            "stock_initial",
            "stock_final",
        )

    def validate(self, attrs):
        """
        Vérifie les quantités et la disponibilité du stock
        avant une sortie.
        """

        instance = self.instance

        type_mouvement = attrs.get(
            "type_mouvement",
            instance.type_mouvement if instance else None
        )

        quantite = attrs.get(
            "quantite",
            instance.quantite if instance else None
        )

        produit = attrs.get(
            "produit",
            instance.produit if instance else None
        )

        if quantite is not None and quantite <= 0:
            raise serializers.ValidationError({
                "quantite": "La quantité doit être supérieure à zéro."
            })

        if type_mouvement == "SORTIE" and produit and quantite:

            stock_disponible = produit.stock_disponible

            # On rétablit virtuellement l'effet de l'ancien mouvement
            # lors d'une modification.
            if instance:
                ancien_produit = instance.produit

                if ancien_produit.pk == produit.pk:
                    if instance.type_mouvement == "ENTREE":
                        stock_disponible -= instance.quantite
                    elif instance.type_mouvement == "SORTIE":
                        stock_disponible += instance.quantite

            if stock_disponible < quantite:
                raise serializers.ValidationError({
                    "quantite": "Stock insuffisant pour effectuer cette sortie."
                })

        return attrs
