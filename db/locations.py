import logging
from supabase import Client

logger = logging.getLogger(__name__)


async def get_locations_by_campus(db: Client, campus_id: int) -> list[dict]:
    result = (
        db.table("locations")
        .select("id, name")
        .eq("campus_id", campus_id)
        .order("name")
        .execute()
    )
    return result.data or []


async def get_location(db: Client, location_id: int) -> dict | None:
    result = db.table("locations").select("id, name").eq("id", location_id).execute()
    return result.data[0] if result.data else None
