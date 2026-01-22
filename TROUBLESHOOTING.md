# Troubleshooting Guide - API Documentation Guard

Common issues and their solutions.

## 🚨 Installation Issues

### Issue: `pip install` fails

**Symptoms:**
```
ERROR: Could not find a version that satisfies the requirement fastapi==0.109.0
```

**Solutions:**
1. Update pip:
   ```bash
   python -m pip install --upgrade pip
   ```

2. Check Python version (requires 3.10+):
   ```bash
   python --version
   ```

3. Try without version pinning:
   ```bash
   pip install fastapi uvicorn pydantic httpx
   ```

---

### Issue: Virtual environment not activating

**Windows:**
```bash
# If .bat doesn't work, try PowerShell
.\venv\Scripts\Activate.ps1

# If that fails, enable script execution
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**Unix/Mac:**
```bash
source venv/bin/activate
```

---

## 🚀 Server Issues

### Issue: Server won't start

**Symptoms:**
```
ModuleNotFoundError: No module named 'api'
```

**Solutions:**
1. Ensure you're in the project root directory:
   ```bash
   cd "c:\Home\code\Extension\projects\API automation"
   ```

2. Run with module syntax:
   ```bash
   python -m api.index
   ```

3. Or use uvicorn directly:
   ```bash
   uvicorn api.index:app --reload
   ```

---

### Issue: Port 8000 already in use

**Symptoms:**
```
ERROR: [Errno 10048] error while attempting to bind on address
```

**Solutions:**

**Windows:**
```powershell
# Find process using port 8000
netstat -ano | findstr :8000

# Kill the process (replace PID)
taskkill /PID <PID> /F

# Or use a different port
uvicorn api.index:app --port 8001
```

**Unix/Mac:**
```bash
# Find and kill process
lsof -ti:8000 | xargs kill -9

