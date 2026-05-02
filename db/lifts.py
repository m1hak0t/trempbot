import logging
from datetime import datetime
from supabase import Client

logger = logging.getLogger(__name__)


async def create_lift(db: Client, driver_id: int, destination_id: int, price: float,
                      total_seats: int, departure_time: datetime) -> dict:
    result = db.table("lifts").insert({
        "driver_id": driver_id,
        "destination_id": destination_id,
        "price": price,
        "total_seats": total_seats,
        "available_seats": total_seats,
        "departure_time": departure_time.isoformat(),
        "status": "active",
    }).execute()
    return result.data[0] if result.data else {}


async def get_lift(db: Client, lift_id: int) -> dict | None:
    result = (
        db.table("lifts")
        .select("*, locations(name), users(first_name)")
        .eq("id", lift_id)
        .execute()
    )
    return result.data[0] if result.data else None


async def get_active_lifts_by_destination(db: Client, destination_id: int) -> list[dict]:
    result = (
        db.table("lifts")
        .select("*, users(first_name)")
        .eq("destination_id", destination_id)
        .eq("status", "active")
        .gt("available_seats", 0)
        .order("departure_time")
        .execute()
    )
    return result.data or []


async def get_driver_active_lifts(db: Client, driver_id: int) -> list[dict]:
    result = (
        db.table("lifts")
        .select("*, locations(name)")
        .eq("driver_id", driver_id)
        .eq("status", "active")
        .order("departure_time")
        .execute()
    )
    return result.data or []


async def cancel_lift(db: Client, lift_id: int) -> None:
    db.table("lifts").update({"status": "cancelled"}).eq("id", lift_id).execute()


async def expire_old_lifts(db: Client) -> int:
    now = datetime.utcnow().isoformat()
    result = (
        db.table("lifts")
        .update({"status": "expired"})
        .eq("status", "active")
        .lt("departure_time", now)
        .execute()
    )
    count = len(result.data) if result.data else 0
    if count:
        logger.info("Expired %d lifts", count)
    return count


async def get_driver_earnings(db: Client, driver_id: int) -> float:
    result = (
        db.table("lifts")
        .select("price, bookings(id)")
        .eq("driver_id", driver_id)
        .execute()
    )
    total = 0.0
    for lift in (result.data or []):
        if lift.get("bookings"):
            total += lift["price"] * len(lift["bookings"])
    return total
