from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from main.helpers import isApiKeyExpired
from main.models import ProfilUtilisateur


class ApiKeyAuthentication(BaseAuthentication):

    def authenticate(self, request):

        api_key = request.headers.get("X-API-Key")

        # Aucune clé API : laisser les autres authentifications agir.
        if not api_key:
            return None

        profil = (
            ProfilUtilisateur.objects
            .select_related("user")
            .filter(api_key=api_key)
            .first()
        )

        # Clé inexistante.
        if profil is None:
            raise AuthenticationFailed(
                "Clé API invalide."
            )

        # Clé expirée.
        if isApiKeyExpired(profil):
            raise AuthenticationFailed(
                "Votre clé API a expiré. Veuillez vous reconnecter."
            )

        utilisateur = profil.user

        # Vérifier que le compte est actif.
        if not utilisateur.est_actif:
            raise AuthenticationFailed(
                "Votre compte utilisateur est désactivé."
            )

        return utilisateur, profil

    def authenticate_header(self, request):
        return "X-API-Key"