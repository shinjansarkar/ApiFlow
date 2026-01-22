"""
Example: How to use the API Guard in your own FastAPI project
"""
from fastapi import FastAPI
from api.middleware import ResponseValidationMiddleware
from schemas.models import User
import os

# Create your FastAPI app
app = FastAPI(title="My API")

# Add the guard middleware (just 2 lines!)
ALERT_URL = os.getenv("ALERT_URL", "https://your-app.vercel.app/api/alerts/notify")
app.add_middleware(ResponseValidationMiddleware, alert_url=ALERT_URL)

# Define your routes with response_model
@app.get("/users/{user_id}", response_model=User)
async def get_user(user_id: int):
    # If this response doesn't match User schema, 
    # you'll get an alert but the user still gets their data!
    return {
        "id": user_id,
        "username": "john",
        "email": "john@example.com",
        "role": "user",
        "is_active": True,
        "created_at": "2026-01-21T10:30:00"
    }

# That's it! The guard is now protecting your API.
