from typing import Dict, Any
from .brevo_provider import BrevoProvider
from .smtp_provider import SMTPProvider


class EmailProviderFactory:
    """郵件服務提供商工廠"""

    PROVIDERS = {
        "brevo": BrevoProvider,
        "smtp": SMTPProvider,
    }

    @classmethod
    def create_provider(cls, provider_name: str, config: Dict[str, Any]):
        """創建郵件服務提供商實例"""
        if provider_name not in cls.PROVIDERS:
            raise ValueError(f"Unsupported email provider: {provider_name}")

        provider_class = cls.PROVIDERS[provider_name]
        return provider_class(config)

    @classmethod
    def get_available_providers(cls):
        """獲取可用的郵件服務提供商列表"""
        return list(cls.PROVIDERS.keys())
