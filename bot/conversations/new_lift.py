import logging
from datetime import datetime

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)

from config import MAX_SEATS
from db.client import get_client
from db import locations as locations_db
from db import lifts as lifts_db
from db import users as users_db

logger = logging.getLogger(__name__)

CHOOSE_DEST, ENTER_SEATS, ENTER_PRICE, ENTER_TIME = range(4)


async def new_lift_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db = get_client()
    locs = await locations_db.get_locations_by_campus(db, campus_id=1)
    if not locs:
        await update.message.reply_text("No destinations configured. Contact an admin.")
        return ConversationHandler.END

    context.user_data["lift_locs"] = locs
    buttons = [
        [InlineKeyboardButton(loc["name"], callback_data=f"dest:{loc['id']}")]
        for loc in locs
    ]
    await update.message.reply_text(
        "Where are you heading?",
        reply_markup=InlineKeyboardMarkup(buttons),
    )
    return CHOOSE_DEST


async def choose_dest(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    loc_id = int(query.data.split(":")[1])
    locs = context.user_data["lift_locs"]
    loc_name = next((l["name"] for l in locs if l["id"] == loc_id), str(loc_id))
    context.user_data["dest_id"] = loc_id
    context.user_data["dest_name"] = loc_name
    await query.edit_message_text(
        f"Destination: <b>{loc_name}</b>\n\nHow many seats are available? (1–{MAX_SEATS})",
        parse_mode="HTML",
    )
    return ENTER_SEATS


async def enter_seats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.strip()
    if not text.isdigit() or not (1 <= int(text) <= MAX_SEATS):
        await update.message.reply_text(f"Please enter a number between 1 and {MAX_SEATS}.")
        return ENTER_SEATS
    context.user_data["seats"] = int(text)
    await update.message.reply_text("What's the price per seat? (₪, enter a number, e.g. 10)")
    return ENTER_PRICE


async def enter_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.strip().replace("₪", "").strip()
    try:
        price = float(text)
        if price < 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("Please enter a valid price (e.g. 10 or 12.5).")
        return ENTER_PRICE
    context.user_data["price"] = price
    await update.message.reply_text(
        "When do you depart? Enter date and time in format: <b>DD/MM HH:MM</b>\n"
        "Example: 15/05 17:30",
        parse_mode="HTML",
    )
    return ENTER_TIME


async def enter_time(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.strip()
    try:
        now = datetime.utcnow()
        dep = datetime.strptime(text, "%d/%m %H:%M").replace(year=now.year)
        if dep < now:
            dep = dep.replace(year=now.year + 1)
    except ValueError:
        await update.message.reply_text("Invalid format. Use DD/MM HH:MM, e.g. 15/05 17:30.")
        return ENTER_TIME

    db = get_client()
    driver_id = update.effective_user.id
    dest_id = context.user_data["dest_id"]
    dest_name = context.user_data["dest_name"]
    seats = context.user_data["seats"]
    price = context.user_data["price"]

    lift = await lifts_db.create_lift(db, driver_id, dest_id, price, seats, dep)
    lift_id = lift.get("id")

    await update.message.reply_html(
        f"Lift posted!\n\n"
        f"Destination: <b>{dest_name}</b>\n"
        f"Departs: {dep.strftime('%d/%m %H:%M')}\n"
        f"Seats: {seats} · ₪{price:.0f}"
    )

    # Notify passengers who have this destination set as home
    await _notify_passengers(context, db, lift_id, dest_id, dest_name, dep, price, seats,
                             update.effective_user.first_name)
    return ConversationHandler.END


async def _notify_passengers(context, db, lift_id, dest_id, dest_name, dep, price, seats, driver_name):
    passengers = await users_db.get_users_by_location(db, dest_id)
    for user in passengers:
        try:
            await context.bot.send_message(
                user["telegram_id"],
                f"New lift to <b>{dest_name}</b>!\n"
                f"Driver: {driver_name} · {dep.strftime('%d/%m %H:%M')}\n"
                f"₪{price:.0f} · {seats} seat(s)\n\n"
                f"Use /rides to book.",
                parse_mode="HTML",
            )
        except Exception:
            logger.warning("Could not notify user %s", user.get("telegram_id"))


async def cancel_conv(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("Cancelled.")
    return ConversationHandler.END


def build_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[CommandHandler("newlift", new_lift_start)],
        states={
            CHOOSE_DEST: [CallbackQueryHandler(choose_dest, pattern=r"^dest:")],
            ENTER_SEATS: [MessageHandler(filters.TEXT & ~filters.COMMAND, enter_seats)],
            ENTER_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, enter_price)],
            ENTER_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, enter_time)],
        },
        fallbacks=[CommandHandler("cancel", cancel_conv)],
        name="new_lift",
        persistent=False,
    )
