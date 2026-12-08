from django.core.checks import Error, register

from .encryption import InvalidEncryptionKey, MissingEncryptionKey, get_api_key_fernet


@register()
def check_api_key_encryption_key(app_configs, **kwargs) -> list[Error]:
    """Fail at startup (runserver, migrate, check) instead of at first use."""
    try:
        get_api_key_fernet()
    except MissingEncryptionKey as exc:
        return [Error(str(exc), id="chatbot.E001")]
    except InvalidEncryptionKey as exc:
        return [Error(str(exc), id="chatbot.E002")]
    return []
