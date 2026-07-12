"""Password hashing and JWT helpers. Raw `bcrypt` rather than `passlib` (passlib
is unmaintained and breaks against modern bcrypt releases); `PyJWT` rather than
`python-jose` (narrower, more actively maintained, and all we need is plain
HS256 encode/decode - no JWK sets or asymmetric key rotation)."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from cryptography.fernet import Fernet

from app.config import get_settings

settings = get_settings()
_fernet = Fernet(settings.credential_encryption_key)


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def create_access_token(subject: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_access_token_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """Raises jwt.PyJWTError (or a subclass) on any invalid/expired token -
    callers are expected to catch this and translate it into a 401."""
    return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])


def encrypt_secret(plain: str) -> str:
    """Encrypts a Jira/Azure DevOps API token before storing it, so a database
    dump alone is never enough to recover a user's third-party credentials."""
    return _fernet.encrypt(plain.encode("utf-8")).decode("utf-8")


def decrypt_secret(encrypted: str) -> str:
    """Raises cryptography.fernet.InvalidToken if the ciphertext is corrupt or
    was encrypted with a different key - callers should treat that as a 500,
    since it means the stored credential can no longer be recovered."""
    return _fernet.decrypt(encrypted.encode("utf-8")).decode("utf-8")
