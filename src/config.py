"""
配置加载器模块

负责从 config.yaml 加载配置，并提供便捷的访问接口。
支持命令行参数覆盖配置文件中的值。
"""

import os
import yaml
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from pathlib import Path


@dataclass
class APIConfig:
    """API 配置"""
    base_url: str
    api_key: str
    model: str
    timeout_seconds: int = 120
    temperature: float = 0.1
    max_tokens: int = 4096


@dataclass
class OCRConfig(APIConfig):
    """GLM-OCR 配置"""
    pass


@dataclass
class LLMConfig(APIConfig):
    """LLM 配置"""
    pass


@dataclass
class RetryConfig:
    """重试配置"""
    max_retries: int = 3
    base_delay_seconds: float = 2.0
    delay_multiplier: float = 2.0
    max_delay_seconds: float = 30.0
    retryable_errors: List[str] = field(default_factory=lambda: [
        "timeout", "rate_limit", "server_error", "json_parse_error"
    ])


@dataclass
class PathsConfig:
    """路径配置"""
    input_dir: str = "./contracts"
    output_dir: str = "./output"
    failed_dir: str = "./output/failed"
    log_dir: str = "./logs"
    database: str = "./output/contracts.db"


@dataclass
class ProcessingConfig:
    """处理配置"""
    extraction_mode: str = "step_by_step"
    skip_completed: bool = True
    parallel_steps: bool = False
    max_concurrent_contracts: int = 1


@dataclass
class QualityConfig:
    """质量控制配置"""
    min_confidence_for_auto_approve: float = 0.9
    min_confidence_for_storage: float = 0.5
    require_step_1_2_success: bool = True


@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    console_output: bool = True
    file_rotation: str = "daily"
    max_log_files: int = 30


@dataclass
class Config:
    """主配置类"""
    ocr: OCRConfig
    llm: LLMConfig
    retry: RetryConfig = field(default_factory=RetryConfig)
    paths: PathsConfig = field(default_factory=PathsConfig)
    processing: ProcessingConfig = field(default_factory=ProcessingConfig)
    quality: QualityConfig = field(default_factory=QualityConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    
    @classmethod
    def from_yaml(cls, config_path: str = "config.yaml") -> "Config":
        """从 YAML 文件加载配置"""
        path = Path(config_path)
        if not path.exists():
            raise FileNotFoundError(f"配置文件不存在: {config_path}")
        
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        
        # 解析 API 配置
        ocr_data = data.get("api", {}).get("ocr", {})
        llm_data = data.get("api", {}).get("llm", {})
        
        ocr_config = OCRConfig(
            base_url=ocr_data.get("base_url", ""),
            api_key=ocr_data.get("api_key", ""),
            model=ocr_data.get("model", "glm-ocr"),
            timeout_seconds=ocr_data.get("timeout_seconds", 120),
        )
        
        llm_config = LLMConfig(
            base_url=llm_data.get("base_url", ""),
            api_key=llm_data.get("api_key", ""),
            model=llm_data.get("model", ""),
            temperature=llm_data.get("temperature", 0.1),
            max_tokens=llm_data.get("max_tokens", 4096),
            timeout_seconds=llm_data.get("timeout_seconds", 120),
        )
        
        # 解析重试配置
        retry_data = data.get("retry", {})
        retry_config = RetryConfig(
            max_retries=retry_data.get("max_retries", 3),
            base_delay_seconds=retry_data.get("base_delay_seconds", 2.0),
            delay_multiplier=retry_data.get("delay_multiplier", 2.0),
            max_delay_seconds=retry_data.get("max_delay_seconds", 30.0),
            retryable_errors=retry_data.get("retryable_errors", []),
        )
        
        # 解析路径配置
        paths_data = data.get("paths", {})
        paths_config = PathsConfig(
            input_dir=paths_data.get("input_dir", "./contracts"),
            output_dir=paths_data.get("output_dir", "./output"),
            failed_dir=paths_data.get("failed_dir", "./output/failed"),
            log_dir=paths_data.get("log_dir", "./logs"),
            database=paths_data.get("database", "./output/contracts.db"),
        )
        
        # 解析处理配置
        proc_data = data.get("processing", {})
        proc_config = ProcessingConfig(
            extraction_mode=proc_data.get("extraction_mode", "step_by_step"),
            skip_completed=proc_data.get("skip_completed", True),
            parallel_steps=proc_data.get("parallel_steps", False),
            max_concurrent_contracts=proc_data.get("max_concurrent_contracts", 1),
        )
        
        # 解析质量配置
        quality_data = data.get("quality", {})
        quality_config = QualityConfig(
            min_confidence_for_auto_approve=quality_data.get("min_confidence_for_auto_approve", 0.9),
            min_confidence_for_storage=quality_data.get("min_confidence_for_storage", 0.5),
            require_step_1_2_success=quality_data.get("require_step_1_2_success", True),
        )
        
        # 解析日志配置
        log_data = data.get("logging", {})
        log_config = LoggingConfig(
            level=log_data.get("level", "INFO"),
            console_output=log_data.get("console_output", True),
            file_rotation=log_data.get("file_rotation", "daily"),
            max_log_files=log_data.get("max_log_files", 30),
        )
        
        return cls(
            ocr=ocr_config,
            llm=llm_config,
            retry=retry_config,
            paths=paths_config,
            processing=proc_config,
            quality=quality_config,
            logging=log_config,
        )
    
    def apply_overrides(self, **kwargs) -> None:
        """应用命令行参数覆盖"""
        for key, value in kwargs.items():
            if value is None:
                continue
            # 支持点分隔的路径，如 "paths.input_dir"
            parts = key.split(".")
            obj = self
            for part in parts[:-1]:
                obj = getattr(obj, part)
            setattr(obj, parts[-1], value)


# 全局配置实例（延迟加载）
_config: Optional[Config] = None


def get_config(config_path: str = "config.yaml") -> Config:
    """获取配置实例（单例）"""
    global _config
    if _config is None:
        _config = Config.from_yaml(config_path)
    return _config


def reload_config(config_path: str = "config.yaml") -> Config:
    """重新加载配置"""
    global _config
    _config = Config.from_yaml(config_path)
    return _config
