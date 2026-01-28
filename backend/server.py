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
