# Production Deployment Checklist

Use this checklist when deploying the API Documentation Guard to production.

## 📋 Pre-Deployment Checklist

### ✅ Code Quality
- [ ] All tests passing (`pytest tests/ -v`)
- [ ] No syntax errors or linting issues
- [ ] Code reviewed (if team project)
- [ ] Dependencies up to date and secure
- [ ] No hardcoded secrets or credentials
- [ ] Error handling in place
- [ ] Logging configured appropriately

### ✅ Configuration
- [ ] Environment variables documented
- [ ] `.env.example` file updated
- [ ] Production environment variables prepared
- [ ] Webhook URLs obtained and tested
- [ ] HTTPS endpoints verified
- [ ] CORS settings configured (if needed)

### ✅ Testing
- [ ] All automated tests pass
- [ ] Manual testing completed
- [ ] Load testing performed
- [ ] Alert delivery tested
- [ ] Slack/Discord webhooks tested
- [ ] Edge cases covered
- [ ] Performance acceptable (<10ms overhead)

### ✅ Documentation
- [ ] README.md up to date
- [ ] API endpoints documented
- [ ] Environment variables documented
- [ ] Deployment steps documented
- [ ] Rollback procedure documented
- [ ] Team onboarded

## 🚀 Vercel Deployment

### Step 1: Prepare Repository
```bash
# Ensure clean git state
git status

# Commit all changes
git add .
git commit -m "Prepare for production deployment"

# Push to main/production branch
git push origin main
```

### Step 2: Install Vercel CLI
```bash
npm install -g vercel
```

### Step 3: Login to Vercel
```bash
vercel login
```

### Step 4: Initial Deployment
```bash
# Deploy to preview first
vercel

# Review the preview URL
# Test thoroughly
```

### Step 5: Production Deployment
```bash
# Deploy to production
vercel --prod
```

### Step 6: Configure Environment Variables

**Via CLI:**
```bash
# Add alert URL
vercel env add ALERT_URL production
# Enter: https://your-app.vercel.app/api/alerts/notify

# Add Slack webhook
vercel env add SLACK_WEBHOOK_URL production
# Enter: https://hooks.slack.com/services/YOUR/WEBHOOK/URL

# Add Discord webhook (optional)
vercel env add DISCORD_WEBHOOK_URL production
# Enter: https://discord.com/api/webhooks/YOUR/WEBHOOK/URL

# Set environment
vercel env add ENVIRONMENT production
# Enter: production
```

**Via Dashboard:**
1. Go to https://vercel.com/dashboard
2. Select your project
3. Go to Settings → Environment Variables
4. Add each variable for Production environment

### Step 7: Verify Deployment
```bash
# Get deployment URL
vercel ls

# Test endpoints
curl https://your-app.vercel.app/
curl https://your-app.vercel.app/api/users
curl https://your-app.vercel.app/api/guard/stats
```

## 🔐 Security Checklist

### Before Going Live
- [ ] All secrets in environment variables (never in code)
- [ ] HTTPS enforced (Vercel does this automatically)
- [ ] Webhook URLs kept private
- [ ] Rate limiting considered
- [ ] Input validation in place
- [ ] Sensitive data redacted from alerts
- [ ] Error messages don't leak sensitive info
- [ ] Dependencies scanned for vulnerabilities

### Recommended Security Additions

1. **Add webhook signature verification:**
```python
import hmac
import hashlib

def verify_webhook_signature(payload: bytes, signature: str, secret: str) -> bool:
    expected = hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
```

2. **Implement rate limiting:**
```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@app.get("/api/users")
@limiter.limit("100/minute")
async def get_users(request: Request):
    ...
```

3. **Add CORS if needed:**
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://your-frontend.com"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
```

## 📊 Monitoring Setup

### 1. Set Up Vercel Analytics
```bash
# Enable in Vercel dashboard
# Settings → Analytics → Enable
```

### 2. Configure Logging

**Add structured logging:**
```python
import json
import logging
from datetime import datetime

class JSONFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
        })

