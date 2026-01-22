"""
Quick Start Guide for Performance-Optimized API
"""

# ============================================
# 1. INSTALL DEPENDENCIES
# ============================================
# Run in terminal:
# pip install -r requirements.txt

# ============================================
# 2. RUN THE APPLICATION
# ============================================
# Option A: Direct run
# python api/index.py

# Option B: With Uvicorn
# uvicorn api.index:app --reload --host 0.0.0.0 --port 8000

# ============================================
# 3. TEST THE OPTIMIZATIONS
# ============================================

# A. Test Basic Endpoints
# curl http://localhost:8000/
# curl http://localhost:8000/api/products
# curl http://localhost:8000/api/users

# B. Test Caching (run twice and compare speed)
# First call (slow - cache miss):
# curl -w "\nTime: %{time_total}s\n" http://localhost:8000/api/products

# Second call (fast - cache hit):
# curl -w "\nTime: %{time_total}s\n" http://localhost:8000/api/products

# C. Check Performance Metrics
# curl http://localhost:8000/api/performance/metrics | jq

# D. View All Stats
# curl http://localhost:8000/api/guard/stats | jq

# ============================================
# 4. RUN UNIT TESTS
# ============================================
# Run all tests:
# pytest tests/ -v

# Run performance tests only:
# pytest tests/test_performance.py -v

# Run with coverage:
# pytest tests/ --cov=api --cov-report=html

# ============================================
# 5. RUN LOAD TESTS
# ============================================

# Install locust:
# pip install locust

# Start load test with web UI:
# locust -f tests/load_test.py --host=http://localhost:8000
# Then open: http://localhost:8089

# Run headless load test (no UI):
# locust -f tests/load_test.py --headless --users 50 --spawn-rate 5 --run-time 2m --host=http://localhost:8000

# ============================================
# 6. MONITOR PERFORMANCE
# ============================================

# Watch cache hit rate:
# watch -n 1 'curl -s http://localhost:8000/api/guard/stats | jq .cache'

# Watch throughput:
# watch -n 1 'curl -s http://localhost:8000/api/performance/metrics | jq .throughput'

# Watch system resources:
# watch -n 1 'curl -s http://localhost:8000/api/performance/metrics | jq .system'

# ============================================
# 7. OPTIONAL: ENABLE REDIS
# ============================================

# Install Redis (Windows):
# 1. Download from: https://github.com/microsoftarchive/redis/releases
# 2. Run redis-server.exe

# Or use Docker:
# docker run -d -p 6379:6379 redis:alpine

# Set environment variable:
# $env:REDIS_URL = "redis://localhost:6379/0"

# Restart application to use Redis caching

# ============================================
# 8. BENCHMARKING
# ============================================

# Using Apache Bench:
# ab -n 1000 -c 10 http://localhost:8000/api/products

# Using wrk (if installed):
# wrk -t4 -c10 -d30s http://localhost:8000/api/products

# Using pytest-benchmark:
# pytest tests/test_performance.py --benchmark-only

# ============================================
# 9. VIEW DOCUMENTATION
# ============================================

# Open API docs:
# http://localhost:8000/docs

# Alternative docs:
# http://localhost:8000/redoc

# ============================================
# 10. KEY METRICS TO MONITOR
# ============================================

# Cache Hit Rate (Target: >70%)
# curl http://localhost:8000/api/guard/stats | jq .cache.hit_rate

# Response Time (Target: <500ms for p95)
# curl http://localhost:8000/api/performance/metrics | jq '.endpoints[] | .avg_duration_ms'

# Throughput (Target: >100 RPS)
# curl http://localhost:8000/api/performance/metrics | jq .throughput.requests_per_second

# Error Rate (Target: <1%)
# curl http://localhost:8000/api/performance/metrics | jq '.endpoints[] | .error_rate'

# ============================================
# TROUBLESHOOTING
# ============================================

# Issue: "Module not found" errors
# Solution: pip install -r requirements.txt

# Issue: Redis connection failed
# Solution: Either install Redis or ignore (will use in-memory cache)

# Issue: Port already in use
# Solution: Change port: uvicorn api.index:app --port 8001

# Issue: Tests failing
# Solution: Make sure app is not running, then: pytest tests/ -v

# ============================================
# PRODUCTION DEPLOYMENT
# ============================================

# 1. Set environment variables:
# export REDIS_URL="redis://your-redis:6379/0"
# export DATABASE_URL="postgresql://..."
# export ALERT_URL="https://your-webhook-url"
# export ENVIRONMENT="production"

# 2. Run with Gunicorn (multiple workers):
# gunicorn api.index:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000

# 3. Use process manager (systemd, supervisor, pm2)

# 4. Set up monitoring (Datadog, New Relic, etc.)

# 5. Enable CDN for static assets

# ============================================
# PERFORMANCE TESTING CHECKLIST
# ============================================
# [ ] Cache hit rate > 70%
# [ ] 95th percentile response time < 500ms
# [ ] Error rate < 1%
# [ ] CPU usage < 80% under load
# [ ] Memory stable (no leaks)
# [ ] Database connections < max_pool_size
# [ ] No connection timeouts
# [ ] Throughput > 100 RPS
