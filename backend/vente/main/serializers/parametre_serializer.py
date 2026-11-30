from rest_framework import serializers

from main.models import (
    ParametresEntreprise,
    PreferencesUtilisateur
)


class ParametresEntrepriseSerializer(serializers.ModelSerializer):

    class Meta:
        model = ParametresEntreprise
        fields = [
            'nom',
            'telephone',
            'email',
            'adresse',
            'devise',
        ]


class PreferencesUtilisateurSerializer(serializers.ModelSerializer):

    class Meta:
        model = PreferencesUtilisateur
        fields = [
            'mode_sombre',
            'notifications',
            'notifications_stock',
            'notifications_ventes',
        ]


class ParametresSerializer(serializers.Serializer):

    entreprise = ParametresEntrepriseSerializer()
    preferences = PreferencesUtilisateurSerializer()

    def update(self, instance, validated_data):
        entreprise_data = validated_data.get('entreprise', {})
        preferences_data = validated_data.get('preferences', {})

        # Mise à jour des informations de l'entreprise
        entreprise, _ = ParametresEntreprise.objects.get_or_create(
            utilisateur=instance
        )

        for champ, valeur in entreprise_data.items():
            setattr(entreprise, champ, valeur)

        entreprise.save()

        # Mise à jour des préférences
        preferences, _ = PreferencesUtilisateur.objects.get_or_create(
            utilisateur=instance
        )

        for champ, valeur in preferences_data.items():
            setattr(preferences, champ, valeur)

        preferences.save()

        return instance

    def to_representation(self, instance):
        entreprise, _ = ParametresEntreprise.objects.get_or_create(
            utilisateur=instance
        )

        preferences, _ = PreferencesUtilisateur.objects.get_or_create(
            utilisateur=instance
        )

        return {
            'entreprise': ParametresEntrepriseSerializer(entreprise).data,
            'preferences': PreferencesUtilisateurSerializer(preferences).data
        }


class ChangerMotDePasseSerializer(serializers.Serializer):

    ancien = serializers.CharField(
        write_only=True,
        required=True
    )

    nouveau = serializers.CharField(
        write_only=True,
        min_length=8,
        required=True
    )

    confirmation = serializers.CharField(
        write_only=True,
        required=True
    )

    def validate(self, donnees):
        if donnees['nouveau'] != donnees['confirmation']:
            raise serializers.ValidationError({
                'confirmation': 'Les deux mots de passe ne correspondent pas.'
            })

        if donnees['ancien'] == donnees['nouveau']:
            raise serializers.ValidationError({
                'nouveau': 'Le nouveau mot de passe doit être différent de l’ancien.'
            })

        return donnees