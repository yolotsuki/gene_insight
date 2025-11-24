"""报告生成服务"""
from typing import Dict, Optional
import logging
from .llm_service import LLMService
from .biopython_service import BiopythonService

logger = logging.getLogger(__name__)


class ReportGenerator:
    """报告生成器类"""
    
    def __init__(self):
        """初始化报告生成器"""
        self.llm_service = LLMService()
    
    def generate_report(self, sequence_info: Dict, blast_result: Optional[Dict], 
                       domain_result: Optional[Dict] = None,
                       pathway_result: Optional[Dict] = None) -> Dict:
        """
        生成综合分析报告
        
        Args:
            sequence_info: 序列信息字典
            blast_result: BLAST比对结果字典
            domain_result: 功能域识别结果字典
            
        Returns:
            包含完整报告的字典
        """
        try:
            # 构建LLM Prompt
            prompt = self._build_prompt(sequence_info, blast_result, domain_result, pathway_result)
            
            # 调用LLM生成报告
            logger.info("开始生成LLM报告...")
            logger.info(f"当前使用的LLM提供商: {self.llm_service.provider}")
            llm_report = self.llm_service.generate_text(prompt)
            
            is_ai_generated = False
            if not llm_report:
                logger.warning("LLM生成报告失败，使用基础报告（fallback）")
                
                # 添加错误提示到报告中
                error_note = "\n\n**⚠️ 注意**：由于LLM API调用失败，当前显示的是基础模板报告，不是AI生成的内容。"
                error_note += f"\n- 使用的LLM提供商: {self.llm_service.provider.upper()}"
                
                # 根据提供商给出具体提示
                if self.llm_service.provider == "deepseek":
                    error_note += "\n- 可能原因："
                    error_note += "\n  • DeepSeek账户余额不足（需要充值）"
                    error_note += "\n  • API密钥错误"
                    error_note += "\n  • 网络连接问题"
                    error_note += "\n- 解决方案：访问 https://platform.deepseek.com/ 检查账户余额并充值"
                else:
                    error_note += "\n- 可能原因：API密钥错误、账户余额不足、网络问题等"
                
                error_note += "\n- 请查看后端日志了解详细错误信息\n"
                
                base_report = self._generate_fallback_report(sequence_info, blast_result, domain_result)
                llm_report = base_report + error_note
                logger.warning("注意：当前显示的是基础模板报告，不是AI生成的内容")
            else:
                is_ai_generated = True
                logger.info(f"LLM成功生成报告，报告长度: {len(llm_report)} 字符")
            
            # 构建完整结果
            result = {
                "sequence_info": sequence_info,
                "blast_result": blast_result,
                "domain_result": domain_result,
                "pathway_result": pathway_result,
                "llm_report": llm_report,
                "summary": self._extract_summary(sequence_info, blast_result, domain_result, pathway_result),
                "is_ai_generated": is_ai_generated,
                "llm_provider": self.llm_service.provider
            }
            
            return result
            
        except Exception as e:
            logger.error(f"生成报告失败: {str(e)}", exc_info=True)
            # 返回基础报告
            return {
                "sequence_info": sequence_info,
                "blast_result": blast_result,
                "llm_report": self._generate_fallback_report(sequence_info, blast_result),
                "summary": self._extract_summary(sequence_info, blast_result),
                "is_ai_generated": False,
                "llm_provider": getattr(self.llm_service, 'provider', 'unknown'),
                "error": str(e)
            }
    
    def _build_prompt(self, sequence_info: Dict, blast_result: Optional[Dict], 
                     domain_result: Optional[Dict] = None,
                     pathway_result: Optional[Dict] = None) -> str:
        """
        构建LLM Prompt
        
        Args:
            sequence_info: 序列信息
            blast_result: BLAST结果
            domain_result: 功能域识别结果
            
        Returns:
            格式化的Prompt字符串
        """
        prompt = """你是一位资深的生物信息学专家。请基于以下序列信息和BLAST比对结果，生成一份专业的基因功能解读报告。

"""
        
        # 添加详细的序列信息
        prompt += "## 序列信息\n"
        seq_type_map = {
            "protein": "蛋白质",
            "dna": "DNA",
            "rna": "RNA"
        }
        seq_type = seq_type_map.get(sequence_info.get("type", "protein"), "未知")
        length = sequence_info.get("length", 0)
        seq_id = sequence_info.get("id", "未知")
        sequence = sequence_info.get("sequence", "")
        
        prompt += f"- 序列ID: {seq_id}\n"
        prompt += f"- 序列类型: {seq_type}\n"
        prompt += f"- 序列长度: {length} 个{'氨基酸' if seq_type == '蛋白质' else '碱基'}\n"
        
        # 添加序列前100个字符（帮助LLM识别不同的序列）
        if sequence:
            seq_preview = sequence[:100] + "..." if len(sequence) > 100 else sequence
            prompt += f"- 序列开头: {seq_preview}\n"
        
        # 添加序列统计信息
        stats = sequence_info.get("statistics", {})
        if stats:
            if "amino_acid_composition" in stats and stats["amino_acid_composition"]:
                # 蛋白质序列：显示主要氨基酸组成
                most_common = stats.get("most_common", [])[:5]
                if most_common:
                    aa_list = [f"{aa}({count})" for aa, count in most_common]
                    prompt += f"- 主要氨基酸组成: {', '.join(aa_list)}\n"
            elif "gc_content" in stats:
                # 核酸序列：显示GC含量
                prompt += f"- GC含量: {stats['gc_content']}%\n"
                base_comp = stats.get("base_composition", {})
                if base_comp:
                    comp_str = ", ".join([f"{base}: {count}" for base, count in sorted(base_comp.items())])
                    prompt += f"- 碱基组成: {comp_str}\n"
        
        # 添加BLAST结果
        if blast_result and blast_result.get("best_hit"):
            prompt += "\n## BLAST比对结果\n"
            best_hit = blast_result["best_hit"]
            
            # 获取完整的匹配序列标题
            title = best_hit.get('title', '未知')
            # 提取更易读的序列名称（去除accession number等）
            if '|' in title:
                title_parts = title.split('|')
                if len(title_parts) > 1:
                    # 通常格式是: accession|name|description
                    readable_title = title_parts[-1].strip() if len(title_parts) > 2 else title
                else:
                    readable_title = title
            else:
                readable_title = title
            
            prompt += f"- 最佳匹配序列: {readable_title}\n"
            
            if best_hit.get('e_value'):
                e_value = best_hit['e_value']
                prompt += f"- E-value: {e_value:.2e}（数值越小，匹配越可靠）\n"
            
            if best_hit.get('identity'):
                prompt += f"- 相似度: {best_hit['identity']}%\n"
            
            if best_hit.get('bit_score'):
                prompt += f"- Bit Score: {best_hit['bit_score']:.2f}\n"
            
            # 添加其他匹配信息
            if blast_result.get("alignments") and len(blast_result["alignments"]) > 1:
                prompt += f"- 共找到 {len(blast_result['alignments'])} 个显著匹配\n"
                # 添加前3个匹配的标题
                prompt += "\n其他显著匹配:\n"
                for idx, alignment in enumerate(blast_result["alignments"][1:4], 2):
                    title = alignment.get("title", "未知")
                    if '|' in title:
                        title_parts = title.split('|')
                        readable_title = title_parts[-1].strip() if len(title_parts) > 2 else title
                    else:
                        readable_title = title
                    prompt += f"  {idx}. {readable_title[:100]}\n"
        
        else:
            prompt += "\n## BLAST比对结果\n"
            prompt += "- 未找到显著匹配\n"
            prompt += "注意：虽然BLAST未找到匹配，但请基于序列本身的特征（长度、组成、序列开头等）进行分析。\n"
        
        # 添加功能域识别结果
        if domain_result and domain_result.get("domains"):
            prompt += "\n## 功能域识别结果\n"
            domains = domain_result.get("domains", [])
            prompt += f"- 识别到 {len(domains)} 个功能域/结构域\n"
            prompt += f"- 数据来源: {domain_result.get('source', '未知')}\n"
            prompt += "\n功能域详情:\n"
            for idx, domain in enumerate(domains[:5], 1):  # 只显示前5个
                prompt += f"  {idx}. {domain.get('name', '未知')} (位置: {domain.get('start', 0)}-{domain.get('end', 0)})\n"
                if domain.get('description'):
                    prompt += f"     描述: {domain.get('description')[:100]}\n"
                if domain.get('database'):
                    prompt += f"     数据库: {domain.get('database')}\n"
        elif sequence_info.get("type") == "protein":
            prompt += "\n## 功能域识别结果\n"
            prompt += "- 未识别到功能域或功能域识别未执行\n"
        
        # 添加通路富集分析结果
        if pathway_result:
            prompt += "\n## 通路富集分析结果\n"
            
            if pathway_result.get("kegg_pathways"):
                pathways = pathway_result.get("kegg_pathways", [])
                prompt += f"- 识别到 {len(pathways)} 个KEGG通路\n"
                prompt += "\nKEGG通路详情:\n"
                for idx, pathway in enumerate(pathways[:5], 1):  # 只显示前5个
                    prompt += f"  {idx}. {pathway.get('name', '未知通路')} (ID: {pathway.get('id', '未知')})\n"
                    if pathway.get('database'):
                        prompt += f"     数据库: {pathway.get('database')}\n"
            
            if pathway_result.get("go_terms"):
                go_terms = pathway_result.get("go_terms", [])
                prompt += f"\n- 识别到 {len(go_terms)} 个GO注释\n"
                prompt += "\nGO注释详情:\n"
                for idx, term in enumerate(go_terms[:5], 1):  # 只显示前5个
                    aspect_map = {"P": "生物学过程", "F": "分子功能", "C": "细胞组分"}
                    aspect = aspect_map.get(term.get('aspect', ''), term.get('aspect', '未知'))
                    prompt += f"  {idx}. {term.get('name', '未知')} (ID: {term.get('id', '未知')}, 类型: {aspect})\n"
            
            if pathway_result.get("source"):
                prompt += f"\n- 数据来源: {pathway_result.get('source')}\n"
            
            if pathway_result.get("note"):
                prompt += f"\n注意: {pathway_result.get('note')}\n"
        else:
            prompt += "\n## 通路富集分析结果\n"
            prompt += "- 未进行通路分析或未找到通路信息\n"
        
        # 添加任务要求
        prompt += """
## 任务要求

请用科学、准确但易懂的中文，综合以上信息，生成一份连贯的分析报告。报告应包括以下内容：

1. **序列特征分析**：分析该序列的基本特征（长度、组成、可能的结构域等）
2. **功能域分析**：
   - 如果提供了功能域识别结果，详细分析每个功能域的功能和意义
   - 解释这些功能域如何影响蛋白质的整体功能
   - 如果没有功能域信息，基于序列特征推测可能存在的结构域
3. **基因功能推测**：
   - 如果有BLAST比对结果，基于匹配序列推测该基因可能的功能
   - 结合功能域信息，更准确地推测基因功能
   - 如果没有BLAST结果，基于序列本身的特征（氨基酸/碱基组成、序列模式等）进行推测
4. **生物学通路分析**：
   - 如果提供了通路富集分析结果，详细分析该基因参与的具体通路
   - 解释这些通路在生物学中的意义和作用
   - 分析通路之间的关联性
   - 如果没有通路信息，基于BLAST结果和功能域信息推测可能参与的通路
5. **疾病相关性**：如果有相关信息，说明该基因家族与哪些疾病有关联
6. **进一步研究建议**：提出后续研究的方向或建议

**重要提示**：
- 如果提供了功能域识别结果，务必在报告中详细分析这些功能域的功能和生物学意义
- 如果提供了BLAST比对结果，优先基于匹配的已知基因进行分析
- 如果没有BLAST结果，请基于序列的组成特征和生物学知识进行分析，不同序列应该有不同的分析结果
- 报告内容要针对**这个具体序列**（注意序列ID和序列开头）进行分析，避免泛泛而谈
- 确保报告内容科学严谨，基于提供的序列信息进行合理推测，避免过度解读。如果信息不足，请明确说明。

## 报告格式

请直接输出分析报告内容，不需要额外的格式标记。
"""
        
        return prompt
    
    def _generate_fallback_report(self, sequence_info: Dict, 
                                  blast_result: Optional[Dict],
                                  domain_result: Optional[Dict] = None) -> str:
        """
        生成备用报告（当LLM调用失败时使用）
        
        Args:
            sequence_info: 序列信息
            blast_result: BLAST结果
            
        Returns:
            基础报告文本
        """
        report = "## 基因序列分析报告\n\n"
        
        # 序列基本信息
        seq_type_map = {
            "protein": "蛋白质",
            "dna": "DNA",
            "rna": "RNA"
        }
        seq_type = seq_type_map.get(sequence_info.get("type", "protein"), "未知")
        length = sequence_info.get("length", 0)
        
        report += f"### 序列基本信息\n"
        report += f"- 序列类型: {seq_type}\n"
        report += f"- 序列长度: {length} 个{'氨基酸' if seq_type == '蛋白质' else '碱基'}\n"
        report += f"- 序列ID: {sequence_info.get('id', '未知')}\n\n"
        
        # BLAST结果
        if blast_result and blast_result.get("best_hit"):
            best_hit = blast_result["best_hit"]
            report += f"### BLAST比对结果\n"
            report += f"- 最佳匹配: {best_hit.get('title', '未知')}\n"
            
            if best_hit.get('e_value'):
                report += f"- E-value: {best_hit['e_value']:.2e}\n"
            
            if best_hit.get('identity'):
                report += f"- 相似度: {best_hit['identity']}%\n"
            
            report += "\n### 功能推测\n"
            report += "基于BLAST比对结果，该序列与已知基因序列存在相似性。"
            report += "建议进一步查阅相关文献和数据库（如UniProt、KEGG）以获取更详细的功能信息。\n"
        else:
            report += "### BLAST比对结果\n"
            report += "未找到显著匹配。可能的原因包括：\n"
            report += "1. 序列较短或质量较低\n"
            report += "2. 这是一个全新的或高度变异的序列\n"
            report += "3. 需要调整BLAST参数\n\n"
            report += "建议：尝试使用不同的BLAST程序或参数，或进行更详细的序列分析。\n"
        
        # 添加功能域信息
        if domain_result and domain_result.get("domains"):
            report += "\n### 功能域识别结果\n"
            domains = domain_result.get("domains", [])
            report += f"- 识别到 {len(domains)} 个功能域/结构域\n"
            report += f"- 数据来源: {domain_result.get('source', '未知')}\n\n"
            report += "功能域详情:\n"
            for idx, domain in enumerate(domains[:5], 1):
                report += f"{idx}. {domain.get('name', '未知')} (位置: {domain.get('start', 0)}-{domain.get('end', 0)})\n"
                if domain.get('description'):
                    report += f"   描述: {domain.get('description')[:100]}\n"
        
        return report
    
    def _extract_summary(self, sequence_info: Dict, 
                        blast_result: Optional[Dict],
                        domain_result: Optional[Dict] = None,
                        pathway_result: Optional[Dict] = None) -> Dict:
        """
        提取关键信息摘要
        
        Args:
            sequence_info: 序列信息
            blast_result: BLAST结果
            
        Returns:
            摘要字典
        """
        summary = {
            "sequence_id": sequence_info.get("id", "未知"),
            "sequence_type": sequence_info.get("type", "未知"),
            "sequence_length": sequence_info.get("length", 0),
            "has_blast_match": False,
            "has_domains": False
        }
        
        if blast_result and blast_result.get("best_hit"):
            summary["has_blast_match"] = True
            summary["best_hit_title"] = blast_result["best_hit"].get("title", "未知")
            summary["e_value"] = blast_result["best_hit"].get("e_value")
            summary["identity"] = blast_result["best_hit"].get("identity")
        
        if domain_result and domain_result.get("domains"):
            summary["has_domains"] = True
            summary["domain_count"] = domain_result.get("domain_count", 0)
        
        if pathway_result:
            summary["has_pathways"] = True
            summary["pathway_count"] = pathway_result.get("pathway_count", 0)
            summary["go_term_count"] = pathway_result.get("go_term_count", 0)
        
        return summary

