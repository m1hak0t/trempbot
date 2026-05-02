import logging
from supabase import Client

logger = logging.getLogger(__name__)


async def register_user(db: Client, telegram_id: int, first_name: str, campus_id: int) -> dict:
    result = db.table("users").upsert({
        "telegram_id": telegram_id,
        "first_name": first_name,
        "campus_id": campus_id,
    }).execute()
    return result.data[0] if result.data else {}


async def get_user(db: Client, telegram_id: int) -> dict | None:
    result = db.table("users").select("*").eq("telegram_id", telegram_id).execute()
    return result.data[0] if result.data else None


async def set_home_locations(db: Client, telegram_id: int, location_ids: list[int]) -> None:
    db.table("user_locations").delete().eq("user_id", telegram_id).execute()
    rows = [{"user_id": telegram_id, "location_id": lid} for lid in location_ids]
    if rows:
        db.table("user_locations").insert(rows).execute()


async def get_home_locations(db: Client, telegram_id: int) -> list[dict]:
    result = (
        db.table("user_locations")
        .select("location_id, locations(name)")
        .eq("user_id", telegram_id)
        .execute()
    )
    return result.data or []


async def get_users_by_location(db: Client, location_id: int) -> list[dict]:
    result = (
        db.table("user_locations")
        .select("user_id, users(telegram_id, first_name)")
        .eq("location_id", location_id)
        .execute()
    )
    return [row["users"] for row in result.data if row.get("users")] if result.data else []
