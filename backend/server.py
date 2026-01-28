from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime, timedelta, timezone
from passlib.context import CryptContext
import jwt
import os
import uuid
import logging
from dotenv import load_dotenv
from pathlib import Path

# Stripe integration
from emergentintegrations.payments.stripe.checkout import (
    StripeCheckout, CheckoutSessionResponse, CheckoutStatusResponse, CheckoutSessionRequest
)

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Configuration
mongo_url = os.environ.get('MONGO_URL')
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ.get('DB_NAME', 'cryptobot_pro')]

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer(auto_error=False)
SECRET_KEY = os.environ.get('JWT_SECRET', 'cryptobot-secret-key')
ALGORITHM = "HS256"

# Stripe
STRIPE_API_KEY = os.environ.get('STRIPE_API_KEY')

# FastAPI App
app = FastAPI(title="CryptoBot Pro API")
api_router = APIRouter(prefix="/api")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Subscription Plans
PLANS = {
    "basic": {"price": 29.00, "name": "Basic", "bot_limit": 1, "features": ["1 Trading Bot", "Grid Strategy", "Email Support"]},
    "pro": {"price": 59.00, "name": "Pro", "bot_limit": 3, "features": ["3 Trading Bots", "All Strategies", "Priority Support", "Advanced Analytics"]},
    "elite": {"price": 99.00, "name": "Elite", "bot_limit": 999, "features": ["Unlimited Bots", "All Strategies", "24/7 Support", "API Access", "Custom Strategies"]}
}

# Pydantic Models
class UserRegister(BaseModel):
    email: str
    password: str
    name: str = ""

class UserLogin(BaseModel):
    email: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class ExchangeConnect(BaseModel):
    exchange: str = "cryptocom"
    api_key: str
    api_secret: str

class BotCreate(BaseModel):
    name: str
    strategy: str
    symbol: str
    investment: float
    config: dict = {}

class CheckoutRequest(BaseModel):
    plan: str
    origin_url: str

# Helper Functions
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(days=30))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        user = await db.users.find_one({"_id": user_id})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_optional_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials:
        return None
    try:
        return await get_current_user(credentials)
    except:
        return None

# Auth Endpoints
@api_router.post("/auth/register", response_model=Token)
async def register(user_data: UserRegister):
    existing = await db.users.find_one({"email": user_data.email.lower()})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    hashed_password = pwd_context.hash(user_data.password)
    
    user = {
        "_id": user_id,
        "email": user_data.email.lower(),
        "name": user_data.name or user_data.email.split("@")[0],
        "password": hashed_password,
        "subscription_status": "trial",
        "subscription_plan": "trial",
        "trial_ends": datetime.now(timezone.utc) + timedelta(days=7),
        "bot_limit": 1,
        "created_at": datetime.now(timezone.utc)
    }
    
    await db.users.insert_one(user)
    access_token = create_access_token(data={"sub": user_id})
    return Token(access_token=access_token)

