
from django.urls import path
from main import views


urlpatterns = [

    # ======================================================
    # 1. AUTHENTIFICATION
    # ======================================================

    path("connexion/", views.connexion, name="connexion"),
    path("inscription/", views.inscription, name="inscription"),
    path("deconnexion/", views.deconnexion, name="deconnexion"),
    path("moi/", views.moi, name="moi"),
    path("users/", views.users, name="users"),

    # ======================================================
    # 2. TABLEAU DE BORD
    # ======================================================

    path(
        "tableau-de-bord/",
        views.tableau_de_bord,
        name="tableau_de_bord"
    ),

    # ======================================================
    # 3. UTILISATEURS
    # ======================================================

    path(
        "utilisateurs/",
        views.utilisateurs,
        name="utilisateurs"
    ),

    path(
        "utilisateurs/<int:id_utilisateur>/",
        views.detail_utilisateur,
        name="detail_utilisateur"
    ),

    # ======================================================
    # 4. PROFILS UTILISATEURS
    # ======================================================

    path(
        "profils-utilisateurs/",
        views.profils_utilisateurs,
        name="profils_utilisateurs"
    ),

    path(
        "mon-profil/",
        views.mon_profil,
        name="mon_profil"
    ),

    # ======================================================
    # 5. CLIENTS
    # ======================================================

    path(
        "clients/",
        views.clients,
        name="clients"
    ),

    path(
        "clients/<int:id_client>/",
        views.detail_client,
        name="detail_client"
    ),

    # ======================================================
    # 6. CATEGORIES DE PRODUITS
    # ======================================================

    path(
        "categories-produits/",
        views.categories_produits,
        name="categories_produits"
    ),

    path(
        "categories-produits/<int:id_categorie>/",
        views.detail_categorie_produit,
        name="detail_categorie_produit"
    ),

    # ======================================================
    # 7. PRODUITS
    # ======================================================

    path(
        "produits/",
        views.produits,
        name="produits"
    ),

    path(
        "produits/<int:id_produit>/",
        views.detail_produit,
        name="detail_produit"
    ),

    # ======================================================
    # 8. DETAILS ET TARIFS DES PRODUITS
    # ======================================================

    path(
        "details-produits/",
        views.details_produits,
        name="details_produits"
    ),

    path(
        "tarifs-produits/",
        views.tarifs_produits,
        name="tarifs_produits"
    ),

    # ======================================================
    # 9. CONTRATS
    # ======================================================

    path(
        "contrats/",
        views.contrats,
        name="contrats"
    ),

    path(
        "contrats/<int:id_contrat>/",
        views.detail_contrat,
        name="detail_contrat"
    ),

    # ======================================================
    # 10. VERSEMENTS
    # ======================================================

    path(
        "versements/",
        views.versements,
        name="versements"
    ),

    path(
        "versements/<int:id_versement>/",
        views.detail_versement,
        name="detail_versement"
    ),

    # ======================================================
    # 11. LIVRAISONS
    # ======================================================

    path(
        "livraisons/",
        views.livraisons,
        name="livraisons"
    ),

    path(
        "livraisons/<int:id_livraison>/",
        views.detail_livraison,
        name="detail_livraison"
    ),

    # ======================================================
    # 12. STOCK
    # ======================================================

    path(
        "stock/",
        views.mouvements_stock,
        name="mouvements_stock"
    ),

    path(
        "stock/<int:id_stock>/",
        views.detail_mouvement_stock,
        name="detail_mouvement_stock"
    ),

]
