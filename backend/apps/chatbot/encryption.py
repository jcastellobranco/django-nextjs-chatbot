"""Encryption of user-supplied provider API keys.

API_KEY_ENCRYPTION_KEY holds one or more Fernet keys separated by commas.
The first key encrypts; every key is tried for decryption, so a key can be
rotated by putting the new key first and keeping the old one after it until
all rows have been re-encrypted.

Generate a key with:
    python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
"""

from cryptography.fernet import Fernet, MultiFernet
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


class MissingEncryptionKey(ImproperlyConfigured):
    pass


class InvalidEncryptionKey(ImproperlyConfigured):
    pass


def configured_keys() -> list[str]:
    raw = getattr(settings, "API_KEY_ENCRYPTION_KEY", "") or ""
    return [key.strip() for key in raw.split(",") if key.strip()]


def get_api_key_fernet() -> MultiFernet:
    keys = configured_keys()
    if not keys:
        raise MissingEncryptionKey(
            "API_KEY_ENCRYPTION_KEY is not set. Stored API keys cannot be "
            "encrypted or decrypted without a stable key. See .env.example."
        )
    try:
        return MultiFernet([Fernet(key) for key in keys])
    except ValueError as exc:
        raise InvalidEncryptionKey(
            "API_KEY_ENCRYPTION_KEY must contain valid Fernet keys "
            "(32 url-safe base64-encoded bytes), separated by commas."
        ) from exc
