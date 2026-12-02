from django.contrib import admin
from .models import (
    Utilisateur,
    Personnel,
    Client,
    CategorieProduit,
    Produit,
    Contrat,
    LigneContrat,
    Versement,
    Livraison,
    LigneLivraison,
    BonLivraison,
    MouvementStock,
)


@admin.register(Utilisateur)
class UtilisateurAdmin(admin.ModelAdmin):
    list_display = ("matriculeutilisa", "user", "actif", "date_creation")
    search_fields = ("user__username",)


@admin.register(Personnel)
class PersonnelAdmin(admin.ModelAdmin):
    list_display = ("matriculeperso", "nom_prenom", "fonction", "contactperso", "actif")
    search_fields = ("nom_prenom", "contactperso")


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("codeclient", "nom_prenom", "contact", "region", "email")
    search_fields = ("codeclient", "nom_prenom", "contact")
    list_filter = ("region",)


@admin.register(CategorieProduit)
class CategorieProduitAdmin(admin.ModelAdmin):
    list_display = ("id_categorie", "nom_categorie", "actif")
    search_fields = ("nom_categorie",)


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = (
        "codeproduit",
        "designationprod",
        "categorie",
        "prix_unitaire_local",
        "prix_unitaire_externe",
        "stockdisponible",
        "actif",
    )
    search_fields = ("codeproduit", "designationprod")
    list_filter = ("categorie", "actif")


@admin.register(Contrat)
class ContratAdmin(admin.ModelAdmin):
    list_display = (
        "numcontrat",
        "client",
        "datecontrat",
        "typevente",
        "montant_total",
        "statut",
    )
    search_fields = ("numcontrat", "client__nom_prenom")
    list_filter = ("typevente", "statut", "datecontrat")


@admin.register(LigneContrat)
class LigneContratAdmin(admin.ModelAdmin):
    list_display = (
        "id_ligne_contrat",
        "contrat",
        "produit",
        "quantite",
        "prix_unitaire",
        "montant_ligne",
    )


@admin.register(Versement)
class VersementAdmin(admin.ModelAdmin):
    list_display = (
        "numversement",
        "contrat",
        "dateversement",
        "montant_verse",
        "modepaiement",
    )
    search_fields = ("numversement", "contrat__numcontrat")


@admin.register(Livraison)
class LivraisonAdmin(admin.ModelAdmin):
    list_display = ("numlivraison", "contrat", "datelivraison", "statut")
    list_filter = ("statut",)


@admin.register(LigneLivraison)
class LigneLivraisonAdmin(admin.ModelAdmin):
    list_display = ("livraison", "ligne_contrat", "quantitelivree")


@admin.register(BonLivraison)
class BonLivraisonAdmin(admin.ModelAdmin):
    list_display = ("numero_bon", "livraison", "date_emission")
    search_fields = ("numero_bon",)


@admin.register(MouvementStock)
class MouvementStockAdmin(admin.ModelAdmin):
    list_display = (
        "id_mouvement",
        "date_mouvement",
        "produit",
        "nature",
        "sens",
        "quantite",
    )
    list_filter = ("nature", "sens", "date_mouvement")
    search_fields = ("produit__designationprod",)
