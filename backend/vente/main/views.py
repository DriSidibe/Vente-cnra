
import uuid

from django.contrib.auth import authenticate, get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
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
    UserProfile,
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
    VersementSerializer,
    LivraisonSerializer,
    BonLivraisonSerializer,
    StockSerializer,
)


User = get_user_model()


# =====================================================
# OUTILS
# =====================================================

def erreur_validation(exc):
    if hasattr(exc, "messages"):
        return {"error": exc.messages}

    return {"error": str(exc)}


def generer_numero_stock():
    return f"STK-{uuid.uuid4().hex[:12].upper()}"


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
                "error": (
                    "Le nom d'utilisateur et le mot de passe "
                    "sont requis."
                )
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

    if not user.is_active:

        return Response(
            {"error": "Ce compte est désactivé."},
            status=status.HTTP_403_FORBIDDEN
        )

    return Response(ouvrir_session(user))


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

    try:

        with transaction.atomic():

            user = serializer.save()
            donnees = ouvrir_session(user)

        return Response(
            donnees,
            status=status.HTTP_201_CREATED
        )

    except IntegrityError:

        return Response(
            {"error": "Ce compte existe déjà."},
            status=status.HTTP_400_BAD_REQUEST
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

    "versements": (
        Versement,
        VersementSerializer
    ),

    "livraisons": (
        Livraison,
        LivraisonSerializer
    ),

    "bons-livraison": (
        BonLivraison,
        BonLivraisonSerializer
    ),

    "stocks": (
        Stock,
        StockSerializer
    ),
}


# =====================================================
# 3. API CRUD GENERIQUE
# =====================================================

