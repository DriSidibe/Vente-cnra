from django.contrib import admin

from .models import (
    Utilisateur,
    Personnel,
    Client,
    CategorieProduit,
    Produit,
    Contrat,
    Versement,
    Livraison,
    BonLivraison,
    Stock,
)


@admin.register(Utilisateur)
class UtilisateurAdmin(admin.ModelAdmin):
    list_display = (
        "matriculeutilisa",
        "user",
        "actif",
        "date_creation",
    )
    search_fields = ("user__username", "user__email")
    list_filter = ("actif",)


@admin.register(Personnel)
class PersonnelAdmin(admin.ModelAdmin):
    list_display = (
        "matriculeperso",
        "nom_prenom",
        "fonction",
        "contactperso",
        "actif",
    )
    search_fields = ("nom_prenom", "contactperso")
    list_filter = ("fonction", "actif")


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = (
        "codeclient",
        "nom_prenom",
        "contact",
        "region",
        "email",
    )
    search_fields = ("codeclient", "nom_prenom", "contact")
    list_filter = ("region",)


@admin.register(CategorieProduit)
class CategorieProduitAdmin(admin.ModelAdmin):
    list_display = ("id_categorie", "nom_categorie", "actif")
    search_fields = ("nom_categorie",)
    list_filter = ("actif",)


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = (
        "codeproduit",
        "designationprod",
        "prix_unitaire_local",
        "prix_unitaire_externe",
        "stockdisponible",
        "seuil_alerte",
        "actif",
    )
    search_fields = ("codeproduit", "designationprod")
    list_filter = ("actif", "categorie")


@admin.register(Contrat)
class ContratAdmin(admin.ModelAdmin):
    list_display = (
        "numcontrat",
        "client",
        "produit",
        "datecontrat",
        "typevente",
        "quantite",
        "prix_unitaire",
        "montant_total",
        "statut",
    )
    search_fields = ("numcontrat", "client__nom_prenom")
    list_filter = ("typevente", "statut", "datecontrat")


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
    list_filter = ("modepaiement", "dateversement")


@admin.register(Livraison)
class LivraisonAdmin(admin.ModelAdmin):
    list_display = (
        "numlivraison",
        "contrat",
        "datelivraison",
        "statut",
    )
    search_fields = ("numlivraison", "contrat__numcontrat")
    list_filter = ("statut", "datelivraison")


@admin.register(BonLivraison)
class BonLivraisonAdmin(admin.ModelAdmin):
    list_display = (
        "idbonlivre",
        "numero_bon",
        "date_emission",
        "livraison",
    )
    search_fields = ("numero_bon",)


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = (
        "numstock",
        "produit",
        "type_stock",
        "quantite",
        "date_stock",
        "utilisateur",
    )

    list_filter = (
        "type_stock",
        "date_stock",
    )

    search_fields = (
        "numstock",
        "produit__designationprod",
        "motif",
    )

    ordering = ("-date_stock",)