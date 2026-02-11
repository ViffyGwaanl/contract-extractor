"""
日志系统模块

提供完整的日志记录功能：
- 控制台彩色输出
- 文件日志，按日期轮转
- 记录API调用耗时、token消耗
- 处理进度实时输出
"""

import os
import sys
import logging
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any
from functools import wraps
import json


class ColoredFormatter(logging.Formatter):
    """彩色日志格式化器"""
    
    # ANSI 颜色代码
    COLORS = {
        'DEBUG': '\033[36m',      # 青色
        'INFO': '\033[32m',       # 绿色
        'WARNING': '\033[33m',    # 黄色
        'ERROR': '\033[31m',      # 红色
        'CRITICAL': '\033[35m',   # 紫色
    }
    RESET = '\033[0m'
    
    def format(self, record):
        # 添加颜色
        color = self.COLORS.get(record.levelname, self.RESET)
        record.levelname = f"{color}{record.levelname}{self.RESET}"
        return super().format(record)


class ContractLogger:
    """合同提取系统日志器"""
    
    def __init__(
        self,
        name: str = "contract_extractor",
        level: str = "INFO",
        log_dir: str = "./logs",
        console_output: bool = True,
        file_rotation: str = "daily",
        max_log_files: int = 30,
    ):
        self.name = name
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # 创建 logger
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, level.upper()))
        self.logger.handlers.clear()  # 清除已有处理器
        
        # 日志格式
        detailed_format = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
        simple_format = "%(asctime)s | %(levelname)s | %(message)s"
        
        # 控制台处理器
        if console_output:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(logging.DEBUG)
            console_handler.setFormatter(ColoredFormatter(simple_format, datefmt="%H:%M:%S"))
            self.logger.addHandler(console_handler)
        
        # 文件处理器（按日期轮转）
        self.log_file = self._get_log_file()
        file_handler = logging.FileHandler(self.log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(logging.Formatter(detailed_format, datefmt="%Y-%m-%d %H:%M:%S"))
        self.logger.addHandler(file_handler)
        
        self.max_log_files = max_log_files
        self._cleanup_old_logs()
        
        # 统计信息
        self.stats: Dict[str, Any] = {
            "total_contracts": 0,
            "successful": 0,
            "failed": 0,
            "total_tokens": 0,
            "total_api_time_ms": 0,
            "start_time": None,
        }
    
    def _get_log_file(self) -> Path:
        """获取当前日志文件路径"""
        today = datetime.now().strftime("%Y%m%d")
        return self.log_dir / f"extractor_{today}.log"
    
    def _cleanup_old_logs(self) -> None:
        """清理旧日志文件"""
        log_files = sorted(self.log_dir.glob("extractor_*.log"))
        if len(log_files) > self.max_log_files:
            for old_file in log_files[:-self.max_log_files]:
                old_file.unlink()
    
    def start_processing(self, total_contracts: int) -> None:
        """开始处理"""
        self.stats["start_time"] = time.time()
        self.stats["total_contracts"] = total_contracts
        self.logger.info(f"{'='*60}")
        self.logger.info(f"开始批量处理，共 {total_contracts} 个合同文件")
        self.logger.info(f"{'='*60}")
    
    def contract_start(self, file_name: str, index: int, total: int) -> None:
        """合同开始处理"""
        self.logger.info(f"[{index}/{total}] 开始处理: {file_name}")
    
    def contract_success(self, file_name: str, confidence: float, duration_ms: int) -> None:
        """合同处理成功"""
        self.stats["successful"] += 1
        self.logger.info(f"✓ 完成: {file_name} (置信度: {confidence:.2f}, 耗时: {duration_ms}ms)")
    
    def contract_failed(self, file_name: str, error: str) -> None:
        """合同处理失败"""
        self.stats["failed"] += 1
        self.logger.error(f"✗ 失败: {file_name} - {error}")
    
    def step_start(self, file_name: str, step_name: str, step_num: int) -> None:
        """步骤开始"""
        self.logger.debug(f"  [{file_name}] 步骤 {step_num}: {step_name} 开始")
    
    def step_success(
        self, 
        file_name: str, 
        step_name: str, 
        step_num: int,
        duration_ms: int,
        tokens_used: int = 0
    ) -> None:
        """步骤成功"""
        self.stats["total_tokens"] += tokens_used
        self.stats["total_api_time_ms"] += duration_ms
        token_info = f", tokens: {tokens_used}" if tokens_used > 0 else ""
        self.logger.debug(f"  [{file_name}] 步骤 {step_num}: {step_name} 完成 ({duration_ms}ms{token_info})")
    
    def step_failed(self, file_name: str, step_name: str, step_num: int, error: str) -> None:
        """步骤失败"""
        self.logger.warning(f"  [{file_name}] 步骤 {step_num}: {step_name} 失败 - {error}")
    
    def step_retry(self, file_name: str, step_name: str, attempt: int, max_attempts: int, delay: float) -> None:
        """步骤重试"""
        self.logger.warning(f"  [{file_name}] 步骤 {step_name} 第 {attempt}/{max_attempts} 次重试 (等待 {delay}s)")
    
    def api_call(self, model: str, tokens_used: int, duration_ms: int) -> None:
        """记录 API 调用"""
        self.logger.debug(f"API调用: model={model}, tokens={tokens_used}, duration={duration_ms}ms")
    
    def finish_processing(self) -> Dict[str, Any]:
        """处理完成"""
        duration = time.time() - self.stats["start_time"] if self.stats["start_time"] else 0
        
        self.logger.info(f"{'='*60}")
        self.logger.info("批量处理完成")
        self.logger.info(f"  总计: {self.stats['total_contracts']} 个")
        self.logger.info(f"  成功: {self.stats['successful']} 个")
        self.logger.info(f"  失败: {self.stats['failed']} 个")
        self.logger.info(f"  总耗时: {duration:.2f}s")
        self.logger.info(f"  API调用总耗时: {self.stats['total_api_time_ms']/1000:.2f}s")
        self.logger.info(f"  总Token消耗: {self.stats['total_tokens']}")
        self.logger.info(f"{'='*60}")
        
        return {
            **self.stats,
            "total_duration_seconds": duration,
        }
    
    def info(self, msg: str) -> None:
        self.logger.info(msg)
    
    def debug(self, msg: str) -> None:
        self.logger.debug(msg)
    
    def warning(self, msg: str) -> None:
        self.logger.warning(msg)
    
    def error(self, msg: str) -> None:
        self.logger.error(msg)


# 全局日志实例
_logger: Optional[ContractLogger] = None


def get_logger(
    level: str = "INFO",
    log_dir: str = "./logs",
    console_output: bool = True,
    file_rotation: str = "daily",
    max_log_files: int = 30,
) -> ContractLogger:
    """获取日志实例"""
    global _logger
    if _logger is None:
        _logger = ContractLogger(
            level=level,
            log_dir=log_dir,
            console_output=console_output,
            file_rotation=file_rotation,
            max_log_files=max_log_files,
        )
    return _logger


def init_logger_from_config(config) -> ContractLogger:
    """从配置初始化日志"""
    global _logger
    _logger = ContractLogger(
        level=config.logging.level,
        log_dir=config.paths.log_dir,
        console_output=config.logging.console_output,
        file_rotation=config.logging.file_rotation,
        max_log_files=config.logging.max_log_files,
    )
    return _logger