@api_view(["GET", "POST", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def gestion_api(request, ressource, pk=None):

    configuration = API_MODELES.get(ressource)

    if configuration is None:

        return Response(
            {"error": "Ressource introuvable."},
            status=status.HTTP_404_NOT_FOUND
        )

    modele, serializer_class = configuration

    objet = None

    if pk is not None:

        objet = get_object_or_404(
            modele,
            pk=pk
        )

    # GET : LISTE OU DETAIL

    if request.method == "GET":

        if objet is not None:

            serializer = serializer_class(objet)

            return Response(serializer.data)

        objets = modele.objects.all()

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

    # POST : AJOUT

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

        except IntegrityError as e:

            return Response(
                {"error": "Conflit de données lors de l'enregistrement."},
                status=status.HTTP_400_BAD_REQUEST
            )

        except DjangoValidationError as exc:

            return Response(
                erreur_validation(exc),
                status=status.HTTP_400_BAD_REQUEST
            )

    # PUT / PATCH : MODIFICATION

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
                {"error": "Conflit de données lors de la modification."},
                status=status.HTTP_400_BAD_REQUEST
            )

        except DjangoValidationError as exc:

            return Response(
                erreur_validation(exc),
                status=status.HTTP_400_BAD_REQUEST
            )

    # DELETE : SUPPRESSION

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

        except DjangoValidationError as exc:

            return Response(
                erreur_validation(exc),
                status=status.HTTP_400_BAD_REQUEST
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

    if livraison.quantite_livree <= 0:

        return Response(
            {
                "error": "La quantité livrée doit être supérieure à zéro."
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    contrat = livraison.contrat

    deja_livre = contrat.cumul_livraison

    if deja_livre + livraison.quantite_livree > contrat.quantite:

        return Response(
            {
                "error": (
                    "La quantité livrée dépasse la quantité "
                    "commandée dans le contrat."
                )
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    # Vérifier si une sortie de stock existe déjà
    stock_existant = Stock.objects.filter(
        livraison=livraison
    ).first()

    if stock_existant:

        if (
            stock_existant.type_stock != "SORTIE"
            or stock_existant.produit_id != contrat.produit_id
            or stock_existant.quantite != livraison.quantite_livree
        ):

            return Response(
                {
                    "error": (
                        "Une opération de stock incompatible "
                        "est déjà associée à cette livraison."
                    )
                },
                status=status.HTTP_409_CONFLICT
            )

    else:

        # Créer la sortie de stock.
        # Stock.save() actualise automatiquement le stock produit.
        Stock.objects.create(
            numstock=generer_numero_stock(),
            type_stock="SORTIE",
            quantite=livraison.quantite_livree,
            motif=f"Livraison {livraison.numlivraison}",
            observation=(
                f"Sortie de stock liée au contrat {contrat.numcontrat}"
            ),
            produit=contrat.produit,
            utilisateur=livraison.utilisateur,
            contrat=contrat,
            livraison=livraison
        )

    livraison.statut = "LIVREE"

    livraison.save(
        update_fields=["statut"]
    )

    return Response(
        {
            "message": "Livraison confirmée avec succès.",
            "numlivraison": livraison.numlivraison,
            "numcontrat": contrat.numcontrat,
            "produit": contrat.produit.designationprod,
            "quantite_livree": livraison.quantite_livree,
            "statut": livraison.statut,
            "stock_restant": contrat.produit.stockdisponible
        },
        status=status.HTTP_200_OK
    )


# =====================================================
# 5. HISTORIQUE DU STOCK D'UN PRODUIT
# =====================================================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def historique_stocks_produit(request, codeproduit):

    produit = get_object_or_404(
        Produit,
        codeproduit=codeproduit
    )

    stocks = Stock.objects.filter(
        produit=produit
    ).select_related(
        "produit",
        "contrat",
        "livraison",
        "utilisateur"
    ).order_by("-date_stock")

    serializer = StockSerializer(
        stocks,
        many=True
    )

    return Response(
        {
            "produit": produit.designationprod,
            "stockdisponible": produit.stockdisponible,
            "historique": serializer.data
        },
        status=status.HTTP_200_OK
    )


# =====================================================
# 6. LISTE DES CONTRATS
# =====================================================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def contrats(request):

    objets = Contrat.objects.select_related(
        "client",
        "produit",
        "utilisateur"
    ).prefetch_related(
        "versements",
        "livraisons"
    ).order_by("-datecontrat")

    serializer = ContratSerializer(
        objets,
        many=True
    )

    return Response(serializer.data)


# =====================================================
# 7. LISTE DES OPERATIONS DE STOCK
# =====================================================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def stocks(request):

    objets = Stock.objects.select_related(
        "produit",
        "contrat",
        "livraison",
        "utilisateur"
    ).order_by("-date_stock")

    serializer = StockSerializer(
        objets,
        many=True
    )

    return Response(serializer.data)



# =====================================================
# GESTION DES CLIENTS
# =====================================================

def generer_code_client():
    """
    Génère automatiquement un code client :
    Cli-000001, Cli-000002, etc.
    """

    codes = Client.objects.filter(
        codeclient__startswith="Cli-"
    ).values_list("codeclient", flat=True)

    maximum = 0

    for code in codes:
        try:
            numero = int(code.replace("Cli-", ""))

            if numero > maximum:
                maximum = numero

        except (ValueError, TypeError):
            continue

    return f"Cli-{maximum + 1:06d}"


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def gestion_clients(request):

    # -----------------------------------------
    # GET : AFFICHER TOUS LES CLIENTS
    # -----------------------------------------
    print("Données reçues pour création client :")

    if request.method == "GET":

        objets = Client.objects.select_related(
            "utilisateur"
        ).order_by("-date_creation")

        serializer = ClientSerializer(
            objets,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    # -----------------------------------------
    # POST : CRÉER UN NOUVEAU CLIENT
    # -----------------------------------------

    if request.method == "POST":

        try:
            print("Données reçues pour création client :", donnees)


            with transaction.atomic():

                # Récupérer le profil CNRA de l'utilisateur connecté
                try:
                    profil_utilisateur = Utilisateur.objects.get(
                        user=request.user
                    )

                except Utilisateur.DoesNotExist:

                    return Response(
                        {
                            "error": (
                                "Votre compte ne possède pas "
                                "de profil utilisateur CNRA."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN
                    )


                # Générer le code côté serveur
                code_client = generer_code_client()


                # Préparer les données
                donnees = request.data.copy()

                # Le serveur contrôle le code client
                donnees.pop("codeclient", None)

                serializer = ClientSerializer(
                    data=donnees
                )

                if not serializer.is_valid():

                    return Response(
                        serializer.errors,
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Enregistrer le client et son créateur
                client = serializer.save(
                    codeclient=code_client,
                    utilisateur=profil_utilisateur
                )

                return Response(
                    ClientSerializer(client).data,
                    status=status.HTTP_201_CREATED
                )

        except IntegrityError:

            return Response(
                {
                    "error": (
                        "Impossible de générer le code client. "
                        "Veuillez réessayer."
                    )
                },
                status=status.HTTP_409_CONFLICT
            )

        except DjangoValidationError as exc:

            return Response(
                erreur_validation(exc),
                status=status.HTTP_400_BAD_REQUEST
            )


# =====================================================
# MODIFIER UN CLIENT
# =====================================================

@api_view(["PUT", "PATCH"])
@permission_classes([IsAuthenticated])
def modifier_client(request, pk):

    client = get_object_or_404(
        Client,
        pk=pk
    )

    serializer = ClientSerializer(
        client,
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

            # On conserve le code client et son créateur
            client = serializer.save(
                codeclient=client.codeclient,
                utilisateur=client.utilisateur
            )

        return Response(
            ClientSerializer(client).data,
            status=status.HTTP_200_OK
        )

    except IntegrityError:

        return Response(
            {
                "error": (
                    "Conflit de données lors de la modification."
                )
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    except DjangoValidationError as exc:

        return Response(
            erreur_validation(exc),
            status=status.HTTP_400_BAD_REQUEST
        )


# =====================================================
# SUPPRIMER UN CLIENT
# =====================================================

@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def supprimer_client(request, pk):

    client = get_object_or_404(
        Client,
        pk=pk
    )

    try:

        with transaction.atomic():

            client.delete()

        return Response(
            {
                "message": "Client supprimé avec succès."
            },
            status=status.HTTP_200_OK
        )

    except ProtectedError:

        return Response(
            {
                "error": (
                    "Suppression impossible : ce client "
                    "est associé à un ou plusieurs contrats."
                )
            },
            status=status.HTTP_409_CONFLICT
        )

    except DjangoValidationError as exc:

        return Response(
            erreur_validation(exc),
            status=status.HTTP_400_BAD_REQUEST
        )

    except IntegrityError:

        return Response(
            {
                "error": "Impossible de supprimer ce client."
            },
            status=status.HTTP_409_CONFLICT
        )
