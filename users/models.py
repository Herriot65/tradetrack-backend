import uuid

from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager

class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")

        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        return self.create_user(email, password, **extra_fields)

class User(AbstractBaseUser, PermissionsMixin):
    google_sub = models.CharField(max_length=255, unique=True, null=True, blank=True)
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=50, blank=True)
    last_name = models.CharField(max_length=50, blank=True)
    entry_configuration = models.JSONField(default=dict, blank=True)
    timezone = models.CharField(max_length=100, blank=True, default="")
    theme = models.CharField(
        max_length=6,
        choices=[("light", "Light"), ("dark", "Dark"), ("system", "System")],
        default="system",
    )
    rating_style = models.CharField(max_length=10, choices=[("score", "Score"), ("stars", "Stars")], default="score")

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    
    def __str__(self):
        return self.email


class AuthSession(models.Model):
    """One browser login; deleting it immediately revokes its access tokens."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="auth_sessions")
    created_at = models.DateTimeField(auto_now_add=True)
    reauthenticated_at = models.DateTimeField()
    expires_at = models.DateTimeField(db_index=True)
    absolute_expires_at = models.DateTimeField()
    remember_me = models.BooleanField(default=False)
    refresh_jti = models.CharField(max_length=255, blank=True)


class AICoachSettings(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="ai_coach_settings")
    provider = models.CharField(max_length=12, blank=True, default="", choices=[("", "Server default"), ("openai", "OpenAI"), ("gemini", "Gemini"), ("groq", "Groq")])
    encrypted_keys = models.JSONField(default=dict, blank=True)
    model_names = models.JSONField(default=dict, blank=True)
