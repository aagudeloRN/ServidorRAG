from slowapi import Limiter
from slowapi.util import get_remote_address

# Inicializar limiter global
# key_func=get_remote_address usa la IP del cliente para trackear límites
limiter = Limiter(key_func=get_remote_address, default_limits=["100/minute"])
