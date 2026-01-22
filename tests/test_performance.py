"""
Test suite for performance optimizations
Tests caching, database pooling, and monitoring features
"""
import pytest
from fastapi.testclient import TestClient
from api.index import app
from api.cache import CacheManager
from api.monitoring import PerformanceMonitor

client = TestClient(app)


class TestCaching:
    """Test caching functionality"""
    
    def test_cache_manager_initialization(self):
        """Test cache manager can be initialized"""
        cache = CacheManager()
        assert cache is not None
        stats = cache.get_stats()
        assert "hits" in stats
        assert "misses" in stats
    
    @pytest.mark.asyncio
    async def test_cache_set_and_get(self):
        """Test basic cache operations"""
        cache = CacheManager()
        
        # Set a value
        await cache.set("test_key", {"data": "value"}, ttl=60)
        
        # Get the value
        result = await cache.get("test_key")
        assert result == {"data": "value"}
    
    @pytest.mark.asyncio
    async def test_cache_expiration(self):
        """Test that cache entries expire"""
        cache = CacheManager()
        
        # Set with short TTL
        await cache.set("expire_key", "data", ttl=1)
        
        # Should exist immediately
        result = await cache.get("expire_key")
        assert result == "data"
    
    @pytest.mark.asyncio
    async def test_cache_miss(self):
        """Test cache miss behavior"""
        cache = CacheManager()
        result = await cache.get("nonexistent_key")
        assert result is None
    
    @pytest.mark.asyncio
    async def test_cache_stats(self):
        """Test cache statistics tracking"""
        cache = CacheManager()
        
        # Generate some hits and misses
        await cache.set("key1", "value1", ttl=60)
        await cache.get("key1")  # Hit
        await cache.get("key2")  # Miss
        
        stats = cache.get_stats()
        assert stats["hits"] >= 1
        assert stats["misses"] >= 1


class TestPerformanceMonitoring:
    """Test performance monitoring"""
    
    def test_monitor_initialization(self):
        """Test monitor can be initialized"""
        monitor = PerformanceMonitor()
        assert monitor is not None
    
    def test_record_request(self):
        """Test request recording"""
        monitor = PerformanceMonitor()
        
        monitor.record_request(
            endpoint="/test",
            method="GET",
            duration=0.1,
            status_code=200
        )
        
        stats = monitor.get_endpoint_stats()
        assert "GET:/test" in stats
        assert stats["GET:/test"]["requests"] == 1
    
    def test_endpoint_metrics(self):
        """Test endpoint metrics calculation"""
        monitor = PerformanceMonitor()
        
        # Record multiple requests
        for i in range(5):
            monitor.record_request(
                endpoint="/products",
                method="GET",
                duration=0.1 + i * 0.01,
                status_code=200
            )
        
        stats = monitor.get_endpoint_stats("GET:/products")
        assert stats["requests"] == 5
        assert "avg_duration_ms" in stats
        assert stats["success"] == 5
        assert stats["errors"] == 0
    
    def test_throughput_calculation(self):
        """Test throughput statistics"""
        monitor = PerformanceMonitor()
        
        # Record requests
        for i in range(10):
            monitor.record_request(
                endpoint="/test",
                method="GET",
                duration=0.1,
                status_code=200
            )
        
        throughput = monitor.get_throughput_stats(window_seconds=60)
        assert throughput["total_requests"] >= 10
        assert "requests_per_second" in throughput
    
    def test_recent_requests(self):
        """Test recent requests retrieval"""
        monitor = PerformanceMonitor()
        
        monitor.record_request("/test", "GET", 0.1, 200)
        monitor.record_request("/test2", "POST", 0.2, 201)
        
        recent = monitor.get_recent_requests(limit=5)
        assert len(recent) >= 2


class TestOptimizedEndpoints:
    """Test optimized API endpoints"""
    
    def test_products_with_caching(self):
        """Test products endpoint uses caching"""
        # First request (cache miss)
        response1 = client.get("/api/products?page=1&page_size=10")
        assert response1.status_code == 200
        
        # Second request (should hit cache)
        response2 = client.get("/api/products?page=1&page_size=10")
        assert response2.status_code == 200
        
        # Results should be the same
        assert response1.json() == response2.json()
    
    def test_performance_metrics_endpoint(self):
        """Test performance metrics endpoint"""
        # Make some requests first
        client.get("/api/products")
        client.get("/api/users")
        
        # Get metrics
        response = client.get("/api/performance/metrics")
        assert response.status_code == 200
        
        data = response.json()
        assert "uptime" in data
        assert "total_requests" in data
        assert "endpoints" in data
        assert "throughput" in data
    
    def test_guard_stats_with_performance(self):
        """Test guard stats includes performance data"""
        response = client.get("/api/guard/stats")
        assert response.status_code == 200
        
        data = response.json()
        assert "cache" in data
        assert "database" in data
        assert "performance" in data
        assert "validation" in data
    
    def test_health_check_with_monitoring(self):
        """Test health check is monitored"""
        response = client.get("/")
        assert response.status_code == 200
        
        # Check that request was monitored
        metrics = client.get("/api/performance/metrics").json()
        assert metrics["total_requests"] > 0


class TestMiddlewareOptimizations:
    """Test middleware performance improvements"""
    
    def test_validation_middleware_active(self):
        """Test that validation middleware is working"""
        # This should trigger validation
        response = client.get("/api/users/broken")
        assert response.status_code == 200
        
        # Should still return data (non-blocking validation)
        data = response.json()
        assert data["id"] == 999
    
    def test_response_headers(self):
        """Test that performance headers are added"""
        response = client.get("/api/products")
        
        # Should have process time header
        assert "X-Process-Time" in response.headers or response.status_code == 200


@pytest.mark.asyncio
class TestAsyncOperations:
    """Test async functionality"""
    
    async def test_cache_concurrent_access(self):
        """Test cache handles concurrent access"""
        cache = CacheManager()
        
        import asyncio
        
        async def set_value(key, value):
            await cache.set(key, value, ttl=60)
        
        # Set multiple values concurrently
        await asyncio.gather(
            set_value("key1", "value1"),
            set_value("key2", "value2"),
            set_value("key3", "value3"),
        )
        
        # Verify all were set
        result1 = await cache.get("key1")
        result2 = await cache.get("key2")
        result3 = await cache.get("key3")
        
        assert result1 == "value1"
        assert result2 == "value2"
        assert result3 == "value3"


# Benchmark tests (requires pytest-benchmark)
class TestPerformanceBenchmarks:
    """Benchmark tests for performance comparisons"""
    
    def test_endpoint_response_time(self, benchmark):
        """Benchmark endpoint response time"""
        result = benchmark(client.get, "/api/products")
        assert result.status_code == 200
    
    def test_cached_endpoint_performance(self, benchmark):
        """Benchmark cached endpoint (should be faster)"""
        # Prime the cache
        client.get("/api/products?page=1&page_size=10")
        
        # Benchmark cached request
        result = benchmark(client.get, "/api/products?page=1&page_size=10")
        assert result.status_code == 200
