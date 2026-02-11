#!/usr/bin/env python3
"""
合同信息提取系统 - 主入口

Usage:
    python main.py process              # 批量处理所有合同
    python main.py process --file xxx   # 处理单个文件
    python main.py visualize            # 生成可视化页面
    python main.py status               # 查看系统状态
    python main.py reset                # 重置数据库
"""

import argparse
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from src.config import Config, get_config
from src.processor.batch_processor import BatchProcessor
from src.storage.database import Database
from src.storage.file_manager import FileManager
from src.visualization.table_generator import TableGenerator
from src.visualization.dashboard_generator import DashboardGenerator


def cmd_process(args, config: Config):
    """批量处理合同"""
    print("\n" + "="*60)
    print("📋 合同信息提取系统 - 批量处理")
    print("="*60 + "\n")
    
    processor = BatchProcessor(config)
    
    try:
        if args.file:
            # 处理单个文件
            file_path = Path(args.file)
            if not file_path.exists():
                print(f"❌ 文件不存在: {args.file}")
                return 1
            
            # 临时将文件复制到输入目录
            import shutil
            dest = Path(config.paths.input_dir) / file_path.name
            if not dest.exists():
                shutil.copy2(file_path, dest)
            
            # 处理
            result = processor._process_single(dest, 1, 1)
            
            if result["success"]:
                print(f"\n✅ 处理成功！置信度: {result['confidence']:.2%}")
            else:
                print(f"\n❌ 处理失败: {result['error']}")
        else:
            # 批量处理
            stats = processor.process_all()
            
            print(f"\n" + "="*60)
            print("📊 处理完成统计")
            print("="*60)
            print(f"  总计: {stats['total']} 个")
            print(f"  成功: {stats['success']} 个")
            print(f"  失败: {stats['failed']} 个")
            
            if stats.get("skipped"):
                print("\n💡 所有合同已处理完成，无新增文件")
            
            # 自动生成可视化
            if stats["success"] > 0:
                print("\n🎨 正在生成可视化页面...")
                cmd_visualize(args, config)
        
        return 0
    
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断处理")
        return 130
    except Exception as e:
        print(f"\n❌ 处理出错: {e}")
        import traceback
        traceback.print_exc()
        return 1
    finally:
        processor.close()


def cmd_visualize(args, config: Config):
    """生成可视化页面"""
    print("\n🎨 生成可视化页面...")
    
    db = Database(config.paths.database)
    
    try:
        # 获取所有已完成的合同
        contracts = db.get_contracts_for_table()
        
        if not contracts:
            print("⚠️ 没有已处理的合同数据，请先运行 process 命令")
            return 1
        
        # 生成表格页面
        table_gen = TableGenerator(config.paths.output_dir + "/html")
        table_path = table_gen.generate(contracts)
        print(f"  ✅ 表格页面: {table_path}")
        
        # 生成可视化大屏
        dashboard_gen = DashboardGenerator(config.paths.output_dir + "/html")
        dashboard_path = dashboard_gen.generate(contracts)
        print(f"  ✅ 可视化大屏: {dashboard_path}")
        
        print(f"\n🌐 请在浏览器中打开: file://{Path(table_path).absolute()}")
        
        return 0
    
    finally:
        db.close()


def cmd_status(args, config: Config):
    """查看系统状态"""
    print("\n📊 系统状态")
    print("="*60)
    
    # 文件状态
    fm = FileManager(
        input_dir=config.paths.input_dir,
        output_dir=config.paths.output_dir,
        failed_dir=config.paths.failed_dir,
    )
    file_stats = fm.count_files()
    
    print("\n📁 文件统计:")
    print(f"  输入目录: {file_stats['input']} 个待处理文件")
    print(f"  输出目录: {file_stats['output']} 个已处理结果")
    print(f"  失败目录: {file_stats['failed']} 个失败文件")
    
    # 数据库状态
    db = Database(config.paths.database)
    try:
        db_stats = db.get_statistics()
        
        print("\n💾 数据库统计:")
        status_dist = db_stats.get("status_distribution", {})
        for status, count in status_dist.items():
            print(f"  {status}: {count} 个")
        
        print(f"\n📈 Token消耗:")
        tokens = db_stats.get("tokens", {})
        print(f"  总计: {tokens.get('total', 0):,}")
        print(f"  平均: {tokens.get('avg', 0):.0f}")
        print(f"  最大: {tokens.get('max', 0):,}")
        
    finally:
        db.close()
    
    # API 配置
    print("\n🔌 API 配置:")
    print(f"  LLM地址: {config.llm.base_url}")
    print(f"  LLM模型: {config.llm.model}")
    print(f"  OCR地址: {config.ocr.base_url}")
    
    return 0


def cmd_reset(args, config: Config):
    """重置数据库"""
    if not args.force:
        confirm = input("⚠️ 这将删除所有处理记录，是否继续？(y/N): ")
        if confirm.lower() != 'y':
            print("已取消")
            return 0
    
    db_path = Path(config.paths.database)
    if db_path.exists():
        db_path.unlink()
        print("✅ 数据库已重置")
    else:
        print("ℹ️ 数据库不存在，无需重置")
    
    return 0


def cmd_export(args, config: Config):
    """导出数据"""
    import json
    
    db = Database(config.paths.database)
    
    try:
        contracts = db.get_contracts_for_table()
        
        if not contracts:
            print("⚠️ 没有数据可导出")
            return 1
        
        # 导出 JSON
        output_path = Path(config.paths.output_dir) / f"export_{args.format}.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(contracts, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 已导出 {len(contracts)} 条记录到: {output_path}")
        
        return 0
    
    finally:
        db.close()


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="合同信息提取系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py process              # 批量处理所有合同
  python main.py process --file contract.md  # 处理单个文件
  python main.py visualize            # 生成可视化页面
  python main.py status               # 查看系统状态
  python main.py export --format json # 导出数据
        """
    )
    
    parser.add_argument(
        "--config", "-c",
        default="config.yaml",
        help="配置文件路径 (默认: config.yaml)"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="可用命令")
    
    # process 命令
    process_parser = subparsers.add_parser("process", help="批量处理合同")
    process_parser.add_argument("--file", "-f", help="处理单个文件")
    process_parser.add_argument("--no-skip", action="store_true", help="不跳过已处理的文件")
    
    # visualize 命令
    subparsers.add_parser("visualize", help="生成可视化页面")
    
    # status 命令
    subparsers.add_parser("status", help="查看系统状态")
    
    # reset 命令
    reset_parser = subparsers.add_parser("reset", help="重置数据库")
    reset_parser.add_argument("--force", "-f", action="store_true", help="跳过确认")
    
    # export 命令
    export_parser = subparsers.add_parser("export", help="导出数据")
    export_parser.add_argument("--format", "-f", default="json", choices=["json", "csv"], help="导出格式")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 0
    
    # 加载配置
    try:
        config = get_config(args.config)
    except FileNotFoundError:
        print(f"❌ 配置文件不存在: {args.config}")
        print("💡 请先创建 config.yaml 文件")
        return 1
    
    # 执行命令
    commands = {
        "process": cmd_process,
        "visualize": cmd_visualize,
        "status": cmd_status,
        "reset": cmd_reset,
        "export": cmd_export,
    }
    
    handler = commands.get(args.command)
    if handler:
        return handler(args, config)
    else:
        parser.print_help()
        return 0


if __name__ == "__main__":
    sys.exit(main())
