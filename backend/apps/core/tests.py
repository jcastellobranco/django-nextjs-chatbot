"""Regression tests for insecure defaults in settings and container startup."""

import os
import subprocess
import sys
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

BACKEND_DIR = Path(settings.BASE_DIR)
PROBE = "import config.settings.development as s; print(s.SECRET_KEY)"


def import_dev_settings(**env: str) -> subprocess.CompletedProcess[str]:
    clean_env = {
        key: value
        for key, value in os.environ.items()
        if key not in {"SECRET_KEY", "DJANGO_SECRET_KEY"}
    }
    clean_env.update(env)
    return subprocess.run(
        [sys.executable, "-c", PROBE],
        cwd=BACKEND_DIR,
        env=clean_env,
        capture_output=True,
        check=False,
        text=True,
        timeout=120,
    )


class SecretKeySettingsTests(SimpleTestCase):
    def test_missing_secret_key_fails_instead_of_using_a_default(self):
        result = import_dev_settings()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SECRET_KEY", result.stderr)

    def test_secret_key_env_var_is_used(self):
        result = import_dev_settings(SECRET_KEY="from-secret-key-var")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.strip().endswith("from-secret-key-var"))

    def test_legacy_django_secret_key_env_var_still_works(self):
        result = import_dev_settings(DJANGO_SECRET_KEY="from-legacy-var")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.strip().endswith("from-legacy-var"))

    def test_unused_hardcoded_master_encryption_key_is_gone(self):
        self.assertFalse(hasattr(settings, "MASTER_ENCRYPTION_KEY"))


class EntrypointTests(SimpleTestCase):
    def setUp(self):
        self.script = (BACKEND_DIR / "entrypoint.sh").read_text()

    def test_no_hardcoded_superuser_credentials(self):
        self.assertNotIn("admin123", self.script)
        self.assertNotIn("create_superuser(", self.script)

    def test_does_not_generate_migrations_at_startup(self):
        self.assertNotIn("makemigrations", self.script)
