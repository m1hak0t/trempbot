import json
import logging

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from db.client import get_client
from db import lifts as lifts_db
from db import bookings as bookings_db
from db import users as users_db

logger = logging.getLogger(__name__)


def _lift_keyboard(lift_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Book", callback_data=json.dumps({"a": "book", "id": lift_id}))]
    ])


def _format_lift(lift: dict) -> str:
    driver = lift.get("users", {}).get("first_name", "?")
    time = lift["departure_time"][:16].replace("T", " ")
    price = lift["price"]
    seats = lift["available_seats"]
    return f"Driver: <b>{driver}</b>\nDeparts: {time}\n₪{price:.0f} · {seats} seat(s) left"


async def rides(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db = get_client()
    home_locations = await users_db.get_home_locations(db, update.effective_user.id)
    if not home_locations:
        await update.message.reply_text(
            "You haven't set any home destinations yet. Use /sethome first."
        )
        return

    found_any = False
    for loc in home_locations:
        loc_id = loc["location_id"]
        loc_name = loc.get("locations", {}).get("name", str(loc_id))
        available = await lifts_db.get_active_lifts_by_destination(db, loc_id)
        if not available:
            continue
        found_any = True
        await update.message.reply_html(f"<b>Lifts to {loc_name}:</b>")
        for lift in available:
            await update.message.reply_html(
                _format_lift(lift),
                reply_markup=_lift_keyboard(lift["id"]),
            )

    if not found_any:
        await update.message.reply_text("No lifts available to your destinations right now.")


async def my_rides(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db = get_client()
    passenger_bookings = await bookings_db.get_passenger_bookings(db, update.effective_user.id)
    if not passenger_bookings:
        await update.message.reply_text("You have no active bookings.")
        return

    for booking in passenger_bookings:
        lift = booking.get("lifts", {})
        dest = lift.get("locations", {}).get("name", "?")
        driver = lift.get("users", {}).get("first_name", "?")
        time = lift.get("departure_time", "")[:16].replace("T", " ")
        price = lift.get("price", 0)
        text = f"<b>{dest}</b> — {time}\nDriver: {driver} · ₪{price:.0f}"
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton(
                "Cancel booking",
                callback_data=json.dumps({"a": "cbooking", "id": booking["id"]}),
            )]
        ])
        await update.message.reply_html(text, reply_markup=keyboard)


async def book_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    data = json.loads(query.data)
    lift_id = data["id"]
    db = get_client()

    booking = await bookings_db.create_booking(db, lift_id, query.from_user.id)
    if not booking:
        await query.edit_message_text("Sorry, no seats left — someone just booked the last one.")
        return

    lift = await lifts_db.get_lift(db, lift_id)
    dest = lift.get("locations", {}).get("name", "?") if lift else "?"
    time = (lift["departure_time"][:16].replace("T", " ")) if lift else "?"
    price = lift.get("price", 0) if lift else 0

    await query.edit_message_text(
        f"Booked! Lift to <b>{dest}</b> at {time}.\nPay <b>₪{price:.0f}</b> cash to the driver.",
        parse_mode="HTML",
    )

    if lift:
        try:
            await context.bot.send_message(
                lift["driver_id"],
                f"<b>{query.from_user.first_name}</b> booked your lift to {dest} at {time}.",
                parse_mode="HTML",
            )
        except Exception:
            logger.warning("Could not notify driver %s", lift["driver_id"])


async def cancel_booking_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    data = json.loads(query.data)
    booking_id = data["id"]
    db = get_client()

    ok = await bookings_db.cancel_booking(db, booking_id, query.from_user.id)
    if ok:
        await query.edit_message_text("Booking cancelled.")
    else:
        await query.edit_message_text("Could not cancel — booking may already be cancelled.")
