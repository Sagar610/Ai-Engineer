"""
Rate limiting service using Redis.
Implements sliding window rate limiting for API endpoints.
"""

import time
from typing import Optional
import aioredis
import logging

from app.core.config import settings
from app.models.user import User

logger = logging.getLogger(__name__)


class RateLimiter:
    """Redis-based rate limiter with sliding window algorithm."""
    
    def __init__(self):
        self.redis_url = settings.redis_url
        self._redis = None
    
    async def _get_redis(self) -> aioredis.Redis:
        """Get Redis connection (lazy loading)."""
        if self._redis is None:
            try:
                self._redis = aioredis.from_url(
                    self.redis_url,
                    encoding="utf-8",
                    decode_responses=True,
                    socket_connect_timeout=5,
                    socket_timeout=5,
                    retry_on_timeout=True,
                    health_check_interval=30,
                )
                # Test connection
                await self._redis.ping()
                logger.info("Redis connection established")
            except Exception as e:
                logger.error(f"Redis connection failed: {e}")
                raise
        return self._redis
    
    async def check_rate_limit(
        self, 
        identifier: str, 
        user: Optional[User] = None
    ) -> bool:
        """
        Check if request is within rate limits.
        
        Args:
            identifier: Unique identifier (user ID or IP)
            user: Optional user object for premium limits
            
        Returns:
            True if request is allowed, False if rate limited
        """
        try:
            redis = await self._get_redis()
            
            # Determine rate limits based on user tier
            if user and user.is_premium:
                requests_per_minute = settings.rate_limit_requests_per_minute * 5  # 5x limit for premium
                requests_per_hour = settings.rate_limit_requests_per_hour * 5
            else:
                requests_per_minute = settings.rate_limit_requests_per_minute
                requests_per_hour = settings.rate_limit_requests_per_hour
            
            current_time = int(time.time())
            
            # Check minute window
            minute_key = f"rate_limit:minute:{identifier}:{current_time // 60}"
            minute_count = await redis.incr(minute_key)
            
            if minute_count == 1:
                await redis.expire(minute_key, 60)  # Expire after 1 minute
            
            if minute_count > requests_per_minute:
                logger.warning(f"Rate limit exceeded (minute): {identifier} - {minute_count}/{requests_per_minute}")
                return False
            
            # Check hour window
            hour_key = f"rate_limit:hour:{identifier}:{current_time // 3600}"
            hour_count = await redis.incr(hour_key)
            
            if hour_count == 1:
                await redis.expire(hour_key, 3600)  # Expire after 1 hour
            
            if hour_count > requests_per_hour:
                logger.warning(f"Rate limit exceeded (hour): {identifier} - {hour_count}/{requests_per_hour}")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Rate limit check failed: {e}")
            # Fail open - allow request if Redis is down
            return True
    
    async def get_rate_limit_info(
        self, 
        identifier: str, 
        user: Optional[User] = None
    ) -> dict:
        """
        Get current rate limit status for identifier.
        
        Args:
            identifier: Unique identifier (user ID or IP)
            user: Optional user object for premium limits
            
        Returns:
            Dict with rate limit information
        """
        try:
            redis = await self._get_redis()
            
            # Determine rate limits based on user tier
            if user and user.is_premium:
                requests_per_minute = settings.rate_limit_requests_per_minute * 5
                requests_per_hour = settings.rate_limit_requests_per_hour * 5
            else:
                requests_per_minute = settings.rate_limit_requests_per_minute
                requests_per_hour = settings.rate_limit_requests_per_hour
            
            current_time = int(time.time())
            
            # Get current counts
            minute_key = f"rate_limit:minute:{identifier}:{current_time // 60}"
            hour_key = f"rate_limit:hour:{identifier}:{current_time // 3600}"
            
            minute_count = await redis.get(minute_key) or 0
            hour_count = await redis.get(hour_key) or 0
            
            return {
                "requests_per_minute": {
                    "limit": requests_per_minute,
                    "used": int(minute_count),
                    "remaining": max(0, requests_per_minute - int(minute_count)),
                    "reset_time": (current_time // 60 + 1) * 60
                },
                "requests_per_hour": {
                    "limit": requests_per_hour,
                    "used": int(hour_count),
                    "remaining": max(0, requests_per_hour - int(hour_count)),
                    "reset_time": (current_time // 3600 + 1) * 3600
                },
                "is_premium": user.is_premium if user else False
            }
            
        except Exception as e:
            logger.error(f"Failed to get rate limit info: {e}")
            return {
                "requests_per_minute": {"limit": 0, "used": 0, "remaining": 0, "reset_time": 0},
                "requests_per_hour": {"limit": 0, "used": 0, "remaining": 0, "reset_time": 0},
                "is_premium": False,
                "error": str(e)
            }
    
    async def reset_rate_limit(self, identifier: str) -> bool:
        """
        Reset rate limit for identifier (admin function).
        
        Args:
            identifier: Unique identifier to reset
            
        Returns:
            True if successful, False otherwise
        """
        try:
            redis = await self._get_redis()
            
            current_time = int(time.time())
            
            # Delete current minute and hour keys
            minute_key = f"rate_limit:minute:{identifier}:{current_time // 60}"
            hour_key = f"rate_limit:hour:{identifier}:{current_time // 3600}"
            
            await redis.delete(minute_key, hour_key)
            
            logger.info(f"Rate limit reset for identifier: {identifier}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to reset rate limit: {e}")
            return False
    
    async def close(self):
        """Close Redis connection."""
        if self._redis:
            await self._redis.close()
            logger.info("Redis connection closed")