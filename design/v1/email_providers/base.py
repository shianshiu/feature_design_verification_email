"""
郵件服務提供商基礎類
Author: Shawn
Date: 2025-01-27
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class EmailResult:
    """郵件發送結果"""

    success: bool
    message_id: Optional[str] = None
    error: Optional[str] = None
    provider: Optional[str] = None


class EmailProvider(ABC):
    """郵件服務提供商抽象基類"""

    def __init__(self, config: Dict[str, Any]):
        """初始化郵件服務提供商"""
        self.config = config
        self._validate_config()

    @abstractmethod
    def _validate_config(self) -> None:
        """驗證配置參數"""
        pass

    @abstractmethod
    def send_verification_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
    ) -> EmailResult:
        """發送驗證郵件"""
        pass

    @abstractmethod
    def get_provider_name(self) -> str:
        """獲取提供商名稱"""
        pass

    def test_connection(self) -> bool:
        """測試連接（可選實現）"""
        return True
