"""Authentication helpers.

    from Services.auth import hash_password, verify_password, create_access_token
    from Services.auth import get_current_user, get_optional_user   # FastAPI dependencies
"""
from Services.auth.dependencies import get_current_user, get_optional_user
from Services.auth.security import create_access_token, decode_access_token, hash_password, verify_password

__all__ = [
    "create_access_token",
    "decode_access_token",
    "get_current_user",
    "get_optional_user",
    "hash_password",
    "verify_password",
]
