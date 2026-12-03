from slowapi import Limiter
from slowapi.util import get_remote_address

# In-memory limiter keyed by client IP. Routes opt in with @limiter.limit(...).
limiter = Limiter(key_func=get_remote_address)
