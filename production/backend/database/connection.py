"""
Database connection pool management using asyncpg.
Provides a singleton connection pool for the application.
"""

import asyncpg
import structlog
from typing import Optional
import os
import ssl
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
from pgvector.asyncpg import register_vector

logger = structlog.get_logger(__name__)

_pool: Optional[asyncpg.Pool] = None


def _clean_dsn(dsn: str):
    """
    Strip asyncpg-unsupported query params (channel_binding) from DSN
    and return (cleaned_dsn, ssl_ctx) tuple for Neon / SSL connections.
    """
    parsed = urlparse(dsn)
    params = parse_qs(parsed.query, keep_blank_values=True)

    # Remove unsupported params
    params.pop("channel_binding", None)

    sslmode = params.pop("sslmode", ["disable"])[0]

    # Rebuild clean DSN without ssl params
    clean_query = urlencode({k: v[0] for k, v in params.items()})
    clean = urlunparse(parsed._replace(query=clean_query))

    # Build ssl context when required
    ssl_ctx = None
    if sslmode in ("require", "verify-ca", "verify-full"):
        ssl_ctx = ssl.create_default_context()
        if sslmode == "require":
            # Accept any cert (common for cloud DBs)
            ssl_ctx.check_hostname = False
            ssl_ctx.verify_mode = ssl.CERT_NONE

    return clean, ssl_ctx


async def get_pool() -> asyncpg.Pool:
    """Get the global database connection pool, initializing if needed."""
    global _pool
    if _pool is None:
        await init_pool()
    return _pool


async def init_pool(
    dsn: Optional[str] = None,
    min_size: int = 2,
    max_size: int = 10,
) -> asyncpg.Pool:
    """Initialize the database connection pool."""
    global _pool

    dsn = dsn or os.environ.get(
        "DATABASE_URL",
        "postgresql://app_user:password@localhost:5432/customer_success",
    ).strip()

    min_size = int(os.environ.get("DB_POOL_MIN_SIZE", min_size))
    max_size = int(os.environ.get("DB_POOL_MAX_SIZE", max_size))

    clean_dsn, ssl_ctx = _clean_dsn(dsn)

    logger.info("initializing_db_pool", min_size=min_size, max_size=max_size)

    _pool = await asyncpg.create_pool(
        dsn=clean_dsn,
        ssl=ssl_ctx,
        min_size=min_size,
        max_size=max_size,
        command_timeout=30,
        init=register_vector,
    )

    logger.info("db_pool_ready")
    return _pool


async def close_pool() -> None:
    """Close the database connection pool."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
        logger.info("db_pool_closed")
