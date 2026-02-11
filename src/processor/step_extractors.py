"""
6步提取器模块

实现合同的6步分步提取：
1. 基础信息提取
2. 合同方信息提取
3. 商务条款提取
4. 技术内容提取
5. 履约管理提取
6. 元数据生成与整合验证

每个步骤支持上下文传递，后续步骤可引用前序步骤的输出。
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, Tuple

from ..config import Config
from ..utils.logger import ContractLogger
from .api_client import LLMClient


# 通用系统指令（所有步骤共享）
SYSTEM_PROMPT = """你是一个专业的合同信息提取系统。你的任务是从合同文档中精确提取结构化信息。

核心规则：
1. 只提取文档中明确存在的信息，不推测、不编造、不补全
2. 找不到的字段统一填null，不要填空字符串""或默认值
3. 所有日期统一使用YYYY-MM-DD格式，无法确定精确日期时填null
4. 所有金额保留原文的数值精度，用字符串格式返回（如"150000.00"），无法确定时填null
5. 输出必须是合法的JSON，不要包含注释、省略号或markdown代码块标记
6. 如果合同内容与当前提取步骤无关（如服务合同没有设备清单），对应字段填null或空数组

质量要求：
- 优先保证准确性，宁可漏提也不要错提
- 对于模糊或有歧义的内容，在_notes字段中说明歧义所在
- 如果同一信息在合同中出现多次且不一致，提取最正式的版本（如正文优先于附件，条款优先于备注）"""


# 步骤定义
STEPS = [
    {
        "id": "step_1_basic_info",
        "name": "基础信息提取",
        "step_number": 1,
        "prompt_file": "step1_basic_info.txt",
        "required_steps": [],
        "fallback": "abort",
    },
    {
        "id": "step_2_parties",
        "name": "合同方信息提取",
        "step_number": 2,
        "prompt_file": "step2_parties.txt",
        "required_steps": ["step_1_basic_info"],
        "fallback": "abort",
    },
    {
        "id": "step_3_commercial",
        "name": "商务条款提取",
        "step_number": 3,
        "prompt_file": "step3_commercial.txt",
        "required_steps": ["step_1_basic_info", "step_2_parties"],
        "fallback": "continue",
    },
    {
        "id": "step_4_technical",
        "name": "技术内容提取",
        "step_number": 4,
        "prompt_file": "step4_technical.txt",
        "required_steps": ["step_1_basic_info"],
        "fallback": "continue",
    },
    {
        "id": "step_5_performance",
        "name": "履约管理提取",
        "step_number": 5,
        "prompt_file": "step5_performance.txt",
        "required_steps": ["step_1_basic_info", "step_2_parties"],
        "fallback": "continue",
    },
    {
        "id": "step_6_metadata",
        "name": "元数据生成与整合验证",
        "step_number": 6,
        "prompt_file": "step6_metadata.txt",
        "required_steps": ["step_1_basic_info", "step_2_parties", "step_3_commercial"],
        "fallback": "generate_basic",
    },
]


class StepExtractor:
    """单步提取器"""
    
    def __init__(
        self,
        llm_client: LLMClient,
        prompts_dir: str,
        logger: Optional[ContractLogger] = None,
    ):
        self.llm_client = llm_client
        self.prompts_dir = Path(prompts_dir)
        self.logger = logger
        
        # 缓存提示词模板
        self._prompt_cache: Dict[str, str] = {}
    
    def _load_prompt_template(self, prompt_file: str) -> str:
        """加载提示词模板"""
        if prompt_file not in self._prompt_cache:
            prompt_path = self.prompts_dir / prompt_file
            if not prompt_path.exists():
                raise FileNotFoundError(f"提示词文件不存在: {prompt_path}")
            with open(prompt_path, "r", encoding="utf-8") as f:
                self._prompt_cache[prompt_file] = f.read()
        return self._prompt_cache[prompt_file]
    
    def extract(
        self,
        step: Dict[str, Any],
        contract_content: str,
        previous_results: Dict[str, Dict[str, Any]],
    ) -> Tuple[Dict[str, Any], int, int]:
        """
        执行单步提取
        
        Args:
            step: 步骤定义
            contract_content: 合同内容
            previous_results: 前序步骤结果 {step_id: result}
        
        Returns:
            (提取结果, tokens_used, duration_ms)
        """
        # 加载提示词模板
        template = self._load_prompt_template(step["prompt_file"])
        
        # 构建上下文部分
        context_section = self._build_context_section(step, previous_results)
        
        # 替换模板变量
        prompt = template.replace("{context_section}", context_section)
        prompt = prompt.replace("{contract_content}", contract_content)
        
        # 步骤6需要当前日期
        if step["step_number"] == 6:
            prompt = prompt.replace("{current_date}", datetime.now().strftime("%Y-%m-%d"))
            prompt = prompt.replace("{previous_results}", self._format_previous_results(previous_results))
        
        # 调用 LLM
        response, tokens_used, duration_ms = self.llm_client.call(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=prompt,
        )
        
        # 解析 JSON 响应
        result = self._parse_json_response(response, step["id"])
        
        return result, tokens_used, duration_ms
    
    def _build_context_section(
        self,
        step: Dict[str, Any],
        previous_results: Dict[str, Dict[str, Any]],
    ) -> str:
        """构建上下文部分"""
        if not step.get("required_steps"):
            return ""
        
        context_parts = []
        
        for req_step_id in step["required_steps"]:
            if req_step_id in previous_results:
                result = previous_results[req_step_id]
                if result and "data" in result:
                    # 根据步骤提取关键上下文
                    if req_step_id == "step_1_basic_info":
                        data = result["data"]
                        context_parts.append(f"合同类型：{data.get('contract_type', '未知')}")
                        if data.get("contract_name"):
                            context_parts.append(f"合同名称：{data['contract_name']}")
                    
                    elif req_step_id == "step_2_parties":
                        parties = result["data"].get("parties", [])
                        party_names = [f"{p.get('party_role', '')}({p.get('short_name', p.get('company_name', ''))})" 
                                      for p in parties]
                        context_parts.append(f"合同当事方：{'、'.join(party_names)}")
        
        if context_parts:
            return "## 上下文（来自前序步骤）\n" + "\n".join(context_parts) + "\n"
        return ""
    
    def _format_previous_results(
        self,
        previous_results: Dict[str, Dict[str, Any]],
    ) -> str:
        """格式化前序结果（用于步骤6）"""
        parts = []
        
        step_names = {
            "step_1_basic_info": "步骤1 基础信息",
            "step_2_parties": "步骤2 合同方信息",
            "step_3_commercial": "步骤3 商务条款",
            "step_4_technical": "步骤4 技术内容",
            "step_5_performance": "步骤5 履约管理",
        }
        
        for step_id, name in step_names.items():
            if step_id in previous_results:
                result = previous_results[step_id]
                parts.append(f"### {name}\n```json\n{json.dumps(result.get('data', {}), ensure_ascii=False, indent=2)}\n```")
            else:
                parts.append(f"### {name}：未完成")
        
        return "\n\n".join(parts)
    
    def _parse_json_response(self, response: str, step_id: str) -> Dict[str, Any]:
        """解析 JSON 响应"""
        # 尝试提取 JSON
        try:
            # 直接解析
            return json.loads(response)
        except json.JSONDecodeError:
            pass
        
        # 尝试从 markdown 代码块中提取
        json_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", response)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass
        
        # 尝试找到第一个 { 和最后一个 }
        first_brace = response.find("{")
        last_brace = response.rfind("}")
        if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
            try:
                return json.loads(response[first_brace:last_brace + 1])
            except json.JSONDecodeError:
                pass
        
        # 解析失败，返回空结构
        return {
            "step": step_id,
            "version": "3.0",
            "data": {},
            "_notes": f"JSON解析失败，原始响应: {response[:500]}",
            "_parse_error": True,
        }


class ExtractionPipeline:
    """6步提取流水线"""
    
    def __init__(
        self,
        config: Config,
        llm_client: LLMClient,
        logger: Optional[ContractLogger] = None,
    ):
        self.config = config
        self.logger = logger
        self.extractor = StepExtractor(
            llm_client=llm_client,
            prompts_dir="./prompts",
            logger=logger,
        )
    
    def process_contract(
        self,
        file_name: str,
        contract_content: str,
    ) -> Tuple[Dict[str, Any], Dict[str, Dict[str, Any]], float]:
        """
        处理单个合同，执行全部6步提取
        
        Args:
            file_name: 文件名
            contract_content: 合同内容
        
        Returns:
            (汇总结果, 各步骤结果, 置信度评分)
        """
        results: Dict[str, Dict[str, Any]] = {}
        step_stats: Dict[int, Dict[str, Any]] = {}
        
        for step in STEPS:
            step_id = step["id"]
            step_num = step["step_number"]
            step_name = step["name"]
            
            if self.logger:
                self.logger.step_start(file_name, step_name, step_num)
            
            try:
                result, tokens, duration = self.extractor.extract(
                    step=step,
                    contract_content=contract_content,
                    previous_results=results,
                )
                
                results[step_id] = result
                step_stats[step_num] = {
                    "tokens": tokens,
                    "duration_ms": duration,
                    "success": not result.get("_parse_error", False),
                }
                
                if self.logger:
                    self.logger.step_success(
                        file_name, step_name, step_num, duration, tokens
                    )
            
            except Exception as e:
                # 处理失败
                results[step_id] = {
                    "step": step_id,
                    "version": "3.0",
                    "data": {},
                    "_error": str(e),
                }
                step_stats[step_num] = {
                    "tokens": 0,
                    "duration_ms": 0,
                    "success": False,
                    "error": str(e),
                }
                
                if self.logger:
                    self.logger.step_failed(file_name, step_name, step_num, str(e))
                
                # 检查降级策略
                if step["fallback"] == "abort":
                    raise Exception(f"步骤 {step_num} 失败，终止处理: {e}")
        
        # 计算置信度
        confidence = self._calculate_confidence(results, step_stats)
        
        # 构建汇总结果
        summary = self._build_summary(results, file_name)
        
        return summary, results, confidence
    
    def _calculate_confidence(
        self,
        results: Dict[str, Dict[str, Any]],
        step_stats: Dict[int, Dict[str, Any]],
    ) -> float:
        """计算整体置信度"""
        # 步骤权重
        weights = {
            1: 0.20,  # 基础信息
            2: 0.20,  # 合同方
            3: 0.25,  # 商务条款
            4: 0.15,  # 技术内容
            5: 0.10,  # 履约管理
            6: 0.10,  # 元数据
        }
        
        total_confidence = 0.0
        
        for step_num, stats in step_stats.items():
            if stats["success"]:
                # 检查数据完整性
                step_id = STEPS[step_num - 1]["id"]
                result = results.get(step_id, {})
                data = result.get("data", {})
                
                # 计算字段填充率
                filled = sum(1 for v in data.values() if v is not None and v != "" and v != [])
                total = len(data) if data else 1
                fill_rate = filled / total if total > 0 else 0
                
                total_confidence += weights[step_num] * fill_rate
        
        return round(total_confidence, 2)
    
    def _build_summary(
        self,
        results: Dict[str, Dict[str, Any]],
        file_name: str,
    ) -> Dict[str, Any]:
        """构建汇总结果"""
        summary = {
            "file_name": file_name,
            "extracted_at": datetime.now().isoformat(),
        }
        
        # 从步骤1提取基础信息
        if "step_1_basic_info" in results:
            data = results["step_1_basic_info"].get("data", {})
            summary["contract_no"] = data.get("contract_no")
            summary["contract_name"] = data.get("contract_name")
            summary["contract_type"] = data.get("contract_type")
            summary["sign_date"] = data.get("sign_date")
            
            validity = data.get("validity_period", {})
            summary["start_date"] = validity.get("start_date")
            summary["end_date"] = validity.get("end_date")
        
        # 从步骤2提取当事方
        if "step_2_parties" in results:
            parties = results["step_2_parties"].get("data", {}).get("parties", [])
            for party in parties:
                role = party.get("party_role", "")
                name = party.get("company_name") or party.get("short_name")
                if "甲" in role:
                    summary["party_a"] = name
                elif "乙" in role:
                    summary["party_b"] = name
        
        # 从步骤3提取金额
        if "step_3_commercial" in results:
            value = results["step_3_commercial"].get("data", {}).get("contract_value", {})
            summary["total_amount"] = value.get("total_amount")
        
        # 从步骤6提取状态
        if "step_6_metadata" in results:
            status = results["step_6_metadata"].get("data", {}).get("contract_status", {})
            summary["status"] = status.get("status")
            summary["days_to_expiry"] = status.get("days_to_expiry")
        
        # 合并所有步骤结果
        summary["extraction_results"] = {}
        for step_id, result in results.items():
            if "data" in result:
                summary["extraction_results"][step_id] = result["data"]
        
        return summary
