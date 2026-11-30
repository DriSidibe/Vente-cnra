
from django.contrib.auth.models import User
from rest_framework import serializers


class UtilisateurSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=False,
        min_length=8
    )

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'first_name',
            'last_name',
            'email',
            'password',
            'is_active',
            'is_staff',
            'is_superuser',
        ]

        read_only_fields = ['id', 'is_superuser']

    def create(self, validated_data):
        password = validated_data.pop('password')

        utilisateur = User(**validated_data)
        utilisateur.set_password(password)
        utilisateur.save()

        return utilisateur

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)

        for attribut, valeur in validated_data.items():
            setattr(instance, attribut, valeur)

        if password:
            instance.set_password(password)

        instance.save()

        return instance
