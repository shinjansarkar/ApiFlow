# Performance Testing Guide

## Running Load Tests

### Using Locust (Recommended)

1. **Install Locust**:
```bash
pip install locust
```

2. **Run basic load test**:
```bash
locust -f tests/load_test.py --host=http://localhost:8000
```

3. **Open web UI**: http://localhost:8089

4. **Configure test**:
   - Users: Start with 10, scale to 100+
   - Spawn rate: 5 users per second
   - Run time: 5 minutes

### Test Scenarios

#### 1. Normal Load Test
Simulates typical user behavior:
```bash
locust -f tests/load_test.py --users 50 --spawn-rate 5 --run-time 5m --host=http://localhost:8000
```

#### 2. Stress Test
Find breaking points:
```bash
locust -f tests/load_test.py --users 500 --spawn-rate 10 --run-time 10m --host=http://localhost:8000
```

#### 3. Spike Test
Sudden traffic bursts:
```bash
locust -f tests/load_test.py --users 100 --spawn-rate 50 --run-time 3m --host=http://localhost:8000
```

## Alternative: K6 Load Testing

### Install K6
```bash
# Windows (Chocolatey)
choco install k6

# Or download from: https://k6.io/
```

### Create K6 test script (k6-test.js):
```javascript
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '30s', target: 20 },  // Ramp up
    { duration: '1m', target: 100 },  // Stay at peak
    { duration: '30s', target: 0 },   // Ramp down
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'], // 95% under 500ms
    http_req_failed: ['rate<0.01'],   // <1% errors
  },
};

export default function () {
  const BASE_URL = 'http://localhost:8000';
  
  // Test products endpoint
  let res = http.get(`${BASE_URL}/api/products`);
  check(res, { 'status is 200': (r) => r.status === 200 });
  
  sleep(1);
  
  // Test health check
  http.get(`${BASE_URL}/`);
  
  sleep(1);
}
```

### Run K6 test:
```bash
k6 run k6-test.js
```

## Using pytest-benchmark

For unit-level performance testing:

```bash
pip install pytest-benchmark
```

Create `tests/test_performance.py`:
```python
import pytest
from fastapi.testclient import TestClient
from api.index import app

client = TestClient(app)

def test_products_performance(benchmark):
    result = benchmark(client.get, "/api/products")
    assert result.status_code == 200

def test_cache_performance(benchmark):
    # First call (cache miss)
    benchmark(client.get, "/api/products?page=1")
```

Run with:
```bash
pytest tests/test_performance.py --benchmark-only
```

## Performance Metrics to Monitor

### Response Time Targets
- **Excellent**: < 100ms
- **Good**: 100-300ms
- **Acceptable**: 300-500ms
- **Slow**: > 500ms

### Throughput Targets
- **Minimum**: 100 requests/second
- **Good**: 500 requests/second
- **Excellent**: 1000+ requests/second

### Error Rate
- **Target**: < 0.1% (1 in 1000)
- **Maximum**: < 1% (1 in 100)

## Monitoring During Tests

### 1. Watch API Metrics
```bash
curl http://localhost:8000/api/performance/metrics
```

### 2. Monitor System Resources
```bash
# CPU and Memory
curl http://localhost:8000/api/guard/stats | jq .performance.system
```

### 3. Check Cache Hit Rate
```bash
curl http://localhost:8000/api/guard/stats | jq .cache
```

## Optimization Checklist

After running tests, optimize based on metrics:

- [ ] Cache hit rate > 70%
- [ ] 95th percentile < 500ms
- [ ] Error rate < 1%
- [ ] CPU usage < 80% under load
- [ ] Memory stable (no leaks)
- [ ] Database connections < max_pool_size
- [ ] No connection timeouts

## Common Performance Issues

### Issue: High Response Time
**Solutions**:
- Enable caching
- Optimize database queries
- Add indexes
- Use connection pooling

### Issue: Low Throughput
**Solutions**:
- Increase worker processes
- Use async/await
- Enable HTTP/2
- Scale horizontally

### Issue: Memory Growth
**Solutions**:
- Check for memory leaks
- Reduce cache size
- Clear old data
- Restart workers periodically

### Issue: Database Bottleneck
**Solutions**:
- Increase connection pool size
- Add read replicas
- Use caching layer
- Optimize queries

## Production Deployment Tips

1. **Enable Redis** for caching
2. **Use Gunicorn** with multiple workers:
   ```bash
   gunicorn api.index:app -w 4 -k uvicorn.workers.UvicornWorker
   ```
3. **Set resource limits** in environment
4. **Enable compression** for responses
5. **Use CDN** for static assets
6. **Monitor** with APM tools (Datadog, New Relic)

## Continuous Performance Testing

Add to CI/CD pipeline:
```yaml
# .github/workflows/performance.yml
name: Performance Tests
on: [pull_request]
jobs:
  load-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Run load test
        run: |
          pip install locust
          locust -f tests/load_test.py --headless --users 50 --spawn-rate 5 --run-time 2m
```
