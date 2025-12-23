from contextlib import asynccontextmanager
from fastapi import FastAPI
import asyncio
import asyncpg
import time
from sqlalchemy import text
import app.core.db as db
from app.core.db import engine
from app.core.config import settings
from app.api.routes.documents import router as documents_router
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup with timeout protection
    try:
        async with asyncio.timeout(60):
            # Test connection
            async with engine.begin() as conn:
                from sqlalchemy import text
                result = await conn.execute(text("SELECT 1"))
                print(f"✅ Database connected: {result.scalar()}")
    except asyncio.TimeoutError:
        print("❌ Database connection timeout - check network/firewall")
        raise
    except Exception as e:
        print(f"❌ Database connection failed: {type(e).__name__}: {e}")
        raise
    
    yield
    
    # Shutdown
    await engine.dispose()
    print("Database connection closed")


##@asynccontextmanager
##async def lifespan(app: FastAPI):
##    start = time.perf_counter()
##    print("🚀 Starting database connection check...")
##    try:
##        # Use a shorter timeout here than the server timeout
##        async with asyncio.timeout(60):
##            async with engine.connect() as conn:
##                await conn.execute(text("SELECT 1"))
##        print(f"✅ DB Connected in {time.perf_counter() - start:.2f}s")
##    except asyncio.TimeoutError:
##        print(f"❌ SQLAlchemy timed out after {time.perf_counter() - start:.2f}s")
##    except asyncio.CancelledError:
##        print(f"💀 Server KILLED the lifespan task after {time.perf_counter() - start:.2f}s")
##        raise
##    yield
##    await engine.dispose()

app = FastAPI(lifespan=lifespan)

app.include_router(documents_router)

@app.get("/health")
async def health():
    return {"status": "ok"}


# Serve the UI at /ui
app.mount("/ui", StaticFiles(directory="web", html=True), name="ui")

# Optional: redirect / to the UI
@app.get("/")
async def root():
    return FileResponse("web/index.html")

