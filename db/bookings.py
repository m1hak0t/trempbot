import logging
from supabase import Client

logger = logging.getLogger(__name__)


async def create_booking(db: Client, lift_id: int, passenger_id: int) -> dict | None:
    """Book a seat via atomic RPC. Returns booking or None if no seats available."""
    result = db.rpc("book_seat", {"p_lift_id": lift_id, "p_passenger_id": passenger_id}).execute()
    return result.data if result.data else None


async def cancel_booking(db: Client, booking_id: int, passenger_id: int) -> bool:
    result = (
        db.table("bookings")
        .update({"status": "cancelled"})
        .eq("id", booking_id)
        .eq("passenger_id", passenger_id)
        .eq("status", "confirmed")
        .execute()
    )
    if not result.data:
        return False
    lift_id = result.data[0]["lift_id"]
    db.rpc("release_seat", {"p_lift_id": lift_id}).execute()
    return True


async def get_passenger_bookings(db: Client, passenger_id: int) -> list[dict]:
    result = (
        db.table("bookings")
        .select("*, lifts(departure_time, price, locations(name), users(first_name))")
        .eq("passenger_id", passenger_id)
        .eq("status", "confirmed")
        .order("created_at", desc=True)
        .execute()
    )
    return result.data or []


async def get_booking(db: Client, booking_id: int) -> dict | None:
    result = db.table("bookings").select("*").eq("id", booking_id).execute()
    return result.data[0] if result.data else None


async def get_lift_bookings(db: Client, lift_id: int) -> list[dict]:
    result = (
        db.table("bookings")
        .select("*, users(telegram_id, first_name)")
        .eq("lift_id", lift_id)
        .eq("status", "confirmed")
        .execute()
    )
    return result.data or []
