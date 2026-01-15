from cryptography.fernet import Fernet
from django.conf import settings

class ASPManager:
    """Advanced Security Protocol Manager for Data Encryption"""
    _cipher = None

    @classmethod
    def get_cipher(cls):
        if cls._cipher is None:
            key = getattr(settings, 'ASP_ENCRYPTION_KEY', None)
            if not key:
                raise ValueError("ASP_ENCRYPTION_KEY not found in settings")
            cls._cipher = Fernet(key.encode())
        return cls._cipher

    @classmethod
    def encrypt(cls, plain_text):
        if not plain_text:
            return None
        cipher = cls.get_cipher()
        return cipher.encrypt(str(plain_text).encode()).decode()

    @classmethod
    def decrypt(cls, cipher_text):
        if not cipher_text:
            return None
        try:
            cipher = cls.get_cipher()
            return cipher.decrypt(cipher_text.encode()).decode()
        except Exception:
            return "[ENCRYPTION_ERROR]"
