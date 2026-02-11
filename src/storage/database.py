"""
数据库模块

使用 SQLite 存储提取结果和处理状态：
- contracts 表：合同主记录
- extraction_results 表：每步提取结果
- processing_events 表：处理事件日志
"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List


class Database:
    """SQLite 数据库管理"""
    
    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn: Optional[sqlite3.Connection] = None
        self._init_db()
    
    def _init_db(self) -> None:
        """初始化数据库表"""
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        
        cursor = self.conn.cursor()
        
        # 合同主记录表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS contracts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_name TEXT UNIQUE NOT NULL,
                file_path TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                confidence_score REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                error_message TEXT,
                -- 汇总字段（从提取结果中聚合）
                contract_no TEXT,
                contract_name TEXT,
                contract_type TEXT,
                sign_date TEXT,
                start_date TEXT,
                end_date TEXT,
                total_amount TEXT,
                party_a TEXT,
                party_b TEXT
            )
        """)
        
        # 提取结果表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS extraction_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                contract_id INTEGER NOT NULL,
                step_number INTEGER NOT NULL,
                step_name TEXT NOT NULL,
                step_version TEXT,
                result_json TEXT,
                confidence REAL,
                tokens_used INTEGER,
                duration_ms INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (contract_id) REFERENCES contracts(id) ON DELETE CASCADE,
                UNIQUE(contract_id, step_number)
            )
        """)
        
        # 处理事件表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS processing_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                contract_id INTEGER NOT NULL,
                step_number INTEGER,
                event_type TEXT NOT NULL,
                started_at TIMESTAMP,
                finished_at TIMESTAMP,
                duration_ms INTEGER,
                tokens_used INTEGER,
                error_message TEXT,
                retry_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (contract_id) REFERENCES contracts(id) ON DELETE CASCADE
            )
        """)
        
        # 创建索引
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_contracts_status ON contracts(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_contracts_file_name ON contracts(file_name)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_extraction_results_contract_id ON extraction_results(contract_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_processing_events_contract_id ON processing_events(contract_id)")
        
        self.conn.commit()
    
    def close(self) -> None:
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            self.conn = None
    
    # ==================== 合同操作 ====================
    
    def create_contract(self, file_name: str, file_path: str) -> int:
        """创建合同记录，返回 ID"""
        cursor = self.conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO contracts (file_name, file_path, status)
                VALUES (?, ?, 'pending')
            """, (file_name, file_path))
            self.conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            # 文件已存在，返回现有 ID
            cursor.execute("SELECT id FROM contracts WHERE file_name = ?", (file_name,))
            row = cursor.fetchone()
            return row["id"] if row else 0
    
    def get_contract_by_filename(self, file_name: str) -> Optional[Dict[str, Any]]:
        """根据文件名获取合同"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM contracts WHERE file_name = ?", (file_name,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_contract_by_id(self, contract_id: int) -> Optional[Dict[str, Any]]:
        """根据 ID 获取合同"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM contracts WHERE id = ?", (contract_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def update_contract_status(
        self,
        contract_id: int,
        status: str,
        confidence_score: Optional[float] = None,
        error_message: Optional[str] = None,
        **summary_fields
    ) -> None:
        """更新合同状态"""
        cursor = self.conn.cursor()
        
        # 构建更新语句
        updates = ["status = ?", "updated_at = CURRENT_TIMESTAMP"]
        params = [status]
        
        if status == "completed":
            updates.append("completed_at = CURRENT_TIMESTAMP")
        
        if confidence_score is not None:
            updates.append("confidence_score = ?")
            params.append(confidence_score)
        
        if error_message is not None:
            updates.append("error_message = ?")
            params.append(error_message)
        
        # 汇总字段
        for field, value in summary_fields.items():
            if field in ["contract_no", "contract_name", "contract_type", 
                         "sign_date", "start_date", "end_date", 
                         "total_amount", "party_a", "party_b"]:
                updates.append(f"{field} = ?")
                params.append(value)
        
        params.append(contract_id)
        
        cursor.execute(f"""
            UPDATE contracts SET {', '.join(updates)}
            WHERE id = ?
        """, params)
        self.conn.commit()
    
    def is_contract_completed(self, file_name: str) -> bool:
        """检查合同是否已完成处理"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT status FROM contracts 
            WHERE file_name = ? AND status = 'completed'
        """, (file_name,))
        return cursor.fetchone() is not None
    
    def get_all_completed_contracts(self) -> List[Dict[str, Any]]:
        """获取所有已完成的合同"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM contracts WHERE status = 'completed' ORDER BY completed_at DESC")
        return [dict(row) for row in cursor.fetchall()]
    
    def get_contracts_by_status(self, status: str) -> List[Dict[str, Any]]:
        """根据状态获取合同列表"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM contracts WHERE status = ? ORDER BY created_at DESC", (status,))
        return [dict(row) for row in cursor.fetchall()]
    
    # ==================== 提取结果操作 ====================
    
    def save_extraction_result(
        self,
        contract_id: int,
        step_number: int,
        step_name: str,
        result_data: Dict[str, Any],
        confidence: Optional[float] = None,
        tokens_used: Optional[int] = None,
        duration_ms: Optional[int] = None,
        step_version: Optional[str] = None,
    ) -> None:
        """保存提取结果"""
        cursor = self.conn.cursor()
        
        # 转换为 JSON
        result_json = json.dumps(result_data, ensure_ascii=False)
        
        cursor.execute("""
            INSERT OR REPLACE INTO extraction_results 
            (contract_id, step_number, step_name, step_version, result_json, confidence, tokens_used, duration_ms)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (contract_id, step_number, step_name, step_version, result_json, 
              confidence, tokens_used, duration_ms))
        self.conn.commit()
    
    def get_extraction_result(self, contract_id: int, step_number: int) -> Optional[Dict[str, Any]]:
        """获取单步提取结果"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM extraction_results 
            WHERE contract_id = ? AND step_number = ?
        """, (contract_id, step_number))
        row = cursor.fetchone()
        if row:
            result = dict(row)
            result["result_data"] = json.loads(result["result_json"]) if result["result_json"] else None
            return result
        return None
    
    def get_all_extraction_results(self, contract_id: int) -> Dict[int, Dict[str, Any]]:
        """获取合同的所有提取结果"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM extraction_results 
            WHERE contract_id = ? ORDER BY step_number
        """, (contract_id,))
        
        results = {}
        for row in cursor.fetchall():
            r = dict(row)
            r["result_data"] = json.loads(r["result_json"]) if r["result_json"] else None
            results[r["step_number"]] = r
        
        return results
    
    # ==================== 处理事件操作 ====================
    
    def log_event(
        self,
        contract_id: int,
        event_type: str,
        step_number: Optional[int] = None,
        started_at: Optional[str] = None,
        finished_at: Optional[str] = None,
        duration_ms: Optional[int] = None,
        tokens_used: Optional[int] = None,
        error_message: Optional[str] = None,
        retry_count: int = 0,
    ) -> None:
        """记录处理事件"""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO processing_events 
            (contract_id, step_number, event_type, started_at, finished_at, 
             duration_ms, tokens_used, error_message, retry_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (contract_id, step_number, event_type, started_at, finished_at,
              duration_ms, tokens_used, error_message, retry_count))
        self.conn.commit()
    
    def get_events_for_contract(self, contract_id: int) -> List[Dict[str, Any]]:
        """获取合同的所有处理事件"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM processing_events 
            WHERE contract_id = ? ORDER BY created_at
        """, (contract_id,))
        return [dict(row) for row in cursor.fetchall()]
    
    # ==================== 统计查询 ====================
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        cursor = self.conn.cursor()
        
        stats = {}
        
        # 状态分布
        cursor.execute("""
            SELECT status, COUNT(*) as count 
            FROM contracts GROUP BY status
        """)
        stats["status_distribution"] = {row["status"]: row["count"] for row in cursor.fetchall()}
        
        # 合同类型分布
        cursor.execute("""
            SELECT contract_type, COUNT(*) as count 
            FROM contracts WHERE contract_type IS NOT NULL GROUP BY contract_type
        """)
        stats["type_distribution"] = {row["contract_type"]: row["count"] for row in cursor.fetchall()}
        
        # Token 消耗统计
        cursor.execute("""
            SELECT SUM(tokens_used) as total_tokens,
                   AVG(tokens_used) as avg_tokens,
                   MAX(tokens_used) as max_tokens
            FROM extraction_results
        """)
        row = cursor.fetchone()
        stats["tokens"] = {
            "total": row["total_tokens"] or 0,
            "avg": row["avg_tokens"] or 0,
            "max": row["max_tokens"] or 0,
        }
        
        # 处理时间统计
        cursor.execute("""
            SELECT AVG(duration_ms) as avg_duration,
                   MAX(duration_ms) as max_duration
            FROM extraction_results
        """)
        row = cursor.fetchone()
        stats["duration"] = {
            "avg_ms": row["avg_duration"] or 0,
            "max_ms": row["max_duration"] or 0,
        }
        
        return stats
    
    def get_amount_distribution(self) -> List[Dict[str, Any]]:
        """获取金额分布（用于可视化）"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT contract_name, total_amount, party_a, party_b, 
                   contract_type, end_date
            FROM contracts 
            WHERE status = 'completed' AND total_amount IS NOT NULL
            ORDER BY CAST(REPLACE(total_amount, ',', '') AS REAL) DESC
        """)
        return [dict(row) for row in cursor.fetchall()]
    
    def get_expiry_timeline(self) -> List[Dict[str, Any]]:
        """获取到期时间线"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT contract_name, contract_type, end_date, 
                   party_a, party_b, total_amount
            FROM contracts 
            WHERE status = 'completed' AND end_date IS NOT NULL
            ORDER BY end_date
        """)
        return [dict(row) for row in cursor.fetchall()]
    
    def get_contracts_for_table(self) -> List[Dict[str, Any]]:
        """获取表格展示用的合同列表"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT id, file_name, contract_no, contract_name, contract_type,
                   sign_date, start_date, end_date, total_amount,
                   party_a, party_b, status, confidence_score, completed_at
            FROM contracts 
            WHERE status = 'completed'
            ORDER BY completed_at DESC
        """)
        return [dict(row) for row in cursor.fetchall()]


# 全局数据库实例
_db: Optional[Database] = None


def get_database(db_path: str) -> Database:
    """获取数据库实例"""
    global _db
    if _db is None:
        _db = Database(db_path)
    return _db
