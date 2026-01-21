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
