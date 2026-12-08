from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase, override_settings

from chatbot.checks import check_api_key_encryption_key
from chatbot.models import UserAPIKey

KEY_A = Fernet.generate_key().decode()
KEY_B = Fernet.generate_key().decode()


@override_settings(API_KEY_ENCRYPTION_KEY=KEY_A)
class UserAPIKeyEncryptionTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="alice@example.com", username="alice", password="pass12345!"
        )

    def make_key(self, secret="sk-test-1234567890"):
        api_key = UserAPIKey(user=self.user, provider="openai", key_name="main")
        api_key.encrypt_api_key(secret)
        api_key.save()
        return api_key

    def test_key_round_trips_through_the_database(self):
        saved = self.make_key()
        reloaded = UserAPIKey.objects.get(pk=saved.pk)
        self.assertEqual(reloaded.decrypt_api_key(), "sk-test-1234567890")

    def test_stored_value_is_not_plaintext(self):
        saved = self.make_key()
        reloaded = UserAPIKey.objects.get(pk=saved.pk)
        self.assertNotIn(b"sk-test-1234567890", bytes(reloaded.encrypted_key))

    def test_old_key_still_decrypts_after_rotation(self):
        saved = self.make_key()
        with self.settings(API_KEY_ENCRYPTION_KEY=f"{KEY_B},{KEY_A}"):
            reloaded = UserAPIKey.objects.get(pk=saved.pk)
            self.assertEqual(reloaded.decrypt_api_key(), "sk-test-1234567890")


class UserAPIKeyMissingKeyTests(SimpleTestCase):
    @override_settings(API_KEY_ENCRYPTION_KEY="")
    def test_encrypt_refuses_to_run_without_a_configured_key(self):
        with self.assertRaises(ImproperlyConfigured):
            UserAPIKey(provider="openai").encrypt_api_key("sk-test-1234567890")

    @override_settings(API_KEY_ENCRYPTION_KEY="not-a-fernet-key")
    def test_invalid_key_is_reported_clearly(self):
        with self.assertRaises(ImproperlyConfigured):
            UserAPIKey(provider="openai").encrypt_api_key("sk-test-1234567890")


class EncryptionKeySystemCheckTests(SimpleTestCase):
    @override_settings(API_KEY_ENCRYPTION_KEY="")
    def test_check_errors_when_key_is_missing(self):
        errors = check_api_key_encryption_key(None)
        self.assertEqual([e.id for e in errors], ["chatbot.E001"])

    @override_settings(API_KEY_ENCRYPTION_KEY="not-a-fernet-key")
    def test_check_errors_when_key_is_invalid(self):
        errors = check_api_key_encryption_key(None)
        self.assertEqual([e.id for e in errors], ["chatbot.E002"])

    @override_settings(API_KEY_ENCRYPTION_KEY=KEY_A)
    def test_check_passes_with_valid_key(self):
        self.assertEqual(check_api_key_encryption_key(None), [])