# Or use different port
uvicorn api.index:app --port 8001
```

---

## 🛡️ Middleware Issues

### Issue: Middleware not intercepting responses

**Symptoms:**
- No validation happening
- No logs appearing
- Broken endpoints don't trigger alerts

**Debug Steps:**

1. Check middleware is added:
   ```python
   # In api/index.py
   app.add_middleware(
       DetailedResponseValidationMiddleware,
       alert_url=ALERT_URL,
       enable_logging=True  # Should see logs
   )
   ```

2. Enable verbose logging:
   ```python
   # Add at top of api/index.py
   import logging
   logging.basicConfig(level=logging.DEBUG)
   ```

3. Test with a simple endpoint:
   ```python
   @app.get("/test", response_model=User)
   async def test():
       return {"id": 1, "username": "test"}  # Missing fields
   ```

4. Check middleware order:
   ```python
   # Middleware should be added BEFORE routes are defined
   app.add_middleware(...)  # First
   
   @app.get("/users")  # Then routes
   async def get_users():
       ...
   ```

---

### Issue: Validation not detecting drift

**Symptoms:**
- Server runs fine
- Responses look wrong
- No alerts triggered

**Possible Causes:**

1. **No response_model defined:**
   ```python
   # ❌ Won't be validated
   @app.get("/users")
   async def get_users():
       return data
   
   # ✅ Will be validated
   @app.get("/users", response_model=List[User])
   async def get_users():
       return data
   ```

2. **Response status is not 2xx:**
   ```python
   # Middleware only validates 2xx responses
   # 404, 500, etc. are skipped
   ```

3. **Response is not JSON:**
   ```python
   # Only validates application/json responses
   # HTML, files, etc. are skipped
   ```

---

## 📡 Alert Issues

### Issue: Alerts not being sent

**Symptoms:**
- Validation fails
- No alerts received
- No errors in logs

**Debug Steps:**

1. Check ALERT_URL is set:
   ```bash
   # Windows
   echo %ALERT_URL%
   
   # Unix/Mac
   echo $ALERT_URL
   ```

2. Test alert endpoint manually:
   ```bash
   curl -X POST http://localhost:3000/api/alerts/notify \
     -H "Content-Type: application/json" \
     -d '{"type":"TEST","route":"/test","expected_model":"Test","validation_errors":[],"response_sample":{},"timestamp":"2026-01-21T10:00:00","severity":"LOW"}'
   ```

3. Run a mock alert server:
   ```python
   # save as mock_server.py
   from http.server import HTTPServer, BaseHTTPRequestHandler
   import json
   
   class Handler(BaseHTTPRequestHandler):
       def do_POST(self):
           length = int(self.headers['Content-Length'])
           data = json.loads(self.rfile.read(length))
           print(f"🚨 Alert received: {data}")
           self.send_response(200)
           self.end_headers()
   
   HTTPServer(('', 3000), Handler).serve_forever()
   ```
   
   ```bash
   python mock_server.py
   ```

4. Check for network errors:
   ```python
   # In middleware.py, add more logging
   async def _send_alert(self, ...):
       try:
           async with httpx.AsyncClient(timeout=5.0) as client:
               response = await client.post(...)
               print(f"Alert sent: {response.status_code}")
       except Exception as e:
           print(f"Alert failed: {e}")  # This will show the error
   ```

---

### Issue: Slack webhook not working

**Symptoms:**
- Alert endpoint works
- Slack receives nothing
- No error messages

**Solutions:**

1. Verify webhook URL:
   ```bash
   curl -X POST YOUR_WEBHOOK_URL \
     -H 'Content-Type: application/json' \
     -d '{"text":"Test message"}'
   ```

2. Check webhook format:
   ```javascript
   // Must be https://hooks.slack.com/services/...
   // Not workspace.slack.com/...
   ```

3. Verify webhook is active:
   - Go to Slack App settings
   - Check webhook status
   - Regenerate if needed

4. Test with minimal payload:
   ```javascript
   fetch(SLACK_WEBHOOK_URL, {
     method: 'POST',
     headers: {'Content-Type': 'application/json'},
     body: JSON.stringify({text: 'Test'})
   })
   ```

---

## 🧪 Testing Issues

### Issue: pytest not finding tests

**Symptoms:**
```
collected 0 items
```

**Solutions:**

1. Install pytest:
   ```bash
   pip install pytest pytest-asyncio
   ```

2. Run from project root:
   ```bash
   cd "c:\Home\code\Extension\projects\API automation"
   pytest tests/
   ```

3. Check test file naming:
   ```
   ✅ test_api.py
   ✅ test_*.py
   ❌ api_test.py  # Won't be discovered
   ```

4. Check test function naming:
   ```python
   ✅ def test_something():
   ❌ def something_test():  # Won't be discovered
   ```

---

### Issue: Tests import errors

**Symptoms:**
```
ModuleNotFoundError: No module named 'api'
```

**Solutions:**

1. Install package in development mode:
   ```bash
   pip install -e .
   ```

2. Or add project root to PYTHONPATH:
   ```bash
   # Windows
   set PYTHONPATH=%cd%
   
   # Unix/Mac
   export PYTHONPATH=$(pwd)
   ```

3. Or run with python -m:
   ```bash
   python -m pytest tests/
   ```

---

## 🚀 Vercel Deployment Issues

### Issue: Deployment fails

**Symptoms:**
```
Error: Build failed
```

**Solutions:**

1. Check vercel.json syntax:
   ```bash
   # Validate JSON
   python -m json.tool vercel.json
   ```

2. Verify Python version:
   ```json
   {
     "builds": [{
       "src": "api/index.py",
       "use": "@vercel/python",
       "config": {
         "runtime": "python3.11"  // Must be 3.9, 3.10, or 3.11
       }
     }]
   }
   ```

3. Check requirements.txt:
   ```bash
   # Test locally first
   pip install -r requirements.txt
   ```

4. View deployment logs:
   ```bash
   vercel logs
   ```

---

### Issue: Edge function not working

**Symptoms:**
- Main app works
- /api/alerts/notify returns 404

**Solutions:**

1. Check routing in vercel.json:
   ```json
   {
     "routes": [
       {
         "src": "/api/alerts/(.*)",
         "dest": "api/alerts/notify.ts"
       }
     ]
   }
   ```

2. Verify file location:
   ```
   api/
   └── alerts/
       └── notify.ts  // Must be exactly here
   ```

3. Check export syntax:
   ```typescript
   export default async function handler(req: Request) {
     // Must use 'export default'
   }
   ```

---

## 🐛 Common Code Issues

### Issue: Pydantic validation errors

**Symptoms:**
```
ValidationError: 2 validation errors for User
```

**Understanding the error:**

```python
[
  {
    "type": "missing",        # Error type
    "loc": ["email"],         # Field location
    "msg": "Field required",  # Human-readable message
    "input": {...}            # The data that was validated
  }
]
```

**Common validation errors:**

1. **Missing required field:**
   ```python
   class User(BaseModel):
       email: str  # Required
   
   # ❌ Error: {"username": "john"}
   # ✅ OK: {"username": "john", "email": "john@example.com"}
   ```

2. **Wrong type:**
   ```python
   class Product(BaseModel):
       price: float
   
   # ❌ Error: {"price": "99.99"}  # String
   # ✅ OK: {"price": 99.99}       # Number
   ```

3. **Invalid format:**
   ```python
   from pydantic import EmailStr
   
   class User(BaseModel):
       email: EmailStr
   
   # ❌ Error: {"email": "notanemail"}
   # ✅ OK: {"email": "user@example.com"}
   ```

---

### Issue: Middleware affecting performance

**Symptoms:**
- Slow response times
- Timeouts

**Solutions:**

1. Profile the middleware:
   ```python
   import time
   
   async def dispatch(self, request, call_next):
       start = time.time()
       response = await call_next(request)
       
       validation_start = time.time()
       # ... validation logic ...
       validation_time = time.time() - validation_start
       
       print(f"Validation took: {validation_time*1000:.2f}ms")
       return response
   ```

2. Skip validation for certain paths:
   ```python
   SKIP_PATHS = ["/health", "/metrics", "/static"]
   
   if request.url.path in SKIP_PATHS:
       return await call_next(request)
   ```

3. Sample validation (only validate some requests):
   ```python
   import random
   
   if random.random() > 0.1:  # 10% of requests
       return await call_next(request)  # Skip validation
   ```

4. Cache response models:
   ```python
   _model_cache = {}
   
   def _get_response_model(self, route):
       if route.path in _model_cache:
           return _model_cache[route.path]
       # ... get model ...
       _model_cache[route.path] = model
       return model
   ```

---

## 📊 Debugging Tips

### Enable maximum logging:

```python
# At top of api/index.py
import logging
import sys

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stdout
)

