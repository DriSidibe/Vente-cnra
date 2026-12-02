
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from main.helpers import isApiKeyExpired
from main.models import UserProfile


class ApiKeyAuthentication(BaseAuthentication):

    def authenticate(self, request):

        api_key = request.headers.get("X-API-Key")

        # Aucune clé API : laisser les autres méthodes
        # d'authentification éventuellement prendre le relais.
        if not api_key:
            return None

        profil = (
            UserProfile.objects
            .select_related("user")
            .filter(api_key=api_key)
            .first()
        )

        if profil is None:
            raise AuthenticationFailed(
                "Clé API invalide."
            )

        if isApiKeyExpired(profil):
            raise AuthenticationFailed(
                "Votre session a expiré. Veuillez vous reconnecter."
            )

        if not profil.user.is_active:
            raise AuthenticationFailed(
                "Ce compte utilisateur est désactivé."
            )

        return profil.user, profil

    def authenticate_header(self, request):
        return "X-API-Key"
