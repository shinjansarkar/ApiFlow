# Testing Guide - API Documentation Guard

## 🧪 Complete Testing Workflow

This guide walks you through testing every aspect of the API Documentation Guard system.

## Prerequisites

```bash
# Ensure server is running
python -m api.index

# Server should be at http://localhost:8000
```

## 1️⃣ Test Normal Operations (Should Pass)

### Test Health Check
```bash
curl http://localhost:8000/
```

**Expected Response:**
```json
{
  "status": "healthy",
  "timestamp": "2026-01-21T10:30:00.123456",
  "version": "1.0.0",
  "environment": "development"
}
```

**Validation:** ✅ Passes (matches HealthCheck model)

---

### Test Empty User List
```bash
curl http://localhost:8000/api/users
```

**Expected Response:**
```json
[]
```

**Validation:** ✅ Passes (empty list is valid)

---

### Test Create User
```bash
curl -X POST http://localhost:8000/api/users \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "securepass123"
  }'
```

**Expected Response:**
```json
{
  "id": 1,
  "username": "testuser",
  "email": "test@example.com",
  "role": "user",
  "is_active": true,
  "created_at": "2026-01-21T10:30:00.123456"
}
```

**Validation:** ✅ Passes (perfect match with User model)

---

### Test Get Created User
```bash
curl http://localhost:8000/api/users/1
```

**Expected Response:** User object  
**Validation:** ✅ Passes

---

### Test Products List
```bash
curl http://localhost:8000/api/products
```

**Expected Response:**
```json
{
  "products": [
    {
      "id": 1,
      "name": "Laptop",
      "description": "High-performance laptop",
      "price": 999.99,
      "stock": 15,
      "category": "Electronics",
      "is_available": true
    },
    ...
  ],
  "total": 2,
  "page": 1,
  "page_size": 10
}
```

**Validation:** ✅ Passes (matches ProductList model)

---

## 2️⃣ Test Schema Drift Detection (Should Trigger Alerts)

### Test 1: Missing Required Fields

```bash
curl http://localhost:8000/api/users/broken
```

**Expected Response:**
```json
{
  "id": 999,
  "username": "broken_user",
  "role": "admin",
  "is_active": true,
  "extra_field": "This shouldn't be here"
}
```

**What's Wrong:**
- ❌ Missing `email` (required field)
- ❌ Missing `created_at` (required field)
- ⚠️ Has `extra_field` (not in schema)

**Expected Behavior:**
1. ✅ User receives response (200 OK)
2. 🚨 Alert fires in background
3. 📊 Guard stats increment

**Check Alert Logs:**
```
✗ Schema drift detected at /api/users/broken
  Expected: User
  Errors: 2
```

**Alert Payload:**
```json
{
  "type": "SCHEMA_DRIFT_DETECTED",
  "route": "/api/users/broken",
  "expected_model": "User",
  "validation_errors": [
    {
      "type": "missing",
      "loc": ["email"],
      "msg": "Field required",
      "input": {...}
    },
    {
      "type": "missing",
      "loc": ["created_at"],
      "msg": "Field required",
      "input": {...}
    }
  ],
  "response_sample": {...},
  "timestamp": "2026-01-21T10:30:00",
  "severity": "HIGH"
}
```

---

### Test 2: Missing Critical Field (price)

```bash
curl http://localhost:8000/api/products/drift-test
```

**Expected Response:**
```json
{
  "id": 999,
  "name": "Mystery Product",
  "description": "Something",
  "stock": 10,
  "category": "Unknown",
  "is_available": true,
  "discount": 0.15
}
```

**What's Wrong:**
- ❌ Missing `price` (required, must be > 0)
- ⚠️ Has `discount` (not in schema)

**Expected Behavior:**
1. ✅ Response delivered
2. 🚨 Alert: "price field required"

---

### Test 3: Type Validation Error

```bash
curl http://localhost:8000/api/test/null-values
```

**Expected Response:**
```json
{
  "id": 123,
  "name": null,
  "description": "A product",
  "price": 49.99,
  "stock": 5,
  "category": "Test",
  "is_available": true
}
```

**What's Wrong:**
- ❌ `name` is `null` but should be `string`

**Expected Alert:**
```json
{
  "validation_errors": [
    {
      "type": "string_type",
      "loc": ["name"],
      "msg": "Input should be a valid string",
      "input": null
    }
  ]
}
```

---

## 3️⃣ Test Statistics & Monitoring

### Get Guard Statistics

```bash
curl http://localhost:8000/api/guard/stats
```

**Expected Response:**
```json
{
  "total_failures": 3,
  "failures": [
    {
      "route": "/api/users/broken",
      "model": "User",
      "error_count": 2,
      "timestamp": "2026-01-21T10:30:00"
    },
    {
      "route": "/api/products/drift-test",
      "model": "Product",
      "error_count": 1,
      "timestamp": "2026-01-21T10:31:00"
    },
    {
      "route": "/api/test/null-values",
      "model": "Product",
      "error_count": 1,
      "timestamp": "2026-01-21T10:32:00"
    }
  ]
}
```

---

## 4️⃣ Test Alert Delivery

### Option A: Test with Mock Server

Create a simple mock server to catch alerts:

```python
# mock_alert_server.py
from http.server import HTTPServer, BaseHTTPRequestHandler
import json

class AlertHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        alert = json.loads(post_data)
        
        print("\n" + "="*60)
        print("🚨 ALERT RECEIVED")
        print("="*60)
        print(f"Route: {alert['route']}")
        print(f"Model: {alert['expected_model']}")
        print(f"Errors: {len(alert['validation_errors'])}")
        print(f"Details: {json.dumps(alert['validation_errors'], indent=2)}")
        print("="*60 + "\n")
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({"success": True}).encode())

if __name__ == '__main__':
    server = HTTPServer(('localhost', 3000), AlertHandler)
    print("Mock alert server running on http://localhost:3000")
    server.serve_forever()
```

