"""
CryptoBot Pro Backend API Tests
Tests for: Auth, User Profile, Dashboard, Bots, Exchange, Plans
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test user credentials
TEST_EMAIL = f"test_{uuid.uuid4().hex[:8]}@example.com"
TEST_PASSWORD = "password123"
TEST_NAME = "Test User"

class TestHealthEndpoints:
    """Health check endpoint tests"""
    
    def test_api_root(self):
        """Test API root endpoint"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "running"
        assert "CryptoBot Pro API" in data["message"]
    
    def test_health_check(self):
        """Test health endpoint"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


class TestAuthEndpoints:
    """Authentication endpoint tests"""
    
    def test_register_success(self):
        """Test user registration"""
        email = f"test_{uuid.uuid4().hex[:8]}@example.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": TEST_PASSWORD,
            "name": TEST_NAME
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert len(data["access_token"]) > 0
    
    def test_register_duplicate_email(self):
        """Test registration with duplicate email fails"""
        email = f"test_{uuid.uuid4().hex[:8]}@example.com"
        # First registration
        requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": TEST_PASSWORD,
            "name": TEST_NAME
        })
        # Second registration with same email
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": TEST_PASSWORD,
            "name": TEST_NAME
        })
        assert response.status_code == 400
        data = response.json()
        assert "already registered" in data["detail"].lower()
    
    def test_login_success(self):
        """Test user login"""
        # First register
        email = f"test_{uuid.uuid4().hex[:8]}@example.com"
        requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": TEST_PASSWORD,
            "name": TEST_NAME
        })
        # Then login
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": email,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
    
    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "nonexistent@example.com",
            "password": "wrongpassword"
        })
        assert response.status_code == 401
        data = response.json()
        assert "invalid" in data["detail"].lower()


class TestUserProfile:
    """User profile endpoint tests"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        email = f"test_{uuid.uuid4().hex[:8]}@example.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": TEST_PASSWORD,
            "name": TEST_NAME
        })
        return response.json()["access_token"]
    
    def test_get_profile_authenticated(self, auth_token):
        """Test getting user profile with valid token"""
        response = requests.get(f"{BASE_URL}/api/user/profile", headers={
            "Authorization": f"Bearer {auth_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "email" in data
        assert "name" in data
        assert "subscription_status" in data
        assert "subscription_plan" in data
        assert data["subscription_status"] == "trial"
        assert data["subscription_plan"] == "trial"
    
    def test_get_profile_unauthenticated(self):
        """Test getting profile without token fails"""
        response = requests.get(f"{BASE_URL}/api/user/profile")
        assert response.status_code == 401


class TestDashboardStats:
    """Dashboard stats endpoint tests"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        email = f"test_{uuid.uuid4().hex[:8]}@example.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": TEST_PASSWORD,
            "name": TEST_NAME
        })
        return response.json()["access_token"]
    
    def test_get_dashboard_stats(self, auth_token):
        """Test getting dashboard stats"""
        response = requests.get(f"{BASE_URL}/api/dashboard/stats", headers={
            "Authorization": f"Bearer {auth_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert "total_profit" in data
        assert "total_investment" in data
        assert "active_bots" in data
        assert "total_bots" in data
        assert "total_trades" in data
        assert "profit_percent" in data
        # New user should have 0 values
        assert data["total_profit"] == 0
        assert data["active_bots"] == 0
    
    def test_dashboard_stats_unauthenticated(self):
        """Test dashboard stats without token fails"""
        response = requests.get(f"{BASE_URL}/api/dashboard/stats")
        assert response.status_code == 401


class TestPlansEndpoint:
    """Plans endpoint tests"""
    
    def test_get_plans(self):
        """Test getting subscription plans"""
        response = requests.get(f"{BASE_URL}/api/plans")
        assert response.status_code == 200
        data = response.json()
        assert "plans" in data
        plans = data["plans"]
        # Check all 3 plans exist
        assert "basic" in plans
        assert "pro" in plans
        assert "elite" in plans
        # Check plan structure
        assert plans["basic"]["price"] == 29.00
        assert plans["pro"]["price"] == 59.00
        assert plans["elite"]["price"] == 99.00
        # Check features exist
        assert "features" in plans["basic"]
        assert "bot_limit" in plans["basic"]


class TestBotsEndpoints:
    """Bot management endpoint tests"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        email = f"test_{uuid.uuid4().hex[:8]}@example.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": TEST_PASSWORD,
            "name": TEST_NAME
        })
        return response.json()["access_token"]
    
    def test_list_bots_empty(self, auth_token):
        """Test listing bots for new user (empty)"""
        response = requests.get(f"{BASE_URL}/api/bots/list", headers={
            "Authorization": f"Bearer {auth_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert "bots" in data
        assert isinstance(data["bots"], list)
        assert len(data["bots"]) == 0
    
    def test_create_bot_without_exchange(self, auth_token):
        """Test creating bot without exchange connection fails"""
        response = requests.post(f"{BASE_URL}/api/bots/create", 
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "name": "Test Bot",
                "strategy": "grid",
                "symbol": "BTC/USDT",
                "investment": 100.0,
                "config": {}
            }
        )
        assert response.status_code == 400
        data = response.json()
        assert "exchange" in data["detail"].lower()
    
    def test_bots_list_unauthenticated(self):
        """Test listing bots without token fails"""
        response = requests.get(f"{BASE_URL}/api/bots/list")
        assert response.status_code == 401


class TestExchangeEndpoints:
    """Exchange connection endpoint tests"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        email = f"test_{uuid.uuid4().hex[:8]}@example.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": TEST_PASSWORD,
            "name": TEST_NAME
        })
        return response.json()["access_token"]
    
    def test_exchange_status_not_connected(self, auth_token):
        """Test exchange status when not connected"""
        response = requests.get(f"{BASE_URL}/api/exchange/status", headers={
            "Authorization": f"Bearer {auth_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert data["connected"] == False
    
    def test_exchange_connect_invalid_keys(self, auth_token):
        """Test exchange connection with invalid API keys"""
        response = requests.post(f"{BASE_URL}/api/exchange/connect",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "exchange": "cryptocom",
                "api_key": "invalid_key",
                "api_secret": "invalid_secret"
            }
        )
        # Should fail with 400 due to invalid credentials
        assert response.status_code == 400
        data = response.json()
        assert "failed" in data["detail"].lower() or "error" in data["detail"].lower()
    
    def test_exchange_status_unauthenticated(self):
        """Test exchange status without token fails"""
        response = requests.get(f"{BASE_URL}/api/exchange/status")
        assert response.status_code == 401


class TestSubscriptionEndpoints:
    """Subscription/checkout endpoint tests"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        email = f"test_{uuid.uuid4().hex[:8]}@example.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": TEST_PASSWORD,
            "name": TEST_NAME
        })
        return response.json()["access_token"]
    
    def test_checkout_creates_session(self, auth_token):
        """Test checkout creates Stripe session"""
        response = requests.post(f"{BASE_URL}/api/subscription/checkout",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "plan": "basic",
                "origin_url": "https://autotrader-crypto-16.preview.emergentagent.com"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "url" in data
        assert "session_id" in data
        assert "stripe.com" in data["url"]
    
    def test_checkout_invalid_plan(self, auth_token):
        """Test checkout with invalid plan fails"""
        response = requests.post(f"{BASE_URL}/api/subscription/checkout",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "plan": "invalid_plan",
                "origin_url": "https://autotrader-crypto-16.preview.emergentagent.com"
            }
        )
        assert response.status_code == 400


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
