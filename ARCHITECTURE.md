"""
API Documentation Guard - Architecture Overview
"""

# ============================================================================
# SYSTEM ARCHITECTURE
# ============================================================================

"""
┌─────────────────────────────────────────────────────────────────────┐
│                     CLIENT APPLICATION                               │
│                  (Web, Mobile, Desktop, etc.)                        │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
                                │ HTTP Request
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                          FASTAPI APP                                 │
│  ┌───────────────────────────────────────────────────────────┐     │
│  │                    Route Handler                           │     │
│  │  @app.get("/users/{id}", response_model=User)             │     │
│  │  async def get_user(id: int):                             │     │
│  │      return user_data                                      │     │
│  └───────────────────────┬───────────────────────────────────┘     │
│                          │                                           │
│                          ▼ Response Generated                        │
│  ┌───────────────────────────────────────────────────────────┐     │
│  │        RESPONSE VALIDATION MIDDLEWARE                      │     │
│  │  ┌─────────────────────────────────────────────────┐     │     │
│  │  │ 1. Intercept Response                            │     │     │
│  │  │ 2. Extract response_model from route             │     │     │
│  │  │ 3. Parse response body (JSON)                    │     │     │
│  │  │ 4. Validate: model.model_validate(data)          │     │     │
│  │  └─────────────────────────────────────────────────┘     │     │
│  │                          │                                 │     │
│  │              ┌───────────┴───────────┐                    │     │
│  │              ▼                       ▼                     │     │
│  │         ✅ Match                ✗ Mismatch                │     │
│  │     (Continue)            (Trigger Alert)                 │     │
│  └──────────┬─────────────────────┬───────────────────────── │     │
│             │                     │                           │     │
└─────────────┼─────────────────────┼───────────────────────────┘
              │                     │
              │                     │ Async POST
              │                     ▼
              │         ┌─────────────────────────────┐
              │         │   VERCEL EDGE FUNCTION      │
              │         │   (api/alerts/notify.ts)    │
              │         │                             │
              │         │  • Format alert message     │
              │         │  • Route to channels        │
              │         └─────────────┬───────────────┘
              │                       │
              │           ┌───────────┼───────────┐
              │           ▼           ▼           ▼
              │       ┌─────┐    ┌──────┐    ┌──────┐
              │       │Slack│    │Discord│   │Email │
              │       └─────┘    └──────┘    └──────┘
              │
              ▼ HTTP 200 OK
┌─────────────────────────────────────────────────────────────────────┐
│                     CLIENT RECEIVES RESPONSE                         │
│                  (User experience unaffected!)                       │
└─────────────────────────────────────────────────────────────────────┘
"""

# ============================================================================
# DATA FLOW
# ============================================================================

"""
REQUEST FLOW:
─────────────

1. Client Request
   GET /api/users/123

2. FastAPI Route Handler
   @app.get("/api/users/{id}", response_model=User)
   async def get_user(id: int):
       return {"id": 123, "username": "john", ...}

3. Response Generated
   {
     "id": 123,
     "username": "john",
     "email": "john@example.com",
     "role": "user",
     "is_active": true,
     "created_at": "2026-01-21T10:30:00"
   }

4. Middleware Validation
   
   4a. Extract response_model (User)
   4b. Parse response body
   4c. Run validation:
       User.model_validate(response_data)
   
   4d. Two paths:
       
       ✅ VALID:
       - Log success
       - Pass response through
       - User gets data
       
       ✗ INVALID:
       - Log drift detected
       - Fire async alert
       - Still pass response through (!)
       - User STILL gets data

5. Alert Processing (Async)
   
   POST https://your-app.vercel.app/api/alerts/notify
   {
     "type": "SCHEMA_DRIFT_DETECTED",
     "route": "/api/users/123",
     "expected_model": "User",
     "validation_errors": [...],
     "response_sample": {...},
     "timestamp": "...",
     "severity": "HIGH"
   }

6. Edge Function Processing
   
   - Receive alert payload
   - Format for each channel (Slack, Discord, etc.)
   - Send notifications
   - Return success/failure

7. Developer Notification
   
   📱 Slack message appears:
   
   🚨 API Schema Drift Detected
   
   Route: /api/users/123
   Expected Model: User
   Severity: HIGH
   
   Validation Errors (2):
   • email: Field required
   • created_at: Field required
"""

