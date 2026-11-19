from datetime import timedelta
from unittest.mock import patch

import pytest
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken
from users.models import AuthSession, User

PASSWORD = "Synthetic-password-123!"
COOKIE = "nexora_refresh"


def post(client, path, data=None, **kwargs):
    csrf = client.get("/api/auth/csrf/").data["csrfToken"]
    return client.post(f"/api/auth/{path}/", data or {}, format="json", HTTP_X_CSRFTOKEN=csrf, **kwargs)


@pytest.fixture
def user(db):
    return User.objects.create_user(email="sessions@example.test", password=PASSWORD)


def login(client, user, remember=False):
    response = post(client, "login", {"email": user.email, "password": PASSWORD, "remember_me": remember})
    assert response.status_code == 200, response.data
    return response


@pytest.mark.django_db
@pytest.mark.parametrize("remember", [False, True])
def test_cookie_flags_and_token_lifetime(user, remember):
    client = APIClient(enforce_csrf_checks=True)
    response = login(client, user, remember)
    assert "refresh" not in response.data
    cookie = response.cookies[COOKIE]
    assert cookie["httponly"] and cookie["secure"]
    assert cookie["samesite"] == "Lax" and cookie["path"] == "/api/auth/"
    assert bool(cookie["max-age"]) == remember
    assert not cookie["domain"]
    access = AccessToken(response.data["access"])
    assert 895 <= access["exp"] - access["iat"] <= 900
    session = AuthSession.objects.get(pk=access["sid"])
    assert timedelta(days=29) < session.absolute_expires_at - session.created_at <= timedelta(days=30)
    assert timedelta(days=6) < session.expires_at - session.created_at <= timedelta(days=7)
    assert response["Cache-Control"] == "no-store"
    assert client.cookies["csrftoken"]["httponly"]


@pytest.mark.django_db
@pytest.mark.parametrize("path", ["login", "google", "refresh", "token/refresh", "logout"])
def test_cookie_endpoints_require_csrf(path):
    client = APIClient(enforce_csrf_checks=True)
    client.get("/api/auth/csrf/")
    assert client.post(f"/api/auth/{path}/", {}, format="json").status_code == 403


@pytest.mark.django_db
def test_cross_origin_is_rejected_even_with_csrf_token(user):
    client = APIClient(enforce_csrf_checks=True)
    response = post(client, "login", {"email": user.email, "password": PASSWORD}, HTTP_ORIGIN="https://attacker.vercel.app")
    assert response.status_code == 403
    assert not AuthSession.objects.exists()


@pytest.mark.django_db
def test_refresh_rotates_and_replay_is_rejected(user):
    client = APIClient(enforce_csrf_checks=True)
    response = login(client, user, True)
    old_cookie = response.cookies[COOKIE].value
    renewed = post(client, "refresh")
    assert renewed.status_code == 200
    assert renewed.cookies[COOKIE].value != old_cookie
    assert "refresh" not in renewed.data
    assert renewed.cookies[COOKIE]["max-age"]
    attacker = APIClient(enforce_csrf_checks=True)
    attacker.cookies[COOKIE] = old_cookie
    assert post(attacker, "refresh").status_code == 401
    assert post(client, "token/refresh").status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize("field", ["expires_at", "absolute_expires_at"])
def test_expired_session_rejects_access_and_refresh(user, field):
    client = APIClient(enforce_csrf_checks=True)
    response = login(client, user)
    AuthSession.objects.update(**{field: timezone.now() - timedelta(seconds=1)})
    client.credentials(HTTP_AUTHORIZATION="Bearer " + response.data["access"])
    assert client.get("/api/auth/me/").status_code == 401
    assert post(client, "refresh").status_code == 401


