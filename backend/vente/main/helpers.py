
import secrets
from datetime import timedelta

from django.utils import timezone


API_KEY_DUREE = timedelta(days=3)


def isApiKeyExpired(userProfile):
    """
    Vérifie si la clé API du profil est absente ou expirée.
    """

    if not userProfile.api_key:
        return True

    if not userProfile.date_expiration_cle_api:
        return True

    return userProfile.date_expiration_cle_api <= timezone.now()


def generateNewApiKey(userProfile):
    """
    Génère une nouvelle clé API valable pendant 3 jours.
    """

    userProfile.api_key = secrets.token_hex(32)

    userProfile.date_expiration_cle_api = (
        timezone.now() + API_KEY_DUREE
    )

    userProfile.save(
        update_fields=[
            "api_key",
            "date_expiration_cle_api"
        ]
    )

    return userProfile
