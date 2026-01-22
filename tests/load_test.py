"""
Load Testing Configuration using Locust
Run with: locust -f tests/load_test.py --host=http://localhost:8000
"""
from locust import HttpUser, task, between
import random


class APIUser(HttpUser):
    """
    Simulates a user making requests to the API
    """
    
    # Wait between 1-5 seconds between tasks
    wait_time = between(1, 5)
    
    def on_start(self):
        """Called when a simulated user starts"""
        print("Starting load test user...")
    
    @task(5)  # Weight: 5 (most common operation)
    def get_products(self):
        """Test GET /api/products endpoint"""
        page = random.randint(1, 3)
        self.client.get(f"/api/products?page={page}&page_size=10")
    
    @task(3)  # Weight: 3
    def get_single_product(self):
        """Test GET /api/products/{id} endpoint"""
        product_id = random.randint(1, 2)
        self.client.get(f"/api/products/{product_id}")
    
    @task(2)  # Weight: 2
    def get_users(self):
        """Test GET /api/users endpoint"""
        self.client.get("/api/users")
    
    @task(1)  # Weight: 1 (less common)
    def create_user(self):
        """Test POST /api/users endpoint"""
        user_data = {
            "username": f"testuser_{random.randint(1000, 9999)}",
            "email": f"test_{random.randint(1000, 9999)}@example.com",
            "password": "testpassword123"
        }
        self.client.post("/api/users", json=user_data)
    
    @task(1)
    def health_check(self):
        """Test health check endpoint"""
        self.client.get("/")
    
    @task(1)
    def get_stats(self):
        """Test statistics endpoint"""
        self.client.get("/api/guard/stats")
    
    @task(1)
    def get_performance_metrics(self):
        """Test performance metrics endpoint"""
        self.client.get("/api/performance/metrics")


class StressTestUser(HttpUser):
    """
    Aggressive stress test - no wait time between requests
    Use this to find breaking points
    """
    
    wait_time = between(0.1, 0.5)  # Very short wait
    
    @task
    def rapid_fire_products(self):
        """Rapidly hit the products endpoint"""
        self.client.get("/api/products")


class SpikeTestUser(HttpUser):
    """
    Simulates sudden traffic spikes
    """
    
    wait_time = between(0.5, 2)
    
    @task(10)
    def burst_requests(self):
        """Make burst of requests"""
        endpoints = [
            "/api/products",
            "/api/users",
            "/",
            "/api/guard/stats"
        ]
        
        for endpoint in endpoints:
            self.client.get(endpoint)


# Performance thresholds for monitoring
# Locust will track these automatically
PERFORMANCE_THRESHOLDS = {
    "max_response_time_ms": 500,  # 95th percentile should be under 500ms
    "max_error_rate": 0.01,       # Less than 1% errors
    "min_throughput_rps": 100     # At least 100 requests/second
}