Run it:
```bash
python mock_alert_server.py
```

### Option B: Test with Real Webhooks

1. **Slack:**
   - Create test workspace
   - Set up webhook
   - Add to `.env`: `SLACK_WEBHOOK_URL=...`
   - Trigger drift endpoint
   - Check Slack channel

2. **Discord:**
   - Create test server
   - Add webhook
   - Set `DISCORD_WEBHOOK_URL=...`
   - Trigger drift endpoint
   - Check Discord channel

---

## 5️⃣ Automated Testing with pytest

### Install Test Dependencies
```bash
pip install pytest pytest-asyncio httpx
```

### Run Tests
```bash
# Run all tests
pytest tests/

# Run with verbose output
pytest tests/ -v

# Run specific test
pytest tests/test_api.py::TestSchemaDrift

# Run with coverage
pytest tests/ --cov=api --cov-report=html
```

### Expected Output
```
tests/test_api.py::TestHealthCheck::test_root_endpoint PASSED
tests/test_api.py::TestUsers::test_get_users_empty PASSED
tests/test_api.py::TestUsers::test_create_user PASSED
tests/test_api.py::TestUsers::test_broken_user_endpoint PASSED
tests/test_api.py::TestProducts::test_get_products PASSED
tests/test_api.py::TestProducts::test_drift_test_endpoint PASSED
tests/test_api.py::TestSchemaDrift::test_null_values_endpoint PASSED

========================== 7 passed in 0.45s ==========================
```

---

## 6️⃣ Load Testing

Test performance impact of middleware:

```bash
# Install Apache Bench
# Windows: Download from Apache website
# Mac: brew install httpd
# Linux: sudo apt install apache2-utils

# Test normal endpoint (1000 requests, 10 concurrent)
ab -n 1000 -c 10 http://localhost:8000/api/products

# Test drift endpoint
ab -n 1000 -c 10 http://localhost:8000/api/users/broken

# Compare response times
```

**Expected Results:**
- Normal endpoint: ~12ms avg
- With validation: ~18ms avg
- Overhead: ~6ms (acceptable)

---

## 7️⃣ Integration Testing Checklist

- [ ] Health check returns 200
- [ ] Can create user successfully
- [ ] Can retrieve created user
- [ ] Products list returns properly
- [ ] Broken endpoints return 200 (don't crash)
- [ ] Alerts fire for broken endpoints
- [ ] Alert payload has correct structure
- [ ] Statistics endpoint tracks failures
- [ ] Slack webhook receives formatted message
- [ ] Discord webhook receives embed
- [ ] Middleware doesn't block user responses
- [ ] Performance overhead is acceptable (<10ms)

---

## 8️⃣ Edge Cases to Test

### Empty Response
```python
@app.get("/empty", response_model=List[User])
async def empty_list():
    return []  # Should pass
```

### Null Response
```python
@app.get("/null", response_model=User)
async def null_user():
    return None  # Should fail
```

### Nested Validation
```python
class Order(BaseModel):
    id: int
    user: User  # Nested model
    items: List[Product]

@app.get("/order/{id}", response_model=Order)
async def get_order(id: int):
    return {...}  # Test nested validation
```

### Optional Fields
```python
class Product(BaseModel):
    id: int
    description: Optional[str] = None

# Should pass with None
return {"id": 1, "description": None}
```

---

## 9️⃣ Debugging Tips

### Enable Verbose Logging

In `api/index.py`:
```python
import logging

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

### Check Middleware Execution

Add print statements:
```python
async def dispatch(self, request: Request, call_next: Callable):
    print(f"🔍 Validating: {request.url.path}")
    response = await call_next(request)
    print(f"✅ Response status: {response.status_code}")
    # ... validation logic
```

### Test Without Middleware

Comment out in `api/index.py`:
```python
# app.add_middleware(...)  # Disabled for testing
```

Compare behavior with/without.

---

## 🎯 Success Criteria

Your API Guard is working correctly if:

1. ✅ All normal endpoints return 200
2. ✅ All broken endpoints return 200 (don't crash!)
3. ✅ Console shows "✗ Schema drift detected" for broken endpoints
4. ✅ Statistics endpoint shows failure count
5. ✅ Alerts reach your webhook/Slack/Discord
6. ✅ Performance overhead < 10ms
7. ✅ No errors in server logs
8. ✅ All pytest tests pass

---

## 📊 Test Report Template

```markdown
## Test Results - API Documentation Guard

**Date:** 2026-01-21
**Environment:** Local Development
**Python Version:** 3.11

### Functional Tests
- [x] Health check: PASS
- [x] User creation: PASS
- [x] Product list: PASS
- [x] Broken user endpoint: PASS (alert triggered)
- [x] Drift test endpoint: PASS (alert triggered)
- [x] Guard statistics: PASS

### Alert Delivery
- [x] Mock server: PASS (alerts received)
- [x] Slack webhook: PASS (messages formatted correctly)
- [ ] Discord webhook: NOT TESTED

### Performance
- Average response time (normal): 12ms
- Average response time (with guard): 18ms
- Overhead: 6ms (ACCEPTABLE)

### Issues Found
None

### Conclusion
✅ System fully operational
```

---

## 🚀 Next Steps

After successful testing:

1. Configure production webhooks
2. Deploy to Vercel
3. Monitor guard statistics
4. Set up automated tests in CI/CD
5. Document any schema changes
6. Train team on alert responses

Happy testing! 🎉
