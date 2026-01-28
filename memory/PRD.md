# CryptoBot Pro - Product Requirements Document

## Original Problem Statement
Build a crypto trading bot SaaS platform named "CryptoBot Pro" where users can subscribe to use automated crypto trading bots. The platform has been expanded to include Web3, NFT, GameFi, and Real World Assets features to stand out from competitors.

## User Personas
- **Crypto Traders**: Users who want to automate their trading without actively monitoring markets
- **DeFi Enthusiasts**: Users interested in yield farming and DeFi protocols
- **NFT Collectors**: Users tracking NFT portfolios and trending collections
- **GameFi Players**: Users earning from play-to-earn games
- **RWA Investors**: Users interested in tokenized real-world assets

## Core Features

### 1. Trading Bots (Original)
- 3-tier subscription pricing ($29/$59/$99 per month)
- 7-day free trial for new users
- Strategies: Grid Trading, DCA, Trend Following
- Exchange Integration via ccxt library

### 2. Web3 Hub (NEW)
- DeFi protocol browser with TVL and APY data
- Wallet connection (Ethereum, BSC, Solana, etc.)
- DeFi portfolio tracking with yield earnings

### 3. NFT Gallery (NEW)
- NFT portfolio tracker with floor prices and rarity ranks
- Trending collections table with 24h volume
- Market stats (volume, sales, trends)

### 4. GameFi Center (NEW)
- Play-to-earn earnings tracker
- Top GameFi projects with market data
- Community leaderboard

### 5. RWA Assets (NEW)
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

### Bug Fixes
- [x] Error message handling (XMLHttpRequest fix)

---

## Testing Status ✅
- **Backend API**: 100% pass rate (19/19 tests)
- **Frontend UI**: 100% - All pages functional
- **Test reports**: `/app/test_reports/iteration_4.json`

---

## API Endpoints

### Authentication
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/auth/register` | POST | User registration |
| `/api/auth/login` | POST | User login |
| `/api/user/profile` | GET | Get user profile |

### Trading
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/bots/create` | POST | Create bot |
| `/api/bots/list` | GET | List bots |
| `/api/bots/{id}/toggle` | PUT | Start/stop bot |
| `/api/bots/{id}` | DELETE | Delete bot |
| `/api/exchange/connect` | POST | Connect exchange |

### Web3
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/web3/protocols` | GET | DeFi protocols list |
| `/api/web3/portfolio` | GET | DeFi portfolio |
| `/api/web3/wallet/connect` | POST | Connect wallet |
| `/api/web3/wallet/status` | GET | Wallet status |

### NFT
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/nft/trending` | GET | Trending collections |
| `/api/nft/portfolio` | GET | User NFT portfolio |
| `/api/nft/market-stats` | GET | Market statistics |

### GameFi
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/gamefi/projects` | GET | GameFi projects |
| `/api/gamefi/earnings` | GET | User earnings |
| `/api/gamefi/leaderboard` | GET | Top earners |

### RWA
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/rwa/assets` | GET | Available assets |
| `/api/rwa/portfolio` | GET | User holdings |
| `/api/rwa/market-overview` | GET | Market overview |

---

## Sample Data Note
The new features (Web3, NFT, GameFi, RWA) currently use **SAMPLE DATA** for demonstration purposes. In production, these would connect to:
- Blockchain APIs (Etherscan, Alchemy, etc.)
- NFT marketplaces (OpenSea, Blur, etc.)
- GameFi platforms (Axie, STEPN, etc.)
- RWA token protocols

---

## Prioritized Backlog

### P0 - Critical
- [ ] Bot Automation Script - Execute actual trades
- [ ] Real blockchain API integration

### P1 - High Priority
- [ ] Admin Dashboard
- [ ] Email notifications
- [ ] Real NFT API integration (OpenSea, etc.)

### P2 - Medium Priority
- [ ] Backtesting feature
- [ ] Real GameFi integrations
- [ ] More exchange support

### P3 - Nice to Have
- [ ] Mobile app
- [ ] Social trading
- [ ] AI strategy optimization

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
│   └── iteration_4.json   # Latest test results
└── memory/
    └── PRD.md             # This file
```
