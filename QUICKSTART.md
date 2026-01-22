# API Documentation Guard - Quick Reference

## 🚀 Quick Start

### Option 1: Using Setup Script (Windows)
```bash
setup.bat
```

### Option 2: Manual Setup
```bash
# Install dependencies
pip install -r requirements.txt
npm install

# Copy environment file
copy .env.example .env

# Run the server
python -m api.index
```

## 📡 API Endpoints

### Working Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check |
| `/api/users` | GET | List all users |
| `/api/users/{id}` | GET | Get specific user |
| `/api/users` | POST | Create user |
| `/api/products` | GET | List products (paginated) |
| `/api/products/{id}` | GET | Get specific product |

### Test Endpoints (Intentionally Broken)
| Endpoint | Method | Issue | Purpose |
|----------|--------|-------|---------|
| `/api/users/broken` | GET | Missing `email`, `created_at` | Test missing required fields |
| `/api/products/drift-test` | GET | Missing `price` field | Test schema drift |
| `/api/test/null-values` | GET | Null where string expected | Test type validation |

### Monitoring
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/guard/stats` | GET | View validation failure statistics |

## 🧪 Testing Schema Drift

### Test 1: Missing Required Fields
```bash
curl http://localhost:8000/api/users/broken
```
**Expected Alert**: `email` and `created_at` fields are required

### Test 2: Missing Price
```bash
curl http://localhost:8000/api/products/drift-test
```
**Expected Alert**: `price` field is required

### Test 3: Type Mismatch
```bash
curl http://localhost:8000/api/test/null-values
```
**Expected Alert**: `name` should be string, got null

### Check Statistics
```bash
curl http://localhost:8000/api/guard/stats
```

## 🔧 Configuration

### Environment Variables (.env)
```env
# Required
ALERT_URL=http://localhost:3000/api/alerts/notify

# Optional - Slack Integration
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK

# Optional - Discord Integration
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/YOUR/WEBHOOK

# Environment
ENVIRONMENT=development
```

## 📦 Deploy to Vercel

```bash
# Install Vercel CLI
npm i -g vercel

# Login
vercel login

# Deploy
vercel --prod

# Set environment variables
vercel env add SLACK_WEBHOOK_URL
vercel env add DISCORD_WEBHOOK_URL
```

## 🔌 Webhook Setup

### Slack Webhook
1. Go to https://api.slack.com/messaging/webhooks
2. Create Incoming Webhook
3. Copy URL to `.env` as `SLACK_WEBHOOK_URL`

### Discord Webhook
1. Discord Server → Settings → Integrations → Webhooks
2. Create webhook
3. Copy URL to `.env` as `DISCORD_WEBHOOK_URL`

## 📊 Alert Format

```json
{
  "type": "SCHEMA_DRIFT_DETECTED",
  "route": "/api/users/broken",
  "expected_model": "User",
  "validation_errors": [
    {
      "type": "missing",
      "loc": ["email"],
      "msg": "Field required"
    }
  ],
  "response_sample": {...},
  "timestamp": "2026-01-21T10:30:00",
  "severity": "HIGH"
}
```

## 💡 Integration Example

```python
from fastapi import FastAPI
from api.middleware import ResponseValidationMiddleware

app = FastAPI()
app.add_middleware(
    ResponseValidationMiddleware,
    alert_url="https://your-app.vercel.app/api/alerts/notify"
)

@app.get("/items/{id}", response_model=Item)
async def get_item(id: int):
    return item_data  # Auto-validated!
```

## 🐛 Troubleshooting

### Middleware not working?
- Check that routes have `response_model` defined
- Verify middleware is added before routes
- Check logs for errors

### Alerts not sending?
- Verify `ALERT_URL` is correct
- Check webhook URLs are valid
- Review Edge Function logs in Vercel

### Import errors?
- Ensure virtual environment is activated
- Run `pip install -r requirements.txt`
- Check Python version (3.10+)

## 📚 Key Files

- `api/index.py` - Main FastAPI app
- `api/middleware.py` - Validation logic
- `api/alerts/notify.ts` - Alert handler
- `schemas/models.py` - Pydantic models
- `vercel.json` - Deployment config

## 🎓 How It Works

1. **Request comes in** → Route handler processes
2. **Response generated** → Middleware intercepts
3. **Validation runs** → Compare against `response_model`
4. **If mismatch** → Alert fires (async, non-blocking)
5. **Response returned** → User gets data regardless

**Key Principle**: Never disrupt user experience, just alert developers!
