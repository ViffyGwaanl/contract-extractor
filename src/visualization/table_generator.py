"""
表格生成模块

生成杂志风格的HTML表格页面，展示提取的合同信息。
"""

import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional


class TableGenerator:
    """表格HTML生成器"""
    
    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate(self, contracts: List[Dict[str, Any]], output_file: str = "table.html") -> Path:
        """
        生成表格HTML
        
        Args:
            contracts: 合同列表
            output_file: 输出文件名
        
        Returns:
            生成的文件路径
        """
        html = self._build_html(contracts)
        
        output_path = self.output_dir / output_file
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)
        
        return output_path
    
    def _build_html(self, contracts: List[Dict[str, Any]]) -> str:
        """构建HTML内容"""
        # 表格行
        rows = []
        for i, c in enumerate(contracts, 1):
            status_class = self._get_status_class(c)
            row = f"""
            <tr onclick="showDetail({c.get('id', 0)})" class="contract-row">
                <td class="col-number"><span class="row-num">{str(i).zfill(2)}</span></td>
                <td class="col-name">{self._escape(c.get('contract_name', '') or c.get('file_name', ''))}</td>
                <td class="col-type"><span class="type-tag">{self._escape(c.get('contract_type', '') or '-')}</span></td>
                <td class="col-party">{self._escape(c.get('party_a', '') or '-')}</td>
                <td class="col-party">{self._escape(c.get('party_b', '') or '-')}</td>
                <td class="col-amount">{self._format_amount(c.get('total_amount'))}</td>
                <td class="col-date">{self._escape(c.get('sign_date', '') or '-')}</td>
                <td class="col-date">{self._escape(c.get('end_date', '') or '-')}</td>
                <td class="col-status"><span class="status-badge {status_class}">{self._get_status_text(c)}</span></td>
                <td class="col-confidence">{self._format_confidence(c.get('confidence_score'))}</td>
            </tr>
            """
            rows.append(row)
        
        rows_html = "\n".join(rows)
        contracts_json = json.dumps(contracts, ensure_ascii=False)
        stats = self._calculate_stats(contracts)
        
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>合同信息管理系统</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,400;0,500;0,600;0,700;1,400&family=Source+Han+Sans+SC:wght@300;400;500&display=swap" rel="stylesheet">
    <style>
        :root {{
            /* 莫兰迪色彩系统 */
            --morandi-cream: #F5F3EF;
            --morandi-warm-gray: #E8E4DE;
            --morandi-stone: #D4CFC6;
            --morandi-taupe: #B8B0A4;
            --morandi-dusty-rose: #C9B8B3;
            --morandi-sage: #B5BFB0;
            --morandi-dusty-blue: #A8B4BC;
            --morandi-lavender: #B8B3C3;
            --morandi-terracotta: #C4A99A;
            --morandi-charcoal: #5A5652;
            --morandi-deep: #3D3A37;
            --morandi-text: #4A4744;
            --morandi-text-light: #7A7672;
            
            /* 字体系统 */
            --font-display: 'Playfair Display', 'Noto Serif SC', serif;
            --font-body: 'Source Han Sans SC', -apple-system, sans-serif;
            --font-serif: 'Noto Serif SC', serif;
        }}
        
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        html {{
            scroll-behavior: smooth;
            font-size: 16px;
        }}
        
        body {{
            font-family: var(--font-body);
            font-weight: 300;
            background-color: var(--morandi-cream);
            color: var(--morandi-text);
            line-height: 1.8;
        }}
        
        /* ==================== 导航栏 ==================== */
        .nav-bar {{
            background: var(--morandi-deep);
            padding: 1.5rem 4rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            position: sticky;
            top: 0;
            z-index: 100;
        }}
        
        .nav-logo {{
            font-family: var(--font-display);
            font-size: 1.2rem;
            letter-spacing: 0.2em;
            color: var(--morandi-cream);
        }}
        
        .nav-links {{
            display: flex;
            gap: 2rem;
        }}
        
        .nav-links a {{
            font-size: 0.85rem;
            color: var(--morandi-taupe);
            text-decoration: none;
            letter-spacing: 0.1em;
            transition: color 0.3s ease;
        }}
        
        .nav-links a:hover,
        .nav-links a.active {{
            color: var(--morandi-cream);
        }}
        
        /* ==================== 封面区 ==================== */
        .cover-section {{
            background: var(--morandi-deep);
            padding: 5rem 4rem;
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 4rem;
            min-height: 50vh;
        }}
        
        .cover-left {{
            display: flex;
            flex-direction: column;
            justify-content: center;
        }}
        
        .cover-label {{
            font-family: var(--font-display);
            font-size: 0.7rem;
            letter-spacing: 0.4em;
            color: var(--morandi-taupe);
            margin-bottom: 2rem;
            text-transform: uppercase;
        }}
        
        .cover-title {{
            font-family: var(--font-display);
            font-size: clamp(2.5rem, 5vw, 4rem);
            font-weight: 400;
            color: var(--morandi-cream);
            line-height: 1.1;
            margin-bottom: 1.5rem;
        }}
        
        .cover-title em {{
            font-style: italic;
            color: var(--morandi-dusty-rose);
        }}
        
        .cover-subtitle {{
            font-family: var(--font-serif);
            font-size: 1.1rem;
            color: var(--morandi-taupe);
            line-height: 1.8;
            max-width: 400px;
        }}
        
        .cover-right {{
            display: flex;
            flex-direction: column;
            justify-content: center;
        }}
        
        /* ==================== 数据统计条 ==================== */
        .stats-strip {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            background: var(--morandi-charcoal);
        }}
        
        .stat-box {{
            padding: 2.5rem 2rem;
            text-align: center;
            border-right: 1px solid rgba(255,255,255,0.1);
        }}
        
        .stat-box:last-child {{
            border-right: none;
        }}
        
        .stat-number {{
            font-family: var(--font-display);
            font-size: 2.5rem;
            font-weight: 400;
            margin-bottom: 0.5rem;
            color: var(--morandi-cream);
        }}
        
        .stat-label {{
            font-size: 0.8rem;
            color: rgba(255,255,255,0.6);
            letter-spacing: 0.1em;
        }}
        
        /* ==================== 工具栏 ==================== */
        .toolbar {{
            background: var(--morandi-warm-gray);
            padding: 1.5rem 4rem;
            display: flex;
            gap: 1.5rem;
            align-items: center;
            border-bottom: 1px solid var(--morandi-stone);
        }}
        
        .toolbar input {{
            flex: 1;
            padding: 0.8rem 1.2rem;
            border: 1px solid var(--morandi-stone);
            border-radius: 4px;
            font-size: 0.9rem;
            background: var(--morandi-cream);
            font-family: var(--font-body);
            transition: all 0.3s ease;
        }}
        
        .toolbar input:focus {{
            outline: none;
            border-color: var(--morandi-taupe);
        }}
        
        .toolbar select {{
            padding: 0.8rem 1.2rem;
            border: 1px solid var(--morandi-stone);
            border-radius: 4px;
            font-size: 0.9rem;
            background: var(--morandi-cream);
            font-family: var(--font-body);
            cursor: pointer;
        }}
        
        /* ==================== 表格区 ==================== */
        .table-section {{
            padding: 3rem 4rem;
        }}
        
        .section-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 2rem;
        }}
        
        .section-title {{
            font-family: var(--font-serif);
            font-size: 1.5rem;
            font-weight: 500;
            color: var(--morandi-deep);
        }}
        
        .table-container {{
            background: white;
            border-radius: 4px;
            overflow: hidden;
            box-shadow: 0 2px 20px rgba(90, 86, 82, 0.08);
        }}
        
        table {{
            width: 100%;
            border-collapse: collapse;
        }}
        
        th {{
            background: var(--morandi-warm-gray);
            padding: 1rem 1.2rem;
            text-align: left;
            font-weight: 400;
            font-size: 0.75rem;
            letter-spacing: 0.15em;
            text-transform: uppercase;
            color: var(--morandi-text-light);
            border-bottom: 2px solid var(--morandi-stone);
        }}
        
        td {{
            padding: 1rem 1.2rem;
            border-bottom: 1px solid var(--morandi-stone);
            font-size: 0.9rem;
            vertical-align: middle;
        }}
        
        .contract-row {{
            cursor: pointer;
            transition: all 0.3s ease;
        }}
        
        .contract-row:hover {{
            background: var(--morandi-cream);
        }}
        
        .col-number {{
            width: 60px;
        }}
        
        .row-num {{
            font-family: var(--font-display);
            font-size: 1.2rem;
            color: var(--morandi-taupe);
        }}
        
        .col-name {{
            font-family: var(--font-serif);
            font-weight: 500;
            color: var(--morandi-deep);
        }}
        
        .col-type {{
            width: 100px;
        }}
        
        .type-tag {{
            display: inline-block;
            padding: 4px 12px;
            background: var(--morandi-lavender);
            color: var(--morandi-deep);
            font-size: 0.75rem;
            border-radius: 2px;
        }}
        
        .col-party {{
            max-width: 150px;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
            color: var(--morandi-text);
        }}
        
        .col-amount {{
            font-family: var(--font-display);
            font-size: 1rem;
            color: var(--morandi-deep);
            text-align: right;
        }}
        
        .col-date {{
            font-size: 0.85rem;
            color: var(--morandi-text-light);
        }}
        
        .col-status {{
            width: 90px;
        }}
        
        .status-badge {{
            display: inline-block;
            padding: 4px 10px;
            font-size: 0.7rem;
            letter-spacing: 0.05em;
            border-radius: 2px;
        }}
        
        .status-valid {{
            background: var(--morandi-sage);
            color: var(--morandi-deep);
        }}
        
        .status-expiring {{
            background: var(--morandi-dusty-rose);
            color: var(--morandi-deep);
        }}
        
        .status-expired {{
            background: var(--morandi-terracotta);
            color: white;
        }}
        
        .status-unknown {{
            background: var(--morandi-stone);
            color: var(--morandi-text);
        }}
        
        .col-confidence {{
            width: 80px;
            text-align: center;
        }}
        
        .confidence-high {{ color: var(--morandi-sage); font-weight: 500; }}
        .confidence-medium {{ color: var(--morandi-terracotta); }}
        .confidence-low {{ color: #dc2626; }}
        
        /* ==================== 模态框 ==================== */
        .modal {{
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(61, 58, 55, 0.8);
            z-index: 1000;
            align-items: center;
            justify-content: center;
            padding: 2rem;
        }}
        
        .modal.active {{
            display: flex;
        }}
        
        .modal-content {{
            background: var(--morandi-cream);
            border-radius: 4px;
            width: 100%;
            max-width: 800px;
            max-height: 80vh;
            overflow-y: auto;
        }}
        
        .modal-header {{
            background: var(--morandi-deep);
            padding: 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        
        .modal-header h2 {{
            font-family: var(--font-display);
            font-size: 1.5rem;
            font-weight: 400;
            color: var(--morandi-cream);
        }}
        
        .modal-close {{
            background: none;
            border: none;
            font-size: 2rem;
            cursor: pointer;
            color: var(--morandi-taupe);
            line-height: 1;
        }}
        
        .modal-body {{
            padding: 2rem;
        }}
        
        .detail-section {{
            margin-bottom: 2rem;
        }}
        
        .detail-section h3 {{
            font-family: var(--font-display);
            font-size: 0.7rem;
            letter-spacing: 0.3em;
            color: var(--morandi-text-light);
            text-transform: uppercase;
            margin-bottom: 1rem;
            padding-bottom: 0.5rem;
            border-bottom: 1px solid var(--morandi-stone);
        }}
        
        .detail-grid {{
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 1rem;
        }}
        
        .detail-item {{
            padding: 1rem;
            background: var(--morandi-warm-gray);
            border-radius: 4px;
        }}
        
        .detail-item label {{
            display: block;
            font-size: 0.75rem;
            color: var(--morandi-text-light);
            margin-bottom: 0.25rem;
        }}
        
        .detail-item span {{
            display: block;
            font-size: 1rem;
            color: var(--morandi-deep);
        }}
        
        /* ==================== 页脚 ==================== */
        footer {{
            padding: 2rem 4rem;
            background: var(--morandi-deep);
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-top: 1px solid rgba(255,255,255,0.1);
        }}
        
        .footer-left {{
            font-family: var(--font-display);
            font-size: 0.85rem;
            letter-spacing: 0.2em;
            color: var(--morandi-taupe);
        }}
        
        .footer-right {{
            font-size: 0.8rem;
            color: rgba(255,255,255,0.5);
        }}
        
        /* ==================== 响应式 ==================== */
        @media (max-width: 1024px) {{
            .cover-section {{
                grid-template-columns: 1fr;
                padding: 3rem 2rem;
            }}
            
            .stats-strip {{
                grid-template-columns: repeat(2, 1fr);
            }}
            
            .table-section {{
                padding: 2rem;
            }}
            
            .toolbar {{
                flex-wrap: wrap;
                padding: 1rem 2rem;
            }}
            
            .nav-bar {{
                padding: 1rem 2rem;
            }}
        }}
        
        @media (max-width: 768px) {{
            .stats-strip {{
                grid-template-columns: 1fr;
            }}
            
            .detail-grid {{
                grid-template-columns: 1fr;
            }}
            
            table {{
                font-size: 0.8rem;
            }}
            
            th, td {{
                padding: 0.75rem;
            }}
        }}
    </style>
</head>
<body>
    <!-- 导航栏 -->
    <nav class="nav-bar">
        <div class="nav-logo">CONTRACT · MANAGEMENT</div>
        <div class="nav-links">
            <a href="table.html" class="active">表格视图</a>
            <a href="dashboard.html">可视化大屏</a>
        </div>
    </nav>
    
    <!-- 封面区 -->
    <section class="cover-section">
        <div class="cover-left">
            <p class="cover-label">Contract Management System</p>
            <h1 class="cover-title">合同信息<br/><em>管理系统</em></h1>
            <p class="cover-subtitle">AI驱动的合同信息提取与可视化，支持PDF识别与智能结构化提取。</p>
        </div>
        <div class="cover-right">
            <div class="stats-strip">
                <div class="stat-box">
                    <div class="stat-number">{stats['total']}</div>
                    <div class="stat-label">合同总数</div>
                </div>
                <div class="stat-box">
                    <div class="stat-number">{stats['with_amount']}</div>
                    <div class="stat-label">有金额记录</div>
                </div>
                <div class="stat-box">
                    <div class="stat-number">{stats['valid']}</div>
                    <div class="stat-label">有效合同</div>
                </div>
                <div class="stat-box">
                    <div class="stat-number">{stats['expiring']}</div>
                    <div class="stat-label">即将到期</div>
                </div>
            </div>
        </div>
    </section>
    
    <!-- 工具栏 -->
    <div class="toolbar">
        <input type="text" id="searchInput" placeholder="搜索合同名称、甲方、乙方..." onkeyup="filterTable()">
        <select id="typeFilter" onchange="filterTable()">
            <option value="">全部类型</option>
            <option value="设备采购">设备采购</option>
            <option value="技术服务">技术服务</option>
            <option value="系统维护">系统维护</option>
            <option value="工程施工">工程施工</option>
            <option value="咨询服务">咨询服务</option>
        </select>
        <select id="statusFilter" onchange="filterTable()">
            <option value="">全部状态</option>
            <option value="valid">有效</option>
            <option value="expiring">即将到期</option>
            <option value="expired">已到期</option>
        </select>
    </div>
    
    <!-- 表格区 -->
    <section class="table-section">
        <div class="section-header">
            <h2 class="section-title">合同列表</h2>
        </div>
        <div class="table-container">
            <table id="contractTable">
                <thead>
                    <tr>
                        <th></th>
                        <th>合同名称</th>
                        <th>类型</th>
                        <th>甲方</th>
                        <th>乙方</th>
                        <th style="text-align:right">金额</th>
                        <th>签订日期</th>
                        <th>到期日期</th>
                        <th>状态</th>
                        <th style="text-align:center">置信度</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>
        </div>
    </section>
    
    <!-- 详情模态框 -->
    <div class="modal" id="detailModal">
        <div class="modal-content">
            <div class="modal-header">
                <h2 id="modalTitle">合同详情</h2>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
            <div class="modal-body" id="modalBody"></div>
        </div>
    </div>
    
    <!-- 页脚 -->
    <footer>
        <div class="footer-left">CONTRACT MANAGEMENT</div>
        <div class="footer-right">AI-Powered Contract Extraction System</div>
    </footer>
    
    <script>
        const contracts = {contracts_json};
        
        function filterTable() {{
            const search = document.getElementById('searchInput').value.toLowerCase();
            const type = document.getElementById('typeFilter').value;
            const status = document.getElementById('statusFilter').value;
            
            const rows = document.querySelectorAll('.contract-row');
            
            rows.forEach((row, index) => {{
                const text = row.textContent.toLowerCase();
                const contract = contracts[index];
                
                let show = true;
                
                if (search && !text.includes(search)) {{
                    show = false;
                }}
                
                if (type && contract.contract_type !== type) {{
                    show = false;
                }}
                
                if (status) {{
                    const rowStatus = getRowStatus(contract);
                    if (rowStatus !== status) {{
                        show = false;
                    }}
                }}
                
                row.style.display = show ? '' : 'none';
            }});
        }}
        
        function getRowStatus(contract) {{
            if (!contract.end_date) return 'unknown';
            const today = new Date();
            const endDate = new Date(contract.end_date);
            const diff = (endDate - today) / (1000 * 60 * 60 * 24);
            
            if (diff < 0) return 'expired';
            if (diff <= 30) return 'expiring';
            return 'valid';
        }}
        
        function showDetail(id) {{
            const contract = contracts.find(c => c.id === id);
            if (!contract) return;
            
            document.getElementById('modalTitle').textContent = contract.contract_name || contract.file_name;
            document.getElementById('modalBody').innerHTML = `
                <div class="detail-section">
                    <h3>基本信息</h3>
                    <div class="detail-grid">
                        <div class="detail-item"><label>合同编号</label><span>${{contract.contract_no || '-'}}</span></div>
                        <div class="detail-item"><label>合同类型</label><span>${{contract.contract_type || '-'}}</span></div>
                        <div class="detail-item"><label>签订日期</label><span>${{contract.sign_date || '-'}}</span></div>
                        <div class="detail-item"><label>到期日期</label><span>${{contract.end_date || '-'}}</span></div>
                    </div>
                </div>
                <div class="detail-section">
                    <h3>合同方</h3>
                    <div class="detail-grid">
                        <div class="detail-item"><label>甲方</label><span>${{contract.party_a || '-'}}</span></div>
                        <div class="detail-item"><label>乙方</label><span>${{contract.party_b || '-'}}</span></div>
                    </div>
                </div>
                <div class="detail-section">
                    <h3>财务信息</h3>
                    <div class="detail-grid">
                        <div class="detail-item"><label>合同金额</label><span>${{contract.total_amount ? '¥' + contract.total_amount : '-'}}</span></div>
                        <div class="detail-item"><label>提取置信度</label><span>${{(contract.confidence_score * 100).toFixed(0)}}%</span></div>
                    </div>
                </div>
            `;
            
            document.getElementById('detailModal').classList.add('active');
        }}
        
        function closeModal() {{
            document.getElementById('detailModal').classList.remove('active');
        }}
        
        document.getElementById('detailModal').addEventListener('click', function(e) {{
            if (e.target === this) closeModal();
        }});
    </script>
</body>
</html>"""
        
        return html
    
    def _escape(self, text: str) -> str:
        """HTML转义"""
        if not text:
            return ""
        return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    
    def _format_amount(self, amount: Optional[str]) -> str:
        """格式化金额"""
        if not amount:
            return "-"
        try:
            value = float(str(amount).replace(",", ""))
            return f"¥{value:,.0f}"
        except (ValueError, TypeError):
            return str(amount)
    
    def _format_confidence(self, confidence: Optional[float]) -> str:
        """格式化置信度"""
        if confidence is None:
            return "-"
        pct = confidence * 100
        if confidence >= 0.85:
            return f'<span class="confidence-high">{pct:.0f}%</span>'
        elif confidence >= 0.7:
            return f'<span class="confidence-medium">{pct:.0f}%</span>'
        else:
            return f'<span class="confidence-low">{pct:.0f}%</span>'
    
    def _get_status_class(self, contract: Dict[str, Any]) -> str:
        """获取状态CSS类"""
        status = self._get_status_text(contract)
        class_map = {
            "有效": "status-valid",
            "即将到期": "status-expiring",
            "已到期": "status-expired",
        }
        return class_map.get(status, "status-unknown")
    
    def _get_status_text(self, contract: Dict[str, Any]) -> str:
        """获取状态文本"""
        end_date = contract.get("end_date")
        if not end_date:
            return "未知"
        
        try:
            today = datetime.now().date()
            end = datetime.strptime(end_date, "%Y-%m-%d").date()
            diff = (end - today).days
            
            if diff < 0:
                return "已到期"
            elif diff <= 30:
                return "即将到期"
            else:
                return "有效"
        except ValueError:
            return "未知"
    
    def _calculate_stats(self, contracts: List[Dict[str, Any]]) -> Dict[str, int]:
        """计算统计信息"""
        stats = {
            "total": len(contracts),
            "with_amount": 0,
            "valid": 0,
            "expiring": 0,
        }
        
        for c in contracts:
            if c.get("total_amount"):
                stats["with_amount"] += 1
            
            status = self._get_status_text(c)
            if status == "有效":
                stats["valid"] += 1
            elif status == "即将到期":
                stats["expiring"] += 1
        
        return stats