# ============================================================================
# VALIDATION LOGIC DETAIL
# ============================================================================

"""
MIDDLEWARE VALIDATION PROCESS:
──────────────────────────────

Step 1: Find Route
─────────────────
for route in app.routes:
    if route.matches(request):
        return route

Step 2: Get Response Model
──────────────────────────
if hasattr(route, "response_model"):
    model = route.response_model
else:
    skip_validation()  # No model defined

Step 3: Extract Response Body
─────────────────────────────
if hasattr(response, "body"):
    body = response.body
    data = json.loads(body)

Step 4: Validate
────────────────
try:
    model.model_validate(data)  # Pydantic v2
    ✅ Success - return response
    
except ValidationError as e:
    ✗ Failed - fire alert
    errors = e.errors()
    asyncio.create_task(send_alert(errors))
    
    # CRITICAL: Still return response!
    return response

Why still return the response?
• User experience is paramount
• Silent failure for user
• Loud alert for developers
• Allows API to keep functioning while team fixes drift
"""

# ============================================================================
# PYDANTIC VALIDATION EXAMPLES
# ============================================================================

"""
EXAMPLE 1: Missing Required Field
──────────────────────────────────

Response Model:
class User(BaseModel):
    id: int
    email: EmailStr  # REQUIRED
    username: str

Actual Response:
{
    "id": 1,
    "username": "john"
    # Missing: email
}

Validation Error:
[
    {
        "type": "missing",
        "loc": ["email"],
        "msg": "Field required",
        "input": {"id": 1, "username": "john"}
    }
]


EXAMPLE 2: Wrong Type
─────────────────────

Response Model:
class Product(BaseModel):
    price: float  # Must be float

Actual Response:
{
    "price": "99.99"  # String instead of float
}

Validation Error:
[
    {
        "type": "float_type",
        "loc": ["price"],
        "msg": "Input should be a valid number",
        "input": "99.99"
    }
]


EXAMPLE 3: Extra Field (Lenient by default)
───────────────────────────────────────────

Response Model:
class User(BaseModel):
    id: int
    username: str

Actual Response:
{
    "id": 1,
    "username": "john",
    "extra_field": "value"  # Not in model
}

Result: ✅ Valid (Pydantic ignores extra fields by default)

To make strict:
class User(BaseModel):
    model_config = ConfigDict(extra='forbid')
"""

# ============================================================================
# DEPLOYMENT ARCHITECTURE
# ============================================================================

"""
VERCEL DEPLOYMENT:
─────────────────

┌──────────────────────────────────────────────────┐
│              VERCEL PLATFORM                      │
│                                                   │
│  ┌────────────────────────────────────────┐     │
│  │    Serverless Function (Python)        │     │
│  │    api/index.py                        │     │
│  │                                         │     │
│  │    • FastAPI app                       │     │
│  │    • All routes                        │     │
│  │    • Middleware                        │     │
│  │    • Auto-scales                       │     │
│  │    • Cold start: ~200ms                │     │
│  └────────────────────────────────────────┘     │
│                                                   │
│  ┌────────────────────────────────────────┐     │
│  │    Edge Function (TypeScript)          │     │
│  │    api/alerts/notify.ts                │     │
│  │                                         │     │
│  │    • Near-instant execution            │     │
│  │    • Runs at CDN edge                  │     │
│  │    • Global distribution               │     │
│  │    • Cold start: ~50ms                 │     │
│  └────────────────────────────────────────┘     │
└──────────────────────────────────────────────────┘

ROUTING (vercel.json):
─────────────────────

/api/alerts/* → Edge Function (notify.ts)
/*            → Serverless Function (index.py)

ENVIRONMENT VARIABLES:
─────────────────────

Production:
• ALERT_URL=https://your-app.vercel.app/api/alerts/notify
• SLACK_WEBHOOK_URL=https://hooks.slack.com/...
• DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/...
• ENVIRONMENT=production

Development:
• ALERT_URL=http://localhost:3000/api/alerts/notify
• ENVIRONMENT=development
"""

