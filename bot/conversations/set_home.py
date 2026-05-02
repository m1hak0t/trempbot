from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CommandHandler,
    CallbackQueryHandler,
)

from db.client import get_client
from db import locations as locations_db
from db import users as users_db

CHOOSING = 0


async def set_home_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db = get_client()
    # campus_id=1 for MVP; multi-campus support will use user's registered campus
    locs = await locations_db.get_locations_by_campus(db, campus_id=1)
    if not locs:
        await update.message.reply_text("No locations configured yet. Contact an admin.")
        return ConversationHandler.END

    context.user_data["all_locations"] = locs
    current = await users_db.get_home_locations(db, update.effective_user.id)
    selected_ids = {row["location_id"] for row in current}
    context.user_data["selected_ids"] = selected_ids

    await update.message.reply_html(
        "Select your home destination(s). Tap to toggle, then press <b>Done</b>.",
        reply_markup=_build_keyboard(locs, selected_ids),
    )
    return CHOOSING


def _build_keyboard(locs: list[dict], selected_ids: set) -> InlineKeyboardMarkup:
    buttons = []
    for loc in locs:
        mark = "✓ " if loc["id"] in selected_ids else ""
        buttons.append([InlineKeyboardButton(
            f"{mark}{loc['name']}",
            callback_data=f"sethome:{loc['id']}",
        )])
    buttons.append([InlineKeyboardButton("Done", callback_data="sethome:done")])
    return InlineKeyboardMarkup(buttons)


async def toggle_location(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    _, value = query.data.split(":", 1)

    if value == "done":
        db = get_client()
        selected = context.user_data.get("selected_ids", set())
        await users_db.set_home_locations(db, query.from_user.id, list(selected))
        locs = context.user_data.get("all_locations", [])
        names = [loc["name"] for loc in locs if loc["id"] in selected]
        if names:
            await query.edit_message_text(
                f"Home destinations saved: <b>{', '.join(names)}</b>\n\n"
                "You'll be notified when lifts to these locations are posted.",
                parse_mode="HTML",
            )
        else:
            await query.edit_message_text("No destinations selected. Notifications cleared.")
        return ConversationHandler.END

    loc_id = int(value)
    selected = context.user_data.setdefault("selected_ids", set())
    if loc_id in selected:
        selected.discard(loc_id)
    else:
        selected.add(loc_id)

    locs = context.user_data["all_locations"]
    await query.edit_message_reply_markup(_build_keyboard(locs, selected))
    return CHOOSING


def build_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[CommandHandler("sethome", set_home_start)],
        states={
            CHOOSING: [CallbackQueryHandler(toggle_location, pattern=r"^sethome:")],
        },
        fallbacks=[],
        name="set_home",
        persistent=False,
    )
