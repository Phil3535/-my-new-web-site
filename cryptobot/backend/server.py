from fastapi import FastAPI, APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime, timedelta
from passlib.context import CryptContext
import jwt
import stripe
import os
import uuid
import logging
from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Configuration
mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ.get('DB_NAME', 'cryptobot_pro')]

# Stripe
stripe.api_key = os.environ.get('STRIPE_SECRET_KEY')

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()
SECRET_KEY = os.environ.get('JWT_SECRET', 'change-this-secret-key')
ALGORITHM = "HS256"

# FastAPI App
app = FastAPI(title="CryptoBot Pro API")
api_router = APIRouter(prefix="/api")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Models
class UserRegister(BaseModel):
    username: str
    email: str
    password: str
    
    @validator('username')
    def validate_username(cls, v):
        if len(v) < 3:
            raise ValueError('Username must be at least 3 characters')
        return v.lower()

class UserLogin(BaseModel):
    username: str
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
    strategy: str  # grid, dca, trend
    symbol: str  # BTC/USDT
    investment: float
    config: dict  # Strategy-specific config

class SubscriptionCreate(BaseModel):
    plan: str  # basic, pro, elite
    payment_method_id: str

# Helper Functions
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=30)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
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

# Auth Endpoints
@api_router.post("/auth/register", response_model=Token)
async def register(user_data: UserRegister):
    # Check existing user
    existing = await db.users.find_one({"$or": [{"username": user_data.username}, {"email": user_data.email}]})
    if existing:
        raise HTTPException(status_code=400, detail="Username or email already exists")
    
    user_id = str(uuid.uuid4())
    hashed_password = pwd_context.hash(user_data.password)
    
    user = {
        "_id": user_id,
        "username": user_data.username,
        "email": user_data.email,
        "password": hashed_password,
        "subscription_status": "trial",
        "subscription_plan": "trial",
        "trial_ends": datetime.utcnow() + timedelta(days=7),
        "created_at": datetime.utcnow()
    }
    
    await db.users.insert_one(user)
    access_token = create_access_token(data={"sub": user_id})
    return Token(access_token=access_token)

@api_router.post("/auth/login", response_model=Token)
async def login(credentials: UserLogin):
    user = await db.users.find_one({"username": credentials.username})
    if not user or not pwd_context.verify(credentials.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    access_token = create_access_token(data={"sub": user["_id"]})
    return Token(access_token=access_token)

@api_router.get("/user/profile")
async def get_profile(current_user: dict = Depends(get_current_user)):
    return {
        "id": current_user["_id"],
        "username": current_user["username"],
        "email": current_user["email"],
        "subscription_status": current_user.get("subscription_status", "trial"),
        "subscription_plan": current_user.get("subscription_plan", "trial"),
        "trial_ends": current_user.get("trial_ends"),
        "created_at": current_user.get("created_at")
    }

# Exchange Connection
@api_router.post("/exchange/connect")
async def connect_exchange(connection: ExchangeConnect, current_user: dict = Depends(get_current_user)):
    from trading_engine import TradingEngine
    
    # Test connection
    try:
        engine = TradingEngine(connection.exchange, connection.api_key, connection.api_secret)
        balance = engine.get_balance()
        
        if not balance:
            raise HTTPException(status_code=400, detail="Failed to connect to exchange")
        
        # Save encrypted credentials
        exchange_data = {
            "_id": str(uuid.uuid4()),
            "user_id": current_user["_id"],
            "exchange": connection.exchange,
            "api_key": connection.api_key,  # TODO: Encrypt in production
            "api_secret": connection.api_secret,  # TODO: Encrypt in production
            "connected_at": datetime.utcnow(),
            "status": "active"
        }
        
        await db.exchanges.insert_one(exchange_data)
        
        return {
            "status": "connected",
            "exchange": connection.exchange,
            "balance": balance.get('total', {})
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Connection failed: {str(e)}")

@api_router.get("/exchange/balance")
async def get_balance(current_user: dict = Depends(get_current_user)):
    exchange_conn = await db.exchanges.find_one({"user_id": current_user["_id"], "status": "active"})
    if not exchange_conn:
        raise HTTPException(status_code=404, detail="No exchange connected")
    
    from trading_engine import TradingEngine
    engine = TradingEngine(exchange_conn["exchange"], exchange_conn["api_key"], exchange_conn["api_secret"])
    balance = engine.get_balance()
    
    return {"balance": balance.get('total', {})}

# Bot Management
@api_router.post("/bots/create")
async def create_bot(bot_data: BotCreate, current_user: dict = Depends(get_current_user)):
    # Check subscription limits
    plan = current_user.get("subscription_plan", "trial")
    user_bots = await db.bots.count_documents({"user_id": current_user["_id"], "status": "active"})
    
    limits = {"trial": 1, "basic": 1, "pro": 3, "elite": 999}
    if user_bots >= limits.get(plan, 1):
        raise HTTPException(status_code=403, detail=f"Bot limit reached for {plan} plan")
    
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
        "total_profit": 0,
        "trades_count": 0,
        "created_at": datetime.utcnow(),
        "last_run": None
    }
    
    await db.bots.insert_one(bot)
    return {"bot_id": bot_id, "status": "created"}

@api_router.get("/bots/list")
async def list_bots(current_user: dict = Depends(get_current_user)):
    bots = await db.bots.find({"user_id": current_user["_id"]}).to_list(100)
    return {"bots": bots}

@api_router.delete("/bots/{bot_id}")
async def delete_bot(bot_id: str, current_user: dict = Depends(get_current_user)):
    result = await db.bots.update_one(
        {"_id": bot_id, "user_id": current_user["_id"]},
        {"$set": {"status": "deleted"}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Bot not found")
    return {"status": "deleted"}

# Subscription
@api_router.post("/subscription/create")
async def create_subscription(sub_data: SubscriptionCreate, current_user: dict = Depends(get_current_user)):
    prices = {"basic": 2900, "pro": 5900, "elite": 9900}  # in cents
    
    try:
        # Create Stripe customer
        customer = stripe.Customer.create(
            email=current_user["email"],
            payment_method=sub_data.payment_method_id,
            invoice_settings={"default_payment_method": sub_data.payment_method_id}
        )
        
        # Create subscription
        subscription = stripe.Subscription.create(
            customer=customer.id,
            items=[{"price_data": {
                "currency": "usd",
                "product_data": {"name": f"CryptoBot Pro - {sub_data.plan.title()}"},
                "unit_amount": prices[sub_data.plan],
                "recurring": {"interval": "month"}
            }}]
        )
        
        # Update user
        await db.users.update_one(
            {"_id": current_user["_id"]},
            {"$set": {
                "subscription_status": "active",
                "subscription_plan": sub_data.plan,
                "stripe_customer_id": customer.id,
                "stripe_subscription_id": subscription.id
            }}
        )
        
        return {"status": "success", "subscription_id": subscription.id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.get("/")
async def root():
    return {"message": "CryptoBot Pro API - Smart Trading Automation"}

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
