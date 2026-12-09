import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import asyncio
from alembic import context
from app.db.base import Base,engine
import app.models.entities

def run(connection):
 context.configure(connection=connection,target_metadata=Base.metadata)
 with context.begin_transaction(): context.run_migrations()
async def main():
 async with engine.connect() as conn: await conn.run_sync(run)
 await engine.dispose()
asyncio.run(main())
