# CryptoBot Pro - Product Requirements Document

## Original Problem Statement
Build a crypto trading bot SaaS platform named "CryptoBot Pro" where users can subscribe to use automated crypto trading bots. The platform owner collects monthly subscription fees, and the bots should use smart, adaptive strategies.

## User Personas
- **Crypto Traders**: Users who want to automate their trading without actively monitoring markets
- **Passive Income Seekers**: Users looking for automated trading solutions

## Core Requirements
1. **Subscription Model**: 3-tier pricing ($29/$59/$99 per month)
2. **7-Day Free Trial**: All new users get a trial period
3. **Trading Strategies**: Grid Trading, DCA (Dollar-Cost Averaging), Trend Following
4. **Exchange Integration**: Start with Crypto.com (via ccxt library)
5. **Payment Gateway**: Stripe for subscription handling

## Tech Stack
- **Frontend**: React with React Router
- **Backend**: FastAPI (Python)
- **Database**: MongoDB
- **Trading**: ccxt library for exchange integration
- **Payments**: Stripe (via emergentintegrations)
- **Authentication**: JWT-based

---

## What's Been Implemented ✅

### Phase 1 - MVP (Completed: Jan 21, 2026)

#### Backend (`/app/backend/server.py`)
- [x] User Authentication (Register/Login with JWT)
- [x] User Profile endpoint
- [x] Dashboard Stats endpoint
- [x] Exchange Connection (connect/status/disconnect)
- [x] Bot Management (create/list/toggle/delete)
- [x] Subscription Plans endpoint
- [x] Stripe Checkout integration
- [x] Payment webhook handling

#### Frontend (`/app/frontend/src/App.js`)
- [x] Landing Page with hero, features, and stats
- [x] Auth Pages (Login/Register)
- [x] Dashboard with stats cards
- [x] Bots Page with create bot modal
- [x] Exchange Connection Page
- [x] Pricing Page with 3 tiers

#### Styling (`/app/frontend/src/App.css`)
- [x] Dark theme design
- [x] Responsive layout
- [x] Modern UI components

---

## Subscription Tiers

| Plan | Price | Bot Limit | Features |
|------|-------|-----------|----------|
| Basic | $29/mo | 1 bot | Grid Strategy, Email Support |
| Pro | $59/mo | 3 bots | All Strategies, Priority Support, Advanced Analytics |
| Elite | $99/mo | Unlimited | All Features, 24/7 Support, API Access, Custom Strategies |

---

## API Endpoints

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/api/auth/register` | POST | No | User registration |
| `/api/auth/login` | POST | No | User login |
| `/api/user/profile` | GET | Yes | Get user profile |
| `/api/dashboard/stats` | GET | Yes | Get trading stats |
| `/api/exchange/connect` | POST | Yes | Connect exchange |
| `/api/exchange/status` | GET | Yes | Check connection |
| `/api/exchange/disconnect` | DELETE | Yes | Disconnect exchange |
| `/api/bots/create` | POST | Yes | Create new bot |
| `/api/bots/list` | GET | Yes | List user's bots |
| `/api/bots/{id}/toggle` | PUT | Yes | Start/stop bot |
| `/api/bots/{id}` | DELETE | Yes | Delete bot |
| `/api/plans` | GET | No | Get subscription plans |
| `/api/subscription/checkout` | POST | Yes | Create Stripe checkout |
| `/api/subscription/status/{id}` | GET | Yes | Check payment status |
| `/api/webhook/stripe` | POST | No | Stripe webhook |

---

## Database Schema

### users
```json
{
  "_id": "uuid",
  "email": "string",
  "name": "string",
  "password": "hashed",
  "subscription_status": "trial|active|expired",
  "subscription_plan": "trial|basic|pro|elite",
  "bot_limit": "number",
  "trial_ends": "datetime",
  "created_at": "datetime"
}
```

### bots
```json
{
  "_id": "uuid",
  "user_id": "string",
  "name": "string",
  "strategy": "grid|dca|trend",
  "symbol": "string",
  "investment": "number",
  "config": "object",
  "status": "active|paused|deleted",
  "total_profit": "number",
  "trades_count": "number",
  "created_at": "datetime"
}
```

### exchanges
```json
{
  "_id": "uuid",
  "user_id": "string",
  "exchange": "string",
  "api_key": "string",
  "api_secret": "string",
  "status": "active",
  "connected_at": "datetime"
}
```

---

## Prioritized Backlog

### P0 - Critical (Must Have)
- [ ] Bot Automation Script - Background process to actually execute trades
- [ ] Secure API key encryption in database

### P1 - High Priority
- [ ] Admin Dashboard - View subscribers, revenue, platform status
- [ ] Email notifications for trades/alerts
- [ ] Subscription cancellation flow

### P2 - Medium Priority
- [ ] Backtesting feature - Test strategies on historical data
- [ ] Enhanced analytics - Performance charts, trade history
- [ ] More exchange support (Binance, Coinbase)

### P3 - Nice to Have
- [ ] Mobile app
- [ ] Social trading (copy successful traders)
- [ ] AI-powered strategy optimization

---

## Testing Status
- Backend API: 95% pass rate (18/19 tests)
- Frontend UI: 100% (all pages functional)
- Test file: `/app/tests/test_backend_api.py`

---

## Environment Variables

### Backend (`/app/backend/.env`)
```
MONGO_URL=mongodb://localhost:27017
DB_NAME=cryptobot_pro
JWT_SECRET=cryptobot-secret-key
STRIPE_API_KEY=sk_test_emergent
```

### Frontend (`/app/frontend/.env`)
```
REACT_APP_BACKEND_URL=https://autotrader-crypto-16.preview.emergentagent.com
```

---

## File Structure
```
/app
├── backend/
│   ├── server.py          # Main FastAPI server
│   ├── requirements.txt   # Python dependencies
│   └── .env              # Environment variables
├── frontend/
│   ├── src/
│   │   ├── App.js        # Main React app
│   │   ├── App.css       # Styles
│   │   └── index.css     # Global styles
│   └── .env              # Frontend config
├── tests/
│   └── test_backend_api.py  # API tests
└── memory/
    └── PRD.md            # This file
```
