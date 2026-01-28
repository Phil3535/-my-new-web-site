"""
Test suite for CryptoBot Pro - New Feature Modules
Tests Web3 Hub, NFT Gallery, GameFi Center, and RWA Assets endpoints
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://autotrader-crypto-16.preview.emergentagent.com')

class TestSetup:
    """Setup fixtures for authenticated tests"""
    
    @pytest.fixture(scope="class")
    def api_client(self):
        """Shared requests session"""
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        return session
    
    @pytest.fixture(scope="class")
    def auth_token(self, api_client):
        """Get authentication token by registering a new test user"""
        test_email = f"test_newfeatures_{uuid.uuid4().hex[:8]}@example.com"
        response = api_client.post(f"{BASE_URL}/api/auth/register", json={
            "email": test_email,
            "password": "testpass123",
            "name": "Test User"
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        # If registration fails (user exists), try login
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@example.com",
            "password": "test123"
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Authentication failed - skipping authenticated tests")
    
    @pytest.fixture(scope="class")
    def authenticated_client(self, api_client, auth_token):
        """Session with auth header"""
        api_client.headers.update({"Authorization": f"Bearer {auth_token}"})
        return api_client


class TestHealthCheck(TestSetup):
    """Basic health check tests"""
    
    def test_api_health(self, api_client):
        """Test API health endpoint"""
        response = api_client.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print("PASS: API health check")
    
    def test_api_root(self, api_client):
        """Test API root endpoint"""
        response = api_client.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "CryptoBot Pro API" in data["message"]
        print("PASS: API root endpoint")


class TestWeb3Hub(TestSetup):
    """Web3 Hub endpoint tests"""
    
    def test_get_defi_protocols(self, authenticated_client):
        """Test GET /api/web3/protocols - returns DeFi protocols list"""
        response = authenticated_client.get(f"{BASE_URL}/api/web3/protocols")
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "protocols" in data
        assert isinstance(data["protocols"], list)
        assert len(data["protocols"]) > 0
        
        # Verify protocol data structure
        protocol = data["protocols"][0]
        assert "id" in protocol
        assert "name" in protocol
        assert "chain" in protocol
        assert "tvl" in protocol
        assert "apy" in protocol
        assert "category" in protocol
        
        print(f"PASS: GET /api/web3/protocols - returned {len(data['protocols'])} protocols")
    
    def test_get_web3_portfolio(self, authenticated_client):
        """Test GET /api/web3/portfolio - returns DeFi portfolio"""
        response = authenticated_client.get(f"{BASE_URL}/api/web3/portfolio")
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "total_value" in data
        assert "positions" in data
        assert "total_earned" in data
        assert isinstance(data["positions"], list)
        
        # Verify position data structure
        if len(data["positions"]) > 0:
            position = data["positions"][0]
            assert "protocol" in position
            assert "asset" in position
            assert "deposited" in position
            assert "apy" in position
            assert "earned" in position
        
        print(f"PASS: GET /api/web3/portfolio - total_value: ${data['total_value']}")
    
    def test_get_wallet_status(self, authenticated_client):
        """Test GET /api/web3/wallet/status - returns connected wallets"""
        response = authenticated_client.get(f"{BASE_URL}/api/web3/wallet/status")
        assert response.status_code == 200
        data = response.json()
        
        assert "wallets" in data
        assert isinstance(data["wallets"], list)
        
        print(f"PASS: GET /api/web3/wallet/status - {len(data['wallets'])} wallets connected")
    
    def test_connect_wallet(self, authenticated_client):
        """Test POST /api/web3/wallet/connect - connects a wallet"""
        test_address = "0x742d35Cc6634C0532925a3b844Bc9e7595f1e123"
        response = authenticated_client.post(f"{BASE_URL}/api/web3/wallet/connect", json={
            "address": test_address,
            "chain": "ethereum"
        })
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "connected"
        assert data["address"] == test_address
        
        print(f"PASS: POST /api/web3/wallet/connect - wallet connected")


class TestNFTGallery(TestSetup):
    """NFT Gallery endpoint tests"""
    
    def test_get_trending_nfts(self, authenticated_client):
        """Test GET /api/nft/trending - returns trending NFT collections"""
        response = authenticated_client.get(f"{BASE_URL}/api/nft/trending")
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "collections" in data
        assert isinstance(data["collections"], list)
        assert len(data["collections"]) > 0
        
        # Verify collection data structure
        collection = data["collections"][0]
        assert "id" in collection
        assert "name" in collection
        assert "floor" in collection
        assert "volume_24h" in collection
        assert "items" in collection
        assert "owners" in collection
        assert "chain" in collection
        
        print(f"PASS: GET /api/nft/trending - returned {len(data['collections'])} collections")
    
    def test_get_nft_portfolio(self, authenticated_client):
        """Test GET /api/nft/portfolio - returns user's NFT portfolio"""
        response = authenticated_client.get(f"{BASE_URL}/api/nft/portfolio")
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "total_value" in data or "nfts" in data
        
        if "nfts" in data:
            assert isinstance(data["nfts"], list)
            if len(data["nfts"]) > 0:
                nft = data["nfts"][0]
                assert "collection" in nft
                assert "token_id" in nft
                assert "floor" in nft
        
        print(f"PASS: GET /api/nft/portfolio - portfolio retrieved")
    
    def test_get_nft_market_stats(self, authenticated_client):
        """Test GET /api/nft/market-stats - returns NFT market statistics"""
        response = authenticated_client.get(f"{BASE_URL}/api/nft/market-stats")
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "total_volume_24h" in data
        assert "total_sales_24h" in data
        assert "avg_sale_price" in data
        assert "market_trend" in data
        
        print(f"PASS: GET /api/nft/market-stats - 24h volume: {data['total_volume_24h']} ETH")


