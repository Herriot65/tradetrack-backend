from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated

from .serializers import RegisterSerializer, UserSerializer
from .authentication import auth_phase, attach_auth_timings

from rest_framework.views import APIView
from django.contrib.auth import authenticate

from .sessions import (enforce_csrf, start_session, refresh_session, clear_cookie,
                       revoke_cookie_session, RecentAuthentication)
from django.middleware.csrf import get_token
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from rest_framework.throttling import ScopedRateThrottle

class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    
class BrowserAuthView(APIView):
    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response["Cache-Control"] = "no-store"
        return response


class LoginView(BrowserAuthView):
    permission_classes = [AllowAny]
    authentication_classes = []

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        enforce_csrf(request)
        email = request.data.get("email")
        password = request.data.get("password")

        user = authenticate(request, email=email, password=password)

        if user is None:
            return attach_auth_timings(request, Response(
                {"detail": "Invalid credentials"},
                status=status.HTTP_401_UNAUTHORIZED
            ))

        with auth_phase(request, "session"):
            response = start_session(request, user)
        return attach_auth_timings(request, response)

class MeView(BrowserAuthView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

    def patch(self, request):
        if {"first_name", "last_name"} & request.data.keys() and not RecentAuthentication().has_permission(request, self):
            raise PermissionDenied(RecentAuthentication.message, code="reauthentication_required")
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    
class CsrfView(BrowserAuthView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        response = Response({"csrfToken": get_token(request)})
        response["Cache-Control"] = "no-store"
        return response


class RefreshView(BrowserAuthView):
    def get_authenticate_header(self, request):
        return 'Bearer realm="api"'

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        enforce_csrf(request)
        return refresh_session(request)


class LogoutView(BrowserAuthView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        enforce_csrf(request)
        revoke_cookie_session(request)
        return clear_cookie(Response({"detail": "Logged out"}))


class ReauthenticateView(BrowserAuthView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "reauthenticate"

    def post(self, request):
        enforce_csrf(request)
        password = request.data.get("password")
        credential = request.data.get("credential")
        valid = False
        if isinstance(password, str) and password and request.user.has_usable_password():
            valid = request.user.check_password(password)
        elif isinstance(credential, str) and credential and len(credential) <= 16384:
            from .google_auth import verify_google_token, GoogleUnavailable
            try:
                claims = verify_google_token(credential)
                valid = (claims["sub"] == request.user.google_sub and
                         timezone.now().timestamp() - 300 <= claims["iat"] <= timezone.now().timestamp() + 30)
            except GoogleUnavailable:
                return Response({"detail": "Google sign-in is temporarily unavailable. Please try again."}, status=503)
            except (ValueError, TypeError, KeyError):
                pass
        if not valid:
            return Response({"detail": "Could not confirm your identity. Please try again."}, status=400)
        request.auth_session.reauthenticated_at = timezone.now()
        request.auth_session.save(update_fields=["reauthenticated_at"])
        return Response({"detail": "Identity confirmed"}, headers={"Cache-Control": "no-store"})


class LogoutAllView(BrowserAuthView):
    permission_classes = [IsAuthenticated, RecentAuthentication]

    def post(self, request):
        enforce_csrf(request)
        request.user.auth_sessions.all().delete()
        return clear_cookie(Response({"detail": "Signed out on all devices"}))


class GoogleLoginView(BrowserAuthView):
    """Exchange a verified Google identity for the platform's own JWT session."""
    permission_classes = [AllowAny]
    authentication_classes = []

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        enforce_csrf(request)
        from django.conf import settings
        from django.contrib.auth import get_user_model
        from django.db import transaction, IntegrityError
        from .google_auth import verify_google_token, GoogleUnavailable
        if not settings.GOOGLE_CLIENT_ID:
            return Response({"detail": "Google sign-in is not configured."}, status=503)
        credential = request.data.get("credential")
        if not isinstance(credential, str) or not credential or len(credential) > 16384:
            return Response({"detail": "A Google credential is required."}, status=400)
        try:
            claims = verify_google_token(credential)
        except GoogleUnavailable:
            return Response({"detail": "Google sign-in is temporarily unavailable. Please try again."}, status=503)
        except ValueError:
            return Response({"detail": "Invalid or expired Google credential."}, status=401)
        User = get_user_model()
        try:
            with transaction.atomic():
                user = User.objects.select_for_update().filter(google_sub=claims["sub"]).first()
                if user is None:
                    user = User.objects.select_for_update().filter(email__iexact=claims["email"]).first()
                    if user is not None:
                        # Google is authoritative for Gmail and verified Workspace domains.
                        authoritative = claims["email"].endswith("@gmail.com") or bool(claims.get("hd"))
                        if user.google_sub or not authoritative:
                            return Response({"detail": "Please sign in with your existing account password."}, status=409)
                        user.google_sub = claims["sub"]
                        user.save(update_fields=["google_sub"])
                    else:
                        user = User.objects.create_user(
                            email=claims["email"], google_sub=claims["sub"],
                            first_name=str(claims.get("given_name", ""))[:50],
                            last_name=str(claims.get("family_name", ""))[:50],
                        )
                if not user.is_active:
                    return Response({"detail": "This account is disabled."}, status=403)
                response = start_session(request, user)
        except IntegrityError:
            return Response({"detail": "Please retry Google sign-in."}, status=409)
        return response


class AICoachSettingsView(BrowserAuthView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from .coach_settings import public_settings
        return Response(public_settings(request.user))

    def patch(self, request):
        from django.db import transaction
        from .models import User, AICoachSettings
        from .serializers import AICoachSettingsSerializer
        from .coach_settings import PROVIDERS, credential_cipher, public_settings

        serializer = AICoachSettingsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        provider = data["provider"]
        with transaction.atomic():
            # Serialize changes to one user's provider keys, including first save.
            User.objects.select_for_update().get(pk=request.user.pk)
            saved, _ = AICoachSettings.objects.get_or_create(user=request.user)
            saved.provider = "" if provider == "server" else provider
            if "model" in data:
                saved.model_names[provider] = data["model"] or PROVIDERS[provider][1]
            if "api_key" in data:
                saved.encrypted_keys[provider] = credential_cipher().encrypt(data["api_key"].encode()).decode()
            if data["remove_key"]:
                saved.encrypted_keys.pop(provider, None)
            saved.save()
        return Response(public_settings(request.user))

    def post(self, request):
        """Verify provider access with a tiny prompt and no journal data."""
        import httpx
        from django.utils import timezone
        from rest_framework.throttling import UserRateThrottle
        from .coach_settings import connection_for
        from core.coach import provider_failure

        class ConnectionTestThrottle(UserRateThrottle):
            rate = "10/hour"
            scope = "coach_connection_test"

        throttle = ConnectionTestThrottle()
        if not throttle.allow_request(request, self):
            return Response({"detail": "Connection tests are limited to 10 per hour."}, status=429)
        try:
            connection = connection_for(request.user)
        except ValueError:
            return Response({"ok": False, "message": "The saved key could not be read. Save it again in Settings."}, status=503)
        if not connection.api_key:
            return Response({"ok": False, "message": "No API key is configured for this provider."}, status=400)
        endpoint = {
            "openai": "https://api.openai.com/v1/chat/completions",
            "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
            "groq": "https://api.groq.com/openai/v1/chat/completions",
        }[connection.provider]
        body = {"model": connection.model, "messages": [{"role": "user", "content": "Reply OK."}], "max_completion_tokens": 1}
        if connection.provider == "gemini":
            body["max_tokens"] = body.pop("max_completion_tokens")
        try:
            with httpx.Client(timeout=15) as client:
                response = client.post(endpoint, headers={"Authorization": f"Bearer {connection.api_key}"}, json=body)
            if response.is_error:
                failure = provider_failure(response)
                return Response({"ok": False, "code": failure.code, "message": str(failure)}, status=200)
            message = response.json()["choices"][0]["message"]
            if not isinstance(message.get("content"), str) or not message["content"].strip():
                return Response({"ok": False, "code": "coach_provider_request", "message": "The provider returned no test response."})
            return Response({"ok": True, "provider": connection.provider, "model": connection.model, "tested_at": timezone.now(), "message": "Connection successful. Your key and model are working."})
        except httpx.TimeoutException:
            return Response({"ok": False, "code": "coach_provider_timeout", "message": "The provider took too long to respond. Try again shortly."})
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
            return Response({"ok": False, "code": "coach_provider_unavailable", "message": "Could not complete the connection test. Check the provider and try again."})
