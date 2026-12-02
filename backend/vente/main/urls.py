
from django.urls import path

from main import views


urlpatterns = [

    # ==========================================
    # AUTHENTIFICATION
    # ==========================================

    path("connexion/", views.connexion, name="connexion"),
    path("inscription/", views.inscription, name="inscription"),
    path("deconnexion/", views.deconnexion, name="deconnexion"),
    path("moi/", views.moi, name="moi"),
    path("users/", views.users, name="users"),

    # ==========================================
    # CATEGORIES
    # ==========================================

    path(
        "categories/",
        views.gestion_api,
        {"ressource": "categories"},
        name="categories"
    ),

    path(
        "categories/<str:pk>/",
        views.gestion_api,
        {"ressource": "categories"},
        name="detail_categorie"
    ),

    # ==========================================
    # UTILISATEURS
    # ==========================================

    path(
        "utilisateurs/",
        views.gestion_api,
        {"ressource": "utilisateurs"},
        name="utilisateurs"
    ),

    path(
        "utilisateurs/<str:pk>/",
        views.gestion_api,
        {"ressource": "utilisateurs"},
        name="detail_utilisateur"
    ),

    # ==========================================
    # PERSONNELS
    # ==========================================

    path(
        "personnels/",
        views.gestion_api,
        {"ressource": "personnels"},
        name="personnels"
    ),

    path(
        "personnels/<str:pk>/",
        views.gestion_api,
        {"ressource": "personnels"},
        name="detail_personnel"
    ),

    # ==========================================
    # CLIENTS
    # ==========================================

    path(
        "clients/",
        views.gestion_api,
        {"ressource": "clients"},
        name="clients"
    ),

    path(
        "clients/<str:pk>/",
        views.gestion_api,
        {"ressource": "clients"},
        name="detail_client"
    ),

    # ==========================================
    # PRODUITS
    # ==========================================

    path(
        "produits/",
        views.gestion_api,
        {"ressource": "produits"},
        name="produits"
    ),

    path(
        "produits/<str:pk>/",
        views.gestion_api,
        {"ressource": "produits"},
        name="detail_produit"
    ),

    # ==========================================
    # CONTRATS
    # ==========================================

    path(
        "contrats/",
        views.gestion_api,
        {"ressource": "contrats"},
        name="gestion_contrats"
    ),

    path(
        "contrats/liste/",
        views.contrats,
        name="liste_contrats"
    ),

    path(
        "contrats/<str:pk>/",
        views.gestion_api,
        {"ressource": "contrats"},
        name="detail_contrat"
    ),

    # ==========================================
    # LIGNES DE CONTRAT
    # ==========================================

    path(
        "lignes-contrat/",
        views.gestion_api,
        {"ressource": "lignes-contrat"},
        name="lignes_contrat"
    ),

    path(
        "lignes-contrat/<str:pk>/",
        views.gestion_api,
        {"ressource": "lignes-contrat"},
        name="detail_ligne_contrat"
    ),

    # ==========================================
    # VERSEMENTS
    # ==========================================

    path(
        "versements/",
        views.gestion_api,
        {"ressource": "versements"},
        name="versements"
    ),

    path(
        "versements/<str:pk>/",
        views.gestion_api,
        {"ressource": "versements"},
        name="detail_versement"
    ),

    # ==========================================
    # LIVRAISONS
    # ==========================================

    path(
        "livraisons/",
        views.gestion_api,
        {"ressource": "livraisons"},
        name="livraisons"
    ),

    path(
        "livraisons/<str:pk>/",
        views.gestion_api,
        {"ressource": "livraisons"},
        name="detail_livraison"
    ),

    path(
        "livraisons/<str:numlivraison>/confirmer/",
        views.confirmer_livraison,
        name="confirmer_livraison"
    ),

    # ==========================================
    # LIGNES DE LIVRAISON
    # ==========================================

    path(
        "lignes-livraison/",
        views.gestion_api,
        {"ressource": "lignes-livraison"},
        name="lignes_livraison"
    ),

    path(
        "lignes-livraison/<str:pk>/",
        views.gestion_api,
        {"ressource": "lignes-livraison"},
        name="detail_ligne_livraison"
    ),

    # ==========================================
    # BONS DE LIVRAISON
    # ==========================================

    path(
        "bons-livraison/",
        views.gestion_api,
        {"ressource": "bons-livraison"},
        name="bons_livraison"
    ),

    path(
        "bons-livraison/<str:pk>/",
        views.gestion_api,
        {"ressource": "bons-livraison"},
        name="detail_bon_livraison"
    ),

    # ==========================================
    # MOUVEMENTS DE STOCK
    # ==========================================

    path(
        "mouvements-stock/",
        views.gestion_api,
        {"ressource": "mouvements-stock"},
        name="gestion_mouvements_stock"
    ),

    path(
        "mouvements-stock/liste/",
        views.mouvements,
        name="liste_mouvements"
    ),

    path(
        "mouvements-stock/produit/<str:codeproduit>/",
        views.historique_mouvements_produit,
        name="historique_mouvements_produit"
    ),

    path(
        "mouvements-stock/<str:pk>/",
        views.gestion_api,
        {"ressource": "mouvements-stock"},
        name="detail_mouvement_stock"
    ),

]
