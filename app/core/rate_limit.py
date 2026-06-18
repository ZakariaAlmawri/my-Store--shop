from slowapi import Limiter
from slowapi.util import get_remote_address

# Global rate limiter initialized with client IP parsing
limiter = Limiter(key_func=get_remote_address)
