"""
API 客户端模块

负责与 LLM API 通信：
- 支持 GLM-OCR 和 LLM 两种 API
- 内置重试机制
- Token 消耗统计
- 请求/响应日志
"""

import json
import time
import base64
from typing import Dict, Any, Optional, Tuple
from pathlib import Path
import requests
from requests.exceptions import RequestException, Timeout

from ..config import LLMConfig, OCRConfig, RetryConfig
from ..utils.retry import retry_call, RetryError, API_RETRY_KEYWORDS
from ..utils.logger import ContractLogger


class APIClientError(Exception):
    """API 客户端错误"""
    pass


class JSONParseError(Exception):
    """JSON 解析错误"""
    pass


class LLMClient:
    """LLM API 客户端"""
    
    def __init__(
        self,
        config: LLMConfig,
        retry_config: RetryConfig,
        logger: Optional[ContractLogger] = None,
    ):
        self.config = config
        self.retry_config = retry_config
        self.logger = logger
        
        # 统计信息
        self.total_tokens = 0
        self.total_calls = 0
        self.total_time_ms = 0
    
    def call(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Tuple[str, int, int]:
        """
        调用 LLM API
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            temperature: 温度参数（可选，覆盖默认值）
            max_tokens: 最大 token 数（可选，覆盖默认值）
        
        Returns:
            (响应文本, 使用的 token 数, 耗时毫秒)
        
        Raises:
            APIClientError: API 调用失败
            JSONParseError: JSON 解析失败（如果需要）
        """
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key}",
        }
        
        payload = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature if temperature is not None else self.config.temperature,
            "max_tokens": max_tokens if max_tokens is not None else self.config.max_tokens,
        }
        
        start_time = time.time()
        
        def _make_request():
            response = requests.post(
                self.config.base_url,
                headers=headers,
                json=payload,
                timeout=self.config.timeout_seconds,
            )
            
            if response.status_code != 200:
                error_msg = f"API 返回错误: {response.status_code} - {response.text}"
                if "rate limit" in response.text.lower():
                    error_msg = f"rate_limit: {error_msg}"
                elif "timeout" in response.text.lower():
                    error_msg = f"timeout: {error_msg}"
                raise APIClientError(error_msg)
            
            return response.json()
        
        try:
            result = retry_call(
                _make_request,
                max_retries=self.retry_config.max_retries,
                base_delay=self.retry_config.base_delay_seconds,
                exponential_base=self.retry_config.delay_multiplier,
                max_delay=self.retry_config.max_delay_seconds,
                retryable_error_messages=API_RETRY_KEYWORDS + ["json_parse"],
                on_retry=self._on_retry if self.logger else None,
            )
        except RetryError as e:
            raise APIClientError(f"API 调用重试失败: {e}") from e.last_exception
        
        duration_ms = int((time.time() - start_time) * 1000)
        
        # 解析响应 - 内容在 content 字段
        try:
            choice = result["choices"][0]["message"]
            content = choice.get("content", "")
            tokens_used = result.get("usage", {}).get("total_tokens", 0)
        except (KeyError, IndexError) as e:
            raise APIClientError(f"API 响应格式错误: {e}")
        
        # 更新统计
        self.total_tokens += tokens_used
        self.total_calls += 1
        self.total_time_ms += duration_ms
        
        if self.logger:
            self.logger.api_call(self.config.model, tokens_used, duration_ms)
        
        return content, tokens_used, duration_ms
    
    def _on_retry(self, attempt: int, exception: Exception, delay: float) -> None:
        """重试回调"""
        if self.logger:
            self.logger.warning(f"API 调用重试 ({attempt}): {exception}, 等待 {delay:.1f}s")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            "total_tokens": self.total_tokens,
            "total_calls": self.total_calls,
            "total_time_ms": self.total_time_ms,
        }


class OCRClient:
    """GLM-OCR API 客户端"""
    
    def __init__(
        self,
        config: OCRConfig,
        retry_config: RetryConfig,
        logger: Optional[ContractLogger] = None,
    ):
        self.config = config
        self.retry_config = retry_config
        self.logger = logger
    
    def parse_file(self, file_path: str) -> Tuple[str, int]:
        """
        解析文件（支持图片和 PDF）
        
        Args:
            file_path: 文件路径
        
        Returns:
            (Markdown 文本, 耗时毫秒)
        """
        headers = {
            "Authorization": self.config.api_key,
        }
        
        # 读取文件并转为 base64
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        with open(path, "rb") as f:
            file_data = f.read()
        
        # 构建 data URL
        mime_type = self._get_mime_type(path.suffix)
        base64_data = base64.b64encode(file_data).decode("utf-8")
        file_url = f"data:{mime_type};base64,{base64_data}"
        
        payload = {
            "model": self.config.model,
            "file": file_url,
        }
        
        start_time = time.time()
        
        def _make_request():
            response = requests.post(
                self.config.base_url,
                headers=headers,
                json=payload,
                timeout=self.config.timeout_seconds,
            )
            
            if response.status_code != 200:
                raise APIClientError(f"OCR API 错误: {response.status_code} - {response.text}")
            
            return response.json()
        
        try:
            result = retry_call(
                _make_request,
                max_retries=self.retry_config.max_retries,
                base_delay=self.retry_config.base_delay_seconds,
                exponential_base=self.retry_config.delay_multiplier,
                max_delay=self.retry_config.max_delay_seconds,
                retryable_error_messages=API_RETRY_KEYWORDS,
            )
        except RetryError as e:
            raise APIClientError(f"OCR API 调用失败: {e}") from e.last_exception
        
        duration_ms = int((time.time() - start_time) * 1000)
        
        # 解析响应 - GLM-OCR 返回格式
        # 实际格式: {"md_results": "markdown字符串", "layout_details": [...], ...}
        try:
            if isinstance(result, dict):
                md_results = result.get("md_results")
                if isinstance(md_results, str):
                    # md_results 直接是字符串
                    content = md_results
                elif isinstance(md_results, list):
                    # 兼容列表格式
                    parts = []
                    for item in md_results:
                        if isinstance(item, str):
                            parts.append(item)
                        elif isinstance(item, dict):
                            parts.append(item.get("text", ""))
                    content = "\n\n".join(parts)
                else:
                    # 其他情况，尝试其他字段
                    content = result.get("text", "") or result.get("content", "") or ""
            elif isinstance(result, str):
                content = result
            else:
                content = str(result)
                
        except Exception as e:
            raise APIClientError(f"OCR 响应解析失败: {e}")
        
        if self.logger:
            self.logger.debug(f"OCR 解析完成: {path.name}, 耗时 {duration_ms}ms")
        
        return content, duration_ms
    
    def _get_mime_type(self, suffix: str) -> str:
        """获取 MIME 类型"""
        mime_map = {
            ".pdf": "application/pdf",
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".gif": "image/gif",
            ".webp": "image/webp",
            ".bmp": "image/bmp",
        }
        return mime_map.get(suffix.lower(), "application/octet-stream")
    
    def is_ocr_needed(self, file_path: str) -> bool:
        """判断文件是否需要 OCR"""
        suffix = Path(file_path).suffix.lower()
        return suffix in [".pdf", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".bmp"]