# In middleware
print(f"🔍 Request: {request.method} {request.url}")
print(f"📝 Route: {route}")
print(f"📋 Model: {response_model}")
print(f"📦 Data: {response_data}")
```

### Use Python debugger:

```python
# Add to middleware
import pdb; pdb.set_trace()  # Breakpoint

# Or use ipdb (better)
import ipdb; ipdb.set_trace()
```

### Test components individually:

```python
# Test Pydantic validation alone
from schemas.models import User

data = {"id": 1, "username": "test"}
try:
    user = User.model_validate(data)
    print("Valid!")
except Exception as e:
    print(f"Invalid: {e}")
```

---

## 💡 Getting Help

If issues persist:

1. Check the documentation:
   - [README.md](README.md)
   - [ARCHITECTURE.md](ARCHITECTURE.md)
   - [TESTING.md](TESTING.md)

2. Enable debug mode and capture logs

3. Test with minimal example

4. Check for similar issues in FastAPI/Pydantic docs

---

## 🎯 Quick Diagnostic Checklist

- [ ] Python version 3.10 or higher
- [ ] Virtual environment activated
- [ ] All dependencies installed
- [ ] Running from project root directory
- [ ] Middleware added before routes
- [ ] response_model defined on routes
- [ ] ALERT_URL environment variable set
- [ ] Port 8000 is available
- [ ] Correct import statements
- [ ] JSON content-type in responses

If all checked and still having issues, review the error messages carefully - they usually point to the solution!
