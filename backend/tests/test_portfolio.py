"""
Test Portfolio Aggregator API Endpoint
Tests the new /api/portfolio/aggregate endpoint
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://autotrader-crypto-16.preview.emergentagent.com').rstrip('/')

class TestPortfolioAggregate:
    """Portfolio Aggregator endpoint tests"""
    
    @pytest.fixture(scope="class")
    def test_user(self):
        """Create a test user and return auth token"""
        unique_email = f"TEST_portfolio_{uuid.uuid4().hex[:8]}@example.com"
        
        # Register new user
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": unique_email,
            "password": "testpass123",
            "name": "Portfolio Test User"
        })
        
        if response.status_code == 200:
            token = response.json().get("access_token")
            return {"token": token, "email": unique_email}
        else:
            pytest.skip(f"Could not create test user: {response.text}")
    
    def test_portfolio_aggregate_requires_auth(self):
        """Test that portfolio aggregate endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/portfolio/aggregate")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS - Portfolio aggregate requires authentication")
    
    def test_portfolio_aggregate_returns_data(self, test_user):
        """Test that portfolio aggregate returns correct data structure"""
        headers = {"Authorization": f"Bearer {test_user['token']}"}
        response = requests.get(f"{BASE_URL}/api/portfolio/aggregate", headers=headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify top-level fields
        assert "total_value" in data, "Missing total_value field"
        assert "total_profit" in data, "Missing total_profit field"
        assert "profit_percent" in data, "Missing profit_percent field"
        assert "breakdown" in data, "Missing breakdown field"
        assert "recent_activity" in data, "Missing recent_activity field"
        assert "performance_history" in data, "Missing performance_history field"
        assert "summary" in data, "Missing summary field"
        
        print(f"PASS - Portfolio aggregate returns all required fields")
        print(f"  Total Value: ${data['total_value']}")
        print(f"  Total Profit: ${data['total_profit']}")
        print(f"  Profit Percent: {data['profit_percent']}%")
    
    def test_portfolio_breakdown_structure(self, test_user):
        """Test that breakdown contains all 5 categories"""
        headers = {"Authorization": f"Bearer {test_user['token']}"}
        response = requests.get(f"{BASE_URL}/api/portfolio/aggregate", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        breakdown = data.get("breakdown", [])
        
        # Should have 5 categories
        assert len(breakdown) == 5, f"Expected 5 breakdown categories, got {len(breakdown)}"
        
        # Verify each category has required fields
        expected_categories = ["Trading Bots", "DeFi", "NFTs", "GameFi", "RWA"]
        actual_categories = [item["category"] for item in breakdown]
        
        for cat in expected_categories:
            assert cat in actual_categories, f"Missing category: {cat}"
        
        # Verify each breakdown item has required fields
        for item in breakdown:
            assert "category" in item, "Missing category in breakdown item"
            assert "value" in item, "Missing value in breakdown item"
            assert "profit" in item, "Missing profit in breakdown item"
            assert "icon" in item, "Missing icon in breakdown item"
            assert "color" in item, "Missing color in breakdown item"
            assert "items" in item, "Missing items count in breakdown item"
        
        print("PASS - Breakdown contains all 5 categories with correct structure")
        for item in breakdown:
            print(f"  {item['icon']} {item['category']}: ${item['value']} ({item['items']} items)")
    
    def test_portfolio_summary_structure(self, test_user):
        """Test that summary contains all quick stats"""
        headers = {"Authorization": f"Bearer {test_user['token']}"}
        response = requests.get(f"{BASE_URL}/api/portfolio/aggregate", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        summary = data.get("summary", {})
        
        # Verify summary fields
        assert "active_bots" in summary, "Missing active_bots in summary"
        assert "defi_positions" in summary, "Missing defi_positions in summary"
        assert "nft_owned" in summary, "Missing nft_owned in summary"
        assert "games_played" in summary, "Missing games_played in summary"
        assert "rwa_holdings" in summary, "Missing rwa_holdings in summary"
        
        print("PASS - Summary contains all quick stats")
        print(f"  Active Bots: {summary['active_bots']}")
        print(f"  DeFi Positions: {summary['defi_positions']}")
        print(f"  NFTs Owned: {summary['nft_owned']}")
        print(f"  Games Active: {summary['games_played']}")
        print(f"  RWA Holdings: {summary['rwa_holdings']}")
    
    def test_portfolio_recent_activity(self, test_user):
        """Test that recent activity has correct structure"""
        headers = {"Authorization": f"Bearer {test_user['token']}"}
        response = requests.get(f"{BASE_URL}/api/portfolio/aggregate", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        activity = data.get("recent_activity", [])
        
        # Should have activity items
        assert len(activity) > 0, "Expected at least one activity item"
        
        # Verify each activity item has required fields
        for item in activity:
            assert "type" in item, "Missing type in activity item"
            assert "description" in item, "Missing description in activity item"
            assert "time" in item, "Missing time in activity item"
            assert "value" in item, "Missing value in activity item"
        
        print(f"PASS - Recent activity has {len(activity)} items with correct structure")
        for item in activity:
            print(f"  [{item['type']}] {item['description']} - ${item['value']}")
    
    def test_portfolio_performance_history(self, test_user):
        """Test that performance history has 7 days of data"""
        headers = {"Authorization": f"Bearer {test_user['token']}"}
        response = requests.get(f"{BASE_URL}/api/portfolio/aggregate", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        history = data.get("performance_history", [])
        
        # Should have 7 days of history
        assert len(history) == 7, f"Expected 7 days of history, got {len(history)}"
        
        # Verify each history item has required fields
        for item in history:
            assert "date" in item, "Missing date in history item"
            assert "value" in item, "Missing value in history item"
        
        print(f"PASS - Performance history has 7 days of data")
        for item in history:
            print(f"  {item['date']}: ${item['value']:,.2f}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
