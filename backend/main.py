"""
合同信息提取系统 - Web API

FastAPI 后端服务，提供：
- 合同上传与管理
- 处理状态实时推送
- 统计分析API
"""

import os
import sys
import json
import asyncio
import uuid
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any

from fastapi import FastAPI, UploadFile, File, HTTPException, Query, BackgroundTasks, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi import WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.exceptions import HTTPException as StarletteHTTPException

# 认证
from backend.auth import (
    authenticate_user, create_access_token, decode_token,
    FAKE_USERS_DB, Token, User
)

# 限流
from backend.rate_limit import check_rate_limit

# 添加项目路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import (
    get_app_config, get_upload_dir, get_output_dir, 
    get_db_path, allowed_file, get_file_type
)
from backend.models.schemas import (
    ContractListResponse, ContractListItem, ContractDetailResponse,
    StatsSummaryResponse, SystemStatusResponse, UploadResponse,
    ProcessingStatusResponse, ProcessingStep, ApiResponse
)

# 导入核心处理模块
from src.storage.database import Database
from src.storage.file_manager import FileManager
from src.processor.api_client import LLMClient, OCRClient
from src.processor.step_extractors import ExtractionPipeline, STEPS

# ==================== 应用初始化 ====================

app = FastAPI(
    title="合同信息提取系统",
    description="AI驱动的合同信息提取与可视化管理系统",
    version="1.0.0",
    debug=True,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态文件和模板
templates = Jinja2Templates(directory=str(PROJECT_ROOT / "frontend" / "templates"))
app.mount("/static", StaticFiles(directory=str(PROJECT_ROOT / "frontend" / "static")), name="static")
app.mount("/output", StaticFiles(directory=str(PROJECT_ROOT / "output")), name="output")

# 全局状态
processing_status: Dict[int, Dict] = {}  # contract_id -> status
connected_websockets: List[WebSocket] = []
app_start_time = datetime.now()


# ==================== 工具函数 ====================

def get_db() -> Database:
    """获取数据库连接"""
    return Database(str(get_db_path()))


def broadcast_progress(contract_id: int, data: dict):
    """广播处理进度"""
    message = json.dumps({"contract_id": contract_id, **data}, ensure_ascii=False)
    for ws in connected_websockets[:]:
        try:
            asyncio.create_task(ws.send_text(message))
        except:
            connected_websockets.remove(ws)


# ==================== 中间件 ====================

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """限流中间件"""
    # 仅对API路径限流
    if request.url.path.startswith("/api"):
        try:
            await check_rate_limit(request)
        except HTTPException as e:
            return JSONResponse(
                status_code=e.status_code,
                content={"success": False, "error": {"code": e.status_code, "message": e.detail}}
            )
    
    response = await call_next(request)
    return response


# ==================== 异常处理 ====================

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc):
    """HTTP异常处理"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "code": exc.status_code,
                "message": exc.detail
            }
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc):
    """请求验证异常处理"""
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": {
                "code": 422,
                "message": "请求参数验证失败",
                "details": exc.errors()
            }
        }
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc):
    """全局异常处理"""
    import traceback
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": 500,
                "message": "服务器内部错误",
                "detail": str(exc) if app.debug else "请查看服务器日志"
            }
        }
    )


# ==================== 认证配置 ====================

security = HTTPBearer(auto_error=False)
AUTH_ENABLED = False  # 设为True启用认证


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """获取当前用户（可选认证）"""
    if not AUTH_ENABLED:
        return User(username="anonymous")
    
    if credentials is None:
        raise HTTPException(status_code=401, detail="未登录")
    
    token = credentials.credentials
    payload = decode_token(token)
    
    if payload is None:
        raise HTTPException(status_code=401, detail="Token无效或已过期")
    
    username = payload.get("sub")
    if username is None:
        raise HTTPException(status_code=401, detail="Token无效")
    
    return User(username=username)


# ==================== 页面路由 ====================

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """管理页面"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    """可视化大屏"""
    return templates.TemplateResponse("dashboard.html", {"request": request})


# ==================== 认证API ====================

@app.post("/api/auth/login", response_model=Token)
async def login(username: str, password: str):
    """用户登录"""
    user = authenticate_user(FAKE_USERS_DB, username, password)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = create_access_token(data={"sub": user.username})
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=86400  # 24小时
    )


@app.get("/api/auth/me")
async def get_me(current_user: User = Depends(get_current_user)):
    """获取当前用户信息"""
    return {"username": current_user.username, "authenticated": True}


# ==================== 合同API ====================

@app.get("/api/contracts", response_model=ContractListResponse)
async def list_contracts(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    contract_type: Optional[str] = None,
    status: Optional[str] = None,
):
    """获取合同列表"""
    db = get_db()
    try:
        # 获取所有合同
        all_contracts = db.get_all_completed_contracts()
        
        # 筛选
        filtered = []
        for c in all_contracts:
            if search:
                search_lower = search.lower()
                if not any([
                    search_lower in (c.get("contract_name") or "").lower(),
                    search_lower in (c.get("party_a") or "").lower(),
                    search_lower in (c.get("party_b") or "").lower(),
                    search_lower in (c.get("file_name") or "").lower(),
                ]):
                    continue
            
            if contract_type and c.get("contract_type") != contract_type:
                continue
            
            if status and c.get("status") != status:
                continue
            
            filtered.append(c)
        
        # 分页
        total = len(filtered)
        total_pages = (total + page_size - 1) // page_size
        start = (page - 1) * page_size
        end = start + page_size
        items = filtered[start:end]
        
        return ContractListResponse(
            items=[ContractListItem(
                id=c["id"],
                file_name=c["file_name"],
                contract_name=c.get("contract_name"),
                contract_type=c.get("contract_type"),
                party_a=c.get("party_a"),
                party_b=c.get("party_b"),
                total_amount=c.get("total_amount"),
                sign_date=c.get("sign_date"),
                end_date=c.get("end_date"),
                status=c.get("status", "completed"),
                confidence_score=c.get("confidence_score"),
                created_at=c.get("created_at", ""),
                completed_at=c.get("completed_at"),
            ) for c in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )
    finally:
        db.close()


@app.get("/api/contracts/{contract_id}", response_model=ContractDetailResponse)
async def get_contract(contract_id: int):
    """获取合同详情"""
    db = get_db()
    try:
        contract = db.get_contract_by_id(contract_id)
        if not contract:
            raise HTTPException(status_code=404, detail="合同不存在")
        
        # 获取提取结果
        extraction_results = {}
        results = db.get_all_extraction_results(contract_id)
        for step_num, result in results.items():
            extraction_results[f"step_{step_num}"] = result.get("result_data", {})
        
        # 获取处理步骤
        events = db.get_events_for_contract(contract_id)
        processing_steps = []
        for step in STEPS:
            step_events = [e for e in events if e.get("step_number") == step["step_number"]]
            if step_events:
                latest = step_events[-1]
                processing_steps.append(ProcessingStep(
                    step_number=step["step_number"],
                    step_name=step["name"],
                    status="completed" if latest.get("event_type") == "success" else "failed",
                    started_at=latest.get("started_at"),
                    finished_at=latest.get("finished_at"),
                    duration_ms=latest.get("duration_ms"),
                    error=latest.get("error_message"),
                ))
            else:
                processing_steps.append(ProcessingStep(
                    step_number=step["step_number"],
                    step_name=step["name"],
                    status="pending",
                ))
        
        return ContractDetailResponse(
            id=contract["id"],
            file_name=contract["file_name"],
            status=contract["status"],
            confidence_score=contract.get("confidence_score"),
            created_at=contract["created_at"],
            updated_at=contract["updated_at"],
            completed_at=contract.get("completed_at"),
            error_message=contract.get("error_message"),
            contract_no=contract.get("contract_no"),
            contract_name=contract.get("contract_name"),
            contract_type=contract.get("contract_type"),
            sign_date=contract.get("sign_date"),
            start_date=contract.get("start_date"),
            end_date=contract.get("end_date"),
            total_amount=contract.get("total_amount"),
            party_a=contract.get("party_a"),
            party_b=contract.get("party_b"),
            extraction_results=extraction_results,
            processing_steps=processing_steps,
        )
    finally:
        db.close()


@app.post("/api/contracts/upload", response_model=UploadResponse)
async def upload_contract(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    process_now: bool = Query(True),
):
    """上传单个合同文件"""
    return await _upload_single_file(file, background_tasks, process_now)


@app.post("/api/contracts/upload-batch")
async def upload_batch(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    process_now: bool = Query(True),
):
    """批量上传合同文件"""
    results = []
    
    for file in files:
        try:
            result = await _upload_single_file(file, background_tasks, process_now)
            results.append({
                "filename": file.filename,
                "success": result.success,
                "contract_id": result.contract_id,
                "message": result.message
            })
        except Exception as e:
            results.append({
                "filename": file.filename,
                "success": False,
                "contract_id": None,
                "message": str(e)
            })
    
    return {
        "success": True,
        "total": len(files),
        "results": results
    }


async def _upload_single_file(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    process_now: bool = True
) -> UploadResponse:
    """上传单个文件的内部方法"""
    # 检查文件类型
    if not allowed_file(file.filename):
        raise HTTPException(status_code=400, detail=f"不支持的文件类型: {file.filename}")
    
    # 检查文件大小
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)
    
    if file_size > 100 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="文件过大，最大支持100MB")
    
    # 保存文件
    upload_dir = get_upload_dir()
    file_path = upload_dir / file.filename
    
    if file_path.exists():
        stem = file_path.stem
        suffix = file_path.suffix
        file_path = upload_dir / f"{stem}_{datetime.now().strftime('%Y%m%d%H%M%S')}{suffix}"
    
    # 分块写入
    CHUNK_SIZE = 1024 * 1024
    with open(file_path, "wb") as f:
        while True:
            chunk = await file.read(CHUNK_SIZE)
            if not chunk:
                break
            f.write(chunk)
    
    # 创建数据库记录
    db = get_db()
    try:
        contract_id = db.create_contract(file_path.name, str(file_path))
    finally:
        db.close()
    
    if process_now:
        background_tasks.add_task(process_contract_task, contract_id, file_path)
    
    return UploadResponse(
        success=True,
        contract_id=contract_id,
        message="上传成功" + ("，正在处理" if process_now else ""),
        filename=file_path.name,
    )


@app.delete("/api/contracts/{contract_id}")
async def delete_contract(contract_id: int):
    """删除合同"""
    db = get_db()
    try:
        contract = db.get_contract_by_id(contract_id)
        if not contract:
            raise HTTPException(status_code=404, detail="合同不存在")
        
        # 删除数据库记录（级联删除会自动清理关联表）
        cursor = db.conn.cursor()
        cursor.execute("DELETE FROM contracts WHERE id = ?", (contract_id,))
        db.conn.commit()
        
        return {"success": True, "message": "删除成功"}
    finally:
        db.close()


@app.post("/api/contracts/{contract_id}/reprocess")
async def reprocess_contract(
    contract_id: int,
    background_tasks: BackgroundTasks,
):
    """重新处理合同"""
    db = get_db()
    try:
        contract = db.get_contract_by_id(contract_id)
        if not contract:
            raise HTTPException(status_code=404, detail="合同不存在")
        
        # 重置状态
        db.update_contract_status(contract_id, "pending")
        
        # 添加后台任务
        file_path = Path(contract["file_path"])
        background_tasks.add_task(process_contract_task, contract_id, file_path)
        
        return {"success": True, "message": "已加入处理队列"}
    finally:
        db.close()


@app.get("/api/contracts/{contract_id}/status", response_model=ProcessingStatusResponse)
async def get_processing_status(contract_id: int):
    """获取处理状态"""
    # 先检查内存中的状态
    if contract_id in processing_status:
        status = processing_status[contract_id]
        return ProcessingStatusResponse(**status)
    
    # 从数据库获取
    db = get_db()
    try:
        contract = db.get_contract_by_id(contract_id)
        if not contract:
            raise HTTPException(status_code=404, detail="合同不存在")
        
        if contract["status"] == "completed":
            return ProcessingStatusResponse(
                contract_id=contract_id,
                file_name=contract["file_name"],
                status="completed",
                current_step=6,
                total_steps=6,
                step_name="完成",
                progress=100.0,
                started_at=contract.get("created_at"),
                error=None,
            )
        elif contract["status"] == "failed":
            return ProcessingStatusResponse(
                contract_id=contract_id,
                file_name=contract["file_name"],
                status="failed",
                current_step=None,
                total_steps=6,
                step_name=None,
                progress=0.0,
                started_at=contract.get("created_at"),
                error=contract.get("error_message"),
            )
        else:
            return ProcessingStatusResponse(
                contract_id=contract_id,
                file_name=contract["file_name"],
                status=contract["status"],
                current_step=None,
                total_steps=6,
                step_name=None,
                progress=0.0,
                started_at=contract.get("created_at"),
                error=None,
            )
    finally:
        db.close()


# ==================== 统计API ====================

@app.get("/api/stats/summary", response_model=StatsSummaryResponse)
async def get_stats_summary():
    """获取统计汇总"""
    db = get_db()
    try:
        contracts = db.get_contracts_for_table()
        stats = db.get_statistics()
        
        # 计算总金额
        total_amount = 0
        for c in contracts:
            amount = c.get("total_amount")
            if amount:
                try:
                    total_amount += float(str(amount).replace(",", ""))
                except:
                    pass
        
        # 计算平均置信度
        confidences = [c.get("confidence_score", 0) for c in contracts if c.get("confidence_score")]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        
        # 即将到期数量
        today = datetime.now().date()
        expiring_soon = 0
        for c in contracts:
            end_date = c.get("end_date")
            if end_date:
                try:
                    end = datetime.strptime(end_date, "%Y-%m-%d").date()
                    diff = (end - today).days
                    if 0 <= diff <= 30:
                        expiring_soon += 1
                except:
                    pass
        
        status_dist = stats.get("status_distribution", {})
        
        return StatsSummaryResponse(
            total_contracts=len(contracts),
            completed_contracts=status_dist.get("completed", 0),
            failed_contracts=status_dist.get("failed", 0),
            processing_contracts=status_dist.get("processing", 0),
            total_amount=f"¥{total_amount:,.0f}",
            avg_confidence=f"{avg_confidence*100:.0f}%",
            expiring_soon=expiring_soon,
            status_distribution=status_dist,
            type_distribution=stats.get("type_distribution", {}),
        )
    finally:
        db.close()


@app.get("/api/stats/distribution")
async def get_distribution():
    """获取分布数据"""
    db = get_db()
    try:
        stats = db.get_statistics()
        return {
            "type": stats.get("type_distribution", {}),
            "status": stats.get("status_distribution", {}),
        }
    finally:
        db.close()


# ==================== 系统API ====================

@app.get("/api/system/status", response_model=SystemStatusResponse)
async def get_system_status():
    """获取系统状态"""
    config = get_app_config()
    uptime = (datetime.now() - app_start_time).total_seconds()
    
    # 检查数据库
    db_status = "ok"
    try:
        db = get_db()
        db.conn.execute("SELECT 1")
        db.close()
    except Exception as e:
        db_status = f"error: {str(e)[:50]}"
    
    return SystemStatusResponse(
        status="ok",
        database=db_status,
        api_llm=config.llm.model,
        api_ocr="glm-ocr",
        uptime_seconds=int(uptime),
        version="1.0.0",
    )


# ==================== 导出功能 ====================

@app.get("/api/contracts/export/json")
async def export_json():
    """导出JSON格式"""
    db = get_db()
    try:
        contracts = db.get_contracts_for_table()
        return JSONResponse(
            content=contracts,
            headers={"Content-Disposition": "attachment; filename=contracts.json"}
        )
    finally:
        db.close()


@app.get("/api/contracts/export/csv")
async def export_csv():
    """导出CSV格式"""
    import csv
    from io import StringIO
    
    db = get_db()
    try:
        contracts = db.get_contracts_for_table()
        
        output = StringIO()
        if contracts:
            fieldnames = ['contract_name', 'contract_type', 'party_a', 'party_b', 
                         'total_amount', 'sign_date', 'end_date', 'confidence_score']
            writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(contracts)
        
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=contracts.csv"}
        )
    finally:
        db.close()


@app.get("/api/contracts/export/excel")
async def export_excel():
    """导出Excel格式"""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from io import BytesIO
    
    db = get_db()
    try:
        contracts = db.get_contracts_for_table()
        
        wb = Workbook()
        ws = wb.active
        ws.title = "合同列表"
        
        # 标题行
        headers = ['序号', '合同名称', '合同类型', '甲方', '乙方', 
                   '金额', '签订日期', '到期日期', '置信度']
        
        header_fill = PatternFill(start_color='C9B8B3', end_color='C9B8B3', fill_type='solid')
        header_font = Font(bold=True)
        
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center')
        
        # 数据行
        for row_idx, c in enumerate(contracts, 2):
            ws.cell(row=row_idx, column=1, value=row_idx - 1)
            ws.cell(row=row_idx, column=2, value=c.get('contract_name') or c.get('file_name'))
            ws.cell(row=row_idx, column=3, value=c.get('contract_type'))
            ws.cell(row=row_idx, column=4, value=c.get('party_a'))
            ws.cell(row=row_idx, column=5, value=c.get('party_b'))
            ws.cell(row=row_idx, column=6, value=c.get('total_amount'))
            ws.cell(row=row_idx, column=7, value=c.get('sign_date'))
            ws.cell(row=row_idx, column=8, value=c.get('end_date'))
            ws.cell(row=row_idx, column=9, value=f"{c.get('confidence_score', 0)*100:.0f}%" if c.get('confidence_score') else '')
        
        # 调整列宽
        ws.column_dimensions['A'].width = 6
        ws.column_dimensions['B'].width = 30
        ws.column_dimensions['C'].width = 12
        ws.column_dimensions['D'].width = 25
        ws.column_dimensions['E'].width = 25
        ws.column_dimensions['F'].width = 12
        ws.column_dimensions['G'].width = 12
        ws.column_dimensions['H'].width = 12
        ws.column_dimensions['I'].width = 10
        
        # 保存到内存
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=contracts.xlsx"}
        )
    finally:
        db.close()


# ==================== WebSocket ====================

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket 实时进度推送"""
    await websocket.accept()
    connected_websockets.append(websocket)
    try:
        while True:
            # 保持连接
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        connected_websockets.remove(websocket)


