"""
重试机制模块

提供灵活的重试装饰器和重试函数：
- 指数退避策略
- 可配置的重试次数和延迟
- 支持特定异常类型重试
- 重试日志记录
"""

import time
import random
from functools import wraps
from typing import Callable, Type, Tuple, Optional, Any, List
import logging


class RetryError(Exception):
    """重试次数耗尽后抛出的异常"""
    def __init__(self, message: str, last_exception: Optional[Exception] = None):
        super().__init__(message)
        self.last_exception = last_exception


def retry_with_backoff(
    max_retries: int = 3,
    base_delay: float = 2.0,
    max_delay: float = 30.0,
    exponential_base: float = 2.0,
    jitter: bool = True,
    retryable_exceptions: Optional[Tuple[Type[Exception], ...]] = None,
    retryable_error_messages: Optional[List[str]] = None,
    on_retry: Optional[Callable[[int, Exception, float], None]] = None,
):
    """
    带指数退避的重试装饰器
    
    Args:
        max_retries: 最大重试次数
        base_delay: 基础延迟时间（秒）
        max_delay: 最大延迟时间（秒）
        exponential_base: 指数基数
        jitter: 是否添加随机抖动
        retryable_exceptions: 可重试的异常类型元组
        retryable_error_messages: 可重试的错误消息关键词列表
        on_retry: 重试时的回调函数 (attempt, exception, delay)
    
    Returns:
        装饰后的函数
    
    Example:
        @retry_with_backoff(max_retries=3, base_delay=2.0)
        def call_api():
            return requests.get("https://api.example.com")
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    
                    # 检查是否可重试
                    if not _is_retryable(e, retryable_exceptions, retryable_error_messages):
                        raise
                    
                    # 最后一次尝试不等待
                    if attempt == max_retries:
                        break
                    
                    # 计算延迟时间（指数退避）
                    delay = min(base_delay * (exponential_base ** attempt), max_delay)
                    
                    # 添加随机抖动
                    if jitter:
                        delay = delay * (0.5 + random.random())
                    
                    # 调用重试回调
                    if on_retry:
                        on_retry(attempt + 1, e, delay)
                    
                    # 等待
                    time.sleep(delay)
            
            # 所有重试都失败
            raise RetryError(
                f"函数 {func.__name__} 重试 {max_retries} 次后仍然失败",
                last_exception
            )
        
        return wrapper
    return decorator


def retry_call(
    func: Callable,
    args: tuple = (),
    kwargs: dict = None,
    max_retries: int = 3,
    base_delay: float = 2.0,
    max_delay: float = 30.0,
    exponential_base: float = 2.0,
    jitter: bool = True,
    retryable_exceptions: Optional[Tuple[Type[Exception], ...]] = None,
    retryable_error_messages: Optional[List[str]] = None,
    on_retry: Optional[Callable[[int, Exception, float], None]] = None,
) -> Any:
    """
    带重试的函数调用
    
    Args:
        func: 要调用的函数
        args: 位置参数
        kwargs: 关键字参数
        max_retries: 最大重试次数
        base_delay: 基础延迟时间（秒）
        max_delay: 最大延迟时间（秒）
        exponential_base: 指数基数
        jitter: 是否添加随机抖动
        retryable_exceptions: 可重试的异常类型元组
        retryable_error_messages: 可重试的错误消息关键词列表
        on_retry: 重试时的回调函数
    
    Returns:
        函数返回值
    """
    if kwargs is None:
        kwargs = {}
    
    last_exception = None
    
    for attempt in range(max_retries + 1):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            last_exception = e
            
            # 检查是否可重试
            if not _is_retryable(e, retryable_exceptions, retryable_error_messages):
                raise
            
            # 最后一次尝试不等待
            if attempt == max_retries:
                break
            
            # 计算延迟时间
            delay = min(base_delay * (exponential_base ** attempt), max_delay)
            
            if jitter:
                delay = delay * (0.5 + random.random())
            
            if on_retry:
                on_retry(attempt + 1, e, delay)
            
            time.sleep(delay)
    
    raise RetryError(
        f"函数 {func.__name__} 重试 {max_retries} 次后仍然失败",
        last_exception
    )


def _is_retryable(
    exception: Exception,
    retryable_exceptions: Optional[Tuple[Type[Exception], ...]] = None,
    retryable_error_messages: Optional[List[str]] = None,
) -> bool:
    """
    判断异常是否可重试
    
    Args:
        exception: 异常实例
        retryable_exceptions: 可重试的异常类型元组
        retryable_error_messages: 可重试的错误消息关键词列表
    
    Returns:
        是否可重试
    """
    # 如果指定了异常类型，检查是否匹配
    if retryable_exceptions:
        if isinstance(exception, retryable_exceptions):
            return True
    
    # 如果指定了错误消息关键词，检查消息
    if retryable_error_messages:
        error_msg = str(exception).lower()
        for keyword in retryable_error_messages:
            if keyword.lower() in error_msg:
                return True
    
    # 如果两者都没指定，默认所有异常都可重试
    if retryable_exceptions is None and retryable_error_messages is None:
        return True
    
    return False


# 预定义的常见网络异常
NETWORK_EXCEPTIONS = (
    ConnectionError,
    TimeoutError,
    OSError,
)

# API 相关异常关键词
API_RETRY_KEYWORDS = [
    "timeout",
    "rate limit",
    "too many requests",
    "service unavailable",
    "internal server error",
    "bad gateway",
    "gateway timeout",
    "json",
    "parse",
]
