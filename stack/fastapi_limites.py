"""
Límite de peticiones para la capa FastAPI (BP-04). Se copia como `backend/config/fastapi_limites.py`.

Django limita con DRF; FastAPI no tiene nada por defecto, y una capa sin límite permite descargar
listados completos con un token robado. Este módulo usa el mismo Redis (REDIS_URL) con una ventana
fija por minuto, hora o día, y responde 429 con Retry-After.

Uso:
  - `limitar_por_ip`: dependencia global de la app (`FastAPI(dependencies=[Depends(limitar_por_ip)])`).
    Frena el abuso anónimo. Límite generoso por defecto (THROTTLE_FAST_IP), porque varias personas
    pueden salir por la misma IP (red de la oficina).
  - `limitar_por_usuario(usuario_id)`: se llama dentro de la dependencia de autenticación del
    proyecto, después de validar el token. Aplica THROTTLE_USER, el mismo valor que DRF.

IP real: `request.client.host` es la IP del cliente solo si Uvicorn corre con `--proxy-headers` y
FORWARDED_ALLOW_IPS apunta al proxy de confianza (Dockerfile y docker-compose.prod.yml).

Si Redis no responde, la petición pasa y se registra un aviso: se prefiere no tumbar la lectura por
una caída del contador. El login y la recuperación, que viven en Django, no dependen de esto.
"""
import logging
import os
import time

from fastapi import HTTPException, Request, status
from redis.asyncio import from_url
from redis.exceptions import RedisError

logger = logging.getLogger("fastapi.limites")

TASA_IP = os.getenv("THROTTLE_FAST_IP", "600/minute")
TASA_USUARIO = os.getenv("THROTTLE_USER", "120/minute")
RUTAS_LIBRES = ("/health",)  # sondas de Docker y del balanceador

_SEGUNDOS = {"s": 1, "m": 60, "h": 3600, "d": 86400}
_redis = from_url(os.getenv("REDIS_URL", "redis://redis:6379/1"), socket_timeout=2, socket_connect_timeout=2)


def parsear_tasa(tasa: str) -> tuple[int, int]:
    """'120/minute' -> (120, 60). Mismo formato que DEFAULT_THROTTLE_RATES de DRF."""
    cantidad, periodo = tasa.split("/")
    return int(cantidad), _SEGUNDOS[periodo.strip()[0].lower()]


async def _consumir(sujeto: str, tasa: str) -> None:
    limite, ventana = parsear_tasa(tasa)
    ahora = time.time()
    clave = f"fast:limite:{sujeto}:{int(ahora // ventana)}"
    try:
        async with _redis.pipeline(transaction=True) as pipe:
            total, _ = await pipe.incr(clave).expire(clave, ventana).execute()
    except RedisError:
        logger.warning("Límite de tasa sin Redis; la petición pasa sin contar (%s).", sujeto.split(":")[0])
        return
    if int(total) > limite:
        espera = max(1, int(ventana - (ahora % ventana)))
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demasiadas solicitudes. Intente de nuevo en unos segundos.",
            headers={"Retry-After": str(espera)},
        )


async def limitar_por_ip(request: Request) -> None:
    """Dependencia global: cuenta por IP del cliente, salvo las sondas de salud."""
    if request.url.path.startswith(RUTAS_LIBRES):
        return
    ip = request.client.host if request.client else "desconocida"
    await _consumir(f"ip:{ip}", TASA_IP)


async def limitar_por_usuario(usuario_id: int | str) -> None:
    """Llamar desde la dependencia de autenticación, con el id del usuario ya validado."""
    await _consumir(f"usuario:{usuario_id}", TASA_USUARIO)
