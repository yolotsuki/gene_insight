"""报告导出服务 - 支持多种格式导出"""
import logging
from typing import Dict, Optional
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class ExportService:
    """报告导出服务类"""
    
    @classmethod
    def export_html(cls, analysis_result: Dict, sequence_info: Dict) -> str:
        """
        导出为HTML格式
        
        Args:
            analysis_result: 分析结果字典
            sequence_info: 序列信息
            
        Returns:
            HTML字符串
        """
        try:
            html = cls._generate_html_report(analysis_result, sequence_info)
            return html
        except Exception as e:
            logger.error(f"HTML导出失败: {str(e)}", exc_info=True)
            raise
    
    @classmethod
    def export_text(cls, analysis_result: Dict, sequence_info: Dict) -> str:
        """
        导出为纯文本格式
        
        Args:
            analysis_result: 分析结果字典
            sequence_info: 序列信息
            
        Returns:
            文本字符串
        """
        try:
            text = cls._generate_text_report(analysis_result, sequence_info)
            return text
        except Exception as e:
            logger.error(f"文本导出失败: {str(e)}", exc_info=True)
            raise
    
    @classmethod
    def _generate_html_report(cls, analysis_result: Dict, sequence_info: Dict) -> str:
        """生成HTML格式报告"""
        
        seq_type_map = {
            "protein": "蛋白质",
            "dna": "DNA",
            "rna": "RNA"
        }
        seq_type = seq_type_map.get(sequence_info.get("type", "protein"), "未知")
        
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>基因序列分析报告 - {sequence_info.get('id', '未知')}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
            max-width: 900px;
            margin: 0 auto;
            padding: 40px 20px;
            line-height: 1.6;
            color: #333;
        }}
        .header {{
            text-align: center;
            border-bottom: 3px solid #667eea;
            padding-bottom: 20px;
            margin-bottom: 30px;
        }}
        .header h1 {{
            color: #667eea;
            margin: 0;
            font-size: 2em;
        }}
        .header .meta {{
            color: #666;
            margin-top: 10px;
            font-size: 0.9em;
        }}
        .section {{
            margin-bottom: 30px;
            page-break-inside: avoid;
        }}
        .section h2 {{
            color: #667eea;
            border-left: 4px solid #667eea;
            padding-left: 15px;
            margin-bottom: 15px;
        }}
        .info-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }}
        .info-item {{
            background: #f8f9ff;
            padding: 15px;
            border-radius: 8px;
            border-left: 4px solid #667eea;
        }}
        .info-item strong {{
            display: block;
            color: #667eea;
            margin-bottom: 5px;
            font-size: 0.9em;
        }}
        .info-item span {{
            color: #333;
            font-size: 1.1em;
        }}
        .report-content {{
            background: #f8f9ff;
            padding: 20px;
            border-radius: 8px;
            white-space: pre-wrap;
            line-height: 1.8;
        }}
        .blast-item, .domain-item, .pathway-item {{
            background: white;
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 10px;
            border-left: 4px solid #4caf50;
        }}
        .footer {{
            text-align: center;
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
            color: #666;
            font-size: 0.9em;
        }}
        @media print {{
            body {{
                padding: 20px;
            }}
            .section {{
                page-break-inside: avoid;
            }}
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🧬 基因序列分析报告</h1>
        <div class="meta">
            生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        </div>
    </div>
"""
        
        # 序列基本信息
        html += """
    <div class="section">
        <h2>📋 序列基本信息</h2>
        <div class="info-grid">
"""
        html += f"""
            <div class="info-item">
                <strong>序列ID</strong>
                <span>{sequence_info.get('id', '未知')}</span>
            </div>
            <div class="info-item">
                <strong>序列类型</strong>
                <span>{seq_type}</span>
            </div>
            <div class="info-item">
                <strong>序列长度</strong>
                <span>{sequence_info.get('length', 0)} {'氨基酸' if seq_type == '蛋白质' else '碱基'}</span>
            </div>
"""
        stats = sequence_info.get('statistics', {})
        if stats.get('gc_content'):
            html += f"""
            <div class="info-item">
                <strong>GC含量</strong>
                <span>{stats['gc_content']}%</span>
            </div>
"""
        html += """
        </div>
    </div>
"""
        
        # BLAST结果
        blast_result = analysis_result.get('blast_result')
        if blast_result and blast_result.get('best_hit'):
            best_hit = blast_result['best_hit']
            html += """
    <div class="section">
        <h2>🔍 BLAST比对结果</h2>
"""
            title = best_hit.get('title', '未知')
            if '|' in title:
                title = title.split('|')[-1] if len(title.split('|')) > 2 else title
            
            html += f"""
        <div class="blast-item">
            <h3>最佳匹配序列</h3>
            <p><strong>标题：</strong>{title}</p>
"""
            if best_hit.get('e_value'):
                html += f"<p><strong>E-value：</strong>{best_hit['e_value']:.2e}</p>"
            if best_hit.get('identity'):
                html += f"<p><strong>相似度：</strong>{best_hit['identity']}%</p>"
            html += """
        </div>
    </div>
"""
        
        # 功能域结果
        domain_result = analysis_result.get('domain_result')
        if domain_result and domain_result.get('domains'):
            domains = domain_result['domains']
            html += f"""
    <div class="section">
        <h2>🧩 功能域识别结果</h2>
        <p><strong>识别到 {len(domains)} 个功能域/结构域</strong></p>
        <p style="color: #666; font-size: 0.9em;">数据来源: {domain_result.get('source', '未知')}</p>
"""
            for idx, domain in enumerate(domains[:10], 1):
                html += f"""
        <div class="domain-item">
            <h4>{idx}. {domain.get('name', '未知功能域')}</h4>
            <p><strong>位置：</strong>{domain.get('start', 0)}-{domain.get('end', 0)}</p>
"""
                if domain.get('description'):
                    html += f"<p>{domain.get('description')}</p>"
                html += "</div>"
            html += "</div>"
        
        # 通路分析结果
        pathway_result = analysis_result.get('pathway_result')
        if pathway_result:
            html += """
    <div class="section">
        <h2>🛤️ 通路富集分析</h2>
"""
            kegg_pathways = pathway_result.get('kegg_pathways', [])
            go_terms = pathway_result.get('go_terms', [])
            
            html += f"""
        <p><strong>KEGG通路：</strong>{len(kegg_pathways)} 个</p>
        <p><strong>GO注释：</strong>{len(go_terms)} 个</p>
        <p style="color: #666; font-size: 0.9em;">数据来源: {pathway_result.get('source', '未知')}</p>
"""
            
            if kegg_pathways:
                html += "<h3>KEGG通路</h3>"
                for pathway in kegg_pathways[:10]:
                    html += f"""
        <div class="pathway-item">
            <h4>{pathway.get('name', '未知通路')}</h4>
            <p>ID: {pathway.get('id', '未知')}</p>
        </div>
"""
            
            if go_terms:
                html += "<h3>GO注释</h3>"
                for term in go_terms[:10]:
                    aspect_map = {"P": "生物学过程", "F": "分子功能", "C": "细胞组分"}
                    aspect = aspect_map.get(term.get('aspect', ''), term.get('aspect', '未知'))
                    html += f"""
        <div class="pathway-item">
            <h4>{term.get('name', '未知')}</h4>
            <p>ID: {term.get('id', '未知')} | 类型: {aspect}</p>
        </div>
"""
            html += "</div>"
        
        # LLM报告
        llm_report = analysis_result.get('llm_report', '')
        if llm_report:
            html += """
    <div class="section">
        <h2>📊 智能分析报告</h2>
        <div class="report-content">
"""
            # 简单格式化报告文本
            formatted_report = llm_report.replace('\n\n', '\n\n')
            html += formatted_report
            html += """
        </div>
    </div>
"""
        
        html += f"""
    <div class="footer">
        <p>智能基因功能解读器 v1.0.0</p>
        <p>基于 FastAPI + BioPython + LLM + KEGG + GO</p>
    </div>
</body>
</html>
"""
        
        return html
    
    @classmethod
    def _generate_text_report(cls, analysis_result: Dict, sequence_info: Dict) -> str:
        """生成纯文本格式报告"""
        
        seq_type_map = {
            "protein": "蛋白质",
            "dna": "DNA",
            "rna": "RNA"
        }
        seq_type = seq_type_map.get(sequence_info.get("type", "protein"), "未知")
        
        text = f"""
{'='*80}
基因序列分析报告
{'='*80}

生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

{'='*80}
1. 序列基本信息
{'='*80}

序列ID: {sequence_info.get('id', '未知')}
序列类型: {seq_type}
序列长度: {sequence_info.get('length', 0)} {'氨基酸' if seq_type == '蛋白质' else '碱基'}
"""
        
        stats = sequence_info.get('statistics', {})
        if stats.get('gc_content'):
            text += f"GC含量: {stats['gc_content']}%\n"
        
        # BLAST结果
        blast_result = analysis_result.get('blast_result')
        if blast_result and blast_result.get('best_hit'):
            best_hit = blast_result['best_hit']
            text += f"""
{'='*80}
2. BLAST比对结果
{'='*80}

最佳匹配序列: {best_hit.get('title', '未知')}
"""
            if best_hit.get('e_value'):
                text += f"E-value: {best_hit['e_value']:.2e}\n"
            if best_hit.get('identity'):
                text += f"相似度: {best_hit['identity']}%\n"
        
        # 功能域结果
        domain_result = analysis_result.get('domain_result')
        if domain_result and domain_result.get('domains'):
            domains = domain_result['domains']
            text += f"""
{'='*80}
3. 功能域识别结果
{'='*80}

识别到 {len(domains)} 个功能域/结构域
数据来源: {domain_result.get('source', '未知')}

"""
            for idx, domain in enumerate(domains[:10], 1):
                text += f"{idx}. {domain.get('name', '未知功能域')} (位置: {domain.get('start', 0)}-{domain.get('end', 0)})\n"
                if domain.get('description'):
                    text += f"   描述: {domain.get('description')}\n"
        
        # 通路分析结果
        pathway_result = analysis_result.get('pathway_result')
        if pathway_result:
            text += f"""
{'='*80}
4. 通路富集分析
{'='*80}

KEGG通路: {len(pathway_result.get('kegg_pathways', []))} 个
GO注释: {len(pathway_result.get('go_terms', []))} 个
数据来源: {pathway_result.get('source', '未知')}

"""
            kegg_pathways = pathway_result.get('kegg_pathways', [])
            if kegg_pathways:
                text += "KEGG通路:\n"
                for pathway in kegg_pathways[:10]:
                    text += f"  - {pathway.get('name', '未知通路')} (ID: {pathway.get('id', '未知')})\n"
            
            go_terms = pathway_result.get('go_terms', [])
            if go_terms:
                text += "\nGO注释:\n"
                for term in go_terms[:10]:
                    aspect_map = {"P": "生物学过程", "F": "分子功能", "C": "细胞组分"}
                    aspect = aspect_map.get(term.get('aspect', ''), term.get('aspect', '未知'))
                    text += f"  - {term.get('name', '未知')} (ID: {term.get('id', '未知')}, 类型: {aspect})\n"
        
        # LLM报告
        llm_report = analysis_result.get('llm_report', '')
        if llm_report:
            text += f"""
{'='*80}
5. 智能分析报告
{'='*80}

{llm_report}

"""
        
        text += f"""
{'='*80}
报告结束
{'='*80}

智能基因功能解读器 v1.0.0
基于 FastAPI + BioPython + LLM + KEGG + GO
"""
        
        return text

