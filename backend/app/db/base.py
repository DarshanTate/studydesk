import os, ssl
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
class Base(DeclarativeBase): pass
url = make_url(os.environ.get('DATABASE_URL', 'postgresql+asyncpg://course:course@localhost/course')).set(drivername='postgresql+asyncpg')
cloud = os.getenv('DB_SSL','false').lower() == 'true' or url.query.get('sslmode') in ('require','verify-ca','verify-full')
url = url.difference_update_query(['sslmode','channel_binding'])
engine = create_async_engine(url, pool_pre_ping=True, pool_size=int(os.getenv('DB_POOL_SIZE','3')), max_overflow=int(os.getenv('DB_MAX_OVERFLOW','2')), connect_args={'ssl':ssl.create_default_context()} if cloud else {})
Session = async_sessionmaker(engine, expire_on_commit=False)