class TestGameFi(TestSetup):
    """GameFi Center endpoint tests"""
    
    def test_get_gamefi_projects(self, authenticated_client):
        """Test GET /api/gamefi/projects - returns GameFi projects"""
        response = authenticated_client.get(f"{BASE_URL}/api/gamefi/projects")
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "projects" in data
        assert isinstance(data["projects"], list)
        assert len(data["projects"]) > 0
        
        # Verify project data structure
        project = data["projects"][0]
        assert "id" in project
        assert "name" in project
        assert "token" in project
        assert "price" in project
        assert "market_cap" in project
        assert "players_24h" in project
        assert "earnings_avg" in project
        assert "category" in project
        
        print(f"PASS: GET /api/gamefi/projects - returned {len(data['projects'])} projects")
    
    def test_get_gamefi_earnings(self, authenticated_client):
        """Test GET /api/gamefi/earnings - returns user's GameFi earnings"""
        response = authenticated_client.get(f"{BASE_URL}/api/gamefi/earnings")
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "total_earnings_usd" in data or "earnings" in data
        
        if "games" in data:
            assert isinstance(data["games"], list)
            if len(data["games"]) > 0:
                game = data["games"][0]
                assert "game" in game
                assert "token" in game
                assert "earned" in game
                assert "value_usd" in game
        
        print(f"PASS: GET /api/gamefi/earnings - earnings retrieved")
    
    def test_get_gamefi_leaderboard(self, authenticated_client):
        """Test GET /api/gamefi/leaderboard - returns earnings leaderboard"""
        response = authenticated_client.get(f"{BASE_URL}/api/gamefi/leaderboard")
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "leaderboard" in data
        assert isinstance(data["leaderboard"], list)
        assert len(data["leaderboard"]) > 0
        
        # Verify leaderboard entry structure
        entry = data["leaderboard"][0]
        assert "rank" in entry
        assert "player" in entry
        assert "earnings_usd" in entry
        assert "top_game" in entry
        
        # Verify user rank is included
        assert "user_rank" in data
        
        print(f"PASS: GET /api/gamefi/leaderboard - {len(data['leaderboard'])} entries, user rank: #{data['user_rank']}")


class TestRWAAssets(TestSetup):
    """RWA (Real World Assets) endpoint tests"""
    
    def test_get_rwa_assets(self, authenticated_client):
        """Test GET /api/rwa/assets - returns available RWA assets"""
        response = authenticated_client.get(f"{BASE_URL}/api/rwa/assets")
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "assets" in data
        assert isinstance(data["assets"], list)
        assert len(data["assets"]) > 0
        
        # Verify asset data structure
        asset = data["assets"][0]
        assert "id" in asset
        assert "name" in asset
        assert "type" in asset
        assert "token" in asset
        assert "price" in asset
        assert "yield" in asset
        assert "min_investment" in asset
        assert "total_value" in asset
        assert "status" in asset
        
        print(f"PASS: GET /api/rwa/assets - returned {len(data['assets'])} assets")
    
    def test_get_rwa_portfolio(self, authenticated_client):
        """Test GET /api/rwa/portfolio - returns user's RWA portfolio"""
        response = authenticated_client.get(f"{BASE_URL}/api/rwa/portfolio")
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "total_value" in data
        assert "total_yield" in data
        assert "holdings" in data
        assert isinstance(data["holdings"], list)
        
        if len(data["holdings"]) > 0:
            holding = data["holdings"][0]
            assert "asset" in holding
            assert "tokens" in holding
            assert "value" in holding
            assert "yield_earned" in holding
        
        print(f"PASS: GET /api/rwa/portfolio - total_value: ${data['total_value']}")
    
    def test_get_rwa_market_overview(self, authenticated_client):
        """Test GET /api/rwa/market-overview - returns RWA market overview"""
        response = authenticated_client.get(f"{BASE_URL}/api/rwa/market-overview")
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "total_market_cap" in data
        assert "total_assets" in data
        assert "avg_yield" in data
        assert "categories" in data
        assert "trending" in data
        
        # Verify categories structure
        assert isinstance(data["categories"], list)
        if len(data["categories"]) > 0:
            category = data["categories"][0]
            assert "name" in category
            assert "market_cap" in category
            assert "assets" in category
            assert "avg_yield" in category
        
        print(f"PASS: GET /api/rwa/market-overview - market cap: ${data['total_market_cap']:,}")


class TestAuthenticationRequired(TestSetup):
    """Test that new endpoints require authentication"""
    
    def test_web3_protocols_requires_auth(self, api_client):
        """Test that /api/web3/protocols requires authentication"""
        # Create a new session without auth
        session = requests.Session()
        response = session.get(f"{BASE_URL}/api/web3/protocols")
        assert response.status_code == 401
        print("PASS: /api/web3/protocols requires authentication")
    
    def test_nft_trending_requires_auth(self, api_client):
        """Test that /api/nft/trending requires authentication"""
        session = requests.Session()
        response = session.get(f"{BASE_URL}/api/nft/trending")
        assert response.status_code == 401
        print("PASS: /api/nft/trending requires authentication")
    
    def test_gamefi_projects_requires_auth(self, api_client):
        """Test that /api/gamefi/projects requires authentication"""
        session = requests.Session()
        response = session.get(f"{BASE_URL}/api/gamefi/projects")
        assert response.status_code == 401
        print("PASS: /api/gamefi/projects requires authentication")
    
    def test_rwa_assets_requires_auth(self, api_client):
        """Test that /api/rwa/assets requires authentication"""
        session = requests.Session()
        response = session.get(f"{BASE_URL}/api/rwa/assets")
        assert response.status_code == 401
        print("PASS: /api/rwa/assets requires authentication")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
