"""
文件管理模块

负责文件的读取、移动和管理：
- 读取合同文件（Markdown / PDF）
- PDF 通过 GLM-OCR 转换为 Markdown
- 移动失败文件到 failed 目录
- 生成失败报告
- 保护原始文件不被修改
"""

import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple, List, TYPE_CHECKING

if TYPE_CHECKING:
    from ..processor.api_client import OCRClient


class FileManager:
    """文件管理器"""
    
    # 支持的文件类型
    MARKDOWN_EXTENSIONS = [".md", ".markdown", ".txt"]
    PDF_EXTENSIONS = [".pdf"]
    IMAGE_EXTENSIONS = [".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"]
    ALL_EXTENSIONS = MARKDOWN_EXTENSIONS + PDF_EXTENSIONS + IMAGE_EXTENSIONS
    
    def __init__(self, input_dir: str, output_dir: str, failed_dir: str):
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        self.failed_dir = Path(failed_dir)
        
        # 确保目录存在
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.failed_dir.mkdir(parents=True, exist_ok=True)
        
        # OCR 缓存目录
        self.ocr_cache_dir = self.output_dir / "ocr_cache"
        self.ocr_cache_dir.mkdir(parents=True, exist_ok=True)
    
    def scan_contracts(self) -> List[Path]:
        """
        扫描合同目录，返回所有待处理的文件
        
        Returns:
            合同文件路径列表（包括 Markdown、PDF、图片）
        """
        if not self.input_dir.exists():
            self.input_dir.mkdir(parents=True, exist_ok=True)
            return []
        
        files = []
        for ext in self.ALL_EXTENSIONS:
            files.extend(self.input_dir.glob(f"*{ext}"))
        
        # 排除隐藏文件
        files = [f for f in files if not f.name.startswith(".")]
        
        return sorted(files)
    
    def get_file_type(self, file_path: Path) -> str:
        """
        获取文件类型
        
        Returns:
            "markdown" | "pdf" | "image" | "unknown"
        """
        suffix = file_path.suffix.lower()
        if suffix in self.MARKDOWN_EXTENSIONS:
            return "markdown"
        elif suffix in self.PDF_EXTENSIONS:
            return "pdf"
        elif suffix in self.IMAGE_EXTENSIONS:
            return "image"
        return "unknown"
    
    def is_ocr_needed(self, file_path: Path) -> bool:
        """判断文件是否需要 OCR 处理"""
        return self.get_file_type(file_path) in ["pdf", "image"]
    
    def read_contract(
        self, 
        file_path: Path, 
        ocr_client: Optional["OCRClient"] = None
    ) -> Tuple[str, str]:
        """
        读取合同文件内容
        
        Args:
            file_path: 文件路径
            ocr_client: OCR客户端（用于处理PDF/图片）
        
        Returns:
            (文件内容, 错误信息)
        
        Note:
            - Markdown/TXT 文件直接读取
            - PDF/图片 通过 GLM-OCR 转换为 Markdown
            - 原始文件不会被修改
        """
        file_type = self.get_file_type(file_path)
        
        if file_type == "markdown":
            # 直接读取 Markdown 文件
            return self._read_markdown(file_path)
        
        elif file_type in ["pdf", "image"]:
            # PDF 或图片，使用 OCR
            if ocr_client is None:
                return "", f"文件类型 '{file_type}' 需要 OCR 处理，但未提供 OCR 客户端"
            return self._process_with_ocr(file_path, ocr_client)
        
        else:
            return "", f"不支持的文件类型: {file_path.suffix}"
    
    def _read_markdown(self, file_path: Path) -> Tuple[str, str]:
        """读取 Markdown 文件"""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            return content, ""
        except UnicodeDecodeError:
            # 尝试其他编码
            try:
                with open(file_path, "r", encoding="gbk") as f:
                    content = f.read()
                return content, ""
            except Exception as e:
                return "", f"文件编码错误: {e}"
        except Exception as e:
            return "", f"读取文件失败: {e}"
    
    def _process_with_ocr(
        self, 
        file_path: Path, 
        ocr_client: "OCRClient"
    ) -> Tuple[str, str]:
        """
        使用 OCR 处理 PDF/图片文件
        
        Args:
            file_path: 文件路径
            ocr_client: OCR 客户端
        
        Returns:
            (Markdown 内容, 错误信息)
        """
        import json
        
        # 检查缓存
        cache_file = self.ocr_cache_dir / f"{file_path.stem}_ocr.json"
        if cache_file.exists():
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    cached = json.load(f)
                # 检查缓存是否过期（7天）
                cache_time = datetime.fromisoformat(cached.get("timestamp", "2000-01-01"))
                if (datetime.now() - cache_time).days < 7:
                    return cached.get("content", ""), ""
            except Exception:
                pass  # 缓存读取失败，重新处理
        
        # 调用 OCR
        try:
            content, duration_ms = ocr_client.parse_file(str(file_path))
            
            if not content:
                return "", "OCR 返回空内容"
            
            # 保存缓存
            cache_data = {
                "file_name": file_path.name,
                "content": content,
                "timestamp": datetime.now().isoformat(),
                "duration_ms": duration_ms,
            }
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
            
            return content, ""
            
        except Exception as e:
            return "", f"OCR 处理失败: {e}"
    
    def move_to_failed(
        self,
        file_path: Path,
        error_message: str,
        failed_step: Optional[str] = None,
    ) -> Path:
        """
        将失败的合同移动到失败目录
        
        Args:
            file_path: 原始文件路径
            error_message: 错误信息
            failed_step: 失败的步骤名称
        
        Returns:
            失败报告文件路径
        """
        # 生成带时间戳的目标文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest_file = self.failed_dir / f"{timestamp}_{file_path.name}"
        
        # 移动文件
        if file_path.exists():
            shutil.copy2(file_path, dest_file)
            # 注意：不删除原文件，只复制一份到失败目录
        
        # 生成失败报告
        report_file = dest_file.with_suffix(".failed.md")
        with open(report_file, "w", encoding="utf-8") as f:
            f.write(f"# 合同处理失败报告\n\n")
            f.write(f"- **原始文件**: {file_path.name}\n")
            f.write(f"- **失败时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            if failed_step:
                f.write(f"- **失败步骤**: {failed_step}\n")
            f.write(f"\n## 错误信息\n\n```\n{error_message}\n```\n")
        
        return report_file
    
    def save_extraction_result(
        self,
        file_name: str,
        result: dict,
    ) -> Path:
        """
        保存提取结果到 JSON 文件
        
        Args:
            file_name: 原始文件名
            result: 提取结果字典
        
        Returns:
            保存的文件路径
        """
        import json
        
        output_file = self.output_dir / f"{Path(file_name).stem}_result.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        return output_file
    
    def get_relative_path(self, file_path: Path) -> str:
        """获取相对于输入目录的相对路径"""
        try:
            return str(file_path.relative_to(self.input_dir))
        except ValueError:
            return str(file_path)
    
    def count_files(self) -> dict:
        """统计文件数量"""
        return {
            "input": len(self.scan_contracts()),
            "output": len(list(self.output_dir.glob("*_result.json"))),
            "failed": len(list(self.failed_dir.glob("*.failed.md"))),
        }
