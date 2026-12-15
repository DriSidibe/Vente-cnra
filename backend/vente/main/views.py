
import secrets
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import authenticate
from django.db import transaction
from django.db.models import Sum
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
    ProduitDetailProduit,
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
    ProduitDetailProduitSerializer,
    ContratSerializer,
    VersementSerializer,
    LivraisonSerializer,
    StockSerializer,
)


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
        donnees = CategorieProduit.objects.select_related(
                "utilisateur"
            ).all()
    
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
            CategorieProduit,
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
            
        return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

    if request.method in ["PUT", "PATCH"]:

        serializer = ProduitSerializer(
            Produit,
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
def detail_produit(request, id_detail_produit):
    detail_produit = None

    if id_detail_produit != 0:
        detail_produit = DetailProduit.objects.get(pk=id_detail_produit)

    if request.method == "GET":
        donnees = DetailProduit.objects.select_related(
                "utilisateur"
            ).all()
    
        return Response(
                DetailProduitSerializer(donnees, many=True).data
            )

    if request.method == "POST":
        serializer = DetailProduitSerializer(data=request.data)
        
        if serializer.is_valid():
            detail_produit = serializer.save(
                    utilisateur=request.user
                )
        
            return Response(
                    DetailProduitSerializer(DetailProduit).data,
                    status=status.HTTP_201_CREATED
                )
            
        return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

    if request.method in ["PUT", "PATCH"]:

        serializer = DetailProduitSerializer(
            DetailProduit,
            data=request.data,
            partial=(request.method == "PATCH")
        )

        if serializer.is_valid():
            serializer.save(utilisateur=detail_produit.utilisateur)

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
# 9. ProduitDetailProduit
# ==========================================================


@api_view(["GET", "POST", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def produit_detail_produit(request, id_produit_detail_produit):
    produit_detail_produit = None

    if id_produit_detail_produit != 0:
         produit_detail_produit = ProduitDetailProduit.objects.get(pk=id_produit_detail_produit)

    if request.method == "GET":
        donnees = ProduitDetailProduit.objects.all()
    
        return Response(
                ProduitDetailProduitSerializer(donnees, many=True).data
            )

    if request.method == "POST":
        serializer = ProduitDetailProduitSerializer(data=request.data)
        
        if serializer.is_valid():
            produit_detail_produit = serializer.save(
                    utilisateur=request.user
                )
        
            return Response(
                    ProduitDetailProduitSerializer(produit_detail_produit).data,
                    status=status.HTTP_201_CREATED
                )
            
        return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

    if request.method in ["PUT", "PATCH"]:

        serializer = ProduitDetailProduitSerializer(
            ProduitDetailProduit,
            data=request.data,
            partial=(request.method == "PATCH")
        )

        if serializer.is_valid():
            serializer.save(utilisateur=produit_detail_produit.utilisateur)

            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    if request.method == "DELETE":
        produit_detail_produit.delete()

        return Response(
            {"message": "Produit Detail_Produit supprimé."},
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
                    ContratSerializer(Contrat).data,
                    status=status.HTTP_201_CREATED
                )
            
        return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

    if request.method in ["PUT", "PATCH"]:

        serializer = ContratSerializer(
            Contrat,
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
        stock_disponible__lte=models.F("seuil_alerte")
    ).count()

    return Response({
        "total_clients": total_clients,
        "total_produits": total_produits,
        "total_contrats": total_contrats,
        "total_versements": total_versements,
        "total_livraisons": total_livraisons,
        "produits_stock_faible": produits_stock_faible,
    })

