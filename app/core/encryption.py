import os
from cryptography.fernet import Fernet
import base64

from app.core.config import settings

# Base secret key for encryption. In production, this should be set via environment variable.
# We generate a static fallback base64 key for development if not present.
# To generate a valid key for production: Fernet.generate_key().decode()
_SECRET_KEY = settings.secret_encryption_key

try:
    _cipher_suite = Fernet(_SECRET_KEY.encode('utf-8'))
except ValueError:
    raise ValueError("SECRET_ENCRYPTION_KEY must be a 32-url-safe-base64-encoded bytes")

def encrypt_string(data: str) -> str:
    if not data:
        return data
    return _cipher_suite.encrypt(data.encode('utf-8')).decode('utf-8')

def decrypt_string(encrypted_data: str) -> str:
    if not encrypted_data:
        return encrypted_data
    try:
        return _cipher_suite.decrypt(encrypted_data.encode('utf-8')).decode('utf-8')
    except Exception as e:
        # Fallback to plain text if decryption fails (e.g. key changed or it wasn't encrypted)
        from app.core.logger import get_logger
        get_logger().warning(f"Decryption failed, returning raw data. Error: {str(e)}")
        return encrypted_data

def encrypt_dict_secrets(data: dict, keys_to_encrypt: list) -> dict:
    """
    Encrypts specific keys within a dictionary.
    Returns a new dictionary.
    """
    if not data:
        return data
    
    result = data.copy()
    for key in keys_to_encrypt:
        if key in result and isinstance(result[key], str):
            # Only encrypt if it's not already starting with "gAAAAA..." which is Fernet's standard prefix
            if not result[key].startswith("gAAAAA"):
                result[key] = encrypt_string(result[key])
    return result

def decrypt_dict_secrets(data: dict, keys_to_encrypt: list) -> dict:
    """
    Decrypts specific keys within a dictionary.
    Returns a new dictionary.
    """
    if not data:
        return data
        
    result = data.copy()
    for key in keys_to_encrypt:
        if key in result and isinstance(result[key], str):
            if result[key].startswith("gAAAAA"):
                result[key] = decrypt_string(result[key])
    return result
