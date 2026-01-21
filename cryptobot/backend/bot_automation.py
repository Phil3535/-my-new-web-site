import asyncio
import logging
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime
from trading_engine import TradingEngine, GridStrategy, DCAStrategy, TrendFollowingStrategy
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BotAutomation:
    """Automated bot execution system"""
    
    def __init__(self, mongo_url: str, db_name: str):
        self.client = AsyncIOMotorClient(mongo_url)
        self.db = self.client[db_name]
        self.running = False
    
    async def run_bot(self, bot: dict, exchange_conn: dict):
        """Execute a single bot's strategy"""
        try:
            engine = TradingEngine(
                exchange_conn['exchange'],
                exchange_conn['api_key'],
                exchange_conn['api_secret']
            )
            
            strategy_type = bot['strategy']
            result = None
            
            if strategy_type == 'grid':
                strategy = GridStrategy(
                    bot['symbol'],
                    bot['config'].get('grid_levels', 10),
                    bot['config'].get('price_range', 0.1),
                    bot['investment']
                )
                result = strategy.execute(engine)
            
            elif strategy_type == 'dca':
                strategy = DCAStrategy(
                    bot['symbol'],
                    bot['config'].get('amount_per_buy', bot['investment']),
                    bot['config'].get('interval_hours', 24)
                )
                result = strategy.execute(engine)
            
            elif strategy_type == 'trend':
                # Fetch historical prices for trend analysis
                # For now, using placeholder
                historical_prices = [100, 102, 103, 105, 104, 106, 108, 110, 109, 111]
                strategy = TrendFollowingStrategy(
                    bot['symbol'],
                    bot['investment'],
                    bot['config'].get('fast_ma', 10),
                    bot['config'].get('slow_ma', 30)
                )
                result = strategy.execute(engine, historical_prices)
            
            # Update bot with execution result
            await self.db.bots.update_one(
                {'_id': bot['_id']},
                {
                    '$set': {
                        'last_run': datetime.utcnow(),
                        'last_result': result
                    }
                }
            )
            
            # Log trade if successful
            if result and result.get('status') == 'success':
                trade = {
                    'bot_id': bot['_id'],
                    'user_id': bot['user_id'],
                    'symbol': bot['symbol'],
                    'strategy': strategy_type,
                    'result': result,
                    'timestamp': datetime.utcnow()
                }
                await self.db.trades.insert_one(trade)
                logger.info(f"Bot {bot['_id']} executed successfully: {result}")
            
            return result
        
        except Exception as e:
            logger.error(f"Error running bot {bot['_id']}: {str(e)}")
            return {'status': 'error', 'message': str(e)}
    
    async def process_bots(self):
        """Process all active bots"""
        try:
            # Find all active bots
            bots = await self.db.bots.find({'status': 'active'}).to_list(1000)
            
            logger.info(f"Processing {len(bots)} active bots...")
            
            for bot in bots:
                # Get user's exchange connection
                exchange_conn = await self.db.exchanges.find_one({
                    'user_id': bot['user_id'],
                    'status': 'active'
                })
                
                if not exchange_conn:
                    logger.warning(f"No exchange connection for bot {bot['_id']}")
                    continue
                
                # Check user subscription
                user = await self.db.users.find_one({'_id': bot['user_id']})
                if not user:
                    continue
                
                subscription_status = user.get('subscription_status', 'trial')
                if subscription_status not in ['active', 'trial']:
                    logger.info(f"User {bot['user_id']} subscription inactive, skipping bot")
                    continue
                
                # Run the bot
                await self.run_bot(bot, exchange_conn)
                
                # Small delay between bots
                await asyncio.sleep(1)
        
        except Exception as e:
            logger.error(f"Error processing bots: {str(e)}")
    
    async def start(self):
        """Start the bot automation loop"""
        self.running = True
        logger.info("Bot automation system started")
        
        while self.running:
            await self.process_bots()
            
            # Run every 5 minutes
            await asyncio.sleep(300)
    
    def stop(self):
        """Stop the automation loop"""
        self.running = False
        logger.info("Bot automation system stopped")

if __name__ == "__main__":
    # Run the bot automation system
    mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
    db_name = os.environ.get('DB_NAME', 'cryptobot_pro')
    
    automation = BotAutomation(mongo_url, db_name)
    
    try:
        asyncio.run(automation.start())
    except KeyboardInterrupt:
        automation.stop()
        logger.info("Bot automation stopped by user")
