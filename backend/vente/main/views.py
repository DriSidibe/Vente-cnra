
import secrets
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import authenticate
from django.db import transaction
from django.db.models import Sum, F
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from main.models import (
    Utilisateur,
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

from main.serializers.users_serializer import (
    ConnexionSerializer,
    InscriptionSerializer,
    UserSerializer,
)

from main.serializers.commercial_serializer import (
    UtilisateurSerializer,
    ProfilUtilisateurSerializer,
    ClientSerializer,
    CategorieProduitSerializer,
    ProduitSerializer,
    DetailProduitSerializer,
    ContratSerializer,
    VersementSerializer,
    LivraisonSerializer,
    StockSerializer,
)

from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType


# ==========================================================
# 1. OUTILS COMMUNS
# ==========================================================

def erreur(message, code=status.HTTP_400_BAD_REQUEST):
    return Response(
        {"detail": message},
        status=code
    )


def obtenir_profil(utilisateur):
    profil, _ = ProfilUtilisateur.objects.get_or_create(
        user=utilisateur,
        defaults={
            "fonction": "Non renseignée",
            "contact_profil": "",
        }
    )
    return profil


def ouvrir_session(utilisateur):
    profil = obtenir_profil(utilisateur)

    profil.api_key = secrets.token_urlsafe(48)
    profil.date_expiration_cle_api = (
        timezone.now() + timedelta(days=30)
    )
    profil.save(
        update_fields=[
            "api_key",
            "date_expiration_cle_api",
        ]
    )

    return {
        "user": UserSerializer(utilisateur).data,
        "api_key": profil.api_key,
        "api_key_expiration_datetime": (
            profil.date_expiration_cle_api
        ),
    }


def verifier_droit_administration(utilisateur):
    return (
        utilisateur.is_authenticated
        and utilisateur.est_actif
        and utilisateur.acces_administration
    )


# ==========================================================
# 2. AUTHENTIFICATION
# ==========================================================

@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def connexion(request):

    serializer = ConnexionSerializer(data=request.data)

    if not serializer.is_valid():
        print("ERREUR CONNEXION :", serializer.errors)
        print("DONNEES RECUES :", request.data)
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
    )

    donnees = serializer.validated_data

    utilisateur = authenticate(
    request,
    nom_utilisateur=donnees["nom_utilisateur"],
    password=donnees["password"]
    )

    if utilisateur is None:
        return erreur(
            "Nom d'utilisateur ou mot de passe incorrect.",
            status.HTTP_401_UNAUTHORIZED
        )

    if not utilisateur.est_actif:
        return erreur(
            "Ce compte est désactivé.",
            status.HTTP_403_FORBIDDEN
        )

    return Response(
        ouvrir_session(utilisateur),
        status=status.HTTP_200_OK
    )


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def inscription(request):

    serializer = InscriptionSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    utilisateur = serializer.save()

    return Response(
        ouvrir_session(utilisateur),
        status=status.HTTP_201_CREATED
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def deconnexion(request):

    profil = obtenir_profil(request.user)

    profil.api_key = None
    profil.date_expiration_cle_api = None
    profil.save(
        update_fields=[
            "api_key",
            "date_expiration_cle_api",
        ]
    )

    return Response(
        {"message": "Déconnexion effectuée."},
        status=status.HTTP_200_OK
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def moi(request):

    return Response(
        UserSerializer(request.user).data,
        status=status.HTTP_200_OK
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def users(request):

    if not verifier_droit_administration(request.user):
        return erreur(
            "Accès réservé à l'administrateur principal.",
            status.HTTP_403_FORBIDDEN
        )

    utilisateurs = Utilisateur.objects.all()

    return Response(
        UserSerializer(utilisateurs, many=True).data
    )


# ==========================================================
# 3. UTILISATEURS
# ==========================================================

@api_view(["GET", "POST", "POST"])
@permission_classes([IsAuthenticated])
def utilisateur(request):

    if request.method == "GET":
        donnees = Utilisateur.objects.all()

        return Response(
            UtilisateurSerializer(donnees, many=True).data
        )

    if not verifier_droit_administration(request.user):
        return erreur(
            "Vous n'avez pas le droit de créer un utilisateur.",
            status.HTTP_403_FORBIDDEN
        )

    serializer = UtilisateurSerializer(data=request.data)

    if serializer.is_valid():
        utilisateur = serializer.save()

        return Response(
            UtilisateurSerializer(utilisateur).data,
            status=status.HTTP_201_CREATED
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )


@api_view(["GET", "POST", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def detail_utilisateur(request, id_utilisateur):

    utilisateur = get_object_or_404(
        Utilisateur,
        pk=id_utilisateur
    )

    if request.method == "GET":
        return Response(
            UtilisateurSerializer(utilisateur).data
        )

    if not verifier_droit_administration(request.user):
        return erreur(
            "Vous n'avez pas le droit de modifier cet utilisateur.",
            status.HTTP_403_FORBIDDEN
        )

    if request.method in ["PUT", "PATCH"]:

        serializer = UtilisateurSerializer(
            utilisateur,
            data=request.data,
            partial=(request.method == "PATCH")
        )

        if serializer.is_valid():
            serializer.save()

            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    if utilisateur == request.user:
        return erreur(
            "Vous ne pouvez pas supprimer votre propre compte."
        )

    utilisateur.delete()

    return Response(
        {"message": "Utilisateur supprimé."},
        status=status.HTTP_200_OK
    )


# ==========================================================
# 4. PROFILS UTILISATEURS
# ==========================================================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def profils_utilisateurs(request):

    profils = ProfilUtilisateur.objects.select_related("user")

    return Response(
        ProfilUtilisateurSerializer(
            profils,
            many=True
        ).data
    )


@api_view(["GET", "POST", "PUT", "PATCH"])
@permission_classes([IsAuthenticated])
def mon_profil(request):

    profil = obtenir_profil(request.user)

    if request.method == "GET":
        return Response(
            ProfilUtilisateurSerializer(profil).data
        )

    serializer = ProfilUtilisateurSerializer(
        profil,
        data=request.data,
        partial=(request.method == "PATCH")
    )

    if serializer.is_valid():
        serializer.save(
            api_key=profil.api_key,
            date_expiration_cle_api=profil.date_expiration_cle_api
        )

        return Response(serializer.data)

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )


# ==========================================================
# 5. CLIENTS
# ==========================================================

@api_view(["GET", "POST", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def client(request, id_client):
    client = None

    controle = verifier_permission_action(request, "client")

    if controle is not None:
        return controle



    if id_client != 0:
        client = Client.objects.get(pk=id_client)
    else:
        client = Client.objects.select_related(
                        "utilisateur"
                    ).all()


    if request.method == "GET":
    
        return Response(
                ClientSerializer(client, many=True).data
            )

    if request.method == "POST":
        serializer = ClientSerializer(data=request.data)
        
        if serializer.is_valid():
            client = serializer.save(
                    utilisateur=request.user
                )
        
            return Response(
                    ClientSerializer(client).data,
                    status=status.HTTP_201_CREATED
                )
            
        return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

    if request.method in ["PUT", "PATCH"]:

        serializer = ClientSerializer(
            client,
            data=request.data,
            partial=(request.method == "PATCH")
        )

        if serializer.is_valid():
            serializer.save(utilisateur=client.utilisateur)

            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    if request.method == "DELETE":
        client.delete()

        return Response(
            {"message": "Client supprimé."},
            status=status.HTTP_200_OK
        )
        


    


# ==========================================================
# 6. CATEGORIES DE PRODUITS
# ==========================================================

@api_view(["GET", "POST", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def categorie_produit(request, id_categorie_produit):
    categorie_produit = None

    if id_categorie_produit != 0:
        categorie_produit = CategorieProduit.objects.get(pk=id_categorie_produit)

    if request.method == "GET":
        donnees = CategorieProduit.objects.all()
    
        return Response(
                CategorieProduitSerializer(donnees, many=True).data
            )

    if request.method == "POST":
        serializer = CategorieProduitSerializer(data=request.data)
        
        if serializer.is_valid():
            categorie_produit = serializer.save(
                    utilisateur=request.user
                )
        
            return Response(
                    CategorieProduitSerializer(categorie_produit).data,
                    status=status.HTTP_201_CREATED
                )
            
        return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

    if request.method in ["PUT", "PATCH"]:

        serializer = CategorieProduitSerializer(
            categorie_produit,
            data=request.data,
            partial=(request.method == "PATCH")
        )

        if serializer.is_valid():
            serializer.save(utilisateur=categorie_produit.utilisateur)

            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    if request.method == "DELETE":
        categorie_produit.delete()

        return Response(
            {"message": "Categorie Produit supprimé."},
            status=status.HTTP_200_OK
        )

# ==========================================================
# 7. PRODUITS
# ==========================================================

@api_view(["GET", "POST", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def produit(request, id_produit):
    produit = None

    controle = verifier_permission_action(request, "produit")

    if controle is not None:
        return controle

    if id_produit != 0:
        produit = Produit.objects.get(pk=id_produit)

    if request.method == "GET":
        donnees = Produit.objects.select_related(
                "utilisateur"
            ).all()
    
        return Response(
                ProduitSerializer(donnees, many=True).data
            )

    if request.method == "POST":
        serializer = ProduitSerializer(data=request.data)
        
        if serializer.is_valid():
            produit = serializer.save(
                    utilisateur=request.user
                )
        
            return Response(
                    ProduitSerializer(produit).data,
                    status=status.HTTP_201_CREATED
                )
        print(serializer.errors)    
        return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

    if request.method in ["PUT", "PATCH"]:

        serializer = ProduitSerializer(
            produit,
            data=request.data,
            partial=(request.method == "PATCH")
        )

        if serializer.is_valid():
            serializer.save(utilisateur=produit.utilisateur)

            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    if request.method == "DELETE":
        for dp in  DetailProduit.objects.all():
            dp.delete()

        produit.delete()

        return Response(
            {"message": "Produit supprimé."},
            status=status.HTTP_200_OK
        )


# ==========================================================
# 8. DETAILS ET TARIFS DES PRODUITS
# ==========================================================
@api_view(["GET", "POST", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def detail_produit(request, id_detail_produit,p):
    detail_produit = None

    if id_detail_produit != 0:
        if p=='p':
            detail_produit = list(DetailProduit.objects.filter(id_Produit=id_detail_produit))[-1]
            return Response(
                            DetailProduitSerializer([detail_produit], many=True).data
                        )
        detail_produit = DetailProduit.objects.get(pk=id_detail_produit)

    if request.method == "GET":
        donnees = DetailProduit.objects.all()
    
        return Response(
                DetailProduitSerializer(donnees, many=True).data
            )

    if request.method == "POST":

        request.data["id_Produit"]= Produit.objects.get(code_produit= request.data.get("id_Produit")).Id_Produit

        print(request.data)
        serializer = DetailProduitSerializer(data=request.data)
        
        if serializer.is_valid():
            detail_produit = serializer.save()
        
            return Response(
                    DetailProduitSerializer(detail_produit).data,
                    status=status.HTTP_201_CREATED
                )

        return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )
    

    if request.method in ["PUT", "PATCH"]:

        request.data["id_Produit"]= Produit.objects.get(code_produit= request.data.get("id_Produit")).Id_Produit


        serializer = DetailProduitSerializer(
            detail_produit,
            data=request.data,
            partial=(request.method == "PATCH")
        )

        if serializer.is_valid():
           
            serializer.save()
            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    if request.method == "DELETE":
        detail_produit.delete()

        return Response(
            {"message": "DetailProduit supprimé."},
            status=status.HTTP_200_OK
        )




# ==========================================================
# 9. CONTRATS
# ==========================================================

@api_view(["GET", "POST", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def contrats(request, id_contrat):
    contrat = None

    if id_contrat != 0:
        contrat = Contrat.objects.get(pk=id_contrat)

    if request.method == "GET":
        donnees = Contrat.objects.select_related(
                "utilisateur"
            ).all()
    
        return Response(
                ContratSerializer(donnees, many=True).data
            )

    if request.method == "POST":
        serializer = ContratSerializer(data=request.data)
        
        if serializer.is_valid():
            contrat = serializer.save(
                    utilisateur=request.user
                )
        
            return Response(
                    ContratSerializer(contrat).data,
                    status=status.HTTP_201_CREATED
                )
            
        return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

    if request.method in ["PUT", "PATCH"]:

        serializer = ContratSerializer(
            contrat,
            data=request.data,
            partial=(request.method == "PATCH")
        )

        if serializer.is_valid():
            serializer.save(utilisateur=Contrat.utilisateur)

            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    if request.method == "DELETE":
        if contrat.versements.exists() or contrat.livraisons.exists():
            return erreur(
                    "Impossible de supprimer un contrat qui possède des versements ou des livraisons."
                )
        contrat.Etat = Contrat.Statut.ANNULE
        contrat.save()

        return Response(
            {"message": "Contrat supprimé."},
            status=status.HTTP_200_OK
        )


# ==========================================================
# 10. VERSEMENTS
# ==========================================================

@api_view(["GET", "POST", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def versement(request, id_versement):
    versement = None

    if id_versement != 0:
        versement = versement.objects.get(pk=id_versement)

    if request.method == "GET":
        donnees = Versement.objects.select_related(
                "utilisateur"
            ).all()
    
        return Response(
                VersementSerializer(donnees, many=True).data
            )

    if request.method == "POST":
        serializer = VersementSerializer(data=request.data)
        
        if serializer.is_valid():
            versement = serializer.save(
                    utilisateur=request.user
                )
        
            return Response(
                    VersementSerializer(Versement).data,
                    status=status.HTTP_201_CREATED
                )
            
        return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

    if request.method in ["PUT", "PATCH"]:

        serializer = VersementSerializer(
            Versement,
            data=request.data,
            partial=(request.method == "PATCH")
        )

        if serializer.is_valid():
            if request.data.get("statut") == Versement.Statut.ANNULE:
            
                versement.statut = Versement.Statut.ANNULE
                versement.save(update_fields=["statut"])
            
                return Response(
                        VersementSerializer(versement).data
                    )
            
            return erreur(
                    "Un versement validé ne peut pas être modifié. Vous pouvez l'annuler."
                )
            

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    if request.method == "DELETE":
        versement.statut = Versement.Statut.ANNULE
        versement.save()

        return Response(
            {"message": "Versement supprimé."},
            status=status.HTTP_200_OK
        )



# ==========================================================
# 11. LIVRAISONS
# ==========================================================

@api_view(["GET", "POST", "POST"])
@permission_classes([IsAuthenticated])
def livraison(request):

    if request.method == "GET":

        donnees = Livraison.objects.select_related(
            "contrat",
            "utilisateur"
        ).all()

        return Response(
            LivraisonSerializer(donnees, many=True).data
        )

    serializer = LivraisonSerializer(
        data=request.data
    )

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    with transaction.atomic():

        contrat = get_object_or_404(
            Contrat.objects.select_for_update(),
            num_contrat=serializer.validated_data["contrat"].num_contrat
        )

        produit = Produit.objects.select_for_update().get(
            pk=contrat.produit_detail.produit_id
        )

        quantite = serializer.validated_data["quantite_livree"]

        deja_livre = contrat.livraisons.aggregate(
            total=Sum("quantite_livree")
        )["total"] or 0

        if deja_livre + quantite > contrat.quantite:
            return erreur(
                "La quantité livrée dépasse la quantité prévue au contrat."
            )

        if produit.stock_disponible < quantite:
            return erreur(
                "Le stock disponible est insuffisant pour effectuer cette livraison."
            )

        livraison = serializer.save(
            utilisateur=request.user
        )

        stock_initial = produit.stock_disponible
        stock_final = stock_initial - quantite

        mouvement = Stock(
            type_mouvement=Stock.TypeMouvement.SORTIE,
            quantite=quantite,
            stock_initial=stock_initial,
            stock_final=stock_final,
            motif=f"Livraison du contrat {contrat.num_contrat}",
            provenance=contrat.num_contrat,
            produit=produit,
            utilisateur=request.user
        )

        mouvement.full_clean()
        mouvement.save()

        produit.stock_disponible = stock_final
        produit.save(update_fields=["stock_disponible"])

    return Response(
        LivraisonSerializer(livraison).data,
        status=status.HTTP_201_CREATED
    )



# ==========================================================
# 12. STOCK
# ==========================================================

@api_view(["GET", "POST", "POST"])
@permission_classes([IsAuthenticated])
def stock(request):

    if request.method == "GET":

        donnees = Stock.objects.select_related(
            "produit",
            "utilisateur"
        ).all()

        return Response(
            StockSerializer(donnees, many=True).data
        )

    serializer = StockSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    with transaction.atomic():

        produit_id = serializer.validated_data["produit"].pk

        produit = get_object_or_404(
            Produit.objects.select_for_update(),
            pk=produit_id
        )

        quantite = serializer.validated_data["quantite"]
        type_mouvement = serializer.validated_data["type_mouvement"]

        stock_initial = produit.stock_disponible

        if type_mouvement == Stock.TypeMouvement.ENTREE:
            stock_final = stock_initial + quantite

        elif type_mouvement == Stock.TypeMouvement.SORTIE:
            stock_final = stock_initial - quantite

            if stock_final < 0:
                return erreur(
                    "Le stock disponible est insuffisant."
                )

        else:
            return erreur("Type de mouvement invalide.")

        mouvement = serializer.save(
            produit=produit,
            utilisateur=request.user,
            stock_initial=stock_initial,
            stock_final=stock_final
        )

        mouvement.full_clean()
        mouvement.save()

        produit.stock_disponible = stock_final
        produit.save(update_fields=["stock_disponible"])

    return Response(
        StockSerializer(mouvement).data,
        status=status.HTTP_201_CREATED
    )


# ==========================================================
# 13. TABLEAU DE BORD
# ==========================================================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def tableau_de_bord(request):

    total_clients = Client.objects.count()
    total_produits = Produit.objects.count()
    total_contrats = Contrat.objects.count()
    total_versements = Versement.objects.filter(
        statut=Versement.Statut.VALIDE
    ).aggregate(
        total=Sum("montant_verse")
    )["total"] or Decimal("0.00")

    total_livraisons = Livraison.objects.aggregate(
        total=Sum("quantite_livree")
    )["total"] or 0

    produits_stock_faible = Produit.objects.filter(
        stock_disponible__lte=F("seuil_alerte")
    ).count()

    return Response({
        "total_clients": total_clients,
        "total_produits": total_produits,
        "total_contrats": total_contrats,
        "total_versements": total_versements,
        "total_livraisons": total_livraisons,
        "produits_stock_faible": produits_stock_faible,
    })





# ==========================================================
# 14. GESTION DES ROLES
# ==========================================================

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def roles(request):

    if not verifier_droit_administration(request.user):
        return erreur(
            "Accès réservé à l'administrateur principal.",
            status.HTTP_403_FORBIDDEN
        )

    if request.method == "GET":

        groupes = Group.objects.prefetch_related(
            "permissions"
        ).all().order_by("name")

        resultat = []

        for groupe in groupes:
            resultat.append({
                "id": groupe.id,
                "nom": groupe.name,
                "permissions": [
                    {
                        "id": p.id,
                        "nom": p.name,
                        "codename": p.codename,
                        "modele": p.content_type.model,
                        "application": p.content_type.app_label
                    }
                    for p in groupe.permissions.all()
                ]
            })

        return Response(resultat)

    nom = request.data.get("nom", "").strip()
    permission_ids = request.data.get("permission_ids", [])

    if not nom:
        return erreur("Le nom du rôle est obligatoire.")

    if Group.objects.filter(name__iexact=nom).exists():
        return erreur("Ce rôle existe déjà.")

    if not isinstance(permission_ids, list):
        return erreur("La liste des permissions est invalide.")

    permissions_selectionnees = Permission.objects.filter(
        id__in=permission_ids,
        content_type__app_label="main"
    )

    if permissions_selectionnees.count() != len(set(permission_ids)):
        return erreur("Certaines permissions sont invalides.")

    groupe = Group.objects.create(name=nom)

    groupe.permissions.set(permissions_selectionnees)

    return Response({
        "message": "Rôle créé avec succès.",
        "id": groupe.id,
        "nom": groupe.name
    }, status=status.HTTP_201_CREATED)


# ==========================================================
# 15. LISTE DES PERMISSIONS
# ==========================================================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def permissions(request):

    if not verifier_droit_administration(request.user):
        return erreur(
            "Accès réservé à l'administrateur principal.",
            status.HTTP_403_FORBIDDEN
        )

    donnees = Permission.objects.select_related(
        "content_type"
    ).filter(
        content_type__app_label="main"
    ).order_by(
        "content_type__model",
        "codename"
    )

    resultat = []

    for permission in donnees:
        resultat.append({
            "id": permission.id,
            "nom": permission.name,
            "codename": permission.codename,
            "modele": permission.content_type.model,
            "application": permission.content_type.app_label
        })

    return Response(resultat)


# ==========================================================
# 16. ATTRIBUTION DE PLUSIEURS ROLES
# ==========================================================

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def droits_utilisateur(request, id_utilisateur):

    if not verifier_droit_administration(request.user):
        return erreur(
            "Accès réservé à l'administrateur principal.",
            status.HTTP_403_FORBIDDEN
        )

    utilisateur_cible = get_object_or_404(
        Utilisateur,
        pk=id_utilisateur
    )

    # ------------------------------------------------------
    # CONSULTER LES DROITS
    # ------------------------------------------------------

    if request.method == "GET":

        groupes = utilisateur_cible.groups.prefetch_related(
            "permissions"
        ).all()

        roles_resultat = []

        for groupe in groupes:
            roles_resultat.append({
                "id": groupe.id,
                "nom": groupe.name,
                "permissions": list(
                    groupe.permissions.values_list("id", flat=True)
                )
            })

        permissions_individuelles = (
            utilisateur_cible.user_permissions.all()
        )

        permissions_effectives_ids = set(
            permissions_individuelles.values_list("id", flat=True)
        )

        for groupe in groupes:
            permissions_effectives_ids.update(
                groupe.permissions.values_list("id", flat=True)
            )

        permissions_effectives = Permission.objects.filter(
            id__in=permissions_effectives_ids
        ).select_related("content_type")

        return Response({
            "utilisateur": {
                "id": utilisateur_cible.idUtilisateur,
                "nom_utilisateur": utilisateur_cible.nom_utilisateur
            },

            "roles": roles_resultat,

            "permissions_individuelles": list(
                permissions_individuelles.values_list("id", flat=True)
            ),

            "permissions_effectives": [
                {
                    "id": p.id,
                    "nom": p.name,
                    "codename": p.codename,
                    "modele": p.content_type.model,
                    "application": p.content_type.app_label
                }
                for p in permissions_effectives
            ]
        })

    # ------------------------------------------------------
    # ENREGISTRER PLUSIEURS ROLES ET PERMISSIONS
    # ------------------------------------------------------

    roles_ids = request.data.get("roles_ids", [])

    permission_ids = request.data.get(
        "permission_ids",
        []
    )

    if not isinstance(roles_ids, list):
        return erreur("La liste des rôles est invalide.")

    if not isinstance(permission_ids, list):
        return erreur("La liste des permissions est invalide.")

    if len(roles_ids) != len(set(roles_ids)):
        return erreur("La liste des rôles contient des doublons.")

    if len(permission_ids) != len(set(permission_ids)):
        return erreur("La liste des permissions contient des doublons.")

    groupes = Group.objects.filter(
        id__in=roles_ids
    )

    if groupes.count() != len(roles_ids):
        return erreur("Un ou plusieurs rôles sont invalides.")

    permissions_selectionnees = Permission.objects.filter(
        id__in=permission_ids,
        content_type__app_label="main"
    )

    if permissions_selectionnees.count() != len(permission_ids):
        return erreur("Une ou plusieurs permissions sont invalides.")

    with transaction.atomic():

        # Un utilisateur peut maintenant avoir plusieurs rôles.
        utilisateur_cible.groups.set(groupes)

        # Permissions individuelles complémentaires.
        utilisateur_cible.user_permissions.set(
            permissions_selectionnees
        )

    return Response({
        "message": "Les rôles et permissions ont été enregistrés.",
        "roles": [
            {
                "id": groupe.id,
                "nom": groupe.name
            }
            for groupe in utilisateur_cible.groups.all()
        ],
        "permissions_individuelles": list(
            utilisateur_cible.user_permissions.values_list(
                "id",
                flat=True
            )
        )
    }, status=status.HTTP_200_OK)


# ==========================================================
# CONTROLE CENTRALISE DES PERMISSIONS
# ==========================================================

def verifier_permission_action(request, modele):
    """
    Vérifie les permissions Django selon la méthode HTTP.

    GET     -> view
    POST    -> add
    PUT     -> change
    PATCH   -> change
    DELETE  -> delete
    """

    utilisateur = request.user

    if not utilisateur.is_authenticated:
        return erreur(
            "Vous devez être connecté.",
            status.HTTP_401_UNAUTHORIZED
        )

    if not utilisateur.est_actif:
        return erreur(
            "Votre compte est désactivé.",
            status.HTTP_403_FORBIDDEN
        )

    actions = {
        "GET": "view",
        "POST": "add",
        "PUT": "change",
        "PATCH": "change",
        "DELETE": "delete",
    }

    action = actions.get(request.method)

    if action is None:
        return erreur(
            "Action non autorisée.",
            status.HTTP_405_METHOD_NOT_ALLOWED
        )

    codename = f"main.{action}_{modele}"

    # Le superutilisateur possède tous les droits.
    if utilisateur.is_superuser:
        return None

    # Vérification des permissions individuelles et des rôles.
    if utilisateur.has_perm(codename):
        return None

    return erreur(
        f"Vous ne possédez pas l'autorisation nécessaire : {codename}.",
        status.HTTP_403_FORBIDDEN
    )