@pytest.mark.django_db
def test_refresh_cannot_extend_absolute_limit(user):
    client = APIClient(enforce_csrf_checks=True)
    login(client, user, True)
    limit = timezone.now() + timedelta(minutes=2)
    AuthSession.objects.update(absolute_expires_at=limit)
    response = post(client, "refresh")
    assert response.status_code == 200
    session = AuthSession.objects.get()
    assert session.expires_at == limit
    assert 115 <= response.cookies[COOKIE]["max-age"] <= 120
    assert AccessToken(response.data["access"])["exp"] <= int(limit.timestamp())


@pytest.mark.django_db
def test_logout_without_access_immediately_revokes_both_tokens(user):
    client = APIClient(enforce_csrf_checks=True)
    response = login(client, user)
    stolen_access = response.data["access"]
    stolen_refresh = response.cookies[COOKIE].value
    assert post(client, "logout").status_code == 200
    assert not AuthSession.objects.exists()
    client.credentials(HTTP_AUTHORIZATION="Bearer " + stolen_access)
    assert client.get("/api/auth/me/").status_code == 401
    client.cookies[COOKIE] = stolen_refresh
    assert post(client, "refresh").status_code == 401
    assert post(client, "logout").status_code == 200  # idempotent


@pytest.mark.django_db
def test_legacy_body_tokens_cannot_restore_session(user):
    refresh = RefreshToken.for_user(user)
    client = APIClient(enforce_csrf_checks=True)
    client.credentials(HTTP_AUTHORIZATION="Bearer " + str(refresh.access_token))
    assert client.get("/api/auth/me/").status_code == 401
    assert post(client, "refresh", {"refresh": str(refresh)}).status_code == 401


@pytest.mark.django_db
@pytest.mark.parametrize("change", ["password", "inactive"])
def test_account_security_changes_revoke_access_and_refresh(user, change):
    client = APIClient(enforce_csrf_checks=True)
    response = login(client, user)
    if change == "password":
        user.set_password("Another-password-123!")
    else:
        user.is_active = False
    user.save()
    client.credentials(HTTP_AUTHORIZATION="Bearer " + response.data["access"])
    assert client.get("/api/auth/me/").status_code == 401
    assert post(client, "refresh").status_code == 401


@pytest.mark.django_db
def test_sensitive_changes_require_recent_authentication(user):
    client = APIClient(enforce_csrf_checks=True)
    response = login(client, user)
    client.credentials(HTTP_AUTHORIZATION="Bearer " + response.data["access"])
    AuthSession.objects.update(reauthenticated_at=timezone.now() - timedelta(minutes=6))
    assert client.patch("/api/auth/me/", {"first_name": "Changed"}, format="json").status_code == 403
    assert client.patch("/api/auth/me/", {"timezone": "Africa/Tunis"}, format="json").status_code == 200
    assert post(client, "logout-all").status_code == 403
    assert post(client, "reauthenticate", {"password": "wrong"}).status_code == 400
    assert post(client, "reauthenticate", {"password": PASSWORD}).status_code == 200
    assert client.patch("/api/auth/me/", {"first_name": "Changed"}, format="json").status_code == 200
    assert post(client, "logout-all").status_code == 200


@pytest.mark.django_db
def test_logout_all_devices_preserves_other_users(user):
    one, two, other = [APIClient(enforce_csrf_checks=True) for _ in range(3)]
    first = login(one, user)
    second = login(two, user)
    outsider = User.objects.create_user(email="other@example.test", password=PASSWORD)
    third = login(other, outsider)
    one.credentials(HTTP_AUTHORIZATION="Bearer " + first.data["access"])
    assert post(one, "logout-all").status_code == 200
    for client, response, expected in [(one, first, 401), (two, second, 401), (other, third, 200)]:
        client.credentials(HTTP_AUTHORIZATION="Bearer " + response.data["access"])
        assert client.get("/api/auth/me/").status_code == expected
        assert post(client, "refresh").status_code == expected


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID="test-client")
def test_google_cookie_and_reauthentication_match_identity(user):
    user.google_sub = "google-user"
    user.save()
    client = APIClient(enforce_csrf_checks=True)
    claims = {"sub": user.google_sub, "email": user.email, "iat": int(timezone.now().timestamp())}
    with patch("users.google_auth.verify_google_token", return_value=claims):
        response = post(client, "google", {"credential": "token", "remember_me": True})
        assert response.status_code == 200
        assert "refresh" not in response.data
        client.credentials(HTTP_AUTHORIZATION="Bearer " + response.data["access"])
        assert post(client, "reauthenticate", {"credential": "token"}).status_code == 200
        claims["sub"] = "different-person"
        assert post(client, "reauthenticate", {"credential": "token"}).status_code == 400
        claims.update(sub=user.google_sub, iat=int(timezone.now().timestamp()) - 600)
        assert post(client, "reauthenticate", {"credential": "token"}).status_code == 400


