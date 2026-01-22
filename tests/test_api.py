"""
Test suite for API Documentation Guard
Run with: pytest tests/
"""
import pytest
from fastapi.testclient import TestClient
from api.index import app

client = TestClient(app)


class TestHealthCheck:
    """Test health check endpoint"""
    
    def test_root_endpoint(self):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data


class TestUsers:
    """Test user endpoints"""
    
    def test_get_users_empty(self):
        response = client.get("/api/users")
        assert response.status_code == 200
        assert response.json() == []
    
    def test_create_user(self):
        user_data = {
            "username": "testuser",
            "email": "test@example.com",
            "password": "password123"
        }
        response = client.post("/api/users", json=user_data)
        assert response.status_code == 201
        data = response.json()
        assert data["username"] == "testuser"
        assert data["email"] == "test@example.com"
        assert "id" in data
        assert "created_at" in data
    
    def test_broken_user_endpoint(self):
        """Test that broken endpoint still returns data (doesn't crash)"""
        response = client.get("/api/users/broken")
        # Should return 200 even though validation fails
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == 999


class TestProducts:
    """Test product endpoints"""
    
    def test_get_products(self):
        response = client.get("/api/products")
        assert response.status_code == 200
        data = response.json()
        assert "products" in data
        assert "total" in data
        assert isinstance(data["products"], list)
    
    def test_get_single_product(self):
        response = client.get("/api/products/1")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == 1
        assert "name" in data
        assert "price" in data
    
    def test_product_not_found(self):
        response = client.get("/api/products/9999")
        assert response.status_code == 404
    
    def test_drift_test_endpoint(self):
        """Test that drift test endpoint still returns data"""
        response = client.get("/api/products/drift-test")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == 999


class TestSchemaDrift:
    """Test schema drift detection"""
    
    def test_null_values_endpoint(self):
        """Test endpoint with null where it shouldn't be"""
        response = client.get("/api/test/null-values")
        # Should complete request despite validation failure
        assert response.status_code == 200


class TestGuardStats:
    """Test guard statistics endpoint"""
    
    def test_get_stats(self):
        response = client.get("/api/guard/stats")
        assert response.status_code == 200
        # Stats structure depends on middleware implementation
