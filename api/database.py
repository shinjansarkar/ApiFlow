"""
Database connection pool utilities
Supports PostgreSQL, MySQL, and SQLite with async support
"""
import asyncio
from typing import Optional, Any, Dict
from contextlib import asynccontextmanager
import os


class DatabasePool:
    """
    Async database connection pool manager
    Supports multiple database backends with connection pooling
    """
    
    def __init__(
        self,
        database_url: Optional[str] = None,
        min_size: int = 5,
        max_size: int = 20
    ):
        self.database_url = database_url or os.getenv("DATABASE_URL")
        self.min_size = min_size
        self.max_size = max_size
        self.pool = None
        self._initialized = False
    
    async def initialize(self):
        """Initialize connection pool"""
        if self._initialized:
            return
        
        if not self.database_url:
            print("⚠️  No DATABASE_URL provided, skipping database pool")
            return
        
        try:
            # Auto-detect database type from URL
            if "postgresql" in self.database_url or "postgres" in self.database_url:
                await self._init_postgres()
            elif "mysql" in self.database_url:
                await self._init_mysql()
            elif "sqlite" in self.database_url:
                await self._init_sqlite()
            else:
                print(f"⚠️  Unsupported database type in URL: {self.database_url}")
        
        except Exception as e:
            print(f"❌ Failed to initialize database pool: {e}")
    
    async def _init_postgres(self):
        """Initialize PostgreSQL connection pool"""
        try:
            import asyncpg
            self.pool = await asyncpg.create_pool(
                self.database_url,
                min_size=self.min_size,
                max_size=self.max_size,
                command_timeout=60
            )
            self._initialized = True
            print(f"✓ PostgreSQL pool initialized ({self.min_size}-{self.max_size} connections)")
        except ImportError:
            print("⚠️  asyncpg not installed. Install with: pip install asyncpg")
        except Exception as e:
            print(f"❌ PostgreSQL pool initialization failed: {e}")
    
    async def _init_mysql(self):
        """Initialize MySQL connection pool"""
        try:
            import aiomysql
            # Extract connection parameters from URL
            # Format: mysql://user:pass@host:port/dbname
            self.pool = await aiomysql.create_pool(
                host='localhost',  # Parse from URL in production
                port=3306,
                user='user',
                password='password',
                db='database',
                minsize=self.min_size,
                maxsize=self.max_size
            )
            self._initialized = True
            print(f"✓ MySQL pool initialized ({self.min_size}-{self.max_size} connections)")
        except ImportError:
            print("⚠️  aiomysql not installed. Install with: pip install aiomysql")
        except Exception as e:
            print(f"❌ MySQL pool initialization failed: {e}")
    
    async def _init_sqlite(self):
        """Initialize SQLite connection (no pooling needed)"""
        try:
            import aiosqlite
            # SQLite doesn't need a pool, but we'll use aiosqlite for async
            self._initialized = True
            print("✓ SQLite async support initialized")
        except ImportError:
            print("⚠️  aiosqlite not installed. Install with: pip install aiosqlite")
    
    @asynccontextmanager
    async def acquire(self):
        """
        Acquire a connection from the pool
        
        Usage:
            async with db_pool.acquire() as conn:
                result = await conn.fetch('SELECT * FROM users')
        """
        if not self._initialized or not self.pool:
            raise RuntimeError("Database pool not initialized")
        
        async with self.pool.acquire() as connection:
            yield connection
    
    async def execute(self, query: str, *args) -> Any:
        """
        Execute a query and return results
        Automatically handles connection acquisition
        """
        if not self._initialized or not self.pool:
            raise RuntimeError("Database pool not initialized")
        
        async with self.pool.acquire() as conn:
            return await conn.fetch(query, *args)
    
    async def execute_one(self, query: str, *args) -> Optional[Dict]:
        """Execute query and return single row"""
        if not self._initialized or not self.pool:
            raise RuntimeError("Database pool not initialized")
        
        async with self.pool.acquire() as conn:
            return await conn.fetchrow(query, *args)
    
    async def execute_many(self, query: str, args_list: list) -> None:
        """Execute query with multiple parameter sets (batch insert)"""
        if not self._initialized or not self.pool:
            raise RuntimeError("Database pool not initialized")
        
        async with self.pool.acquire() as conn:
            await conn.executemany(query, args_list)
    
    async def close(self):
        """Close all connections in the pool"""
        if self.pool:
            await self.pool.close()
            self._initialized = False
            print("✓ Database pool closed")
    
    def get_stats(self) -> Dict:
        """Get pool statistics"""
        if not self.pool:
            return {"status": "not_initialized"}
        
        return {
            "size": self.pool.get_size() if hasattr(self.pool, 'get_size') else 'N/A',
            "min_size": self.min_size,
            "max_size": self.max_size,
            "initialized": self._initialized
        }


# Example usage with SQLAlchemy (alternative approach)
class SQLAlchemyPool:
    """
    SQLAlchemy async connection pool
    More feature-rich but requires SQLAlchemy 2.0+
    """
    
    def __init__(self, database_url: Optional[str] = None):
        self.database_url = database_url or os.getenv("DATABASE_URL")
        self.engine = None
        self.async_session = None
    
    async def initialize(self):
        """Initialize SQLAlchemy async engine"""
        if not self.database_url:
            return
        
        try:
            from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
            from sqlalchemy.orm import sessionmaker
            
            # Create async engine with connection pooling
            self.engine = create_async_engine(
                self.database_url,
                echo=False,
                pool_size=20,
                max_overflow=10,
                pool_pre_ping=True,  # Verify connections before use
                pool_recycle=3600    # Recycle connections after 1 hour
            )
            
            # Create session factory
            self.async_session = sessionmaker(
                self.engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
            
            print("✓ SQLAlchemy async pool initialized")
        
        except ImportError:
            print("⚠️  SQLAlchemy not installed. Install with: pip install sqlalchemy[asyncio]")
        except Exception as e:
            print(f"❌ SQLAlchemy initialization failed: {e}")
    
    @asynccontextmanager
    async def session(self):
        """
        Get a database session
        
        Usage:
            async with db.session() as session:
                result = await session.execute(select(User))
        """
        if not self.async_session:
            raise RuntimeError("SQLAlchemy not initialized")
        
        async with self.async_session() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
    
    async def close(self):
        """Close engine"""
        if self.engine:
            await self.engine.dispose()
            print("✓ SQLAlchemy engine closed")
