
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db import transaction, IntegrityError
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404

from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from main.helpers import generateNewApiKey, isApiKeyExpired

from main.models import (
    Contrat,
    CategorieProduit,
    Produit,
    Client,
    LigneLivraison,
    BonLivraison,
    Livraison,
    Versement,
    LigneContrat,
    Utilisateur,
    Personnel,
    MouvementStock,
    UserProfile,
)

from .serializers.users_serializer import (
    ConnexionSerializer,
    InscriptionSerializer,
    UserProfileSerializer,
    UserSerializer,
)

from .serializers.commercial_serializer import (
    UtilisateurSerializer,
    PersonnelSerializer,
    ClientSerializer,
    CategorieProduitSerializer,
    ProduitSerializer,
    ContratSerializer,
    LigneContratSerializer,
    VersementSerializer,
    LivraisonSerializer,
    LigneLivraisonSerializer,
    BonLivraisonSerializer,
    MouvementStockSerializer,
)


# =====================================================
# 1. AUTHENTIFICATION
# =====================================================

def ouvrir_session(user):

    profil, _ = UserProfile.objects.get_or_create(
        user=user
    )

    if isApiKeyExpired(profil):
        generateNewApiKey(profil)

    return UserProfileSerializer(profil).data


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def connexion(request):

    serializer = ConnexionSerializer(data=request.data)

    if not serializer.is_valid():

        return Response(
            {
                "error": "Le nom d'utilisateur et le mot de passe sont requis."
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    user = authenticate(
        request,
        **serializer.validated_data
    )

    if user is None:

        return Response(
            {
                "error": "Nom d'utilisateur ou mot de passe incorrect."
            },
            status=status.HTTP_401_UNAUTHORIZED
        )

    return Response(ouvrir_session(user))


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def inscription(request):

    serializer = InscriptionSerializer(data=request.data)

    if not serializer.is_valid():

        messages = [
            str(message)
            for liste in serializer.errors.values()
            for message in liste
        ]

        return Response(
            {"error": " ".join(messages)},
            status=status.HTTP_400_BAD_REQUEST
        )

    with transaction.atomic():

        user = serializer.save()
        donnees = ouvrir_session(user)

    return Response(
        donnees,
        status=status.HTTP_201_CREATED
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def deconnexion(request):

    profil = request.auth

    if profil is None or not hasattr(profil, "api_key"):
        return Response(
            {"error": "Session invalide."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    profil.api_key = None
    profil.api_key_expiration_datetime = None
    profil.save(
        update_fields=[
            "api_key",
            "api_key_expiration_datetime"
        ]
    )

    return Response({
        "message": "Déconnexion réussie."
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def moi(request):

    return Response(
        UserSerializer(request.user).data
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def users(request):

    utilisateurs = User.objects.order_by("id")

    serializer = UserSerializer(
        utilisateurs,
        many=True
    )

    return Response(serializer.data)


# =====================================================
# 2. CONFIGURATION DES API
# =====================================================

API_MODELES = {

    "categories": (
        CategorieProduit,
        CategorieProduitSerializer
    ),

    "utilisateurs": (
        Utilisateur,
        UtilisateurSerializer
    ),

    "personnels": (
        Personnel,
        PersonnelSerializer
    ),

    "clients": (
        Client,
        ClientSerializer
    ),

    "produits": (
        Produit,
        ProduitSerializer
    ),

    "contrats": (
        Contrat,
        ContratSerializer
    ),

    "lignes-contrat": (
        LigneContrat,
        LigneContratSerializer
    ),

    "versements": (
        Versement,
        VersementSerializer
    ),

    "livraisons": (
        Livraison,
        LivraisonSerializer
    ),

    "lignes-livraison": (
        LigneLivraison,
        LigneLivraisonSerializer
    ),

    "bons-livraison": (
        BonLivraison,
        BonLivraisonSerializer
    ),

    "mouvements-stock": (
        MouvementStock,
        MouvementStockSerializer
    ),

}


# =====================================================
# 3. API CRUD GENERIQUE
# =====================================================

@api_view(["GET", "POST", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def gestion_api(request, ressource, pk=None):

    # Vérification de la ressource
    configuration = API_MODELES.get(ressource)

    if configuration is None:

        return Response(
            {"error": "Ressource introuvable."},
            status=status.HTTP_404_NOT_FOUND
        )

    modele, serializer_class = configuration

    # Récupération de l'objet
    objet = None

    if pk is not None:

        objet = get_object_or_404(
            modele,
            pk=pk
        )

    # -------------------------------------------------
    # GET : LISTE OU DETAIL
    # -------------------------------------------------

    if request.method == "GET":

        if objet is not None:

            serializer = serializer_class(objet)

            return Response(serializer.data)

        objets = modele.objects.all()

        # Filtres génériques sur les champs du modèle
        for champ in modele._meta.concrete_fields:

            valeur = request.query_params.get(champ.name)

            if valeur is not None:
                objets = objets.filter(
                    **{champ.name: valeur}
                )

        serializer = serializer_class(
            objets,
            many=True
        )

        return Response(serializer.data)

    # -------------------------------------------------
    # POST : AJOUT
    # -------------------------------------------------

    if request.method == "POST":

        if pk is not None:

            return Response(
                {"error": "Utilise l'URL de la liste pour ajouter."},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = serializer_class(
            data=request.data
        )

        if not serializer.is_valid():

            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        try:

            with transaction.atomic():
                objet = serializer.save()

            return Response(
                serializer_class(objet).data,
                status=status.HTTP_201_CREATED
            )

        except IntegrityError:

            return Response(
                {"error": "Impossible d'enregistrer : conflit de données."},
                status=status.HTTP_400_BAD_REQUEST
            )

    # -------------------------------------------------
    # PUT / PATCH : MODIFICATION
    # -------------------------------------------------

    if request.method in ["PUT", "PATCH"]:

        if objet is None:

            return Response(
                {"error": "Identifiant manquant."},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = serializer_class(
            objet,
            data=request.data,
            partial=(request.method == "PATCH")
        )

        if not serializer.is_valid():

            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        try:

            with transaction.atomic():
                objet = serializer.save()

            return Response(
                serializer_class(objet).data,
                status=status.HTTP_200_OK
            )

        except IntegrityError:

            return Response(
                {"error": "Modification impossible : conflit de données."},
                status=status.HTTP_400_BAD_REQUEST
            )

    # -------------------------------------------------
    # DELETE : SUPPRESSION
    # -------------------------------------------------

    if request.method == "DELETE":

        if objet is None:

            return Response(
                {"error": "Identifiant manquant."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:

            with transaction.atomic():
                objet.delete()

            return Response(
                {"message": "Suppression effectuée avec succès."},
                status=status.HTTP_200_OK
            )

        except ProtectedError:

            return Response(
                {
                    "error": (
                        "Suppression impossible : cet élément "
                        "est utilisé par d'autres enregistrements."
                    )
                },
                status=status.HTTP_409_CONFLICT
            )

        except IntegrityError:

            return Response(
                {"error": "Impossible de supprimer cet élément."},
                status=status.HTTP_409_CONFLICT
            )


# =====================================================
# 4. CONFIRMATION D'UNE LIVRAISON
# =====================================================

@api_view(["POST"])
@permission_classes([IsAuthenticated])
@transaction.atomic
def confirmer_livraison(request, numlivraison):

    livraison = get_object_or_404(
        Livraison.objects.select_for_update(),
        numlivraison=numlivraison
    )

    if livraison.statut == "ANNULEE":

        return Response(
            {
                "error": "Une livraison annulée ne peut pas être confirmée."
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    if livraison.statut == "LIVREE":

        return Response(
            {
                "message": "Cette livraison est déjà confirmée."
            },
            status=status.HTTP_200_OK
        )

    livraison.statut = "LIVREE"

    livraison.save(
        update_fields=["statut"]
    )

    lignes_contrat = LigneContrat.objects.filter(
        lignes_livraison__livraison=livraison
    ).distinct()

    for ligne in lignes_contrat:

        ligne.actualiser_livraison()

    return Response(
        {
            "message": "Livraison confirmée avec succès.",
            "numlivraison": livraison.numlivraison,
            "statut": livraison.statut
        },
        status=status.HTTP_200_OK
    )


# =====================================================
# 5. HISTORIQUE DES MOUVEMENTS D'UN PRODUIT
# =====================================================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def historique_mouvements_produit(request, codeproduit):

    produit = get_object_or_404(
        Produit,
        codeproduit=codeproduit
    )

    mouvements = MouvementStock.objects.filter(
        produit=produit
    ).order_by("-date_mouvement")

    serializer = MouvementStockSerializer(
        mouvements,
        many=True
    )

    return Response(
        {
            "produit": produit.designationprod,
            "stockdisponible": produit.stockdisponible,
            "mouvements": serializer.data
        }
    )


# =====================================================
# 6. RACCOURCIS : CONTRATS ET MOUVEMENTS
# =====================================================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def contrats(request):

    objets = Contrat.objects.select_related(
        "client",
        "utilisateur"
    ).prefetch_related(
        "lignes",
        "versements",
        "livraisons"
    ).order_by("-datecontrat")

    serializer = ContratSerializer(
        objets,
        many=True
    )

    return Response(serializer.data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def mouvements(request):

    objets = MouvementStock.objects.select_related(
        "produit",
        "contrat",
        "livraison",
        "utilisateur"
    ).order_by("-date_mouvement")

    serializer = MouvementStockSerializer(
        objets,
        many=True
    )

    return Response(serializer.data)
