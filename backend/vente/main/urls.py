
from django.urls import path
from main import views

urlpatterns = [

    # AUTHENTIFICATION
    path("connexion/", views.connexion, name="connexion"),
    path("inscription/", views.inscription, name="inscription"),
    path("deconnexion/", views.deconnexion, name="deconnexion"),
    path("moi/", views.moi, name="moi"),
    path("users/", views.users, name="users"),

    # TABLEAU DE BORD
    path(
        "tableau-de-bord/",
        views.tableau_de_bord,
        name="tableau_de_bord"
    ),

    # UTILISATEURS
    path("utilisateurs/", views.utilisateur, name="utilisateurs"),
    path(
        "utilisateurs/<int:id_utilisateur>/",
        views.detail_utilisateur,
        name="detail_utilisateur"
    ),

    # PROFILS
    path(
        "profils-utilisateurs/",
        views.profils_utilisateurs,
        name="profils_utilisateurs"
    ),
    path("mon-profil/", views.mon_profil, name="mon_profil"),

    # CLIENTS
    path("client/<int:id_client>/", views.client, name="clients"),

    # PRODUITS
    path(
        "categorie_produit/<int:id_categorie_produit>/",
        views.categorie_produit,
        name="categorie_produit"
    ),
    path("produit/<int:id_produit>/", views.produit, name="produit"),
    path(
        "detail_produit/<int:id_detail_produit>/<str:p>/",
        views.detail_produit,
        name="detail_produit"
    ),

    # CONTRATS
    path("contrats/<int:id_contrat>/", views.contrats, name="contrats"),

    # VERSEMENTS
    path("versement/<int:id_versement>/", views.versement, name="versement"),

    # LIVRAISONS
    path("livraison/<int:id_livraison>/", views.livraison, name="livraison"),

    # STOCK
    path("stock/<int:id_stock>/", views.stock, name="stock"),

    # ROLES ET PERMISSIONS
    path("roles/", views.roles, name="roles"),
    path("permissions/", views.permissions, name="permissions"),
    path(
        "droits_utilisateur/<int:id_utilisateur>/",
        views.droits_utilisateur,
        name="droits_utilisateur"
    ),
]