# ==================== 后台任务 ====================

def process_contract_task(contract_id: int, file_path: Path):
    """处理合同的后台任务"""
    import time
    
    config = get_app_config()
    
    # 初始化组件
    llm_client = LLMClient(config.llm, config.retry)
    ocr_client = OCRClient(config.ocr, config.retry)
    pipeline = ExtractionPipeline(config, llm_client)
    file_manager = FileManager(
        config.paths.input_dir,
        config.paths.output_dir,
        config.paths.failed_dir,
    )
    db = get_db()
    
    try:
        # 更新状态为处理中
        db.update_contract_status(contract_id, "processing")
        processing_status[contract_id] = {
            "contract_id": contract_id,
            "file_name": file_path.name,
            "status": "processing",
            "current_step": 0,
            "total_steps": 6,
            "step_name": "读取文件",
            "progress": 0.0,
            "started_at": datetime.now().isoformat(),
            "error": None,
        }
        
        start_time = time.time()
        
        # 读取合同
        content, error = file_manager.read_contract(file_path, ocr_client)
        if error:
            raise Exception(error)
        
        # 执行6步提取
        results = {}
        for i, step in enumerate(STEPS):
            step_id = step["id"]
            step_num = step["step_number"]
            step_name = step["name"]
            
            # 更新进度
            progress = (i / 6) * 100
            processing_status[contract_id] = {
                "contract_id": contract_id,
                "file_name": file_path.name,
                "status": "processing",
                "current_step": step_num,
                "total_steps": 6,
                "step_name": step_name,
                "progress": progress,
                "started_at": datetime.now().isoformat(),
                "error": None,
            }
            
            # 记录步骤开始
            db.log_event(
                contract_id=contract_id,
                event_type="start",
                step_number=step_num,
                started_at=datetime.now().isoformat(),
            )
            
            try:
                result, tokens, duration = pipeline.extractor.extract(
                    step=step,
                    contract_content=content,
                    previous_results=results,
                )
                results[step_id] = result
                
                # 保存结果
                db.save_extraction_result(
                    contract_id=contract_id,
                    step_number=step_num,
                    step_name=step_name,
                    result_data=result,
                    tokens_used=tokens,
                    duration_ms=duration,
                )
                
                db.log_event(
                    contract_id=contract_id,
                    event_type="success",
                    step_number=step_num,
                    finished_at=datetime.now().isoformat(),
                    duration_ms=duration,
                    tokens_used=tokens,
                )
            except Exception as e:
                db.log_event(
                    contract_id=contract_id,
                    event_type="failure",
                    step_number=step_num,
                    finished_at=datetime.now().isoformat(),
                    error_message=str(e),
                )
                
                # 检查是否需要终止
                if step.get("fallback") == "abort":
                    raise Exception(f"步骤 {step_num} 失败: {e}")
                
                results[step_id] = {"error": str(e)}
        
        # 计算置信度
        confidence = 0.85  # 简化计算
        
        # 构建汇总
        summary = pipeline._build_summary(results, file_path.name)
        
        # 更新合同状态
        db.update_contract_status(
            contract_id,
            "completed",
            confidence_score=confidence,
            contract_no=summary.get("contract_no"),
            contract_name=summary.get("contract_name"),
            contract_type=summary.get("contract_type"),
            sign_date=summary.get("sign_date"),
            start_date=summary.get("start_date"),
            end_date=summary.get("end_date"),
            total_amount=summary.get("total_amount"),
            party_a=summary.get("party_a"),
            party_b=summary.get("party_b"),
        )
        
        duration_ms = int((time.time() - start_time) * 1000)
        
        # 更新完成状态
        processing_status[contract_id] = {
            "contract_id": contract_id,
            "file_name": file_path.name,
            "status": "completed",
            "current_step": 6,
            "total_steps": 6,
            "step_name": "完成",
            "progress": 100.0,
            "started_at": datetime.now().isoformat(),
            "error": None,
        }
        
    except Exception as e:
        # 处理失败
        db.update_contract_status(contract_id, "failed", error_message=str(e))
        processing_status[contract_id] = {
            "contract_id": contract_id,
            "file_name": file_path.name,
            "status": "failed",
            "current_step": None,
            "total_steps": 6,
            "step_name": None,
            "progress": 0.0,
            "started_at": datetime.now().isoformat(),
            "error": str(e),
        }
    finally:
        db.close()


# ==================== 启动 ====================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
