import os
from motor.motor_asyncio import AsyncIOMotorClient
from loguru import logger

# MongoDB connection string from .env (already defined in .env)
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/antigravity")

# Create async Motor client
client = AsyncIOMotorClient(MONGO_URI)

# Determine default database name (if URI contains a db name)
# Motor's get_default_database uses the path component of the URI or falls back to "test"
# We'll fallback to "antigravity" if not provided
if client.get_default_database() is None:
    db = client["antigravity"]
else:
    db = client.get_default_database()

# Application port (can be overridden by .env)
PORT = int(os.getenv("PORT", "8000"))

# Simple logger configuration using loguru
logger.remove()  # Remove default handler
logger.add(sys.stderr, level="INFO")
