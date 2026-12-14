import hashlib
import hmac
import secrets


class PasswordHasher:
    """Hashes passwords with scrypt (stdlib) and a random per-user salt."""

    SALT_BYTES = 16
    KEY_BYTES = 64

    def __init__(self, n: int = 2**14, r: int = 8, p: int = 1) -> None:
        self._n, self._r, self._p = n, r, p

    def hash(self, password: str) -> tuple[bytes, bytes]:
        salt = secrets.token_bytes(self.SALT_BYTES)
        return self._derive(password, salt), salt

    def verify(self, password: str, password_hash: bytes, salt: bytes) -> bool:
        return hmac.compare_digest(self._derive(password, salt), password_hash)

    def _derive(self, password: str, salt: bytes) -> bytes:
        return hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=self._n,
            r=self._r,
            p=self._p,
            dklen=self.KEY_BYTES,
        )
