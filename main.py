import logging

from telegram.ext import Application, CommandHandler, CallbackQueryHandler

from config import BOT_TOKEN
from bot.handlers.start import start, help_command
from bot.handlers.lifts import my_lifts, cancel_lift_callback
from bot.handlers.rides import rides, my_rides, book_callback, cancel_booking_callback
from bot.conversations.new_lift import build_handler as new_lift_handler
from bot.conversations.set_home import build_handler as set_home_handler
from bot.scheduler import build_scheduler

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def main() -> None:
    app = Application.builder().token(BOT_TOKEN).build()

    # Conversation handlers (must be registered before plain command handlers)
    app.add_handler(new_lift_handler())
    app.add_handler(set_home_handler())

    # Plain command handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("mylifts", my_lifts))
    app.add_handler(CommandHandler("rides", rides))
    app.add_handler(CommandHandler("myrides", my_rides))

    # Inline keyboard callbacks
    app.add_handler(CallbackQueryHandler(cancel_lift_callback, pattern=r'^\{"a":"clift"'))
    app.add_handler(CallbackQueryHandler(book_callback, pattern=r'^\{"a":"book"'))
    app.add_handler(CallbackQueryHandler(cancel_booking_callback, pattern=r'^\{"a":"cbooking"'))

    # Background scheduler
    scheduler = build_scheduler()
    scheduler.start()
    logger.info("Scheduler started")

    logger.info("Bot starting — polling")
    app.run_polling()

    scheduler.shutdown()


if __name__ == "__main__":
    main()
