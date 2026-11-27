"""Per-account provider configuration. Credentials never leave the backend."""
import base64
import hashlib
from dataclasses import dataclass, field

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from django.conf import settings

from .models import AICoachSettings

PROVIDERS = {
    "openai": ("OpenAI", "gpt-4.1-mini"),
    "gemini": ("Gemini", "gemini-3.5-flash-lite"),
    "groq": ("Groq", "qwen/qwen3.8-27b"),
}


@dataclass(frozen=True)
class CoachConnection:
    provider: str
    model: str
    api_key: str = field(repr=False)


def credential_cipher():
    # Domain-separated from signing/session uses of SECRET_KEY. Retain former
    # secrets in SECRET_KEY_FALLBACKS when rotating the deployment secret.
    secrets = [settings.SECRET_KEY, *settings.SECRET_KEY_FALLBACKS]
    return MultiFernet([
        Fernet(base64.urlsafe_b64encode(hashlib.sha256(
            ("nexora:coach-api-key:v1:" + secret).encode()
        ).digest())) for secret in secrets
    ])


def connection_for(user):
    saved = AICoachSettings.objects.filter(user_id=user.pk).first()
    if not saved or not saved.provider:
        return CoachConnection(settings.COACH_PROVIDER, settings.COACH_MODEL, settings.COACH_API_KEY)
    token = saved.encrypted_keys.get(saved.provider, "")
    try:
        key = credential_cipher().decrypt(token.encode()).decode() if token else ""
    except (InvalidToken, ValueError, UnicodeError, AttributeError):
        raise ValueError("Your saved AI key could not be read. Save it again in Settings → AI Coach.") from None
    return CoachConnection(saved.provider, saved.model_names.get(saved.provider) or PROVIDERS[saved.provider][1], key)


def public_settings(user):
    saved = AICoachSettings.objects.filter(user_id=user.pk).first()
    provider = saved.provider if saved and saved.provider else "server"
    return {
        "provider": provider,
        "server_provider": settings.COACH_PROVIDER,
        "server_model": settings.COACH_MODEL,
        "server_configured": bool(settings.COACH_API_KEY),
        "providers": [
            {"id": name, "label": label, "default_model": model,
             "model": saved.model_names.get(name, model) if saved else model,
             "has_key": bool(saved and saved.encrypted_keys.get(name))}
            for name, (label, model) in PROVIDERS.items()
        ],
    }
