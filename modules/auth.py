"""Administrator authentication using salted PBKDF2-HMAC-SHA256 password hashing."""

import hashlib
import json
import os
import secrets

from modules.exceptions import AuthenticationError, DataIntegrityError, StorageError
from modules.storage import atomic_write_json
from modules.validators import is_strict_int

PBKDF2_ITERATIONS = 200_000
HASH_ALGORITHM = "pbkdf2_hmac_sha256"
MAX_LOGIN_ATTEMPTS = 3


class AuthManager:
    """Manages first-launch administrator setup and credential verification."""

    def __init__(self, admin_file_path: str):
        self.admin_file_path = os.path.abspath(admin_file_path)

    def exists(self) -> bool:
        """Return True if the admin credentials file exists."""
        return os.path.exists(self.admin_file_path)

    @staticmethod
    def _derive_hash(password: str, salt_hex: str, iterations: int) -> str:
        salt_bytes = bytes.fromhex(salt_hex)
        derived = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt_bytes,
            iterations,
        )
        return derived.hex()

    def create_admin(self, username: str, password: str, confirm_password: str) -> dict:
        """Validate and persist initial administrator credentials (never plaintext)."""
        if self.exists():
            raise AuthenticationError(
                "Administrator credentials already exist and cannot be overwritten."
            )

        if not isinstance(username, str) or not username.strip():
            raise AuthenticationError("Username cannot be blank.")
        cleaned_username = username.strip()

        # Do not trim or alter password content; only reject empty or whitespace-only input.
        if not isinstance(password, str) or not password or not password.strip():
            raise AuthenticationError("Password cannot be blank.")
        if not isinstance(confirm_password, str) or password != confirm_password:
            raise AuthenticationError("Passwords do not match.")

        salt_hex = secrets.token_bytes(16).hex()
        password_hash = self._derive_hash(password, salt_hex, PBKDF2_ITERATIONS)

        record = {
            "username": cleaned_username,
            "salt": salt_hex,
            "password_hash": password_hash,
            "iterations": PBKDF2_ITERATIONS,
            "algorithm": HASH_ALGORITHM,
        }
        atomic_write_json(self.admin_file_path, record)
        return record

    def load_admin(self) -> dict:
        """Load and validate the stored administrator credentials file."""
        if not self.exists():
            raise DataIntegrityError(
                f"Administrator credentials file not found at '{self.admin_file_path}'. "
                "Restore a known-good credentials file or start in a separate clean directory."
            )

        try:
            with open(self.admin_file_path, "r", encoding="utf-8") as f:
                record = json.load(f)
        except json.JSONDecodeError as exc:
            raise DataIntegrityError(
                f"Credentials file '{self.admin_file_path}' contains malformed JSON: {exc}. "
                "Restore a valid backup; existing file was not modified."
            ) from exc
        except OSError as exc:
            raise StorageError(
                f"Unable to read credentials file '{self.admin_file_path}': {exc}"
            ) from exc

        required_keys = {"username", "salt", "password_hash", "iterations", "algorithm"}
        if not isinstance(record, dict) or set(record.keys()) != required_keys:
            raise DataIntegrityError(
                "Administrator credentials file has an invalid structure."
            )

        if not isinstance(record["username"], str) or not record["username"].strip():
            raise DataIntegrityError("Stored administrator username is invalid.")
        if record["algorithm"] != HASH_ALGORITHM:
            raise DataIntegrityError("Unsupported password hashing algorithm in credentials file.")
        if not is_strict_int(record["iterations"]) or record["iterations"] <= 0:
            raise DataIntegrityError("Invalid PBKDF2 iteration count in credentials file.")

        try:
            bytes.fromhex(record["salt"])
            bytes.fromhex(record["password_hash"])
        except (TypeError, ValueError) as exc:
            raise DataIntegrityError("Corrupted salt or password hash format.") from exc

        if not record["salt"] or not record["password_hash"]:
            raise DataIntegrityError("Stored salt or password hash cannot be empty.")

        return record

    def verify_login(self, username: str, password: str) -> bool:
        """Verify username and password against the stored salted PBKDF2 hash."""
        admin = self.load_admin()
        if not isinstance(username, str) or not isinstance(password, str):
            return False

        cleaned_username = username.strip()
        candidate_hash = self._derive_hash(
            password, admin["salt"], admin["iterations"]
        )
        username_match = secrets.compare_digest(cleaned_username, admin["username"])
        password_match = secrets.compare_digest(candidate_hash, admin["password_hash"])
        return username_match and password_match
