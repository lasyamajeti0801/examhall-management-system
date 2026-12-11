import secrets
import pyotp
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.audit.services import log_audit_event
from apps.core.mixins import TenantScopedMixin
from apps.core.permissions import IsAdminUserRole, RoleChoices
from apps.core.throttling import LoginRateThrottle
from .models import User
from .serializers import (
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    LoginSerializer,
    ResetPasswordSerializer,
    TOTPVerifySerializer,
    UserCreateSerializer,
    UserSerializer,
)


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        password = serializer.validated_data["password"]
        totp_code = serializer.validated_data.get("totp_code", "").strip()

        user = User.objects.select_related("institution", "campus", "department").filter(email=email).first()
        if not user:
            return Response({"detail": "Invalid email or password."}, status=status.HTTP_401_UNAUTHORIZED)

        if user.is_locked:
            return Response(
                {"detail": "Account is temporarily locked due to repeated failed login attempts. Try again later."},
                status=status.HTTP_423_LOCKED,
            )

        if not user.is_active:
            return Response({"detail": "Account is deactivated. Contact administrator."}, status=status.HTTP_403_FORBIDDEN)

        if not user.check_password(password):
            user.register_failed_login()
            log_audit_event(
                action="LOGIN_FAILED",
                resource_type="User",
                resource_id=str(user.id),
                institution=user.institution,
                details={"email": email},
                request=request,
            )
            return Response({"detail": "Invalid email or password."}, status=status.HTTP_401_UNAUTHORIZED)

        if user.is_2fa_enabled:
            if not totp_code:
                return Response(
                    {"requires_2fa": True, "detail": "Two-factor authentication code required."},
                    status=status.HTTP_202_ACCEPTED,
                )
            totp = pyotp.TOTP(user.totp_secret)
            if not totp.verify(totp_code, valid_window=1):
                return Response({"detail": "Invalid 2FA verification code."}, status=status.HTTP_401_UNAUTHORIZED)

        user.reset_login_attempts()
        user.last_login = timezone.now()
        user.save(update_fields=["last_login"])

        refresh = RefreshToken.for_user(user)
        log_audit_event(
            action="LOGIN_SUCCESS",
            resource_type="User",
            resource_id=str(user.id),
            actor=user,
            institution=user.institution,
            request=request,
        )
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception:
                pass
        log_audit_event(
            action="LOGOUT",
            resource_type="User",
            resource_id=str(request.user.id),
            actor=request.user,
            request=request,
        )
        return Response({"detail": "Successfully logged out."}, status=status.HTTP_200_OK)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        allowed_fields = {"full_name", "phone"}
        data = {k: v for k, v in request.data.items() if k in allowed_fields}
        serializer = UserSerializer(request.user, data=data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["old_password"]):
            return Response({"detail": "Current password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        log_audit_event(
            action="PASSWORD_CHANGED",
            resource_type="User",
            resource_id=str(request.user.id),
            actor=request.user,
            request=request,
        )
        return Response({"detail": "Password updated successfully."})


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email=email, is_active=True).first()
        response_payload = {"detail": "If an account exists with this email, a reset token has been generated."}
        if user:
            token = secrets.token_urlsafe(24)
            user.password_reset_token = token
            user.password_reset_expires = timezone.now() + timezone.timedelta(hours=1)
            user.save(update_fields=["password_reset_token", "password_reset_expires"])
            send_mail(
                subject="ExamSphere Password Reset",
                message=f"Your password reset token is: {token}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
            if settings.DEBUG:
                response_payload["dev_reset_token"] = token
        return Response(response_payload)


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        token = serializer.validated_data["token"].strip()
        user = User.objects.filter(email=email).first()
        if (
            not user
            or not user.password_reset_token
            or user.password_reset_token != token
            or not user.password_reset_expires
            or user.password_reset_expires < timezone.now()
        ):
            return Response({"detail": "Invalid or expired reset token."}, status=status.HTTP_400_BAD_REQUEST)
        user.set_password(serializer.validated_data["new_password"])
        user.password_reset_token = ""
        user.password_reset_expires = None
        user.reset_login_attempts()
        user.save()
        log_audit_event(
            action="PASSWORD_RESET",
            resource_type="User",
            resource_id=str(user.id),
            institution=user.institution,
            request=request,
        )
        return Response({"detail": "Password has been reset successfully."})


class VerifyEmailView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = (request.data.get("email") or "").strip().lower()
        token = (request.data.get("token") or "").strip()
        user = User.objects.filter(email=email, email_verification_token=token).first()
        if not user or not token:
            return Response({"detail": "Invalid verification token."}, status=status.HTTP_400_BAD_REQUEST)
        user.is_email_verified = True
        user.email_verification_token = ""
        user.save(update_fields=["is_email_verified", "email_verification_token"])
        return Response({"detail": "Email verified successfully."})


class TwoFactorSetupView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        secret = pyotp.random_base32()
        request.user.totp_secret = secret
        request.user.save(update_fields=["totp_secret"])
        uri = pyotp.TOTP(secret).provisioning_uri(name=request.user.email, issuer_name="ExamSphere")
        return Response({"secret": secret, "provisioning_uri": uri})


class TwoFactorEnableView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = TOTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.totp_secret:
            return Response({"detail": "2FA setup has not been initiated."}, status=status.HTTP_400_BAD_REQUEST)
        if not pyotp.TOTP(request.user.totp_secret).verify(serializer.validated_data["code"], valid_window=1):
            return Response({"detail": "Invalid TOTP code."}, status=status.HTTP_400_BAD_REQUEST)
        request.user.is_2fa_enabled = True
        request.user.save(update_fields=["is_2fa_enabled"])
        return Response({"detail": "Two-factor authentication enabled."})


class TwoFactorDisableView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        request.user.is_2fa_enabled = False
        request.user.totp_secret = ""
        request.user.save(update_fields=["is_2fa_enabled", "totp_secret"])
        return Response({"detail": "Two-factor authentication disabled."})


class UserViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = User.objects.select_related("institution", "campus", "department").all()
    permission_classes = [IsAdminUserRole]
    search_fields = ["email", "full_name", "phone"]
    filterset_fields = ["role", "is_active", "institution", "campus", "department"]
    ordering_fields = ["full_name", "email", "created_at", "role"]

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        return UserSerializer

    def perform_create(self, serializer):
        super().perform_create(serializer)
        log_audit_event(
            action="USER_CREATED",
            resource_type="User",
            resource_id=str(serializer.instance.id),
            actor=self.request.user,
            details={"email": serializer.instance.email, "role": serializer.instance.role},
            request=self.request,
        )

    @action(detail=True, methods=["post"], url_path="toggle-active")
    def toggle_active(self, request, pk=None):
        user = self.get_object()
        if user.id == request.user.id:
            return Response({"detail": "Cannot deactivate your own account."}, status=status.HTTP_400_BAD_REQUEST)
        user.is_active = not user.is_active
        user.save(update_fields=["is_active"])
        log_audit_event(
            action="USER_STATUS_TOGGLED",
            resource_type="User",
            resource_id=str(user.id),
            actor=request.user,
            details={"is_active": user.is_active},
            request=request,
        )
        return Response(UserSerializer(user).data)
