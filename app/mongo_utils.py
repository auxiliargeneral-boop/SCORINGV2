from .config import db, logger

async def get_admin_user(username: str):
    """Return admin user document or None."""
    return await db["users"].find_one({"username": username})

async def create_admin_user(username: str, password_hash: str):
    """Insert a new admin user. Returns inserted_id."""
    result = await db["users"].insert_one({"username": username, "password_hash": password_hash})
    return result.inserted_id
