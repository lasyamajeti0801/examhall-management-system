from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from apps.core.permissions import RoleChoices
from .models import User


class UserSerializer(serializers.ModelSerializer):
    institution_name = serializers.CharField(source="institution.name", read_only=True)
    campus_name = serializers.CharField(source="campus.name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = User
        fields = [
            "id", "email", "full_name", "role", "institution", "institution_name",
            "campus", "campus_name", "department", "department_name", "phone",
            "avatar", "is_active", "is_email_verified", "is_2fa_enabled",
            "last_login", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "last_login", "created_at", "updated_at", "is_2fa_enabled"]


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])

    class Meta:
        model = User
        fields = [
            "id", "email", "full_name", "password", "role",
            "institution", "campus", "department", "phone", "is_active",
        ]

    def validate(self, attrs):
        request = self.context.get("request")
        if request and request.user.is_authenticated and request.user.role != RoleChoices.SUPER_ADMIN:
            if attrs.get("role") == RoleChoices.SUPER_ADMIN:
                raise serializers.ValidationError({"role": "Only Super Admin can create Super Admin accounts."})
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    totp_code = serializers.CharField(required=False, allow_blank=True, default="")


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, validators=[validate_password])


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, validators=[validate_password])


class TOTPVerifySerializer(serializers.Serializer):
    code = serializers.CharField(max_length=10)
