"""
数据模型定义

使用 Pydantic 定义 API 的请求/响应模型
"""

from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class ContractStatus(str, Enum):
    """合同状态"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ProcessingStep(BaseModel):
    """处理步骤状态"""
    step_number: int
    step_name: str
    status: str  # pending, processing, completed, failed
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    duration_ms: Optional[int] = None
    error: Optional[str] = None


# ==================== 请求模型 ====================

class ContractUploadRequest(BaseModel):
    """合同上传请求"""
    filename: str
    content_type: str


class ContractQueryRequest(BaseModel):
    """合同查询请求"""
    page: int = 1
    page_size: int = 20
    search: Optional[str] = None
    contract_type: Optional[str] = None
    status: Optional[str] = None
    sort_by: str = "created_at"
    sort_order: str = "desc"


class ConfigUpdateRequest(BaseModel):
    """配置更新请求"""
    api_llm_base_url: Optional[str] = None
    api_llm_model: Optional[str] = None
    api_llm_max_tokens: Optional[int] = None


# ==================== 响应模型 ====================

class ContractListItem(BaseModel):
    """合同列表项"""
    id: int
    file_name: str
    contract_name: Optional[str]
    contract_type: Optional[str]
    party_a: Optional[str]
    party_b: Optional[str]
    total_amount: Optional[str]
    sign_date: Optional[str]
    end_date: Optional[str]
    status: str
    confidence_score: Optional[float]
    created_at: str
    completed_at: Optional[str]


class ContractListResponse(BaseModel):
    """合同列表响应"""
    items: List[ContractListItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class ContractDetailResponse(BaseModel):
    """合同详情响应"""
    id: int
    file_name: str
    status: str
    confidence_score: Optional[float]
    created_at: str
    updated_at: str
    completed_at: Optional[str]
    error_message: Optional[str]
    
    # 汇总字段
    contract_no: Optional[str]
    contract_name: Optional[str]
    contract_type: Optional[str]
    sign_date: Optional[str]
    start_date: Optional[str]
    end_date: Optional[str]
    total_amount: Optional[str]
    party_a: Optional[str]
    party_b: Optional[str]
    
    # 提取结果
    extraction_results: Dict[str, Any] = {}
    
    # 处理步骤
    processing_steps: List[ProcessingStep] = []


class ProcessingStatusResponse(BaseModel):
    """处理状态响应"""
    contract_id: int
    file_name: str
    status: str
    current_step: Optional[int]
    total_steps: int
    step_name: Optional[str]
    progress: float  # 0-100
    started_at: Optional[str]
    error: Optional[str]


class StatsSummaryResponse(BaseModel):
    """统计汇总响应"""
    total_contracts: int
    completed_contracts: int
    failed_contracts: int
    processing_contracts: int
    total_amount: str
    avg_confidence: str
    expiring_soon: int
    status_distribution: Dict[str, int]
    type_distribution: Dict[str, int]


class SystemStatusResponse(BaseModel):
    """系统状态响应"""
    status: str  # ok, error
    database: str
    api_llm: str
    api_ocr: str
    uptime_seconds: int
    version: str


class UploadResponse(BaseModel):
    """上传响应"""
    success: bool
    contract_id: Optional[int]
    message: str
    filename: str


class ApiResponse(BaseModel):
    """通用API响应"""
    success: bool
    message: str
    data: Optional[Any] = None
