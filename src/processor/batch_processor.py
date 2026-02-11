"""
批量处理引擎模块

负责批量处理合同文件：
- 扫描合同目录
- 幂等性检查
- 调用6步提取流水线
- 处理失败隔离
- 保存结果到数据库
"""

import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List

from ..config import Config
from ..utils.logger import ContractLogger, init_logger_from_config
from .api_client import LLMClient, OCRClient
from .step_extractors import ExtractionPipeline
from ..storage.database import Database
from ..storage.file_manager import FileManager


class BatchProcessor:
    """批量处理器"""
    
    def __init__(self, config: Config):
        self.config = config
        
        # 初始化日志
        self.logger = init_logger_from_config(config)
        
        # 初始化 API 客户端
        self.llm_client = LLMClient(
            config=config.llm,
            retry_config=config.retry,
            logger=self.logger,
        )
        
        # 初始化 OCR 客户端
        self.ocr_client = OCRClient(
            config=config.ocr,
            retry_config=config.retry,
            logger=self.logger,
        )
        
        # 初始化提取流水线
        self.pipeline = ExtractionPipeline(
            config=config,
            llm_client=self.llm_client,
            logger=self.logger,
        )
        
        # 初始化数据库
        self.db = Database(config.paths.database)
        
        # 初始化文件管理器
        self.file_manager = FileManager(
            input_dir=config.paths.input_dir,
            output_dir=config.paths.output_dir,
            failed_dir=config.paths.failed_dir,
        )
    
    def process_all(self) -> Dict[str, Any]:
        """
        批量处理所有合同
        
        Returns:
            处理统计信息
        """
        # 扫描合同文件
        contract_files = self.file_manager.scan_contracts()
        
        if not contract_files:
            self.logger.warning("未找到待处理的合同文件")
            return {"total": 0, "processed": 0, "success": 0, "failed": 0}
        
        # 过滤已完成的文件（幂等性）
        if self.config.processing.skip_completed:
            contract_files = [
                f for f in contract_files
                if not self.db.is_contract_completed(f.name)
            ]
        
        if not contract_files:
            self.logger.info("所有合同已处理完成，无新增文件")
            return {"total": 0, "processed": 0, "success": 0, "failed": 0, "skipped": True}
        
        # 开始处理
        self.logger.start_processing(len(contract_files))
        
        stats = {
            "total": len(contract_files),
            "processed": 0,
            "success": 0,
            "failed": 0,
            "results": [],
        }
        
        for idx, file_path in enumerate(contract_files, 1):
            result = self._process_single(file_path, idx, len(contract_files))
            stats["processed"] += 1
            
            if result["success"]:
                stats["success"] += 1
            else:
                stats["failed"] += 1
            
            stats["results"].append(result)
        
        # 完成
        final_stats = self.logger.finish_processing()
        stats.update(final_stats)
        
        return stats
    
    def _process_single(
        self,
        file_path: Path,
        index: int,
        total: int,
    ) -> Dict[str, Any]:
        """处理单个合同"""
        file_name = file_path.name
        start_time = time.time()
        
        self.logger.contract_start(file_name, index, total)
        
        # 创建合同记录
        contract_id = self.db.create_contract(
            file_name=file_name,
            file_path=str(file_path),
        )
        
        # 记录开始事件
        self.db.log_event(
            contract_id=contract_id,
            event_type="start",
            started_at=datetime.now().isoformat(),
        )
        
        try:
            # 读取合同内容（自动处理 Markdown/PDF/图片）
            content, error = self.file_manager.read_contract(
                file_path, 
                ocr_client=self.ocr_client
            )
            if error:
                raise Exception(error)
            
            # 更新状态为处理中
            self.db.update_contract_status(contract_id, "processing")
            
            # 执行6步提取
            summary, step_results, confidence = self.pipeline.process_contract(
                file_name=file_name,
                contract_content=content,
            )
            
            # 保存各步骤结果
            for step_id, result in step_results.items():
                step_num = self._get_step_number(step_id)
                step_name = self._get_step_name(step_id)
                
                self.db.save_extraction_result(
                    contract_id=contract_id,
                    step_number=step_num,
                    step_name=step_name,
                    result_data=result,
                    confidence=confidence,
                )
            
            # 更新合同状态和汇总字段
            self.db.update_contract_status(
                contract_id=contract_id,
                status="completed",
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
            
            # 保存 JSON 结果文件
            self.file_manager.save_extraction_result(file_name, summary)
            
            # 记录成功事件
            duration_ms = int((time.time() - start_time) * 1000)
            self.db.log_event(
                contract_id=contract_id,
                event_type="success",
                finished_at=datetime.now().isoformat(),
                duration_ms=duration_ms,
            )
            
            self.logger.contract_success(file_name, confidence, duration_ms)
            
            return {
                "file_name": file_name,
                "success": True,
                "confidence": confidence,
                "duration_ms": duration_ms,
            }
        
        except Exception as e:
            error_msg = str(e)
            
            # 移动到失败目录
            self.file_manager.move_to_failed(
                file_path=file_path,
                error_message=error_msg,
                failed_step="extraction",
            )
            
            # 更新合同状态
            self.db.update_contract_status(
                contract_id=contract_id,
                status="failed",
                error_message=error_msg,
            )
            
            # 记录失败事件
            duration_ms = int((time.time() - start_time) * 1000)
            self.db.log_event(
                contract_id=contract_id,
                event_type="failure",
                finished_at=datetime.now().isoformat(),
                duration_ms=duration_ms,
                error_message=error_msg,
            )
            
            self.logger.contract_failed(file_name, error_msg)
            
            return {
                "file_name": file_name,
                "success": False,
                "error": error_msg,
                "duration_ms": duration_ms,
            }
    
    def _get_step_number(self, step_id: str) -> int:
        """获取步骤编号"""
        step_map = {
            "step_1_basic_info": 1,
            "step_2_parties": 2,
            "step_3_commercial": 3,
            "step_4_technical": 4,
            "step_5_performance": 5,
            "step_6_metadata": 6,
        }
        return step_map.get(step_id, 0)
    
    def _get_step_name(self, step_id: str) -> str:
        """获取步骤名称"""
        name_map = {
            "step_1_basic_info": "基础信息提取",
            "step_2_parties": "合同方信息提取",
            "step_3_commercial": "商务条款提取",
            "step_4_technical": "技术内容提取",
            "step_5_performance": "履约管理提取",
            "step_6_metadata": "元数据生成与整合验证",
        }
        return name_map.get(step_id, "未知步骤")
    
    def get_status(self) -> Dict[str, Any]:
        """获取处理状态"""
        file_stats = self.file_manager.count_files()
        db_stats = self.db.get_statistics()
        
        return {
            "files": file_stats,
            "database": db_stats,
            "api": self.llm_client.get_stats(),
        }
    
    def close(self) -> None:
        """关闭资源"""
        self.db.close()
