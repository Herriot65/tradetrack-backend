"""Browser sessions: rotating HttpOnly refresh cookies and revocable access JWTs."""
from datetime import timedelta
from uuid import UUID

from django.conf import settings
from django.db import transaction
from django.middleware.csrf import get_token, rotate_token
from django.utils import timezone
from rest_framework.authentication import CSRFCheck
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied, ValidationError
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken, UntypedToken
from rest_framework_simplejwt.settings import api_settings

from .models import AuthSession

COOKIE_PATH = "/api/auth/"


def enforce_csrf(request):
    # APIView is exempt from Django's middleware, so cookie-authenticated auth
    # endpoints explicitly enforce both the CSRF token and Origin/Referer checks.
    check = CSRFCheck(lambda request: None)
    check.process_request(request)
    reason = check.process_view(request, None, (), {})
    if reason:
        raise PermissionDenied("CSRF verification failed.")


def session_id(token):
    try:
        return UUID(str(token["sid"]))
    except (KeyError, ValueError, TypeError, AttributeError):
        raise AuthenticationFailed("Please sign in again.")


class SessionJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        result = super().authenticate(request)
        if result is None:
            return None
        user, token = result
        now = timezone.now()
        session = AuthSession.objects.filter(
            id=session_id(token), user=user, expires_at__gt=now,
            absolute_expires_at__gt=now,
        ).first()
        if session is None:
            raise AuthenticationFailed("Session expired. Please sign in again.")
        request.auth_session = session
        return user, token


class RecentAuthentication(BasePermission):
    message = "Please confirm your identity again to continue."
    code = "reauthentication_required"

    def has_permission(self, request, view):
        session = getattr(request, "auth_session", None)
        return bool(session and session.reauthenticated_at > timezone.now() - timedelta(minutes=5))


def cookie_response(session, refresh, *, user=None, rotate_csrf=None):
    access = refresh.access_token
    now = timezone.now()
    access.set_exp(from_time=now, lifetime=min(
        api_settings.ACCESS_TOKEN_LIFETIME, session.expires_at - now, session.absolute_expires_at - now,
    ))
    payload = {"access": str(access)}
    if user is not None:
        from .serializers import UserSerializer
        payload["user"] = UserSerializer(user).data
    if rotate_csrf is not None:
        rotate_token(rotate_csrf)
        payload["csrfToken"] = get_token(rotate_csrf)
    response = Response(payload)
    response["Cache-Control"] = "no-store"
    response.set_cookie(
        settings.AUTH_REFRESH_COOKIE, str(refresh), path=COOKIE_PATH,
        httponly=True, secure=settings.AUTH_COOKIE_SECURE, samesite="Lax",
        max_age=max(1, int((session.expires_at - timezone.now()).total_seconds())) if session.remember_me else None,
    )
    return response


def clear_cookie(response):
    response.delete_cookie(settings.AUTH_REFRESH_COOKIE, path=COOKIE_PATH, samesite="Lax")
    response["Cache-Control"] = "no-store"
    return response


def start_session(request, user):
    remember = request.data.get("remember_me", False)
    if not isinstance(remember, bool):
        raise ValidationError({"remember_me": "Expected a boolean."})
    now = timezone.now()
    with transaction.atomic():
        # Replacing the cookie also revokes the previous browser session.
        revoke_cookie_session(request)
        session = AuthSession.objects.create(
            user=user, remember_me=remember, reauthenticated_at=now,
            expires_at=now + timedelta(days=7), absolute_expires_at=now + timedelta(days=30),
        )
        refresh = RefreshToken.for_user(user)
        refresh["sid"] = str(session.id)
        session.refresh_jti = refresh["jti"]
        session.save(update_fields=["refresh_jti"])
        return cookie_response(session, refresh, user=user, rotate_csrf=request)


def cookie_token(request):
    try:
        return RefreshToken(request.COOKIES.get(settings.AUTH_REFRESH_COOKIE, ""))
    except TokenError:
        raise AuthenticationFailed("Session expired. Please sign in again.")


def refresh_session(request):
    token = cookie_token(request)
    with transaction.atomic():
        session = AuthSession.objects.select_for_update().select_related("user").filter(id=session_id(token)).first()
        now = timezone.now()
        if (session is None or not session.user.is_active or
                str(session.user_id) != str(token.get("user_id")) or
                session.refresh_jti != token["jti"] or session.expires_at <= now or
                session.absolute_expires_at <= now):
            raise AuthenticationFailed("Session expired. Please sign in again.")
        from rest_framework_simplejwt.utils import get_md5_hash_password
        if token.get("hash_password") != get_md5_hash_password(session.user.password):
            raise AuthenticationFailed("Please sign in again.")
        token.blacklist()
        token.set_jti()
        token.set_iat()
        session.expires_at = min(now + timedelta(days=7), session.absolute_expires_at)
        token.set_exp(lifetime=session.expires_at - now)
        token.outstand()
        session.refresh_jti = token["jti"]
        session.save(update_fields=["expires_at", "refresh_jti"])
        return cookie_response(session, token)


def revoke_cookie_session(request):
    # A signed, previously rotated refresh cookie must still be able to revoke
    # its session if logout races another tab's refresh. Never accept body JWTs.
    try:
        token = UntypedToken(request.COOKIES.get(settings.AUTH_REFRESH_COOKIE, ""))
        if token.get("token_type") == "refresh":
            AuthSession.objects.filter(id=session_id(token), user_id=token.get("user_id")).delete()
    except (TokenError, AuthenticationFailed):
        pass
