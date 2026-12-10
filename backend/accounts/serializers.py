from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from .models import Business, BusinessMembership, User


class RegistrationSerializer(serializers.Serializer):
    username = serializers.CharField(
        max_length=150,
        validators=[
            UnicodeUsernameValidator(),
            UniqueValidator(queryset=User.objects.all()),
        ],
    )
    email = serializers.EmailField(required=False, allow_blank=True, max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    business_name = serializers.CharField(max_length=255)

    def validate(self, attrs):
        unexpected_fields = set(self.initial_data.keys()) - set(self.fields)
        if unexpected_fields:
            raise serializers.ValidationError({
                field: ['This field is not allowed.']
                for field in sorted(unexpected_fields)
            })

        candidate_user = User(
            username=attrs['username'],
            email=attrs.get('email', ''),
        )
        try:
            validate_password(attrs['password'], user=candidate_user)
        except DjangoValidationError as error:
            raise serializers.ValidationError(
                {'password': error.messages}
            ) from error

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
        )
        business = Business.objects.create(name=validated_data['business_name'])
        return BusinessMembership.objects.create(
            user=user,
            business=business,
            role=BusinessMembership.Role.ADMIN,
        )


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        unexpected_fields = set(self.initial_data.keys()) - set(self.fields)
        if unexpected_fields:
            raise serializers.ValidationError({
                field: ['This field is not allowed.']
                for field in sorted(unexpected_fields)
            })
        return attrs
