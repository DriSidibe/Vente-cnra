
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from rest_framework import serializers

from main.models import ProfilUtilisateur


Utilisateur = get_user_model()


# ==========================================================
# 1. SERIALIZER UTILISATEUR
# ==========================================================

class UserSerializer(serializers.ModelSerializer):

    class Meta:
        model = Utilisateur
        fields = [
            'idUtilisateur',
            'nom_utilisateur',
            'prenom',
            'nom',
            'courriel',
            'est_actif',
            'acces_administration',
        ]
        read_only_fields = [
            'idUtilisateur',
        ]


# ==========================================================
# 2. SERIALIZER PROFIL UTILISATEUR
# ==========================================================

class UserProfileSerializer(serializers.ModelSerializer):

    user = UserSerializer(read_only=True)

    class Meta:
        model = ProfilUtilisateur
        fields = [
            'user',
            'api_key',
            'date_expiration_cle_api',
            'fonction',
            'contact_profil',
        ]
        read_only_fields = [
            'api_key',
            'date_expiration_cle_api',
        ]


# ==========================================================
# 3. SERIALIZER CONNEXION
# ==========================================================

class ConnexionSerializer(serializers.Serializer):

    nom_utilisateur = serializers.CharField(
        trim_whitespace=True
    )

    password = serializers.CharField(
        trim_whitespace=False,
        write_only=True
    )


# ==========================================================
# 4. SERIALIZER INSCRIPTION
# ==========================================================

class InscriptionSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )

    class Meta:
        model = Utilisateur
        fields = [
            'nom_utilisateur',
            'prenom',
            'nom',
            'courriel',
            'password',
        ]
        extra_kwargs = {
            'nom_utilisateur': {
                'required': True,
                'allow_blank': False,
            },
            'prenom': {
                'required': True,
                'allow_blank': False,
            },
            'nom': {
                'required': True,
                'allow_blank': False,
            },
            'courriel': {
                'required': False,
                'allow_blank': True,
            },
        }

    def validate(self, attrs):

        utilisateur = Utilisateur(**{
            cle: valeur
            for cle, valeur in attrs.items()
            if cle != 'password'
        })

        try:
            validate_password(
                attrs['password'],
                utilisateur
            )

        except ValidationError as erreur:
            raise serializers.ValidationError({
                'password': erreur.messages
            })

        return attrs

    def create(self, validated_data):

        mot_de_passe = validated_data.pop('password')

        utilisateur = Utilisateur.objects.create_user(
            password=mot_de_passe,
            **validated_data
        )

        return utilisateur
