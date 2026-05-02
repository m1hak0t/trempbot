from telegram import Update
from telegram.ext import ContextTypes

from db.client import get_client
from db import users as users_db


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    db = get_client()
    await users_db.register_user(db, user.id, user.first_name, campus_id=1)
    await update.message.reply_html(
        f"Welcome to TrempBot, <b>{user.first_name}</b>!\n\n"
        "I connect drivers and passengers on campus.\n\n"
        "<b>Drivers:</b>\n"
        "  /newlift — post a lift\n"
        "  /mylifts — manage your active lifts\n\n"
        "<b>Passengers:</b>\n"
        "  /sethome — set your home destinations\n"
        "  /rides — browse available lifts\n"
        "  /myrides — view your bookings\n\n"
        "Use /sethome to start getting notified when a lift heads your way!"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_html(
        "<b>TrempBot Commands</b>\n\n"
        "/start — register and see welcome message\n"
        "/sethome — set your home destinations\n"
        "/newlift — post a new lift as a driver\n"
        "/mylifts — view and cancel your active lifts\n"
        "/rides — browse lifts to your home destinations\n"
        "/myrides — view your confirmed bookings\n"
        "/cancel — cancel a booking or lift\n"
        "/help — show this message"
    )
