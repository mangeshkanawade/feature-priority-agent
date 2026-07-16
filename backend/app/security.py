"""Encryption helper for third-party API tokens (Jira/Azure DevOps).

Auth (JWT + password hashing) was removed when the app went public - see
the now-deleted routers/auth.py and dependencies.get_current_user. This
Fernet-based encryption is unrelated to that and stays regardless, since
Integration rows (unmounted from the public app, but kept in the codebase
for a future non-public relaunch) still need their stored tokens encrypted
at rest."""

from cryptography.fernet import Fernet

from app.config import get_settings

settings = get_settings()
_fernet = Fernet(settings.credential_encryption_key)


def encrypt_secret(plain: str) -> str:
    """Encrypts a Jira/Azure DevOps API token before storing it, so a database
    dump alone is never enough to recover a user's third-party credentials."""
    return _fernet.encrypt(plain.encode("utf-8")).decode("utf-8")


def decrypt_secret(encrypted: str) -> str:
    """Raises cryptography.fernet.InvalidToken if the ciphertext is corrupt or
    was encrypted with a different key - callers should treat that as a 500,
    since it means the stored credential can no longer be recovered."""
    return _fernet.decrypt(encrypted.encode("utf-8")).decode("utf-8")
