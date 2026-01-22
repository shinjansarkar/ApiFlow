"""
API Documentation Guard Middleware
Validates API responses against their defined response_model schemas
"""
import json
import asyncio
from typing import Callable, Any, Optional, List
from datetime import datetime
from collections import deque
from fastapi import Request, Response
from fastapi.routing import APIRoute
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import StreamingResponse, FileResponse
from pydantic import BaseModel, ValidationError
import httpx


class ResponseValidationMiddleware(BaseHTTPMiddleware):
    """
    Middleware that intercepts responses and validates them against
    the route's defined response_model
    """
    
    def __init__(self, app, alert_url: Optional[str] = None):
        super().__init__(app)
        self.alert_url = alert_url or "http://localhost:3000/api/alerts/notify"
        # Connection pooling for better performance
        self.http_client = httpx.AsyncClient(
            timeout=5.0,
            limits=httpx.Limits(max_keepalive_connections=5, max_connections=10)
        )
        self.alert_queue: deque = deque(maxlen=100)
        self._batch_task = None
        
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Intercept the response and validate it
        """
        # Call the actual route handler
        response = await call_next(request)
        
        # Only validate JSON responses with 2xx status codes
        if not (200 <= response.status_code < 300):
            return response
            
        # Skip validation for non-JSON responses
        content_type = response.headers.get("content-type", "")
        if "application/json" not in content_type:
            return response
        
        # Find the route that handled this request
        route = self._find_route(request)
        if not route:
            return response
            
        # Get the response_model from the route
        response_model = self._get_response_model(route)
        if not response_model:
            # No response_model defined, skip validation
            return response
        
        # Extract response body
        response_body = await self._get_response_body(response)
        if response_body is None:
            return response
        
        # Validate the response
        try:
            response_data = json.loads(response_body)
            # Validate using Pydantic v2
            response_model.model_validate(response_data)
        except ValidationError as e:
            # Schema drift detected! Fire alert asynchronously
            asyncio.create_task(
                self._send_alert(
                    route=str(request.url.path),
                    expected_model=response_model.__name__,
                    validation_errors=e.errors(),
                    response_sample=response_data if isinstance(response_data, dict) else {}
                )
            )
        except json.JSONDecodeError:
            # Response is not valid JSON
            pass
        except Exception as e:
            # Log unexpected errors but don't crash
            print(f"Validation middleware error: {str(e)}")
        
        # Return the original response to the user (don't disrupt their experience)
        return response
    
    def _find_route(self, request: Request) -> Optional[APIRoute]:
        """Find the route that matches this request"""
        for route in request.app.routes:
            if isinstance(route, APIRoute):
                match, _ = route.matches(request.scope)
                if match.name == "full":
                    return route
        return None
    
    def _get_response_model(self, route: APIRoute) -> Optional[type[BaseModel]]:
        """Extract the response_model from a route"""
        # FastAPI stores response_model in the endpoint's metadata
        if hasattr(route, "response_model"):
            return route.response_model
        return None
    
    async def _get_response_body(self, response: Response) -> Optional[bytes]:
        """Extract the body from a response"""
        # Handle different response types
        if isinstance(response, StreamingResponse) or isinstance(response, FileResponse):
            return None
        
        # For regular Response objects, the body is in response.body
        if hasattr(response, "body"):
            return response.body
        
        return None
    
    async def _send_alert(
        self,
        route: str,
        expected_model: str,
        validation_errors: list,
        response_sample: dict
    ):
        """
        Send an alert to the configured webhook/edge function
        Uses persistent connection pool for better performance
        """
        alert_payload = {
            "type": "SCHEMA_DRIFT_DETECTED",
            "route": route,
            "expected_model": expected_model,
            "validation_errors": validation_errors,
            "response_sample": response_sample,
            "timestamp": datetime.utcnow().isoformat(),
            "severity": "HIGH"
        }
        
        # Add to queue for batch processing
        self.alert_queue.append(alert_payload)
        
        # Start batch processor if not running
        if not self._batch_task or self._batch_task.done():
            self._batch_task = asyncio.create_task(self._process_alert_batch())
    
    async def _process_alert_batch(self):
        """
        Process alerts in batches for better performance
        """
        await asyncio.sleep(1.0)  # Wait to collect multiple alerts
        
        if not self.alert_queue:
            return
        
        # Collect all pending alerts
        alerts = []
        while self.alert_queue:
            alerts.append(self.alert_queue.popleft())
        
        try:
            # Send batch of alerts using persistent connection
            await self.http_client.post(
                self.alert_url,
                json={"alerts": alerts, "count": len(alerts)},
                headers={"Content-Type": "application/json"}
            )
        except Exception as e:
            print(f"Failed to send alert batch: {str(e)}")


class DetailedResponseValidationMiddleware(BaseHTTPMiddleware):
    """
    Enhanced version with more detailed tracking and reporting
    Optimized with connection pooling and batch processing
    """
    
    def __init__(self, app, alert_url: Optional[str] = None, enable_logging: bool = True):
        super().__init__(app)
        self.alert_url = alert_url
        self.enable_logging = enable_logging
        self.validation_failures = deque(maxlen=1000)  # Use deque with max size
        # Connection pooling for performance
        self.http_client = httpx.AsyncClient(
            timeout=5.0,
            limits=httpx.Limits(max_keepalive_connections=5, max_connections=10)
        )
        self.alert_queue: deque = deque(maxlen=100)
        self._batch_task = None
        
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Enhanced dispatch with detailed logging"""
        response = await call_next(request)
        
        # Validation logic (similar to above)
        if not (200 <= response.status_code < 300):
            return response
        
        content_type = response.headers.get("content-type", "")
        if "application/json" not in content_type:
            return response
        
        route = self._find_route(request)
        if not route:
            return response
        
        response_model = self._get_response_model(route)
        if not response_model:
            return response
        
        response_body = await self._get_response_body(response)
        if response_body is None:
            return response
        
        try:
            response_data = json.loads(response_body)
            response_model.model_validate(response_data)
            
            if self.enable_logging:
                print(f"✓ Schema validation passed: {request.url.path}")
                
        except ValidationError as e:
            if self.enable_logging:
                print(f"✗ Schema drift detected at {request.url.path}")
                print(f"  Expected: {response_model.__name__}")
                print(f"  Errors: {len(e.errors())}")
            
            # Track failures
            failure_record = {
                "route": str(request.url.path),
                "model": response_model.__name__,
                "error_count": len(e.errors()),
                "timestamp": datetime.utcnow()
            }
            self.validation_failures.append(failure_record)
            
            # Send alert if URL is configured
            if self.alert_url:
                asyncio.create_task(
                    self._send_alert(
                        route=str(request.url.path),
                        expected_model=response_model.__name__,
                        validation_errors=e.errors(),
                        response_sample=response_data if isinstance(response_data, dict) else {}
                    )
                )
        
        return response
    
    def _find_route(self, request: Request) -> Optional[APIRoute]:
        """Find matching route"""
        for route in request.app.routes:
            if isinstance(route, APIRoute):
                match, _ = route.matches(request.scope)
                if match.name == "full":
                    return route
        return None
    
    def _get_response_model(self, route: APIRoute) -> Optional[type[BaseModel]]:
        """Get response model from route"""
        if hasattr(route, "response_model"):
            return route.response_model
        return None
    
    async def _get_response_body(self, response: Response) -> Optional[bytes]:
        """Extract response body"""
        if isinstance(response, (StreamingResponse, FileResponse)):
            return None
        if hasattr(response, "body"):
            return response.body
        return None
    
    async def _send_alert(
        self,
        route: str,
        expected_model: str,
        validation_errors: list,
        response_sample: dict
    ):
        """Send alert notification using batch processing"""
        alert_payload = {
            "type": "SCHEMA_DRIFT_DETECTED",
            "route": route,
            "expected_model": expected_model,
            "validation_errors": validation_errors,
            "response_sample": response_sample,
            "timestamp": datetime.utcnow().isoformat(),
            "severity": "HIGH"
        }
        
        # Queue alert for batch processing
        self.alert_queue.append(alert_payload)
        
        # Start batch processor if not running
        if not self._batch_task or self._batch_task.done():
            self._batch_task = asyncio.create_task(self._process_alert_batch())
    
    async def _process_alert_batch(self):
        """Process queued alerts in batches"""
        await asyncio.sleep(1.0)  # Collect multiple alerts
        
        if not self.alert_queue:
            return
        
        alerts = []
        while self.alert_queue:
            alerts.append(self.alert_queue.popleft())
        
        try:
            await self.http_client.post(
                self.alert_url,
                json={"alerts": alerts, "count": len(alerts)},
                headers={"Content-Type": "application/json"}
            )
        except Exception as e:
            print(f"Alert delivery failed: {str(e)}")
    
    def get_failure_report(self) -> dict:
        """Get a summary of validation failures"""
        return {
            "total_failures": len(self.validation_failures),
            "failures": self.validation_failures[-10:]  # Last 10
        }
