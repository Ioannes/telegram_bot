import asyncio

from models import Base, engine


async def create():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


asyncio.run(create())
