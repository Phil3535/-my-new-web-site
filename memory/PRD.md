# CryptoBot Pro - Product Requirements Document

## Original Problem Statement
Build a crypto trading bot SaaS platform named "CryptoBot Pro" where users can subscribe to use automated crypto trading bots. The platform has been expanded to include Web3, NFT, GameFi, Real World Assets, and a unified Portfolio Aggregator to stand out from competitors.

## User Personas
- **Crypto Traders**: Users who want to automate their trading without actively monitoring markets
- **DeFi Enthusiasts**: Users interested in yield farming and DeFi protocols
- **NFT Collectors**: Users tracking NFT portfolios and trending collections
- **GameFi Players**: Users earning from play-to-earn games
- **RWA Investors**: Users interested in tokenized real-world assets

## Core Features

### 1. Portfolio Aggregator (NEW - Jan 28, 2026)
- **Unified dashboard** showing total crypto wealth across ALL modules
- Total portfolio value with 7-day performance chart
- Quick stats: Active Bots, DeFi Positions, NFTs, Games, RWA Holdings
- Portfolio breakdown by category with visual bars
- Asset allocation pie chart with percentages
- Recent activity feed across all modules

### 2. Trading Bots (Original)
- 3-tier subscription pricing ($29/$59/$99 per month)
- 7-day free trial for new users
- Strategies: Grid Trading, DCA, Trend Following
- Exchange Integration via ccxt library

### 3. Web3 Hub
- DeFi protocol browser with TVL and APY data
- Wallet connection (Ethereum, BSC, Solana, etc.)
- DeFi portfolio tracking with yield earnings

### 4. NFT Gallery
- NFT portfolio tracker with floor prices and rarity ranks
- Trending collections table with 24h volume
- Market stats (volume, sales, trends)

### 5. GameFi Center
- Play-to-earn earnings tracker
- Top GameFi projects with market data
- Community leaderboard

### 6. RWA Assets
- Tokenized real-world assets marketplace
- Category filters (Real Estate, Commodities, Bonds, Energy, Collectibles)
- Portfolio tracking with yield earnings

## Tech Stack
- **Frontend**: React with React Router
- **Backend**: FastAPI (Python)
- **Database**: MongoDB
- **Trading**: ccxt library
- **Payments**: Stripe (via emergentintegrations)
- **Authentication**: JWT-based

---

## What's Been Implemented ✅

### Phase 1 - MVP (Jan 21, 2026)
- [x] User Authentication (Register/Login with JWT)
- [x] Dashboard with stats
- [x] Bot Management (CRUD)
- [x] Exchange Connection
- [x] Stripe Checkout integration
- [x] Dark theme UI

### Phase 2 - Feature Expansion (Jan 28, 2026)
- [x] **Web3 Hub** - DeFi protocols, wallet connection, portfolio tracking
- [x] **NFT Gallery** - Portfolio, trending collections, market stats
- [x] **GameFi Center** - Earnings tracker, projects list, leaderboard
- [x] **RWA Assets** - Marketplace, category filters, portfolio
- [x] **Portfolio Aggregator** - Unified view of all crypto wealth

### Bug Fixes
- [x] Error message handling (XMLHttpRequest fix)

---

## Testing Status ✅
- **Backend API**: 100% pass rate
- **Frontend UI**: 100% - All pages functional
- **Test reports**: `/app/test_reports/iteration_5.json`

---

## API Endpoints

### Portfolio Aggregator
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/portfolio/aggregate` | GET | Unified portfolio view across all modules |

### Authentication
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/auth/register` | POST | User registration |
| `/api/auth/login` | POST | User login |

### Trading & Web3/NFT/GameFi/RWA
(See previous documentation)

---

## Sample Data Note
The new features (Web3, NFT, GameFi, RWA, Portfolio) currently use **SAMPLE DATA** for demonstration purposes. In production, these would connect to blockchain APIs.

---

## Prioritized Backlog

### P0 - Critical
- [ ] Bot Automation Script - Execute actual trades
- [ ] Real blockchain API integration

### P1 - High Priority
- [ ] Admin Dashboard
- [ ] Real NFT/DeFi API integration

### P2 - Medium Priority
- [ ] Backtesting feature
- [ ] More exchange support

---

## File Structure
```
/app
├── backend/
│   └── server.py          # FastAPI with all endpoints
├── frontend/
│   └── src/
│       ├── App.js         # React app with all pages
│       └── App.css        # Dark theme styles
├── test_reports/
│   └── iteration_5.json   # Latest test results
└── memory/
    └── PRD.md             # This file
```
