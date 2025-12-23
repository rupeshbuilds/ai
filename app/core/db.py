from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool
from app.core.config import settings
import os

import socket

engine = create_async_engine(
    "postgresql+asyncpg://user:app@0.0.0.0:5432/db",
    # Disable features that cause "invisible" hangs during handshake
    connect_args={
        "ssl": False, # Explicitly disable if not using SSL
        "server_settings": {
            "jit": "off", # Avoid JIT compilation overhead on startup
            "application_name": "app"
        },
        "timeout": 60, # asyncpg specific timeout
    },
    # Prevent the pool from trying to open too many connections at once
    pool_size=5,
    max_overflow=0,
    # This ensures we don't pick up a "dead" connection from the pool
    pool_pre_ping=True 
)

async_session_maker = async_sessionmaker(
    bind=engine, 
    autocommit=False,
    autoflush=False,
    class_=AsyncSession, 
    expire_on_commit=False
)

Base = declarative_base()

async def get_db() -> AsyncSession:
    if async_session_maker  is None:
        raise RuntimeError("DB not initialized. Did lifespan startup run?")
    async with async_session_maker () as session:
        yield session

