"""
可视化大屏生成模块

生成杂志风格的HTML可视化大屏页面。
"""

import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from collections import Counter


class DashboardGenerator:
    """可视化大屏生成器"""
    
    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate(self, contracts: List[Dict[str, Any]], output_file: str = "dashboard.html") -> Path:
        """
        生成可视化大屏HTML
        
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
        stats = self._calculate_stats(contracts)
        
        # 图表数据
        type_distribution = json.dumps(stats["type_distribution"])
        status_distribution = json.dumps(stats["status_distribution"])
        amount_distribution = json.dumps(stats["amount_distribution"])
        monthly_trend = json.dumps(stats["monthly_trend"])
        
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>合同数据分析大屏</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,400;0,500;0,600;0,700;1,400&family=Source+Han+Sans+SC:wght@300;400;500&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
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
            
            /* 图表颜色 */
            --chart-1: #C9B8B3;
            --chart-2: #A8B4BC;
            --chart-3: #B5BFB0;
            --chart-4: #B8B3C3;
            --chart-5: #C4A99A;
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
            text-align: center;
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
            max-width: 600px;
            margin: 0 auto;
        }}
        
        /* ==================== 数据统计条 ==================== */
        .stats-strip {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            background: var(--morandi-charcoal);
        }}
        
        .stat-box {{
            padding: 3rem 2rem;
            text-align: center;
            border-right: 1px solid rgba(255,255,255,0.1);
        }}
        
        .stat-box:last-child {{
            border-right: none;
        }}
        
        .stat-number {{
            font-family: var(--font-display);
            font-size: 3rem;
            font-weight: 400;
            margin-bottom: 0.5rem;
            color: var(--morandi-cream);
        }}
        
        .stat-label {{
            font-size: 0.85rem;
            color: rgba(255,255,255,0.6);
            letter-spacing: 0.1em;
        }}
        
        /* ==================== 图表网格 ==================== */
        .charts-section {{
            padding: 4rem;
        }}
        
        .charts-grid {{
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 2rem;
        }}
        
        .chart-card {{
            background: white;
            border-radius: 4px;
            padding: 2rem;
            box-shadow: 0 2px 20px rgba(90, 86, 82, 0.08);
        }}
        
        .chart-card h3 {{
            font-family: var(--font-serif);
            font-size: 1.1rem;
            font-weight: 500;
            color: var(--morandi-deep);
            margin-bottom: 1.5rem;
            padding-bottom: 0.75rem;
            border-bottom: 2px solid var(--morandi-stone);
        }}
        
        .chart-container {{
            position: relative;
            height: 280px;
        }}
        
        /* ==================== 时间线区 ==================== */
        .timeline-section {{
            background: var(--morandi-warm-gray);
            padding: 4rem;
        }}
        
        .section-title {{
            font-family: var(--font-serif);
            font-size: 1.5rem;
            font-weight: 500;
            color: var(--morandi-deep);
            margin-bottom: 2rem;
        }}
        
        .timeline {{
            display: flex;
            overflow-x: auto;
            gap: 1.5rem;
            padding-bottom: 1rem;
        }}
        
        .timeline-item {{
            flex-shrink: 0;
            width: 220px;
            background: white;
            border-radius: 4px;
            padding: 1.5rem;
            border-left: 4px solid var(--morandi-taupe);
            box-shadow: 0 2px 10px rgba(90, 86, 82, 0.08);
        }}
        
        .timeline-item.expired {{ border-left-color: var(--morandi-terracotta); }}
        .timeline-item.expiring {{ border-left-color: var(--morandi-dusty-rose); }}
        .timeline-item.valid {{ border-left-color: var(--morandi-sage); }}
        
        .timeline-date {{
            font-family: var(--font-display);
            font-size: 0.85rem;
            color: var(--morandi-text-light);
            margin-bottom: 0.5rem;
        }}
        
        .timeline-name {{
            font-family: var(--font-serif);
            font-size: 1rem;
            font-weight: 500;
            color: var(--morandi-deep);
            margin-bottom: 0.5rem;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}
        
        .timeline-amount {{
            font-family: var(--font-display);
            font-size: 1.1rem;
            color: var(--morandi-charcoal);
        }}
        
        /* ==================== 排行榜 ==================== */
        .rank-section {{
            padding: 4rem;
        }}
        
        .rank-grid {{
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 2rem;
        }}
        
        .rank-card {{
            background: white;
            border-radius: 4px;
            padding: 2rem;
            box-shadow: 0 2px 20px rgba(90, 86, 82, 0.08);
        }}
        
        .rank-card h3 {{
            font-family: var(--font-serif);
            font-size: 1.1rem;
            font-weight: 500;
            color: var(--morandi-deep);
            margin-bottom: 1.5rem;
            padding-bottom: 0.75rem;
            border-bottom: 2px solid var(--morandi-stone);
        }}
        
        .rank-list {{
            list-style: none;
        }}
        
        .rank-list li {{
            display: flex;
            align-items: center;
            padding: 0.8rem 0;
            border-bottom: 1px solid var(--morandi-stone);
        }}
        
        .rank-list li:last-child {{
            border-bottom: none;
        }}
        
        .rank-num {{
            width: 28px;
            height: 28px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-family: var(--font-display);
            font-size: 0.85rem;
            margin-right: 1rem;
            flex-shrink: 0;
        }}
        
        .rank-1 {{ background: var(--morandi-dusty-rose); color: white; }}
        .rank-2 {{ background: var(--morandi-dusty-blue); color: white; }}
        .rank-3 {{ background: var(--morandi-sage); color: white; }}
        .rank-other {{ background: var(--morandi-stone); color: var(--morandi-text); }}
        
        .rank-info {{
            flex: 1;
            overflow: hidden;
        }}
        
        .rank-name {{
            font-size: 0.9rem;
            color: var(--morandi-deep);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}
        
        .rank-party {{
            font-size: 0.8rem;
            color: var(--morandi-text-light);
        }}
        
        .rank-value {{
            font-family: var(--font-display);
            font-size: 1rem;
            color: var(--morandi-charcoal);
        }}
        
        /* ==================== 引用区 ==================== */
        .quote-section {{
            background: linear-gradient(135deg, var(--morandi-deep) 0%, var(--morandi-charcoal) 100%);
            padding: 5rem 4rem;
            text-align: center;
        }}
        
        .quote-text {{
            font-family: var(--font-display);
            font-size: clamp(1.2rem, 2.5vw, 2rem);
            font-weight: 400;
            font-style: italic;
            color: var(--morandi-cream);
            line-height: 1.6;
            max-width: 800px;
            margin: 0 auto 1.5rem;
        }}
        
        .quote-author {{
            font-family: var(--font-serif);
            font-size: 1rem;
            color: var(--morandi-taupe);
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
            .stats-strip {{
                grid-template-columns: repeat(2, 1fr);
            }}
            
            .charts-grid,
            .rank-grid {{
                grid-template-columns: 1fr;
            }}
            
            .charts-section,
            .timeline-section,
            .rank-section {{
                padding: 2rem;
            }}
        }}
        
        @media (max-width: 768px) {{
            .stats-strip {{
                grid-template-columns: 1fr;
            }}
            
            .nav-bar {{
                padding: 1rem 2rem;
            }}
            
            .cover-section {{
                padding: 3rem 2rem;
            }}
        }}
    </style>
</head>
<body>
    <!-- 导航栏 -->
    <nav class="nav-bar">
        <div class="nav-logo">CONTRACT · ANALYTICS</div>
        <div class="nav-links">
            <a href="table.html">表格视图</a>
            <a href="dashboard.html" class="active">可视化大屏</a>
        </div>
    </nav>
    
    <!-- 封面区 -->
    <section class="cover-section">
        <p class="cover-label">Contract Analytics Dashboard</p>
        <h1 class="cover-title">合同数据分析<br/><em>大屏</em></h1>
        <p class="cover-subtitle">实时监控 · 智能分析 · 风险预警</p>
    </section>
    
    <!-- 数据统计条 -->
    <div class="stats-strip">
        <div class="stat-box">
            <div class="stat-number">{stats['total_contracts']}</div>
            <div class="stat-label">合同总数</div>
        </div>
        <div class="stat-box">
            <div class="stat-number">{stats['total_amount']}</div>
            <div class="stat-label">合同总金额</div>
        </div>
        <div class="stat-box">
            <div class="stat-number" style="color: var(--morandi-dusty-rose)">{stats['expiring_count']}</div>
            <div class="stat-label">即将到期</div>
        </div>
        <div class="stat-box">
            <div class="stat-number">{stats['avg_confidence']}</div>
            <div class="stat-label">平均置信度</div>
        </div>
    </div>
    
    <!-- 图表区 -->
    <section class="charts-section">
        <div class="charts-grid">
            <div class="chart-card">
                <h3>合同类型分布</h3>
                <div class="chart-container">
                    <canvas id="typeChart"></canvas>
                </div>
            </div>
            
            <div class="chart-card">
                <h3>合同状态分布</h3>
                <div class="chart-container">
                    <canvas id="statusChart"></canvas>
                </div>
            </div>
            
            <div class="chart-card">
                <h3>金额区间分布</h3>
                <div class="chart-container">
                    <canvas id="amountChart"></canvas>
                </div>
            </div>
            
            <div class="chart-card">
                <h3>月度签约趋势</h3>
                <div class="chart-container">
                    <canvas id="trendChart"></canvas>
                </div>
            </div>
        </div>
    </section>
    
    <!-- 时间线区 -->
    <section class="timeline-section">
        <h2 class="section-title">合同到期时间线</h2>
        <div class="timeline" id="timeline">
            {self._build_timeline(stats['expiry_timeline'])}
        </div>
    </section>
    
    <!-- 排行榜 -->
    <section class="rank-section">
        <div class="rank-grid">
            <div class="rank-card">
                <h3>金额TOP10合同</h3>
                <ul class="rank-list">
                    {self._build_rank_list(stats['top_contracts'])}
                </ul>
            </div>
            
            <div class="rank-card">
                <h3>合作伙伴排行</h3>
                <ul class="rank-list">
                    {self._build_partner_list(stats['partner_rank'])}
                </ul>
            </div>
        </div>
    </section>
    
    <!-- 引用区 -->
    <section class="quote-section">
        <p class="quote-text">"数据驱动决策，智能管理合同生命周期"</p>
        <p class="quote-author">— AI-Powered Contract Management</p>
    </section>
    
    <!-- 页脚 -->
    <footer>
        <div class="footer-left">CONTRACT ANALYTICS</div>
        <div class="footer-right">Powered by AI</div>
    </footer>
    
    <script>
        // 图表颜色
        const chartColors = [
            '#C9B8B3', '#A8B4BC', '#B5BFB0', '#B8B3C3', '#C4A99A',
            '#D4CFC6', '#B8B0A4', '#9CA8B0', '#A5B5A0', '#B0A8B8'
        ];
        
        // 合同类型分布
        new Chart(document.getElementById('typeChart'), {{
            type: 'doughnut',
            data: {{
                labels: Object.keys({type_distribution}),
                datasets: [{{
                    data: Object.values({type_distribution}),
                    backgroundColor: chartColors,
                    borderWidth: 0
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{
                    legend: {{
                        position: 'right',
                        labels: {{ 
                            color: '#4A4744', 
                            font: {{ family: 'Source Han Sans SC', size: 11 }},
                            padding: 15
                        }}
                    }}
                }}
            }}
        }});
        
        // 状态分布
        new Chart(document.getElementById('statusChart'), {{
            type: 'pie',
            data: {{
                labels: Object.keys({status_distribution}),
                datasets: [{{
                    data: Object.values({status_distribution}),
                    backgroundColor: ['#B5BFB0', '#C9B8B3', '#C4A99A', '#D4CFC6'],
                    borderWidth: 0
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{
                    legend: {{
                        position: 'right',
                        labels: {{ 
                            color: '#4A4744',
                            font: {{ family: 'Source Han Sans SC' }}
                        }}
                    }}
                }}
            }}
        }});
        
        // 金额分布
        new Chart(document.getElementById('amountChart'), {{
            type: 'bar',
            data: {{
                labels: Object.keys({amount_distribution}),
                datasets: [{{
                    label: '合同数量',
                    data: Object.values({amount_distribution}),
                    backgroundColor: '#C9B8B3',
                    borderRadius: 4
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{
                    legend: {{ display: false }}
                }},
                scales: {{
                    y: {{
                        beginAtZero: true,
                        ticks: {{ color: '#7A7672', font: {{ family: 'Source Han Sans SC' }} }},
                        grid: {{ color: 'rgba(212, 207, 198, 0.5)' }}
                    }},
                    x: {{
                        ticks: {{ color: '#7A7672', font: {{ family: 'Source Han Sans SC' }} }},
                        grid: {{ display: false }}
                    }}
                }}
            }}
        }});
        
        // 月度趋势
        new Chart(document.getElementById('trendChart'), {{
            type: 'line',
            data: {{
                labels: Object.keys({monthly_trend}),
                datasets: [{{
                    label: '签约数量',
                    data: Object.values({monthly_trend}),
                    borderColor: '#A8B4BC',
                    backgroundColor: 'rgba(168, 180, 188, 0.2)',
                    fill: true,
                    tension: 0.4,
                    pointBackgroundColor: '#A8B4BC',
                    pointRadius: 4
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{
                    legend: {{ display: false }}
                }},
                scales: {{
                    y: {{
                        beginAtZero: true,
                        ticks: {{ color: '#7A7672', font: {{ family: 'Source Han Sans SC' }} }},
                        grid: {{ color: 'rgba(212, 207, 198, 0.5)' }}
                    }},
                    x: {{
                        ticks: {{ color: '#7A7672', font: {{ family: 'Source Han Sans SC' }} }},
                        grid: {{ display: false }}
                    }}
                }}
            }}
        }});
    </script>
</body>
</html>"""
        
        return html
    
    def _calculate_stats(self, contracts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """计算统计数据"""
        stats = {
            "total_contracts": len(contracts),
            "total_amount": "¥0",
            "expiring_count": 0,
            "avg_confidence": "0%",
            "type_distribution": {},
            "status_distribution": {},
            "amount_distribution": {},
            "monthly_trend": {},
            "expiry_timeline": [],
            "top_contracts": [],
            "partner_rank": [],
        }
        
        if not contracts:
            return stats
        
        # 总金额
        total = 0
        for c in contracts:
            amount = c.get("total_amount")
            if amount:
                try:
                    total += float(str(amount).replace(",", ""))
                except (ValueError, TypeError):
                    pass
        stats["total_amount"] = f"¥{total/10000:,.1f}万" if total >= 10000 else f"¥{total:,.0f}"
        
        # 即将到期数量
        today = datetime.now().date()
        for c in contracts:
            end_date = c.get("end_date")
            if end_date:
                try:
                    end = datetime.strptime(end_date, "%Y-%m-%d").date()
                    diff = (end - today).days
                    if 0 <= diff <= 30:
                        stats["expiring_count"] += 1
                except ValueError:
                    pass
        
        # 平均置信度
        confidences = [c.get("confidence_score", 0) for c in contracts if c.get("confidence_score")]
        if confidences:
            avg = sum(confidences) / len(confidences)
            stats["avg_confidence"] = f"{avg*100:.0f}%"
        
        # 类型分布
        types = [c.get("contract_type") or "未分类" for c in contracts]
        stats["type_distribution"] = dict(Counter(types))
        
        # 状态分布
        statuses = []
        for c in contracts:
            end_date = c.get("end_date")
            if not end_date:
                statuses.append("未知")
                continue
            try:
                end = datetime.strptime(end_date, "%Y-%m-%d").date()
                diff = (end - today).days
                if diff < 0:
                    statuses.append("已到期")
                elif diff <= 30:
                    statuses.append("即将到期")
                else:
                    statuses.append("有效")
            except ValueError:
                statuses.append("未知")
        stats["status_distribution"] = dict(Counter(statuses))
        
        # 金额分布
        amount_ranges = {"<10万": 0, "10-50万": 0, "50-100万": 0, "100-500万": 0, ">500万": 0}
        for c in contracts:
            amount = c.get("total_amount")
            if not amount:
                continue
            try:
                value = float(str(amount).replace(",", ""))
                if value < 100000:
                    amount_ranges["<10万"] += 1
                elif value < 500000:
                    amount_ranges["10-50万"] += 1
                elif value < 1000000:
                    amount_ranges["50-100万"] += 1
                elif value < 5000000:
                    amount_ranges["100-500万"] += 1
                else:
                    amount_ranges[">500万"] += 1
            except (ValueError, TypeError):
                pass
        stats["amount_distribution"] = amount_ranges
        
        # 月度趋势
        monthly = {}
        for c in contracts:
            sign_date = c.get("sign_date")
            if sign_date:
                try:
                    month = sign_date[:7]
                    monthly[month] = monthly.get(month, 0) + 1
                except:
                    pass
        stats["monthly_trend"] = dict(sorted(monthly.items())[-12:])
        
        # 到期时间线
        timeline = []
        for c in contracts:
            end_date = c.get("end_date")
            if end_date:
                try:
                    end = datetime.strptime(end_date, "%Y-%m-%d").date()
                    diff = (end - today).days
                    timeline.append({
                        "name": c.get("contract_name") or c.get("file_name"),
                        "date": end_date,
                        "amount": c.get("total_amount"),
                        "days": diff,
                    })
                except ValueError:
                    pass
        stats["expiry_timeline"] = sorted(timeline, key=lambda x: x["date"])[:20]
        
        # 金额TOP10
        sorted_contracts = sorted(
            [c for c in contracts if c.get("total_amount")],
            key=lambda x: float(str(x.get("total_amount", "0")).replace(",", "")),
            reverse=True
        )[:10]
        stats["top_contracts"] = [
            {
                "name": c.get("contract_name") or c.get("file_name"),
                "party": c.get("party_b", ""),
                "amount": c.get("total_amount"),
            }
            for c in sorted_contracts
        ]
        
        # 合作伙伴排行
        partners = Counter()
        for c in contracts:
            party = c.get("party_b")
            if party:
                partners[party] += 1
        stats["partner_rank"] = [
            {"name": name, "count": count}
            for name, count in partners.most_common(10)
        ]
        
        return stats
    
    def _build_timeline(self, timeline: List[Dict[str, Any]]) -> str:
        """构建时间线HTML"""
        if not timeline:
            return '<p style="color: var(--morandi-text-light);">暂无到期合同数据</p>'
        
        items = []
        for item in timeline:
            days = item.get("days", 0)
            if days < 0:
                status = "expired"
            elif days <= 30:
                status = "expiring"
            else:
                status = "valid"
            
            amount_str = ""
            if item.get("amount"):
                try:
                    val = float(str(item["amount"]).replace(",", ""))
                    amount_str = f"¥{val:,.0f}"
                except:
                    amount_str = str(item["amount"])
            
            items.append(f"""
                <div class="timeline-item {status}">
                    <div class="timeline-date">{item.get('date', '-')}</div>
                    <div class="timeline-name">{item.get('name', '-')[:20]}...</div>
                    <div class="timeline-amount">{amount_str}</div>
                </div>
            """)
        
        return "\n".join(items)
    
    def _build_rank_list(self, contracts: List[Dict[str, Any]]) -> str:
        """构建排行榜HTML"""
        if not contracts:
            return '<li style="color: var(--morandi-text-light);">暂无数据</li>'
        
        items = []
        for i, c in enumerate(contracts):
            rank_class = f"rank-{i+1}" if i < 3 else "rank-other"
            
            amount_str = "¥0"
            if c.get("amount"):
                try:
                    val = float(str(c["amount"]).replace(",", ""))
                    if val >= 10000:
                        amount_str = f"¥{val/10000:,.1f}万"
                    else:
                        amount_str = f"¥{val:,.0f}"
                except:
                    amount_str = str(c["amount"])
            
            items.append(f"""
                <li>
                    <span class="rank-num {rank_class}">{i + 1}</span>
                    <div class="rank-info">
                        <div class="rank-name">{c.get('name', '-')[:20]}</div>
                        <div class="rank-party">{c.get('party', '-')[:15]}</div>
                    </div>
                    <span class="rank-value">{amount_str}</span>
                </li>
            """)
        
        return "\n".join(items)
    
    def _build_partner_list(self, partners: List[Dict[str, Any]]) -> str:
        """构建合作伙伴列表HTML"""
        if not partners:
            return '<li style="color: var(--morandi-text-light);">暂无数据</li>'
        
        items = []
        for i, p in enumerate(partners):
            rank_class = f"rank-{i+1}" if i < 3 else "rank-other"
            
            items.append(f"""
                <li>
                    <span class="rank-num {rank_class}">{i + 1}</span>
                    <div class="rank-info">
                        <div class="rank-name">{p.get('name', '-')}</div>
                    </div>
                    <span class="rank-value">{p.get('count', 0)} 份</span>
                </li>
            """)
        
        return "\n".join(items)
