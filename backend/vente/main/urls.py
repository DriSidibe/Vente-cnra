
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
        views.utilisateur,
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


    path(
        "client/<int:id_client>/",
        views.client,
        name="clients"
    ),

    path(
        "categorie_produit/<int:id_categorie_produit>/",
        views.categorie_produit,
        name="categorie_produit"
    ),

    path(
        "produit/<int:id_produit>/",
        views.produit,
        name="produit"
    ),

    path(
        "detail_produit/<int:id_detail_produit>/",
        views.detail_produit,
        name="detail_produit"
    ),

    path(
        "produit_detail_produit/<int:id_produit_detail_produit>/",
        views.produit_detail_produit,
        name="produit_detail_produit"
    ),

    path(
        "contrats/<int:id_contrat>/",
        views.contrats,
        name="contrats"
    ),

    path(
        "versement/<int:id_versement>/",
        views.versement,
        name="versement"
    ),


    path(
        "livraison/<int:id_livraison>/",
        views.livraison,            name="livraison"
    ),

    path(
        "stock/<int:id_stock>/",
        views.stock,            
        name="stock"
    ),

    path(
        "tableau_de_bord/",
        views.tableau_de_bord,            
        name="tableau_de_bord"
    ),
        

]
