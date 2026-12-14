
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from main.models import (
    Utilisateur,
    ProfilUtilisateur,
    Client,
    CategorieProduit,
    Produit,
    DetailProduit,
    ProduitDetailProduit,
    Contrat,
    Versement,
    Livraison,
    Stock,
)


@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):

    model = Utilisateur

    ordering = ("nom_utilisateur",)

    list_display = (
        "idUtilisateur",
        "nom_utilisateur",
        "prenom",
        "nom",
        "courriel",
        "est_actif",
        "acces_administration",
        "is_superuser",
    )

    list_filter = (
        "est_actif",
        "acces_administration",
        "is_superuser",
    )

    search_fields = (
        "nom_utilisateur",
        "prenom",
        "nom",
        "courriel",
    )

    readonly_fields = (
        "last_login",
        "date_creation",
    )

    fieldsets = (
        ("Authentification", {
            "fields": (
                "nom_utilisateur",
                "password",
            )
        }),
        ("Informations personnelles", {
            "fields": (
                "prenom",
                "nom",
                "courriel",
            )
        }),
        ("Autorisations", {
            "fields": (
                "est_actif",
                "acces_administration",
                "is_superuser",
                "groups",
                "user_permissions",
            )
        }),
        ("Dates", {
            "fields": (
                "last_login",
                "date_creation",
            )
        }),
    )

    add_fieldsets = (
        ("Création d'un utilisateur", {
            "classes": ("wide",),
            "fields": (
                "nom_utilisateur",
                "password1",
                "password2",
                "prenom",
                "nom",
                "courriel",
                "est_actif",
                "acces_administration",
                "is_superuser",
            ),
        }),
    )


@admin.register(ProfilUtilisateur)
class ProfilUtilisateurAdmin(admin.ModelAdmin):

    list_display = (
        "idProfil",
        "user",
        "fonction",
        "contact_profil",
        "api_key",
        "date_expiration_cle_api",
    )

    search_fields = (
        "user__nom_utilisateur",
        "user__prenom",
        "user__nom",
        "fonction",
    )


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):

    list_display = (
        "idClient",
        "code_client",
        "nom_prenom",
        "contact",
        "courriel",
        "region",
        "utilisateur",
    )

    search_fields = (
        "code_client",
        "nom_prenom",
        "contact",
        "courriel",
    )

    list_filter = ("region",)


@admin.register(CategorieProduit)
class CategorieProduitAdmin(admin.ModelAdmin):

    list_display = (
        "idCategorie",
        "nom_categorie",
        "actif",
    )

    search_fields = ("nom_categorie",)

    list_filter = ("actif",)


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):

    list_display = (
        "Id_Produit",
        "code_produit",
        "designation",
        "categorie",
        "stock_disponible",
        "seuil_alerte",
        "stock_faible",
        "actif",
    )

    search_fields = (
        "code_produit",
        "designation",
    )

    list_filter = (
        "categorie",
        "actif",
    )


@admin.register(DetailProduit)
class DetailProduitAdmin(admin.ModelAdmin):

    list_display = (
        "idDetailproduit",
        "prix_unitaire_local",
        "prix_unitaire_externe",
    )

    ordering = ("idDetailproduit",)


@admin.register(ProduitDetailProduit)
class ProduitDetailProduitAdmin(admin.ModelAdmin):

    list_display = (
        "IdProduitDetailProduit",
        "produit",
        "detail_produit",
        "date_debut",
        "date_fin",
        "est_promotion",
    )

    list_filter = ("est_promotion",)


@admin.register(Contrat)
class ContratAdmin(admin.ModelAdmin):

    list_display = (
        "idContrat",
        "num_contrat",
        "client",
        "produit_detail",
        "type_vente",
        "quantite",
        "montant_total",
        "statut",
    )

    search_fields = (
        "num_contrat",
        "client__nom_prenom",
    )

    list_filter = (
        "type_vente",
        "mode_paiement",
        "statut",
    )



@admin.register(Versement)
class VersementAdmin(admin.ModelAdmin):

    list_display = (
        "idVersement",
        "num_versement",
        "contrat",
        "date_heure_versement",
        "montant_verse",
        "mode_paiement",
        "statut",
    )

    search_fields = (
        "num_versement",
        "contrat__num_contrat",
    )

    list_filter = (
        "mode_paiement",
        "statut",
        "date_heure_versement",
    )

    ordering = (
        "-date_heure_versement",
    )



@admin.register(Livraison)
class LivraisonAdmin(admin.ModelAdmin):

    list_display = (
        "idLivraison",
        "num_livraison",
        "contrat",
        "date_heure_livraison",
        "quantite_livree",
    )

    search_fields = (
        "num_livraison",
        "contrat__num_contrat",
    )


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):

    list_display = (
        "idStock",
        "num_stock",
        "produit",
        "date_mouvement",
        "type_mouvement",
        "quantite",
        "stock_initial",
        "stock_final",
    )

    search_fields = (
        "num_stock",
        "produit__designation",
    )

    list_filter = (
        "type_mouvement",
        "date_mouvement",
    )