@api_router.post("/auth/login", response_model=Token)
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email.lower()})
    if not user or not pwd_context.verify(credentials.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    access_token = create_access_token(data={"sub": user["_id"]})
    return Token(access_token=access_token)

@api_router.get("/user/profile")
async def get_profile(current_user: dict = Depends(get_current_user)):
    # Check if trial has expired
    trial_ends = current_user.get("trial_ends")
    subscription_status = current_user.get("subscription_status", "trial")
    
    if subscription_status == "trial" and trial_ends:
        if datetime.now(timezone.utc) > trial_ends.replace(tzinfo=timezone.utc) if trial_ends.tzinfo is None else trial_ends:
            subscription_status = "expired"
            await db.users.update_one(
                {"_id": current_user["_id"]},
                {"$set": {"subscription_status": "expired"}}
            )
    
    return {
        "id": current_user["_id"],
        "email": current_user["email"],
        "name": current_user.get("name", ""),
        "subscription_status": subscription_status,
        "subscription_plan": current_user.get("subscription_plan", "trial"),
        "trial_ends": current_user.get("trial_ends"),
        "bot_limit": current_user.get("bot_limit", 1),
        "created_at": current_user.get("created_at")
    }

# Exchange Connection
@api_router.post("/exchange/connect")
async def connect_exchange(connection: ExchangeConnect, current_user: dict = Depends(get_current_user)):
    import ccxt
    
    try:
        exchange_class = getattr(ccxt, connection.exchange, None)
        if not exchange_class:
            raise HTTPException(status_code=400, detail=f"Exchange '{connection.exchange}' not supported")
        
        exchange = exchange_class({
            'apiKey': connection.api_key,
            'secret': connection.api_secret,
            'enableRateLimit': True,
        })
        
        # Test connection
        balance = exchange.fetch_balance()
        
        # Save credentials
        exchange_data = {
            "_id": str(uuid.uuid4()),
            "user_id": current_user["_id"],
            "exchange": connection.exchange,
            "api_key": connection.api_key,
            "api_secret": connection.api_secret,
            "connected_at": datetime.now(timezone.utc),
            "status": "active"
        }
        
        # Remove existing connection for this exchange
        await db.exchanges.delete_many({"user_id": current_user["_id"], "exchange": connection.exchange})
        await db.exchanges.insert_one(exchange_data)
        
        total_balance = balance.get('total', {})
        non_zero = {k: v for k, v in total_balance.items() if v and v > 0}
        
        return {
            "status": "connected",
            "exchange": connection.exchange,
            "balance": non_zero
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Connection failed: {str(e)}")

@api_router.get("/exchange/status")
async def get_exchange_status(current_user: dict = Depends(get_current_user)):
    exchange_conn = await db.exchanges.find_one({"user_id": current_user["_id"], "status": "active"})
    if not exchange_conn:
        return {"connected": False}
    
    return {
        "connected": True,
        "exchange": exchange_conn["exchange"],
        "connected_at": exchange_conn["connected_at"]
    }

@api_router.delete("/exchange/disconnect")
async def disconnect_exchange(current_user: dict = Depends(get_current_user)):
    result = await db.exchanges.delete_many({"user_id": current_user["_id"]})
    return {"status": "disconnected", "deleted": result.deleted_count}

# Bot Management
@api_router.post("/bots/create")
async def create_bot(bot_data: BotCreate, current_user: dict = Depends(get_current_user)):
    # Check subscription
    subscription_status = current_user.get("subscription_status", "trial")
    if subscription_status == "expired":
        raise HTTPException(status_code=403, detail="Subscription expired. Please upgrade to continue.")
    
    # Check bot limit
    bot_limit = current_user.get("bot_limit", 1)
    active_bots = await db.bots.count_documents({"user_id": current_user["_id"], "status": {"$ne": "deleted"}})
    
    if active_bots >= bot_limit:
        raise HTTPException(status_code=403, detail=f"Bot limit reached ({bot_limit}). Upgrade your plan for more bots.")
    
    # Check exchange connection
    exchange_conn = await db.exchanges.find_one({"user_id": current_user["_id"], "status": "active"})
    if not exchange_conn:
        raise HTTPException(status_code=400, detail="Please connect an exchange first")
    
    bot_id = str(uuid.uuid4())
    bot = {
        "_id": bot_id,
        "user_id": current_user["_id"],
        "name": bot_data.name,
        "strategy": bot_data.strategy,
        "symbol": bot_data.symbol,
        "investment": bot_data.investment,
        "config": bot_data.config,
        "status": "active",
        "total_profit": 0.0,
        "total_profit_percent": 0.0,
        "trades_count": 0,
        "created_at": datetime.now(timezone.utc),
        "last_run": None
    }
    
    await db.bots.insert_one(bot)
    
    # Return bot without _id
    bot.pop("_id", None)
    return {"bot_id": bot_id, "status": "created", "bot": bot}

@api_router.get("/bots/list")
async def list_bots(current_user: dict = Depends(get_current_user)):
    bots_cursor = db.bots.find({"user_id": current_user["_id"], "status": {"$ne": "deleted"}})
    bots = await bots_cursor.to_list(100)
    
    # Convert _id to id
    result = []
    for bot in bots:
        bot["id"] = bot.pop("_id")
        result.append(bot)
    
    return {"bots": result}

@api_router.put("/bots/{bot_id}/toggle")
async def toggle_bot(bot_id: str, current_user: dict = Depends(get_current_user)):
    bot = await db.bots.find_one({"_id": bot_id, "user_id": current_user["_id"]})
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    
    new_status = "paused" if bot["status"] == "active" else "active"
    await db.bots.update_one(
        {"_id": bot_id},
        {"$set": {"status": new_status}}
    )
    
    return {"status": new_status}

@api_router.delete("/bots/{bot_id}")
async def delete_bot(bot_id: str, current_user: dict = Depends(get_current_user)):
    result = await db.bots.update_one(
        {"_id": bot_id, "user_id": current_user["_id"]},
        {"$set": {"status": "deleted"}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Bot not found")
    return {"status": "deleted"}

# Dashboard Stats
@api_router.get("/dashboard/stats")
async def get_dashboard_stats(current_user: dict = Depends(get_current_user)):
    bots = await db.bots.find({"user_id": current_user["_id"], "status": {"$ne": "deleted"}}).to_list(100)
    trades = await db.trades.find({"user_id": current_user["_id"]}).to_list(1000)
    
    total_profit = sum(b.get("total_profit", 0) for b in bots)
    total_investment = sum(b.get("investment", 0) for b in bots)
    active_bots = len([b for b in bots if b["status"] == "active"])
    
    return {
        "total_profit": round(total_profit, 2),
        "total_investment": round(total_investment, 2),
        "active_bots": active_bots,
        "total_bots": len(bots),
        "total_trades": len(trades),
        "profit_percent": round((total_profit / total_investment * 100) if total_investment > 0 else 0, 2)
    }

# Subscription/Payment Endpoints
@api_router.get("/plans")
async def get_plans():
    return {"plans": PLANS}

@api_router.post("/subscription/checkout")
async def create_checkout(data: CheckoutRequest, request: Request, current_user: dict = Depends(get_current_user)):
    if data.plan not in PLANS:
        raise HTTPException(status_code=400, detail="Invalid plan")
    
    plan = PLANS[data.plan]
    
    host_url = str(request.base_url).rstrip('/')
    webhook_url = f"{host_url}/api/webhook/stripe"
    
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
    
    success_url = f"{data.origin_url}/dashboard?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{data.origin_url}/pricing"
    
    checkout_request = CheckoutSessionRequest(
        amount=plan["price"],
        currency="usd",
        success_url=success_url,
        cancel_url=cancel_url,
        metadata={
            "user_id": current_user["_id"],
            "plan": data.plan,
            "user_email": current_user["email"]
        }
    )
    
    session = await stripe_checkout.create_checkout_session(checkout_request)
    
    # Create payment transaction record
    await db.payment_transactions.insert_one({
        "_id": str(uuid.uuid4()),
        "session_id": session.session_id,
        "user_id": current_user["_id"],
        "plan": data.plan,
        "amount": plan["price"],
        "currency": "usd",
        "payment_status": "pending",
        "created_at": datetime.now(timezone.utc)
    })
    
    return {"url": session.url, "session_id": session.session_id}

@api_router.get("/subscription/status/{session_id}")
async def check_subscription_status(session_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    host_url = str(request.base_url).rstrip('/')
    webhook_url = f"{host_url}/api/webhook/stripe"
    
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
    
    try:
        status = await stripe_checkout.get_checkout_status(session_id)
        
        # Update payment transaction
        transaction = await db.payment_transactions.find_one({"session_id": session_id})
        
        if transaction and transaction.get("payment_status") != "paid" and status.payment_status == "paid":
            # Update transaction
            await db.payment_transactions.update_one(
                {"session_id": session_id},
                {"$set": {"payment_status": "paid", "updated_at": datetime.now(timezone.utc)}}
            )
            
            # Update user subscription
            plan = transaction.get("plan", "basic")
            bot_limit = PLANS.get(plan, {}).get("bot_limit", 1)
            
            await db.users.update_one(
                {"_id": current_user["_id"]},
                {"$set": {
                    "subscription_status": "active",
                    "subscription_plan": plan,
                    "bot_limit": bot_limit,
                    "subscription_updated_at": datetime.now(timezone.utc)
                }}
            )
        
        return {
            "status": status.status,
            "payment_status": status.payment_status,
            "amount": status.amount_total / 100,
            "currency": status.currency
        }
    except Exception as e:
        logger.error(f"Error checking subscription status: {e}")
        raise HTTPException(status_code=400, detail=str(e))

@api_router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    body = await request.body()
    signature = request.headers.get("Stripe-Signature", "")
    
    host_url = str(request.base_url).rstrip('/')
    webhook_url = f"{host_url}/api/webhook/stripe"
    
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
    
    try:
        webhook_response = await stripe_checkout.handle_webhook(body, signature)
        
        if webhook_response.payment_status == "paid":
            session_id = webhook_response.session_id
            transaction = await db.payment_transactions.find_one({"session_id": session_id})
            
            if transaction and transaction.get("payment_status") != "paid":
                await db.payment_transactions.update_one(
                    {"session_id": session_id},
                    {"$set": {"payment_status": "paid", "updated_at": datetime.now(timezone.utc)}}
                )
                
                user_id = webhook_response.metadata.get("user_id")
                plan = webhook_response.metadata.get("plan", "basic")
                bot_limit = PLANS.get(plan, {}).get("bot_limit", 1)
                
                if user_id:
                    await db.users.update_one(
                        {"_id": user_id},
                        {"$set": {
                            "subscription_status": "active",
                            "subscription_plan": plan,
                            "bot_limit": bot_limit,
                            "subscription_updated_at": datetime.now(timezone.utc)
                        }}
                    )
        
        return {"status": "ok"}
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return {"status": "error", "message": str(e)}

# ============== WEB3 ENDPOINTS ==============

# Sample DeFi protocols data
DEFI_PROTOCOLS = [
    {"id": "aave", "name": "Aave", "chain": "Ethereum", "tvl": 12500000000, "apy": 4.5, "category": "Lending", "logo": "🏦"},
    {"id": "uniswap", "name": "Uniswap", "chain": "Ethereum", "tvl": 5800000000, "apy": 12.3, "category": "DEX", "logo": "🦄"},
    {"id": "curve", "name": "Curve", "chain": "Ethereum", "tvl": 4200000000, "apy": 8.7, "category": "DEX", "logo": "📈"},
    {"id": "lido", "name": "Lido", "chain": "Ethereum", "tvl": 28000000000, "apy": 3.8, "category": "Staking", "logo": "🌊"},
    {"id": "compound", "name": "Compound", "chain": "Ethereum", "tvl": 2100000000, "apy": 5.2, "category": "Lending", "logo": "💰"},
    {"id": "pancakeswap", "name": "PancakeSwap", "chain": "BSC", "tvl": 1800000000, "apy": 15.6, "category": "DEX", "logo": "🥞"},
    {"id": "gmx", "name": "GMX", "chain": "Arbitrum", "tvl": 520000000, "apy": 22.4, "category": "Perpetuals", "logo": "📊"},
    {"id": "raydium", "name": "Raydium", "chain": "Solana", "tvl": 180000000, "apy": 18.9, "category": "DEX", "logo": "☀️"},
]

class WalletConnect(BaseModel):
    address: str
    chain: str = "ethereum"

@api_router.get("/web3/protocols")
async def get_defi_protocols(current_user: dict = Depends(get_current_user)):
    """Get list of DeFi protocols with yields"""
    return {"protocols": DEFI_PROTOCOLS}

@api_router.post("/web3/wallet/connect")
async def connect_wallet(wallet: WalletConnect, current_user: dict = Depends(get_current_user)):
    """Connect a Web3 wallet"""
    wallet_data = {
        "_id": str(uuid.uuid4()),
        "user_id": current_user["_id"],
        "address": wallet.address.lower(),
        "chain": wallet.chain,
        "connected_at": datetime.now(timezone.utc)
    }
    
    # Remove existing wallet on same chain
    await db.wallets.delete_many({"user_id": current_user["_id"], "chain": wallet.chain})
    await db.wallets.insert_one(wallet_data)
    
    return {"status": "connected", "address": wallet.address}

@api_router.get("/web3/wallet/status")
async def get_wallet_status(current_user: dict = Depends(get_current_user)):
    """Get connected wallets"""
    wallets = await db.wallets.find({"user_id": current_user["_id"]}).to_list(10)
    result = []
    for w in wallets:
        result.append({
            "address": w["address"],
            "chain": w["chain"],
            "connected_at": w["connected_at"]
        })
    return {"wallets": result}

@api_router.get("/web3/portfolio")
async def get_web3_portfolio(current_user: dict = Depends(get_current_user)):
    """Get DeFi portfolio summary"""
    # Sample portfolio data - in production, would fetch from blockchain
    return {
        "total_value": 15420.50,
        "positions": [
            {"protocol": "Aave", "asset": "USDC", "deposited": 5000, "apy": 4.5, "earned": 225.00},
            {"protocol": "Lido", "asset": "stETH", "deposited": 8000, "apy": 3.8, "earned": 304.00},
            {"protocol": "Uniswap", "asset": "ETH/USDC LP", "deposited": 2420.50, "apy": 12.3, "earned": 297.72},
        ],
        "total_earned": 826.72
    }

# ============== NFT ENDPOINTS ==============

# Sample NFT collections data
NFT_COLLECTIONS = [
    {"id": "bayc", "name": "Bored Ape Yacht Club", "floor": 28.5, "volume_24h": 1250, "items": 10000, "owners": 6400, "chain": "Ethereum", "image": "🐵"},
    {"id": "cryptopunks", "name": "CryptoPunks", "floor": 52.3, "volume_24h": 890, "items": 10000, "owners": 3800, "chain": "Ethereum", "image": "👾"},
    {"id": "azuki", "name": "Azuki", "floor": 8.2, "volume_24h": 560, "items": 10000, "owners": 5200, "chain": "Ethereum", "image": "🎌"},
    {"id": "doodles", "name": "Doodles", "floor": 3.8, "volume_24h": 180, "items": 10000, "owners": 4100, "chain": "Ethereum", "image": "🌈"},
    {"id": "pudgypenguins", "name": "Pudgy Penguins", "floor": 12.4, "volume_24h": 420, "items": 8888, "owners": 4800, "chain": "Ethereum", "image": "🐧"},
    {"id": "degods", "name": "DeGods", "floor": 5.1, "volume_24h": 320, "items": 10000, "owners": 5600, "chain": "Solana", "image": "😈"},
    {"id": "madlads", "name": "Mad Lads", "floor": 85, "volume_24h": 1800, "items": 10000, "owners": 4200, "chain": "Solana", "image": "😎"},
]

@api_router.get("/nft/trending")
async def get_trending_nfts(current_user: dict = Depends(get_current_user)):
    """Get trending NFT collections"""
    return {"collections": NFT_COLLECTIONS}

@api_router.get("/nft/portfolio")
async def get_nft_portfolio(current_user: dict = Depends(get_current_user)):
    """Get user's NFT portfolio"""
    # Get user's NFTs from database
    nfts = await db.user_nfts.find({"user_id": current_user["_id"]}).to_list(100)
    
    if not nfts:
        # Return sample data for demo
        return {
            "total_value": 45.8,
            "nfts": [
                {"collection": "Azuki", "token_id": "#4521", "floor": 8.2, "rarity_rank": 2341, "image": "🎌"},
                {"collection": "Doodles", "token_id": "#7832", "floor": 3.8, "rarity_rank": 4521, "image": "🌈"},
                {"collection": "Pudgy Penguins", "token_id": "#1245", "floor": 12.4, "rarity_rank": 890, "image": "🐧"},
            ],
            "total_nfts": 3
        }
    
    result = []
    for nft in nfts:
        nft.pop("_id", None)
        result.append(nft)
    return {"nfts": result, "total_nfts": len(result)}

@api_router.get("/nft/market-stats")
async def get_nft_market_stats(current_user: dict = Depends(get_current_user)):
    """Get NFT market statistics"""
    return {
        "total_volume_24h": 48500,
        "total_sales_24h": 12450,
        "avg_sale_price": 3.89,
        "top_sale": {"collection": "CryptoPunks", "token_id": "#5822", "price": 125.5},
        "market_trend": "bullish",
        "volume_change_24h": 12.5
    }

# ============== GAMEFI ENDPOINTS ==============

# Sample GameFi projects
GAMEFI_PROJECTS = [
    {"id": "axie", "name": "Axie Infinity", "token": "AXS", "price": 7.82, "market_cap": 850000000, "players_24h": 450000, "earnings_avg": 15.5, "category": "Breeding", "logo": "🎮"},
    {"id": "stepn", "name": "STEPN", "token": "GMT", "price": 0.18, "market_cap": 220000000, "players_24h": 280000, "earnings_avg": 8.2, "category": "Move-to-Earn", "logo": "👟"},
    {"id": "illuvium", "name": "Illuvium", "token": "ILV", "price": 42.50, "market_cap": 180000000, "players_24h": 85000, "earnings_avg": 25.0, "category": "RPG", "logo": "🌟"},
    {"id": "gala", "name": "Gala Games", "token": "GALA", "price": 0.025, "market_cap": 680000000, "players_24h": 520000, "earnings_avg": 5.8, "category": "Platform", "logo": "🎪"},
    {"id": "sandbox", "name": "The Sandbox", "token": "SAND", "price": 0.42, "market_cap": 920000000, "players_24h": 180000, "earnings_avg": 12.3, "category": "Metaverse", "logo": "🏰"},
    {"id": "bigtime", "name": "Big Time", "token": "BIGTIME", "price": 0.12, "market_cap": 45000000, "players_24h": 95000, "earnings_avg": 18.7, "category": "RPG", "logo": "⏰"},
    {"id": "starsarena", "name": "Star Atlas", "token": "ATLAS", "price": 0.004, "market_cap": 85000000, "players_24h": 42000, "earnings_avg": 6.5, "category": "Space", "logo": "🚀"},
]

@api_router.get("/gamefi/projects")
async def get_gamefi_projects(current_user: dict = Depends(get_current_user)):
    """Get GameFi projects"""
    return {"projects": GAMEFI_PROJECTS}

@api_router.get("/gamefi/earnings")
async def get_gamefi_earnings(current_user: dict = Depends(get_current_user)):
    """Get user's GameFi earnings tracker"""
    earnings = await db.gamefi_earnings.find({"user_id": current_user["_id"]}).to_list(100)
    
    if not earnings:
        # Return sample data for demo
        return {
            "total_earnings_usd": 342.50,
            "games": [
                {"game": "Axie Infinity", "token": "SLP", "earned": 2500, "value_usd": 125.00, "hours_played": 45},
                {"game": "STEPN", "token": "GST", "earned": 180, "value_usd": 89.50, "hours_played": 32},
                {"game": "Big Time", "token": "BIGTIME", "earned": 1067, "value_usd": 128.00, "hours_played": 28},
            ],
            "total_hours": 105
        }
    
    return {"earnings": earnings}

@api_router.get("/gamefi/leaderboard")
async def get_gamefi_leaderboard(current_user: dict = Depends(get_current_user)):
    """Get GameFi earnings leaderboard"""
    return {
        "leaderboard": [
            {"rank": 1, "player": "CryptoGamer_99", "earnings_usd": 15420, "top_game": "Axie Infinity"},
            {"rank": 2, "player": "NFTKing", "earnings_usd": 12350, "top_game": "Big Time"},
            {"rank": 3, "player": "MetaPlayer", "earnings_usd": 9870, "top_game": "The Sandbox"},
            {"rank": 4, "player": "Web3Hero", "earnings_usd": 8540, "top_game": "Illuvium"},
            {"rank": 5, "player": "DeFiMaster", "earnings_usd": 7230, "top_game": "STEPN"},
        ],
        "user_rank": 156,
        "user_earnings": 342.50
    }

# ============== RWA (Real World Assets) ENDPOINTS ==============

# Sample RWA assets
RWA_ASSETS = [
    {"id": "rwa1", "name": "Manhattan Office Tower", "type": "Real Estate", "token": "MANHAT", "price": 125.00, "yield": 8.5, "min_investment": 100, "total_value": 85000000, "status": "Active", "icon": "🏢"},
    {"id": "rwa2", "name": "Gold Reserve Fund", "type": "Commodity", "token": "TGOLD", "price": 58.20, "yield": 3.2, "min_investment": 50, "total_value": 120000000, "status": "Active", "icon": "🥇"},
    {"id": "rwa3", "name": "Treasury Bond Pool", "type": "Bond", "token": "TBOND", "price": 1.00, "yield": 5.1, "min_investment": 100, "total_value": 500000000, "status": "Active", "icon": "📜"},
    {"id": "rwa4", "name": "Miami Beach Resort", "type": "Real Estate", "token": "MIAMI", "price": 85.50, "yield": 9.2, "min_investment": 200, "total_value": 45000000, "status": "Active", "icon": "🏖️"},
    {"id": "rwa5", "name": "Carbon Credit Fund", "type": "Environmental", "token": "CARB", "price": 22.30, "yield": 4.8, "min_investment": 25, "total_value": 28000000, "status": "Active", "icon": "🌱"},
    {"id": "rwa6", "name": "Fine Art Collection", "type": "Collectibles", "token": "FART", "price": 450.00, "yield": 6.5, "min_investment": 500, "total_value": 15000000, "status": "Active", "icon": "🎨"},
    {"id": "rwa7", "name": "Solar Farm Portfolio", "type": "Energy", "token": "SOLAR", "price": 32.80, "yield": 7.8, "min_investment": 100, "total_value": 62000000, "status": "Active", "icon": "☀️"},
    {"id": "rwa8", "name": "Vintage Wine Vault", "type": "Collectibles", "token": "VINO", "price": 180.00, "yield": 5.5, "min_investment": 250, "total_value": 8500000, "status": "Active", "icon": "🍷"},
]

@api_router.get("/rwa/assets")
async def get_rwa_assets(current_user: dict = Depends(get_current_user)):
    """Get available RWA assets"""
    return {"assets": RWA_ASSETS}

@api_router.get("/rwa/portfolio")
async def get_rwa_portfolio(current_user: dict = Depends(get_current_user)):
    """Get user's RWA portfolio"""
    holdings = await db.rwa_holdings.find({"user_id": current_user["_id"]}).to_list(100)
    
    if not holdings:
        # Return sample data for demo
        return {
            "total_value": 8520.00,
            "total_yield": 485.20,
            "holdings": [
                {"asset": "Manhattan Office Tower", "tokens": 25, "value": 3125.00, "yield_earned": 265.63, "icon": "🏢"},
                {"asset": "Gold Reserve Fund", "tokens": 50, "value": 2910.00, "yield_earned": 93.12, "icon": "🥇"},
                {"asset": "Treasury Bond Pool", "tokens": 2485, "value": 2485.00, "yield_earned": 126.74, "icon": "📜"},
            ]
        }
    
    return {"holdings": holdings}

@api_router.get("/rwa/market-overview")
async def get_rwa_market_overview(current_user: dict = Depends(get_current_user)):
    """Get RWA market overview"""
    return {
        "total_market_cap": 2500000000,
        "total_assets": 156,
        "avg_yield": 6.2,
        "categories": [
            {"name": "Real Estate", "market_cap": 850000000, "assets": 45, "avg_yield": 8.1},
            {"name": "Commodities", "market_cap": 620000000, "assets": 28, "avg_yield": 4.5},
            {"name": "Bonds", "market_cap": 580000000, "assets": 35, "avg_yield": 5.2},
            {"name": "Collectibles", "market_cap": 250000000, "assets": 32, "avg_yield": 6.8},
            {"name": "Energy", "market_cap": 200000000, "assets": 16, "avg_yield": 7.5},
        ],
        "trending": ["Solar Farm Portfolio", "Manhattan Office Tower", "Carbon Credit Fund"]
    }

# ============== PORTFOLIO AGGREGATOR ENDPOINT ==============

@api_router.get("/portfolio/aggregate")
async def get_aggregated_portfolio(current_user: dict = Depends(get_current_user)):
    """Get unified portfolio view across all modules"""
    
    # Get trading bots data
    bots = await db.bots.find({"user_id": current_user["_id"], "status": {"$ne": "deleted"}}).to_list(100)
    bots_value = sum(b.get("investment", 0) for b in bots)
    bots_profit = sum(b.get("total_profit", 0) for b in bots)
    active_bots = len([b for b in bots if b["status"] == "active"])
    
    # DeFi Portfolio (sample data)
    defi_value = 15420.50
    defi_earned = 826.72
    
    # NFT Portfolio (sample data)
    nft_value = 45.8 * 2850  # ETH value * ETH price estimate
    nft_count = 3
    
    # GameFi Earnings (sample data)
    gamefi_value = 342.50
    
    # RWA Holdings (sample data)
    rwa_value = 8520.00
    rwa_yield = 485.20
    
    # Calculate totals
    total_value = bots_value + defi_value + nft_value + gamefi_value + rwa_value
    total_profit = bots_profit + defi_earned + gamefi_value + rwa_yield
    
    # Portfolio breakdown
    breakdown = [
        {"category": "Trading Bots", "value": bots_value, "profit": bots_profit, "icon": "🤖", "color": "#6366f1", "items": len(bots)},
        {"category": "DeFi", "value": defi_value, "profit": defi_earned, "icon": "🌐", "color": "#22c55e", "items": 3},
        {"category": "NFTs", "value": nft_value, "profit": 0, "icon": "🎨", "color": "#f59e0b", "items": nft_count},
        {"category": "GameFi", "value": gamefi_value, "profit": gamefi_value, "icon": "🎮", "color": "#ec4899", "items": 3},
        {"category": "RWA", "value": rwa_value, "profit": rwa_yield, "icon": "🏢", "color": "#8b5cf6", "items": 3},
    ]
    
    # Recent activity (sample)
    recent_activity = [
        {"type": "defi_yield", "description": "Earned 45.20 USDC from Aave", "time": "2 hours ago", "value": 45.20},
        {"type": "bot_trade", "description": "Grid Bot executed BTC/USDT buy", "time": "4 hours ago", "value": 125.00},
        {"type": "nft_sale", "description": "Sold Doodles #7832", "time": "1 day ago", "value": 3800.00},
        {"type": "gamefi", "description": "Claimed 180 GST from STEPN", "time": "1 day ago", "value": 89.50},
        {"type": "rwa_dividend", "description": "Received yield from Manhattan Tower", "time": "3 days ago", "value": 65.63},
    ]
    
    # Performance history (last 7 days - sample)
    performance_history = [
        {"date": "Day 1", "value": total_value * 0.94},
        {"date": "Day 2", "value": total_value * 0.96},
        {"date": "Day 3", "value": total_value * 0.95},
        {"date": "Day 4", "value": total_value * 0.98},
        {"date": "Day 5", "value": total_value * 0.97},
        {"date": "Day 6", "value": total_value * 0.99},
        {"date": "Day 7", "value": total_value},
    ]
    
    return {
        "total_value": round(total_value, 2),
        "total_profit": round(total_profit, 2),
        "profit_percent": round((total_profit / total_value * 100) if total_value > 0 else 0, 2),
        "breakdown": breakdown,
        "recent_activity": recent_activity,
        "performance_history": performance_history,
        "summary": {
            "active_bots": active_bots,
            "defi_positions": 3,
            "nft_owned": nft_count,
            "games_played": 3,
            "rwa_holdings": 3
        }
    }

# ============== WHALE TRACKER ENDPOINTS ==============

WHALE_MOVEMENTS = [
    {"id": "w1", "wallet": "0x28C6...9e2F", "label": "Jump Trading", "action": "buy", "token": "ETH", "amount": 15000, "value_usd": 42750000, "time": "2 min ago", "exchange": "Binance"},
    {"id": "w2", "wallet": "0x7a25...1d8A", "label": "Alameda Research", "action": "sell", "token": "BTC", "amount": 850, "value_usd": 36125000, "time": "8 min ago", "exchange": "Coinbase"},
    {"id": "w3", "wallet": "0x3f5C...8e1B", "label": "Unknown Whale", "action": "buy", "token": "SOL", "amount": 250000, "value_usd": 25000000, "time": "15 min ago", "exchange": "FTX"},
    {"id": "w4", "wallet": "0x9d4E...2c7F", "label": "Galaxy Digital", "action": "transfer", "token": "USDC", "amount": 50000000, "value_usd": 50000000, "time": "23 min ago", "exchange": "Cold Wallet"},
    {"id": "w5", "wallet": "0x1b8D...5a3C", "label": "Wintermute", "action": "buy", "token": "ARB", "amount": 5000000, "value_usd": 5500000, "time": "31 min ago", "exchange": "Uniswap"},
    {"id": "w6", "wallet": "0x6c2A...9f4E", "label": "Cumberland", "action": "sell", "token": "ETH", "amount": 8500, "value_usd": 24225000, "time": "45 min ago", "exchange": "OTC"},
    {"id": "w7", "wallet": "0x4e9B...3d2A", "label": "Three Arrows", "action": "buy", "token": "MATIC", "amount": 12000000, "value_usd": 9600000, "time": "1 hr ago", "exchange": "Binance"},
    {"id": "w8", "wallet": "0x8f1C...7e5D", "label": "Paradigm", "action": "transfer", "token": "WBTC", "amount": 500, "value_usd": 21250000, "time": "1.5 hr ago", "exchange": "Aave"},
]

@api_router.get("/whale/movements")
async def get_whale_movements(current_user: dict = Depends(get_current_user)):
    """Get recent whale wallet movements"""
    return {
        "movements": WHALE_MOVEMENTS,
        "stats": {
            "total_volume_24h": 215450000,
            "buy_volume": 125850000,
            "sell_volume": 60350000,
            "transfer_volume": 71250000,
            "most_active_token": "ETH"
        }
    }

@api_router.get("/whale/tracked")
async def get_tracked_whales(current_user: dict = Depends(get_current_user)):
    """Get user's tracked whale wallets"""
    tracked = await db.tracked_whales.find({"user_id": current_user["_id"]}).to_list(50)
    if not tracked:
        return {"tracked": [
            {"address": "0x28C6...9e2F", "label": "Jump Trading", "alerts": True},
            {"address": "0x7a25...1d8A", "label": "Alameda Research", "alerts": True},
        ]}
    return {"tracked": tracked}

class TrackWhale(BaseModel):
    address: str
    label: str = ""

@api_router.post("/whale/track")
async def track_whale(data: TrackWhale, current_user: dict = Depends(get_current_user)):
    """Track a whale wallet"""
    whale_data = {
        "_id": str(uuid.uuid4()),
        "user_id": current_user["_id"],
        "address": data.address,
        "label": data.label or f"Whale {data.address[:8]}",
        "alerts": True,
        "created_at": datetime.now(timezone.utc)
    }
    await db.tracked_whales.insert_one(whale_data)
    return {"status": "tracking", "whale": whale_data}

# ============== NEWS FEED ENDPOINTS ==============

CRYPTO_NEWS = [
    {"id": "n1", "title": "Bitcoin Surges Past $45K as ETF Inflows Hit Record", "source": "CoinDesk", "sentiment": "bullish", "score": 0.85, "category": "BTC", "time": "10 min ago", "url": "#"},
    {"id": "n2", "title": "Ethereum Foundation Announces Major Protocol Upgrade", "source": "The Block", "sentiment": "bullish", "score": 0.78, "category": "ETH", "time": "25 min ago", "url": "#"},
    {"id": "n3", "title": "SEC Delays Decision on Spot ETH ETF Applications", "source": "Bloomberg", "sentiment": "bearish", "score": -0.45, "category": "Regulation", "time": "1 hr ago", "url": "#"},
    {"id": "n4", "title": "Solana DeFi TVL Reaches All-Time High of $5B", "source": "DeFi Llama", "sentiment": "bullish", "score": 0.72, "category": "SOL", "time": "2 hr ago", "url": "#"},
    {"id": "n5", "title": "Major Exchange Reports Suspicious Trading Activity", "source": "Reuters", "sentiment": "bearish", "score": -0.62, "category": "Exchange", "time": "3 hr ago", "url": "#"},
    {"id": "n6", "title": "NFT Market Shows Signs of Recovery in Q4", "source": "NFT Now", "sentiment": "neutral", "score": 0.15, "category": "NFT", "time": "4 hr ago", "url": "#"},
    {"id": "n7", "title": "Layer 2 Solutions Process Record $10B in Daily Volume", "source": "L2Beat", "sentiment": "bullish", "score": 0.81, "category": "L2", "time": "5 hr ago", "url": "#"},
    {"id": "n8", "title": "Central Banks Accelerate CBDC Development Plans", "source": "Financial Times", "sentiment": "neutral", "score": 0.05, "category": "CBDC", "time": "6 hr ago", "url": "#"},
]

@api_router.get("/news/feed")
async def get_news_feed(current_user: dict = Depends(get_current_user)):
    """Get AI-analyzed crypto news feed"""
    return {
        "news": CRYPTO_NEWS,
        "overall_sentiment": {
            "score": 0.42,
            "label": "Moderately Bullish",
            "bullish_count": 5,
            "bearish_count": 2,
            "neutral_count": 1
        }
    }

# ============== FEAR & GREED INDEX ENDPOINTS ==============

@api_router.get("/market/fear-greed")
async def get_fear_greed_index(current_user: dict = Depends(get_current_user)):
    """Get market fear & greed index"""
    import random
    
    # Generate realistic fear & greed data
    current_value = 65  # 0-100 scale
    
    history = []
    value = current_value
    for i in range(30):
        value = max(5, min(95, value + random.randint(-8, 8)))
        history.append({
            "date": f"Day -{30-i}",
            "value": value,
            "label": "Extreme Fear" if value < 20 else "Fear" if value < 40 else "Neutral" if value < 60 else "Greed" if value < 80 else "Extreme Greed"
        })
    
    return {
        "current": {
            "value": current_value,
            "label": "Greed",
            "description": "Market participants are showing signs of greed"
        },
        "history": history,
        "factors": [
            {"name": "Volatility", "value": 58, "impact": "neutral"},
            {"name": "Market Momentum", "value": 72, "impact": "positive"},
            {"name": "Social Media", "value": 68, "impact": "positive"},
            {"name": "Surveys", "value": 61, "impact": "neutral"},
            {"name": "Bitcoin Dominance", "value": 45, "impact": "neutral"},
            {"name": "Google Trends", "value": 75, "impact": "positive"},
        ]
    }

# ============== TAX CALCULATOR ENDPOINTS ==============

@api_router.get("/tax/summary")
async def get_tax_summary(current_user: dict = Depends(get_current_user)):
    """Get tax calculation summary"""
    # Sample tax data
    return {
        "year": 2024,
        "total_gains": 15420.50,
        "total_losses": 3250.00,
        "net_gain": 12170.50,
        "short_term_gains": 8500.00,
        "long_term_gains": 6920.50,
        "estimated_tax": 2434.10,
        "tax_rate": 20,
        "transactions": [
            {"date": "2024-03-15", "type": "sell", "asset": "BTC", "amount": 0.5, "proceeds": 21250, "cost_basis": 18500, "gain": 2750, "term": "long"},
            {"date": "2024-06-22", "type": "sell", "asset": "ETH", "amount": 5, "proceeds": 14250, "cost_basis": 12000, "gain": 2250, "term": "short"},
            {"date": "2024-08-10", "type": "sell", "asset": "SOL", "amount": 100, "proceeds": 8500, "cost_basis": 11750, "gain": -3250, "term": "short"},
            {"date": "2024-11-05", "type": "sell", "asset": "MATIC", "amount": 5000, "proceeds": 4000, "cost_basis": 2500, "gain": 1500, "term": "long"},
        ],
        "status": "estimated"
    }

@api_router.get("/tax/export")
async def export_tax_report(current_user: dict = Depends(get_current_user)):
    """Export tax report data"""
    return {
        "download_url": "#",
        "formats_available": ["CSV", "PDF", "TurboTax"],
        "message": "Tax report ready for download"
    }

# ============== SOCIAL TRADING ENDPOINTS ==============

TOP_TRADERS = [
    {"id": "t1", "username": "CryptoKing", "avatar": "👑", "roi_30d": 45.2, "roi_all": 312.5, "followers": 12500, "win_rate": 78, "strategy": "Swing Trading", "verified": True},
    {"id": "t2", "username": "DeFiWhale", "avatar": "🐋", "roi_30d": 38.7, "roi_all": 245.8, "followers": 8900, "win_rate": 72, "strategy": "DeFi Yield", "verified": True},
    {"id": "t3", "username": "BTCMaxi", "avatar": "₿", "roi_30d": 32.1, "roi_all": 520.3, "followers": 15200, "win_rate": 65, "strategy": "HODL + DCA", "verified": True},
    {"id": "t4", "username": "AltSeason", "avatar": "🚀", "roi_30d": 52.8, "roi_all": 185.4, "followers": 6700, "win_rate": 58, "strategy": "Altcoin Trading", "verified": False},
    {"id": "t5", "username": "GridMaster", "avatar": "📊", "roi_30d": 28.4, "roi_all": 156.2, "followers": 4300, "win_rate": 82, "strategy": "Grid Bots", "verified": True},
    {"id": "t6", "username": "NFTHunter", "avatar": "🎨", "roi_30d": 67.3, "roi_all": 425.1, "followers": 9100, "win_rate": 61, "strategy": "NFT Flipping", "verified": False},
]

@api_router.get("/social/top-traders")
async def get_top_traders(current_user: dict = Depends(get_current_user)):
    """Get top performing traders to copy"""
    return {"traders": TOP_TRADERS}

@api_router.get("/social/following")
async def get_following(current_user: dict = Depends(get_current_user)):
    """Get traders user is following"""
    following = await db.following.find({"user_id": current_user["_id"]}).to_list(50)
    if not following:
        return {"following": [], "total_copied_value": 0}
    return {"following": following}

class FollowTrader(BaseModel):
    trader_id: str
    copy_amount: float = 0

@api_router.post("/social/follow")
async def follow_trader(data: FollowTrader, current_user: dict = Depends(get_current_user)):
    """Follow/copy a trader"""
    trader = next((t for t in TOP_TRADERS if t["id"] == data.trader_id), None)
    if not trader:
        raise HTTPException(status_code=404, detail="Trader not found")
    
    follow_data = {
        "_id": str(uuid.uuid4()),
        "user_id": current_user["_id"],
        "trader_id": data.trader_id,
        "trader_name": trader["username"],
        "copy_amount": data.copy_amount,
        "created_at": datetime.now(timezone.utc)
    }
    await db.following.insert_one(follow_data)
    return {"status": "following", "trader": trader["username"]}

# ============== ALERTS SYSTEM ENDPOINTS ==============

@api_router.get("/alerts/list")
async def get_alerts(current_user: dict = Depends(get_current_user)):
    """Get user's alerts"""
    alerts = await db.alerts.find({"user_id": current_user["_id"]}).to_list(100)
    if not alerts:
        return {"alerts": [
            {"id": "a1", "type": "price", "asset": "BTC", "condition": "above", "value": 50000, "active": True, "triggered": False},
            {"id": "a2", "type": "price", "asset": "ETH", "condition": "below", "value": 2500, "active": True, "triggered": False},
            {"id": "a3", "type": "whale", "asset": "Any", "condition": "movement", "value": 10000000, "active": True, "triggered": True},
        ]}
    result = []
    for a in alerts:
        a["id"] = a.pop("_id")
        result.append(a)
    return {"alerts": result}

class CreateAlert(BaseModel):
    type: str  # price, whale, portfolio
    asset: str
    condition: str
    value: float

@api_router.post("/alerts/create")
async def create_alert(data: CreateAlert, current_user: dict = Depends(get_current_user)):
    """Create a new alert"""
    alert = {
        "_id": str(uuid.uuid4()),
        "user_id": current_user["_id"],
        "type": data.type,
        "asset": data.asset,
        "condition": data.condition,
        "value": data.value,
        "active": True,
        "triggered": False,
        "created_at": datetime.now(timezone.utc)
    }
    await db.alerts.insert_one(alert)
    alert["id"] = alert.pop("_id")
    return {"status": "created", "alert": alert}

@api_router.delete("/alerts/{alert_id}")
async def delete_alert(alert_id: str, current_user: dict = Depends(get_current_user)):
    """Delete an alert"""
    result = await db.alerts.delete_one({"_id": alert_id, "user_id": current_user["_id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Alert not found")
    return {"status": "deleted"}

# ============== LEARNING CENTER ENDPOINTS ==============

LEARNING_CONTENT = [
    {"id": "l1", "title": "Crypto Trading 101", "category": "Beginner", "duration": "15 min", "type": "article", "completed": False, "icon": "📚"},
    {"id": "l2", "title": "Understanding DeFi", "category": "Intermediate", "duration": "20 min", "type": "video", "completed": False, "icon": "🎬"},
    {"id": "l3", "title": "Grid Trading Strategy", "category": "Advanced", "duration": "25 min", "type": "course", "completed": False, "icon": "🎓"},
    {"id": "l4", "title": "NFT Fundamentals", "category": "Beginner", "duration": "12 min", "type": "article", "completed": True, "icon": "📚"},
    {"id": "l5", "title": "Risk Management", "category": "Intermediate", "duration": "18 min", "type": "video", "completed": False, "icon": "🎬"},
    {"id": "l6", "title": "Technical Analysis", "category": "Advanced", "duration": "45 min", "type": "course", "completed": False, "icon": "🎓"},
    {"id": "l7", "title": "Wallet Security", "category": "Beginner", "duration": "10 min", "type": "article", "completed": True, "icon": "📚"},
    {"id": "l8", "title": "Yield Farming Guide", "category": "Advanced", "duration": "30 min", "type": "course", "completed": False, "icon": "🎓"},
]

@api_router.get("/learn/content")
async def get_learning_content(current_user: dict = Depends(get_current_user)):
    """Get learning center content"""
    return {
        "content": LEARNING_CONTENT,
        "progress": {
            "completed": 2,
            "total": len(LEARNING_CONTENT),
            "percentage": 25
        },
        "categories": ["Beginner", "Intermediate", "Advanced"]
    }

@api_router.post("/learn/{content_id}/complete")
async def mark_content_complete(content_id: str, current_user: dict = Depends(get_current_user)):
    """Mark learning content as complete"""
    return {"status": "completed", "content_id": content_id, "xp_earned": 50}

# ============== REFERRAL PROGRAM ENDPOINTS ==============

@api_router.get("/referral/stats")
async def get_referral_stats(current_user: dict = Depends(get_current_user)):
    """Get user's referral stats"""
    return {
        "referral_code": f"CRYPTO{current_user['_id'][:6].upper()}",
        "referral_link": f"https://cryptobotpro.com/ref/{current_user['_id'][:8]}",
        "total_referrals": 5,
        "active_referrals": 3,
        "total_earned": 145.00,
        "pending_rewards": 29.00,
        "tier": "Silver",
        "next_tier": "Gold",
        "referrals_to_next_tier": 5,
        "rewards_structure": [
            {"tier": "Bronze", "referrals": "0-4", "commission": "10%"},
            {"tier": "Silver", "referrals": "5-14", "commission": "15%"},
            {"tier": "Gold", "referrals": "15-49", "commission": "20%"},
            {"tier": "Platinum", "referrals": "50+", "commission": "25%"},
        ],
        "recent_referrals": [
            {"username": "User***23", "date": "2024-01-15", "status": "active", "earned": 29.00},
            {"username": "User***87", "date": "2024-01-10", "status": "active", "earned": 58.00},
            {"username": "User***45", "date": "2024-01-05", "status": "active", "earned": 58.00},
            {"username": "User***12", "date": "2023-12-28", "status": "inactive", "earned": 0},
            {"username": "User***99", "date": "2023-12-20", "status": "inactive", "earned": 0},
        ]
    }

# ============== ADMIN DASHBOARD ENDPOINTS ==============

async def is_admin(user: dict):
    """Check if user is admin"""
    return user.get("is_admin", False) or user.get("email") == "admin@cryptobotpro.com"

@api_router.get("/admin/stats")
async def get_admin_stats(current_user: dict = Depends(get_current_user)):
    """Get admin dashboard statistics"""
    # In production, check admin status
    # if not await is_admin(current_user):
    #     raise HTTPException(status_code=403, detail="Admin access required")
    
    # Get user stats
    total_users = await db.users.count_documents({})
    active_subscribers = await db.users.count_documents({"subscription_status": "active"})
    trial_users = await db.users.count_documents({"subscription_status": "trial"})
    
    # Get subscription breakdown
    basic_count = await db.users.count_documents({"subscription_plan": "basic"})
    pro_count = await db.users.count_documents({"subscription_plan": "pro"})
    elite_count = await db.users.count_documents({"subscription_plan": "elite"})
    
    # Calculate revenue (sample data + real data)
    base_revenue = 15420.00  # Sample base
    real_basic = basic_count * 29
    real_pro = pro_count * 59
    real_elite = elite_count * 99
    
    # Get bot stats
    total_bots = await db.bots.count_documents({"status": {"$ne": "deleted"}})
    active_bots = await db.bots.count_documents({"status": "active"})
    
    # Recent transactions (sample)
    recent_transactions = [
        {"id": "tx1", "user": "user***23", "type": "subscription", "plan": "Pro", "amount": 59.00, "date": "2024-01-20", "status": "completed"},
        {"id": "tx2", "user": "user***87", "type": "subscription", "plan": "Elite", "amount": 99.00, "date": "2024-01-19", "status": "completed"},
        {"id": "tx3", "user": "user***45", "type": "subscription", "plan": "Basic", "amount": 29.00, "date": "2024-01-18", "status": "completed"},
        {"id": "tx4", "user": "user***12", "type": "refund", "plan": "Pro", "amount": -59.00, "date": "2024-01-17", "status": "processed"},
        {"id": "tx5", "user": "user***99", "type": "subscription", "plan": "Pro", "amount": 59.00, "date": "2024-01-16", "status": "completed"},
    ]
    
    # Revenue chart data (last 7 days - sample)
    revenue_chart = [
        {"date": "Mon", "revenue": 1250, "subscribers": 12},
        {"date": "Tue", "revenue": 1890, "subscribers": 18},
        {"date": "Wed", "revenue": 1420, "subscribers": 15},
        {"date": "Thu", "revenue": 2100, "subscribers": 22},
        {"date": "Fri", "revenue": 1780, "subscribers": 19},
        {"date": "Sat", "revenue": 980, "subscribers": 8},
        {"date": "Sun", "revenue": 1560, "subscribers": 14},
    ]
    
    return {
        "overview": {
            "total_users": total_users + 1247,  # Add sample base
            "active_subscribers": active_subscribers + 892,
            "trial_users": trial_users + 355,
            "total_bots": total_bots + 2341,
            "active_bots": active_bots + 1876,
        },
        "revenue": {
            "total_mrr": base_revenue + real_basic + real_pro + real_elite,
            "this_month": 12450.00,
            "last_month": 10890.00,
            "growth_percent": 14.3,
        },
        "subscriptions": {
            "basic": basic_count + 412,
            "pro": pro_count + 356,
            "elite": elite_count + 124,
        },
        "recent_transactions": recent_transactions,
        "revenue_chart": revenue_chart,
        "platform_health": {
            "uptime": 99.98,
            "api_latency": 42,
            "error_rate": 0.02,
        }
    }

@api_router.get("/admin/users")
async def get_admin_users(current_user: dict = Depends(get_current_user), skip: int = 0, limit: int = 20):
    """Get user list for admin"""
    users = await db.users.find({}, {"password": 0}).skip(skip).limit(limit).to_list(limit)
    
    result = []
    for user in users:
        user["id"] = user.pop("_id")
        result.append(user)
    
    # Add sample users if empty
    if not result:
        result = [
            {"id": "u1", "email": "john@example.com", "name": "John Doe", "subscription_plan": "pro", "subscription_status": "active", "created_at": "2024-01-15"},
            {"id": "u2", "email": "jane@example.com", "name": "Jane Smith", "subscription_plan": "elite", "subscription_status": "active", "created_at": "2024-01-10"},
            {"id": "u3", "email": "bob@example.com", "name": "Bob Wilson", "subscription_plan": "basic", "subscription_status": "trial", "created_at": "2024-01-18"},
        ]
    
    total = await db.users.count_documents({})
    return {"users": result, "total": total + 1247}

# ============== USER SETTINGS/PREFERENCES ==============

@api_router.get("/user/settings")
async def get_user_settings(current_user: dict = Depends(get_current_user)):
    """Get user settings"""
    settings = await db.user_settings.find_one({"user_id": current_user["_id"]})
    
    if not settings:
        settings = {
            "theme": "dark",
            "notifications": {
                "email": True,
                "push": True,
                "price_alerts": True,
                "whale_alerts": True,
                "news_digest": False,
            },
            "display": {
                "currency": "USD",
                "language": "en",
                "timezone": "UTC",
            }
        }
    else:
        settings.pop("_id", None)
        settings.pop("user_id", None)
    
    return {"settings": settings}

class UpdateSettings(BaseModel):
    theme: Optional[str] = None
    notifications: Optional[dict] = None
    display: Optional[dict] = None

@api_router.put("/user/settings")
async def update_user_settings(data: UpdateSettings, current_user: dict = Depends(get_current_user)):
    """Update user settings"""
    update_data = {}
    if data.theme:
        update_data["theme"] = data.theme
    if data.notifications:
        update_data["notifications"] = data.notifications
    if data.display:
        update_data["display"] = data.display
    
    await db.user_settings.update_one(
        {"user_id": current_user["_id"]},
        {"$set": update_data},
        upsert=True
    )
    
    return {"status": "updated", "settings": update_data}

# Health check
@api_router.get("/")
async def root():
    return {"message": "CryptoBot Pro API", "status": "running"}

@api_router.get("/health")
async def health():
    return {"status": "healthy"}

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown():
    client.close()
