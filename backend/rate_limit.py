"""
限流模块

实现简单的IP限流
"""

from fastapi import Request, HTTPException
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, Tuple
import asyncio


class RateLimiter:
    """滑动窗口限流器"""
    
    def __init__(self, requests_per_minute: int = 60, requests_per_hour: int = 1000):
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
        self._requests: Dict[str, list] = defaultdict(list)
        self._lock = asyncio.Lock()
    
    async def is_allowed(self, key: str) -> Tuple[bool, dict]:
        """
        检查是否允许请求
        
        Returns:
            (is_allowed, info) - 是否允许和限流信息
        """
        async with self._lock:
            now = datetime.now()
            minute_ago = now - timedelta(minutes=1)
            hour_ago = now - timedelta(hours=1)
            
            # 获取该key的请求记录
            requests = self._requests[key]
            
            # 清理过期记录
            requests[:] = [r for r in requests if r > hour_ago]
            
            # 统计
            minute_count = sum(1 for r in requests if r > minute_ago)
            hour_count = len(requests)
            
            info = {
                "minute_count": minute_count,
                "hour_count": hour_count,
                "minute_limit": self.requests_per_minute,
                "hour_limit": self.requests_per_hour,
            }
            
            # 检查限制
            if minute_count >= self.requests_per_minute:
                return False, {**info, "reason": "超过每分钟限制"}
            
            if hour_count >= self.requests_per_hour:
                return False, {**info, "reason": "超过每小时限制"}
            
            # 记录本次请求
            requests.append(now)
            
            return True, info
    
    async def check_or_raise(self, key: str) -> dict:
        """检查限流，超限抛出异常"""
        allowed, info = await self.is_allowed(key)
        if not allowed:
            raise HTTPException(
                status_code=429,
                detail=f"请求过于频繁，请稍后再试。{info.get('reason', '')}",
                headers={"Retry-After": "60"}
            )
        return info


# 全局限流器
rate_limiter = RateLimiter(
    requests_per_minute=60,
    requests_per_hour=1000
)


async def check_rate_limit(request: Request):
    """限流中间件"""
    # 使用IP作为限流key
    client_ip = request.client.host if request.client else "unknown"
    await rate_limiter.check_or_raise(client_ip)
