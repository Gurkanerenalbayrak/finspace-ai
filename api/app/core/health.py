import redis.asyncio as redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


async def check_database(database_url: str) -> bool:
    engine = create_async_engine(database_url)
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
    finally:
        await engine.dispose()


async def check_redis(redis_url: str) -> bool:
    client = redis.from_url(redis_url)  # type: ignore[no-untyped-call]
    try:
        await client.ping()
        return True
    except Exception:
        return False
    finally:
        await client.aclose()
