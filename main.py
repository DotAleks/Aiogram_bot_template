import asyncio
import logging
from aiohttp import web

from aiogram import Bot, Dispatcher
from aiogram.webhook.aiohttp_server import SimpleRequestHandler
from aiogram.fsm.storage.redis import RedisStorage

from redis.asyncio import Redis

from core.config import config
from handlers.routers import routers
from core.logger import setup_logger
from database import Database


logger = setup_logger(logging.INFO,__name__)

async def on_startup(bot: Bot) -> None:
    """Create webhook"""
    try:
        await bot.set_webhook(
            url=config.WEBHOOK_URL
        )
        logger.info('The webhook has been installed successfully.')
    except Exception as error:
        logger.error(f'Error installing webhook: {error}')

async def on_shutdown(bot: Bot) -> None:
    """Delete webhook"""
    try:
        await bot.delete_webhook()
        logger.info('The webhook has been successfully removed.')
    except Exception as error:
        logger.error(f'Error deleting webhook: {error}')

def get_app(bot: Bot, dp: Dispatcher) -> web.Application:
    """Create aiohttp application"""
    try:
        
        webhook = SimpleRequestHandler(
            bot=bot,
            dispatcher=dp
        )

        app =  web.Application()

        webhook.register(app,path=config.WEBHOOK_PATH)

        async def health(request: web.Request) -> web.Response:
            return web.Response(text='OK')
        
        app.router.add_get('/health',health)

        app.on_startup.append(lambda _: on_startup(bot))
        app.on_shutdown.append(lambda _: on_shutdown(bot))
        logger.info('Application created successfully')
        return app
    except Exception as error:
        logger.error(f'Error while creating application: {error}')
        raise
    
async def main() -> None:
    """Running a bot"""
    try:
        logger.info('Running a bot...')
        bot = Bot(token=config.BOT_TOKEN)
        
        try:
            database = Database(config.DB_URL)
            logger.info('Database is initialized')
        except Exception as error:
            logger.critical('Failed to create database connection')
        
        await database.create_all_tables()

        
        try:
            redis=Redis(
            host=config.REDIS_HOST,
            port=config.REDIS_PORT,
            db=config.REDIS_DB,
            decode_responses=False
            )
            storage = RedisStorage(redis)
        except Exception as error:
            logging.error(f'Failed to create Redis connection: {error}')
        
        logger.info('Redis storage is initialized')
        dp = Dispatcher(storage=storage)
        dp['database'] = database
        dp.include_routers(*routers)

        app = get_app(bot,dp)

        web.run_app(app, host=config.WEBAPP_HOST, port=config.WEBAPP_PORT)
        logger.info(f'The server is running on {config.WEBAPP_HOST}:{config.WEBAPP_PORT}')
    except Exception as error:
        logger.critical(f'Error starting the bot: {error}')

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except Exception as error:
        logger.critical(f'An unexpected error occurred while starting the bot: {error}')