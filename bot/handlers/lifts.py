from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from db.client import get_client
from db import lifts as lifts_db
from db import bookings as bookings_db


def _format_lift(lift: dict) -> str:
    dest = lift.get("locations", {}).get("name", "?")
    time = lift["departure_time"][:16].replace("T", " ")
    price = lift["price"]
    seats = lift["available_seats"]
    return f"<b>{dest}</b> — {time}\n₪{price:.0f} · {seats} seat(s) left"


async def my_lifts(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db = get_client()
    lifts = await lifts_db.get_driver_active_lifts(db, update.effective_user.id)
    if not lifts:
        await update.message.reply_text("You have no active lifts.")
        return

    for lift in lifts:
        bookings = await bookings_db.get_lift_bookings(db, lift["id"])
        passenger_list = ", ".join(b["users"]["first_name"] for b in bookings) or "none"
        text = _format_lift(lift) + f"\nPassengers: {passenger_list}"
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("Cancel lift", callback_data=f'{{"a":"clift","id":{lift["id"]}}}')]
        ])
        await update.message.reply_html(text, reply_markup=keyboard)

    earnings = await lifts_db.get_driver_earnings(db, update.effective_user.id)
    await update.message.reply_html(f"Total earnings (cash): <b>₪{earnings:.0f}</b>")


async def cancel_lift_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    import json
    data = json.loads(query.data)
    lift_id = data["id"]
    db = get_client()

    lift = await lifts_db.get_lift(db, lift_id)
    if not lift or lift["driver_id"] != query.from_user.id:
        await query.edit_message_text("Lift not found or not yours.")
        return

    bookings = await bookings_db.get_lift_bookings(db, lift_id)
    await lifts_db.cancel_lift(db, lift_id)

    for booking in bookings:
        try:
            await context.bot.send_message(
                booking["users"]["telegram_id"],
                f"Your lift to <b>{lift['locations']['name']}</b> was cancelled by the driver.",
                parse_mode="HTML",
            )
        except Exception:
            pass

    await query.edit_message_text("Lift cancelled. Passengers have been notified.")
