"""
Performance monitoring and profiling utilities
Tracks response times, throughput, and system metrics
"""
import time
import psutil
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import deque
from functools import wraps
import asyncio


class PerformanceMonitor:
    """
    Real-time performance monitoring for API endpoints
    Tracks response times, request counts, and system metrics
    """
    
    def __init__(self, max_history: int = 1000):
        self.max_history = max_history
        self.request_history: deque = deque(maxlen=max_history)
        self.endpoint_stats: Dict[str, Dict] = {}
        self.start_time = datetime.utcnow()
        
    def record_request(
        self,
        endpoint: str,
        method: str,
        duration: float,
        status_code: int,
        timestamp: Optional[datetime] = None
    ):
        """Record a request for monitoring"""
        if timestamp is None:
            timestamp = datetime.utcnow()
        
        # Add to history
        self.request_history.append({
            "endpoint": endpoint,
            "method": method,
            "duration": duration,
            "status_code": status_code,
            "timestamp": timestamp
        })
        
        # Update endpoint-specific stats
        key = f"{method}:{endpoint}"
        if key not in self.endpoint_stats:
            self.endpoint_stats[key] = {
                "count": 0,
                "total_duration": 0,
                "min_duration": float('inf'),
                "max_duration": 0,
                "errors": 0,
                "success": 0
            }
        
        stats = self.endpoint_stats[key]
        stats["count"] += 1
        stats["total_duration"] += duration
        stats["min_duration"] = min(stats["min_duration"], duration)
        stats["max_duration"] = max(stats["max_duration"], duration)
        
        if 200 <= status_code < 400:
            stats["success"] += 1
        else:
            stats["errors"] += 1
    
    def get_endpoint_stats(self, endpoint: Optional[str] = None) -> Dict:
        """Get statistics for specific endpoint or all endpoints"""
        if endpoint:
            stats = self.endpoint_stats.get(endpoint, {})
            if stats:
                return self._calculate_metrics(stats)
            return {"error": "Endpoint not found"}
        
        # Return all endpoints
        result = {}
        for endpoint, stats in self.endpoint_stats.items():
            result[endpoint] = self._calculate_metrics(stats)
        
        return result
    
    def _calculate_metrics(self, stats: Dict) -> Dict:
        """Calculate derived metrics"""
        count = stats["count"]
        if count == 0:
            return stats
        
        avg_duration = stats["total_duration"] / count
        error_rate = (stats["errors"] / count * 100) if count > 0 else 0
        
        return {
            "requests": count,
            "avg_duration_ms": round(avg_duration * 1000, 2),
            "min_duration_ms": round(stats["min_duration"] * 1000, 2),
            "max_duration_ms": round(stats["max_duration"] * 1000, 2),
            "success": stats["success"],
            "errors": stats["errors"],
            "error_rate": f"{error_rate:.2f}%"
        }
    
    def get_recent_requests(self, limit: int = 10) -> List[Dict]:
        """Get most recent requests"""
        recent = list(self.request_history)[-limit:]
        return [
            {
                "endpoint": r["endpoint"],
                "method": r["method"],
                "duration_ms": round(r["duration"] * 1000, 2),
                "status": r["status_code"],
                "time": r["timestamp"].isoformat()
            }
            for r in recent
        ]
    
    def get_throughput_stats(self, window_seconds: int = 60) -> Dict:
        """Calculate requests per second over time window"""
        now = datetime.utcnow()
        cutoff = now - timedelta(seconds=window_seconds)
        
        recent = [r for r in self.request_history if r["timestamp"] > cutoff]
        
        if not recent:
            return {"requests_per_second": 0, "window_seconds": window_seconds}
        
        rps = len(recent) / window_seconds
        
        return {
            "requests_per_second": round(rps, 2),
            "total_requests": len(recent),
            "window_seconds": window_seconds
        }
    
    def get_system_metrics(self) -> Dict:
        """Get current system resource usage"""
        try:
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            # Get process-specific metrics
            process = psutil.Process()
            process_memory = process.memory_info()
            
            return {
                "cpu": {
                    "percent": cpu_percent,
                    "count": psutil.cpu_count()
                },
                "memory": {
                    "total_gb": round(memory.total / (1024**3), 2),
                    "available_gb": round(memory.available / (1024**3), 2),
                    "percent_used": memory.percent
                },
                "disk": {
                    "total_gb": round(disk.total / (1024**3), 2),
                    "free_gb": round(disk.free / (1024**3), 2),
                    "percent_used": disk.percent
                },
                "process": {
                    "memory_mb": round(process_memory.rss / (1024**2), 2),
                    "threads": process.num_threads()
                }
            }
        except Exception as e:
            return {"error": f"Failed to get system metrics: {str(e)}"}
    
    def get_full_report(self) -> Dict:
        """Get comprehensive performance report"""
        uptime = datetime.utcnow() - self.start_time
        
        return {
            "uptime": {
                "seconds": int(uptime.total_seconds()),
                "formatted": str(uptime).split('.')[0]
            },
            "total_requests": len(self.request_history),
            "endpoints": self.get_endpoint_stats(),
            "throughput": self.get_throughput_stats(),
            "system": self.get_system_metrics(),
            "recent_requests": self.get_recent_requests(5)
        }
    
    def reset_stats(self):
        """Reset all statistics"""
        self.request_history.clear()
        self.endpoint_stats.clear()
        self.start_time = datetime.utcnow()


def track_performance(monitor: PerformanceMonitor):
    """
    Decorator to track endpoint performance
    
    Usage:
        @track_performance(monitor)
        async def my_endpoint():
            return {"data": "response"}
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            status_code = 200
            
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                status_code = 500
                raise
            finally:
                duration = time.time() - start_time
                endpoint = func.__name__
                monitor.record_request(
                    endpoint=endpoint,
                    method="GET",  # Could be enhanced to detect actual method
                    duration=duration,
                    status_code=status_code
                )
        
        return wrapper
    return decorator


# Performance monitoring middleware
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request, Response


class PerformanceMonitoringMiddleware(BaseHTTPMiddleware):
    """
    Middleware to automatically track all request performance
    """
    
    def __init__(self, app, monitor: Optional[PerformanceMonitor] = None):
        super().__init__(app)
        self.monitor = monitor
    
    async def dispatch(self, request: Request, call_next) -> Response:
        start_time = time.time()
        
        # Get monitor from app state if not provided
        if not self.monitor and hasattr(request.app.state, 'monitor'):
            self.monitor = request.app.state.monitor
        
        try:
            response = await call_next(request)
            duration = time.time() - start_time
            
            # Record metrics if monitor is available
            if self.monitor:
                self.monitor.record_request(
                    endpoint=request.url.path,
                    method=request.method,
                    duration=duration,
                    status_code=response.status_code
                )
            
            # Add performance header
            response.headers["X-Process-Time"] = f"{duration:.3f}s"
            
            return response
        
        except Exception as e:
            duration = time.time() - start_time
            if self.monitor:
                self.monitor.record_request(
                    endpoint=request.url.path,
                    method=request.method,
                    duration=duration,
                    status_code=500
                )
            raise
    
    def get_monitor(self) -> PerformanceMonitor:
        """Get the performance monitor instance"""
        return self.monitor