handler = logging.StreamHandler()
handler.setFormatter(JSONFormatter())
logging.root.addHandler(handler)
```

### 3. Set Up Alerts

**Create alert rules:**
- High error rate (>5% in 5 minutes)
- Response time spike (>500ms average)
- Multiple schema drift detections (>10 in 1 hour)
- Edge function errors

### 4. Create Dashboard

**Metrics to track:**
- Total requests
- Validation success rate
- Schema drift detections
- Alert delivery rate
- Average response time
- Error rate

## 🔄 Post-Deployment Checklist

### Immediate (Within 1 hour)
- [ ] Health check endpoint responding
- [ ] All endpoints accessible
- [ ] Test schema drift detection
- [ ] Verify alerts are delivered
- [ ] Check logs for errors
- [ ] Monitor performance metrics
- [ ] Test from different locations

### Short Term (Within 24 hours)
- [ ] Monitor error rates
- [ ] Review alert accuracy
- [ ] Check webhook delivery success rate
- [ ] Verify statistics are tracking correctly
- [ ] Review performance under load
- [ ] Document any issues
- [ ] Update team on deployment status

### Long Term (Within 1 week)
- [ ] Review all alerts received
- [ ] Analyze false positive rate
- [ ] Optimize if needed
- [ ] Gather user feedback
- [ ] Plan improvements
- [ ] Update documentation based on learnings

## 🐛 Troubleshooting Production Issues

### Issue: Deployment Fails

**Check:**
1. Vercel logs: `vercel logs`
2. Build output in dashboard
3. Python version compatibility
4. Dependencies in requirements.txt
5. vercel.json syntax

### Issue: Endpoints Return 500

**Debug:**
1. Check Vercel function logs
2. Verify environment variables
3. Test locally with production config
4. Check for missing dependencies
5. Review error stack traces

### Issue: Alerts Not Sending

**Verify:**
1. ALERT_URL is correct
2. Edge function is deployed
3. Webhook URLs are valid
4. Network connectivity
5. Check edge function logs

### Issue: High Latency

**Investigate:**
1. Cold start times
2. Validation overhead
3. Database queries (if any)
4. External API calls
5. Consider caching

## 🔧 Configuration Examples

### Production .env
```env
# Alert Configuration
ALERT_URL=https://your-app.vercel.app/api/alerts/notify

# Notification Channels
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/T00000000/B00000000/XXXXXXXXXXXXXXXXXXXX
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/000000000000000000/xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# Environment
ENVIRONMENT=production

# Optional: Monitoring
SENTRY_DSN=https://xxxx@sentry.io/xxxx
LOG_LEVEL=INFO
```

### Vercel Project Settings

**Functions:**
- Memory: 512 MB (adjust based on needs)
- Timeout: 10 seconds (API routes)
- Timeout: 5 seconds (Edge functions)

**Environment Variables:**
- Set for "Production" environment
- Mark sensitive ones as "Sensitive"
- Document all variables

**Domains:**
- Add custom domain if needed
- Configure DNS
- Enable HTTPS (automatic)

## 📈 Performance Optimization

### Recommended Settings

1. **Enable caching:**
```python
from functools import lru_cache

@lru_cache(maxsize=128)
def get_response_model(route_path: str):
    # Cache response models
    return model
```

2. **Optimize validation:**
```python
# Skip validation for certain paths
SKIP_VALIDATION = ["/health", "/metrics"]

if request.url.path in SKIP_VALIDATION:
    return await call_next(request)
```

3. **Async everything:**
```python
# Ensure all I/O is async
async with httpx.AsyncClient() as client:
    await client.post(...)
```

## 🔄 Rollback Procedure

### If Something Goes Wrong

1. **Immediate rollback via Vercel:**
```bash
# List deployments
vercel ls

# Promote previous deployment
vercel promote [deployment-url]
```

2. **Via Dashboard:**
- Go to Deployments
- Find last working deployment
- Click "Promote to Production"

3. **Via Git:**
```bash
# Revert to previous commit
git revert HEAD
git push origin main
# Vercel will auto-deploy
```

## ✅ Success Criteria

Deployment is successful when:

- [ ] All endpoints return expected responses
- [ ] Health check returns 200
- [ ] Schema drift detection works
- [ ] Alerts are delivered successfully
- [ ] Statistics are tracking correctly
- [ ] Performance is acceptable (<50ms average)
- [ ] Error rate is low (<1%)
- [ ] No critical bugs reported
- [ ] Team can access and use the system
- [ ] Documentation is accurate

## 📞 Support Resources

### Vercel Support
- Documentation: https://vercel.com/docs
- Support: https://vercel.com/support
- Community: https://github.com/vercel/vercel/discussions

### Project Documentation
- README.md - Main documentation
- TROUBLESHOOTING.md - Common issues
- ARCHITECTURE.md - System design
- TESTING.md - Testing guide

## 🎉 Post-Deployment

### Announce to Team
```
🎉 API Documentation Guard is now live!

Production URL: https://your-app.vercel.app
Alert Channel: #api-alerts on Slack

Features:
✅ Automatic schema drift detection
✅ Real-time alerts
✅ Zero user impact
✅ Built-in monitoring

Getting Started:
- View stats: https://your-app.vercel.app/api/guard/stats
- Test drift: https://your-app.vercel.app/api/users/broken
- Documentation: [Link to docs]

Questions? Check the documentation or ask in #dev-support
```

### Schedule Reviews
- [ ] 1-day review: Initial feedback
- [ ] 1-week review: Performance analysis
- [ ] 1-month review: Feature improvements
- [ ] Quarterly review: Strategic alignment

---

## 🚀 You're Live!

Congratulations on deploying the API Documentation Guard! 

Monitor the system closely in the first few days and be ready to iterate based on real-world usage.

**Remember:** The goal is to catch schema drift early, not to block users. Keep the alerts actionable and the system reliable.

Happy monitoring! 📊
