# API Documentation Guard

A production-ready **Context-Aware API Documentation Guard** for FastAPI that automatically detects schema drift between your API responses and their defined `response_model` schemas.

## 🎯 Problem It Solves

**Silent Schema Drift**: When your API code changes but documentation/response models don't update, causing:
- Outdated API documentation
- Type mismatch errors in client applications
- Broken integrations that go unnoticed until production

## 🏗️ Architecture

```
FastAPI Request → Route Handler → Response Generated
                                       ↓
                            Validation Middleware
                                       ↓
                          ✓ Match → Return Response
                          ✗ Mismatch → Alert + Return Response
                                       ↓
                            Vercel Edge Function
                                       ↓
                            Slack/Discord Alert
```

## 📁 Project Structure

```
api-guard-project/
├── api/
│   ├── index.py              # Main FastAPI application
│   ├── middleware.py         # Validation middleware
│   └── alerts/
│       └── notify.ts         # Vercel Edge Function for alerts
├── schemas/
│   └── models.py             # Pydantic response models
├── vercel.json               # Vercel deployment config
├── requirements.txt          # Python dependencies
├── package.json              # Node.js dependencies
└── README.md                 # This file
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# Python dependencies
pip install -r requirements.txt

# Node.js dependencies (for Vercel Edge Functions)
npm install
```

### 2. Run Locally

```bash
# Start the FastAPI server
python -m api.index

# Or use uvicorn directly
uvicorn api.index:app --reload --port 8000
```

### 3. Test the Endpoints

**Working Endpoints:**
```bash
# Health check
curl http://localhost:8000/

# Get users (empty list initially)
curl http://localhost:8000/api/users

# Create a user
curl -X POST http://localhost:8000/api/users \
  -H "Content-Type: application/json" \
  -d '{
    "username": "johndoe",
    "email": "john@example.com",
    "password": "secret123"
  }'

# Get products
curl http://localhost:8000/api/products
```

**Intentionally Broken Endpoints (to test drift detection):**
```bash
# Missing required fields (email, created_at)
curl http://localhost:8000/api/users/broken

# Missing required field (price)
curl http://localhost:8000/api/products/drift-test

# Null value where string expected
curl http://localhost:8000/api/test/null-values

# Check guard statistics
curl http://localhost:8000/api/guard/stats
```

## 🔍 How It Works

### 1. Middleware Interception

The `ResponseValidationMiddleware` wraps every response:

```python
@app.get("/api/users/{user_id}", response_model=User)
async def get_user(user_id: int):
    return user_data  # Middleware validates this against User model
```

### 2. Validation Logic

```python
# Extract response body
response_data = json.loads(response_body)

# Validate against the route's response_model
response_model.model_validate(response_data)  # Pydantic v2
```

### 3. Alert Trigger

When validation fails:
- ✅ **User still gets their response** (no disruption)
- 🚨 **Alert fires asynchronously** to your webhook
- 📊 **Statistics tracked** for monitoring

### 4. Alert Delivery

The Vercel Edge Function (`api/alerts/notify.ts`) receives the alert and formats it for:
- **Slack** (rich formatted message with error details)
- **Discord** (embedded message)
- **Console logs** (for development)

## 🔧 Configuration

### Environment Variables

Create a `.env` file:

```env
# Alert webhook URL (Vercel Edge Function)
ALERT_URL=https://your-app.vercel.app/api/alerts/notify

# Slack webhook (optional)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL

# Discord webhook (optional)
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/YOUR/WEBHOOK/URL

# Environment identifier
ENVIRONMENT=production
```

### Vercel Deployment

```bash
# Install Vercel CLI
npm i -g vercel

# Login to Vercel
vercel login

# Deploy
vercel --prod
```

Set environment variables in Vercel dashboard:
```bash
vercel env add ALERT_URL
vercel env add SLACK_WEBHOOK_URL
vercel env add DISCORD_WEBHOOK_URL
```

## 📊 Example Alert

When schema drift is detected, you'll receive:

```
🚨 API Schema Drift Detected

Route: /api/users/broken
Expected Model: User
Severity: HIGH
Timestamp: 2026-01-21 10:30:00

Validation Errors (2):
• email: Field required
• created_at: Field required

Response Sample:
{
  "id": 999,
  "username": "broken_user",
  "role": "admin",
  "is_active": true,
  "extra_field": "This shouldn't be here"
}
```

## 🧪 Testing Schema Drift

The project includes several intentionally broken endpoints:

1. **`/api/users/broken`** - Missing required fields
2. **`/api/products/drift-test`** - Missing `price` field
3. **`/api/test/null-values`** - Null where string expected

Test them to see the guard in action!

## 📈 Monitoring

Check guard statistics:
```bash
curl http://localhost:8000/api/guard/stats
```

Response:
```json
{
  "total_failures": 5,
  "failures": [
    {
      "route": "/api/users/broken",
      "model": "User",
      "error_count": 2,
      "timestamp": "2026-01-21T10:30:00"
    }
  ]
}
```

## 🔌 Integrations

### Slack Setup

1. Go to your Slack workspace
2. Create an Incoming Webhook: https://api.slack.com/messaging/webhooks
3. Copy the webhook URL
4. Set `SLACK_WEBHOOK_URL` environment variable

### Discord Setup

1. Go to your Discord server
2. Server Settings → Integrations → Webhooks
3. Create webhook, copy URL
4. Set `DISCORD_WEBHOOK_URL` environment variable

## 🛠️ Customization

### Add Custom Alert Channels

Edit `api/alerts/notify.ts`:

```typescript
// Add email alerts
if (process.env.EMAIL_SERVICE_API) {
  await sendToEmail(process.env.EMAIL_SERVICE_API, alert)
}

// Add PagerDuty
if (process.env.PAGERDUTY_KEY) {
  await sendToPagerDuty(process.env.PAGERDUTY_KEY, alert)
}
```

### Custom Validation Rules

Extend the middleware in `api/middleware.py`:

```python
class CustomValidationMiddleware(ResponseValidationMiddleware):
    def _validate_custom_rules(self, data: dict):
        # Add your custom business logic validation
        if data.get("price", 0) < 0:
            self._send_alert(...)
```

## 🎓 Key Features

✅ **Non-Intrusive**: Users always get their response  
✅ **Real-Time Alerts**: Immediate notification of schema drift  
✅ **Production-Ready**: Async processing, error handling  
✅ **Easy Integration**: Add 2 lines of code to existing FastAPI apps  
✅ **Multiple Channels**: Slack, Discord, Email, etc.  
✅ **Detailed Reports**: Full error context and sample responses  
✅ **Vercel-Optimized**: Edge functions for fast alert delivery  

## 📝 License

MIT

## 🤝 Contributing

Feel free to submit issues and enhancement requests!

## 📚 Learn More

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Pydantic V2 Documentation](https://docs.pydantic.dev/latest/)
- [Vercel Edge Functions](https://vercel.com/docs/functions/edge-functions)
