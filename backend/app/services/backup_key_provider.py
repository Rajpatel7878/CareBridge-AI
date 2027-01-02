"""Backup encryption key provider boundary.

The default provider reads a base64-encoded 32-byte key from the backend
environment variable ``BACKUP_ENCRYPTION_KEY``.  External secret-manager
adapters are defined as an integration boundary only: they never invent
credentials and fail closed until a real implementation is configured.
"""

from __future__ import annotations

import base64
import os
from abc import ABC, abstractmethod

KEY_SIZE = 32
ENV_KEY_NAME = "BACKUP_ENCRYPTION_KEY"


class KeyProviderError(RuntimeError):
    """Base error for backup key provider failures."""


class KeyProviderNotConfigured(KeyProviderError):
    """The selected provider is missing required configuration."""


class KeyProviderUnavailable(KeyProviderError):
    """The selected provider integration is not implemented/enabled."""


class BackupKeyProvider(ABC):
    """Interface for resolving the active AES-256-GCM backup key."""

    name: str

    @abstractmethod
    def get_key(self) -> bytes:
        """Return a 32-byte key. Never log or persist the returned value."""


class EnvKeyProvider(BackupKeyProvider):
    name = "env"

    def __init__(self, env_var: str = ENV_KEY_NAME):
        self._env_var = env_var

    def get_key(self) -> bytes:
        raw = os.getenv(self._env_var)
        if not raw:
            raise KeyProviderNotConfigured(f"{self._env_var} is required")
        try:
            key = base64.b64decode(raw, validate=True)
        except Exception as exc:
            raise KeyProviderNotConfigured(
                f"{self._env_var} must be valid base64"
            ) from exc
        if len(key) != KEY_SIZE:
            raise KeyProviderNotConfigured(
                f"{self._env_var} must decode to exactly {KEY_SIZE} bytes"
            )
        return key


class _ExternalKeyProvider(BackupKeyProvider):
    """Base for future external key managers (Vault, AWS KMS, Azure Key Vault).

    No network calls are made until an adapter is implemented and verified.
    """

    required_env: tuple[str, ...] = ()

    def _require(self) -> None:
        missing = [name for name in self.required_env if not os.getenv(name)]
        if missing:
            raise KeyProviderNotConfigured(
                f"{self.name} provider requires: {', '.join(missing)}"
            )
        raise KeyProviderUnavailable(
            f"{self.name} provider adapter is not implemented in this build"
        )

    def get_key(self) -> bytes:  # pragma: no cover - boundary only
        self._require()
        raise KeyProviderUnavailable(
            f"{self.name} provider adapter is not implemented in this build"
        )


class VaultKeyProvider(_ExternalKeyProvider):
    name = "vault"
    required_env = ("VAULT_ADDR", "VAULT_TOKEN", "VAULT_BACKUP_KEY_PATH")


class AWSKMSKeyProvider(_ExternalKeyProvider):
    name = "aws_kms"
    required_env = ("AWS_REGION", "AWS_KMS_KEY_ID")


class AzureKeyVaultKeyProvider(_ExternalKeyProvider):
    name = "azure_key_vault"
    required_env = ("AZURE_KEY_VAULT_URL", "AZURE_KEY_NAME")


_PROVIDERS: dict[str, type[BackupKeyProvider]] = {
    "env": EnvKeyProvider,
    "vault": VaultKeyProvider,
    "aws_kms": AWSKMSKeyProvider,
    "azure_key_vault": AzureKeyVaultKeyProvider,
}


def get_key_provider(name: str | None = None) -> BackupKeyProvider:
    """Return the configured provider. Defaults to the environment provider."""
    selected = (name or os.getenv("BACKUP_KEY_PROVIDER") or "env").strip().lower()
    provider_cls = _PROVIDERS.get(selected)
    if provider_cls is None:
        raise KeyProviderNotConfigured(f"Unknown BACKUP_KEY_PROVIDER: {selected}")
    return provider_cls()


def load_backup_key(name: str | None = None) -> bytes:
    return get_key_provider(name).get_key()