@pytest.mark.django_db
def test_reauthentication_is_csrf_protected_and_rate_limited(user):
    client = APIClient(enforce_csrf_checks=True)
    response = login(client, user)
    client.credentials(HTTP_AUTHORIZATION="Bearer " + response.data["access"])
    assert client.post("/api/auth/reauthenticate/", {"password": PASSWORD}).status_code == 403
    for _ in range(4):
        assert post(client, "reauthenticate", {"password": "wrong"}).status_code == 400
    assert post(client, "reauthenticate", {"password": PASSWORD}).status_code == 429


@pytest.mark.django_db
def test_replacing_login_revokes_previous_browser_session(user):
    client = APIClient(enforce_csrf_checks=True)
    first = login(client, user)
    login(client, user)
    client.credentials(HTTP_AUTHORIZATION="Bearer " + first.data["access"])
    assert client.get("/api/auth/me/").status_code == 401
    assert AuthSession.objects.count() == 1


@pytest.mark.django_db
def test_logout_with_rotated_cookie_still_revokes_session(user):
    client = APIClient(enforce_csrf_checks=True)
    response = login(client, user)
    old_cookie = response.cookies[COOKIE].value
    assert post(client, "refresh").status_code == 200
    client.cookies[COOKIE] = old_cookie
    assert post(client, "logout").status_code == 200
    assert not AuthSession.objects.exists()


@pytest.mark.django_db
def test_cleanup_preserves_live_sessions(user):
    from django.core.management import call_command
    one, two = APIClient(), APIClient()
    first = login(one, user)
    login(two, user)
    AuthSession.objects.filter(pk=AccessToken(first.data["access"])["sid"]).update(expires_at=timezone.now() - timedelta(seconds=1))
    call_command("clear_expired_sessions")
    assert AuthSession.objects.count() == 1


@pytest.mark.django_db
@pytest.mark.parametrize("remember", [False, True])
def test_rotation_preserves_cookie_persistence(user, remember):
    client = APIClient(enforce_csrf_checks=True)
    login(client, user, remember)
    response = post(client, "refresh")
    assert response.status_code == 200
    assert bool(response.cookies[COOKIE]["max-age"]) == remember
    assert response.cookies[COOKIE]["secure"] and response.cookies[COOKIE]["httponly"]


@pytest.mark.django_db
def test_expiry_and_security_responses_are_not_cacheable(user):
    client = APIClient(enforce_csrf_checks=True)
    assert post(client, "refresh")["Cache-Control"] == "no-store"
    response = login(client, user)
    client.credentials(HTTP_AUTHORIZATION="Bearer " + response.data["access"])
    assert client.get("/api/auth/me/")["Cache-Control"] == "no-store"


@pytest.mark.django_db
def test_refresh_does_not_refresh_identity_confirmation(user):
    client = APIClient(enforce_csrf_checks=True)
    login(client, user)
    confirmed_at = timezone.now() - timedelta(minutes=6)
    AuthSession.objects.update(reauthenticated_at=confirmed_at)
    response = post(client, "refresh")
    client.credentials(HTTP_AUTHORIZATION="Bearer " + response.data["access"])
    assert AuthSession.objects.get().reauthenticated_at == confirmed_at
    assert post(client, "logout-all").status_code == 403