# ============================================================================
# PERFORMANCE CONSIDERATIONS
# ============================================================================

"""
PERFORMANCE ANALYSIS:
────────────────────

Request without middleware:
├─ Route handler: 10ms
├─ JSON serialization: 2ms
└─ Total: ~12ms

Request with middleware:
├─ Route handler: 10ms
├─ JSON serialization: 2ms
├─ Middleware interception: 1ms
├─ Route lookup: 0.5ms
├─ Model extraction: 0.1ms
├─ Response parsing: 1ms
├─ Pydantic validation: 2-5ms (depends on model complexity)
├─ Alert trigger (async): 0.1ms (non-blocking)
└─ Total: ~17-21ms

Overhead: ~5-9ms per request (acceptable for most applications)

OPTIMIZATION STRATEGIES:
───────────────────────

1. Skip validation for specific routes
   if request.path in SKIP_PATHS:
       return response

2. Sample validation (only validate X% of requests)
   if random.random() < 0.1:  # 10% of requests
       validate()

3. Cache response models
   model_cache[route_path] = response_model

4. Async validation (even less blocking)
   asyncio.create_task(validate_in_background())

5. Rate limit alerts (don't spam for same error)
   if error_key not in recent_alerts:
       send_alert()
"""

# ============================================================================
# SECURITY CONSIDERATIONS
# ============================================================================

"""
SECURITY BEST PRACTICES:
───────────────────────

1. Don't send sensitive data in alerts
   ✗ Bad:  response_sample: {"password": "secret123"}
   ✅ Good: response_sample: {"password": "[REDACTED]"}

2. Secure webhook URLs
   • Store in environment variables
   • Never commit to git
   • Rotate periodically

3. Validate alert payload signature
   • Use HMAC signatures
   • Verify webhook authenticity

4. Rate limit alert endpoint
   • Prevent abuse
   • Implement backoff

5. Sanitize error messages
   • Remove stack traces
   • Hide internal paths
   • Redact PII

IMPLEMENTATION:
──────────────

def sanitize_response_sample(data: dict) -> dict:
    '''Remove sensitive fields from alert payload'''
    sensitive_fields = ['password', 'token', 'secret', 'api_key']
    return {
        k: '[REDACTED]' if k in sensitive_fields else v
        for k, v in data.items()
    }
"""

# ============================================================================
# MONITORING & OBSERVABILITY
# ============================================================================

"""
METRICS TO TRACK:
────────────────

1. Validation Success Rate
   successes / total_validations

2. Drift Detection Rate
   failures / total_validations

3. Most Common Errors
   GROUP BY error_type, route

4. Alert Delivery Success
   delivered_alerts / total_alerts

5. Response Time Impact
   avg(response_time_with_middleware) - avg(response_time_without)

DASHBOARD EXAMPLE:
─────────────────

┌─────────────────────────────────────────────────┐
│     API Documentation Guard Dashboard           │
├─────────────────────────────────────────────────┤
│                                                  │
│  📊 Validation Success Rate: 94.2%              │
│  🚨 Drift Detections (24h): 47                  │
│  ⚡ Avg Overhead: 6ms                           │
│  📈 Trending: +12% this week                    │
│                                                  │
│  Top Failing Routes:                            │
│  1. /api/users/profile     - 23 failures        │
│  2. /api/products/list     - 15 failures        │
│  3. /api/orders/{id}       -  9 failures        │
│                                                  │
│  Common Errors:                                 │
│  • Missing 'email' field (15 occurrences)       │
│  • Invalid 'price' type (12 occurrences)        │
│  • Null 'name' field (8 occurrences)            │
│                                                  │
└─────────────────────────────────────────────────┘
"""
