"""通路富集分析服务 - 使用KEGG和GO数据库"""
import requests
import logging
import re
from typing import Dict, Optional, List
import time

logger = logging.getLogger(__name__)


class PathwayService:
    """通路富集分析服务类"""
    
    # KEGG API端点
    KEGG_API_BASE = "https://rest.kegg.jp"
    
    # GO数据库API（使用QuickGO）
    GO_API_BASE = "https://www.ebi.ac.uk/QuickGO/services"
    
    @classmethod
    def analyze_pathways(cls, blast_result: Optional[Dict], 
                        sequence_info: Dict) -> Optional[Dict]:
        """
        基于BLAST结果进行通路富集分析
        
        Args:
            blast_result: BLAST比对结果
            sequence_info: 序列信息
            
        Returns:
            通路分析结果字典（总是返回，即使没有找到通路信息）
        """
        try:
            logger.info("开始通路富集分析...")
            
            reason = None
            gene_ids = []
            
            # 检查BLAST结果
            if not blast_result or not blast_result.get("best_hit"):
                if not blast_result:
                    reason = "BLAST比对结果为空，无法提取基因ID"
                else:
                    reason = "BLAST比对未找到匹配序列，无法提取基因ID"
                logger.info(f"{reason}，使用基于序列特征的推测")
                result = cls._generate_fallback_pathway_analysis(sequence_info)
                result["is_predicted"] = True
                result["reason"] = reason
                return result
            
            # 从BLAST结果中提取基因/蛋白质ID
            gene_ids = cls._extract_gene_ids(blast_result)
            
            if not gene_ids:
                reason = "无法从BLAST结果中提取基因ID（UniProt/RefSeq/GenBank ID），无法查询KEGG和GO数据库"
                logger.warning(f"{reason}，使用基于序列特征的推测")
                result = cls._generate_fallback_pathway_analysis(sequence_info)
                result["is_predicted"] = True
                result["reason"] = reason
                return result
            
            logger.info(f"提取到 {len(gene_ids)} 个基因ID: {gene_ids[:3]}...")
            
            # 查询KEGG通路
            kegg_pathways = cls._query_kegg_pathways(gene_ids)
            
            # 查询GO注释
            go_terms = cls._query_go_terms(gene_ids)
            
            # 如果查询结果为空，使用fallback
            if not kegg_pathways and not go_terms:
                reason = f"已提取到基因ID ({', '.join(gene_ids[:3])})，但KEGG和GO数据库中未找到相关通路信息"
                logger.info(f"{reason}，使用基于序列特征的推测")
                result = cls._generate_fallback_pathway_analysis(sequence_info)
                result["is_predicted"] = True
                result["reason"] = reason
                return result
            
            # 生成通路富集分析结果
            result = {
                "gene_ids": gene_ids[:5],  # 只返回前5个
                "kegg_pathways": kegg_pathways,
                "go_terms": go_terms,
                "pathway_count": len(kegg_pathways),
                "go_term_count": len(go_terms),
                "source": "KEGG + GO",
                "is_predicted": False,
                "reason": f"通过基因ID ({', '.join(gene_ids[:3])}) 从KEGG和GO数据库查询获得"
            }
            
            logger.info(f"通路分析完成: 找到 {len(kegg_pathways)} 个KEGG通路, {len(go_terms)} 个GO术语")
            
            return result
            
        except Exception as e:
            logger.error(f"通路分析失败: {str(e)}", exc_info=True)
            # 即使出错也返回fallback结果，而不是None
            result = cls._generate_fallback_pathway_analysis(sequence_info)
            result["is_predicted"] = True
            result["reason"] = f"通路分析过程中出现错误: {str(e)}，使用基于序列特征的推测"
            return result
    
    @classmethod
    def _extract_gene_ids(cls, blast_result: Dict) -> List[str]:
        """
        从BLAST结果中提取基因/蛋白质ID
        
        Args:
            blast_result: BLAST比对结果
            
        Returns:
            基因ID列表
        """
        gene_ids = []
        
        # 从最佳匹配中提取
        if blast_result.get("best_hit"):
            title = blast_result["best_hit"].get("title", "")
            ids = cls._parse_ids_from_title(title)
            gene_ids.extend(ids)
        
        # 从所有匹配中提取（最多前3个）
        alignments = blast_result.get("alignments", [])[:3]
        for alignment in alignments:
            title = alignment.get("title", "")
            ids = cls._parse_ids_from_title(title)
            gene_ids.extend(ids)
        
        # 去重
        return list(set(gene_ids))
    
    @classmethod
    def _parse_ids_from_title(cls, title: str) -> List[str]:
        """
        从BLAST标题中解析ID
        
        支持的格式：
        - sp|P12345|PROTEIN_NAME (UniProt)
        - ref|NP_123456.1| (RefSeq)
        - gi|123456|ref|NP_123456.1| (GenBank)
        
        Args:
            title: BLAST结果标题
            
        Returns:
            ID列表
        """
        ids = []
        
        if not title:
            return ids
        
        # 提取UniProt ID (sp|P12345|...)
        uniprot_match = re.search(r'sp\|([A-Z0-9]+)\|', title)
        if uniprot_match:
            ids.append(uniprot_match.group(1))
        
        # 提取RefSeq ID (ref|NP_123456.1|)
        refseq_match = re.search(r'ref\|([A-Z_0-9.]+)\|', title)
        if refseq_match:
            ids.append(refseq_match.group(1))
        
        # 提取GenBank GI (gi|123456|)
        gi_match = re.search(r'gi\|(\d+)\|', title)
        if gi_match:
            ids.append(f"GI:{gi_match.group(1)}")
        
        return ids
    
    @classmethod
    def _query_kegg_pathways(cls, gene_ids: List[str]) -> List[Dict]:
        """
        查询KEGG通路信息
        
        Args:
            gene_ids: 基因ID列表
            
        Returns:
            KEGG通路列表
        """
        pathways = []
        
        try:
            # 尝试使用UniProt ID查询KEGG
            # KEGG API: /conv/uniprot/{uniprot_id}
            for gene_id in gene_ids[:3]:  # 只查询前3个
                try:
                    # 将UniProt ID转换为KEGG基因ID
                    conv_url = f"{cls.KEGG_API_BASE}/conv/uniprot/{gene_id}"
                    response = requests.get(conv_url, timeout=10)
                    
                    if response.status_code == 200 and response.text.strip():
                        # 解析KEGG基因ID (格式: up:UniProt_ID\torg:gene_id)
                        lines = response.text.strip().split('\n')
                        kegg_gene_ids = []
                        for line in lines:
                            if '\t' in line:
                                parts = line.split('\t')
                                if len(parts) >= 2:
                                    kegg_id = parts[1].split(':')[-1]
                                    kegg_gene_ids.append(kegg_id)
                        
                        # 查询每个KEGG基因的通路
                        for kegg_id in kegg_gene_ids[:2]:  # 只查询前2个
                            pathway_info = cls._get_kegg_gene_pathways(kegg_id)
                            if pathway_info:
                                pathways.extend(pathway_info)
                            
                            time.sleep(0.5)  # 避免请求过快
                    
                    time.sleep(0.5)
                    
                except Exception as e:
                    logger.debug(f"查询KEGG通路失败 (ID: {gene_id}): {str(e)}")
                    continue
            
            # 去重
            seen = set()
            unique_pathways = []
            for pathway in pathways:
                pathway_id = pathway.get("id")
                if pathway_id and pathway_id not in seen:
                    seen.add(pathway_id)
                    unique_pathways.append(pathway)
            
            return unique_pathways[:10]  # 最多返回10个通路
            
        except Exception as e:
            logger.warning(f"KEGG通路查询异常: {str(e)}")
            return []
    
    @classmethod
    def _get_kegg_gene_pathways(cls, kegg_gene_id: str) -> List[Dict]:
        """
        获取KEGG基因的通路信息
        
        Args:
            kegg_gene_id: KEGG基因ID (格式: org:gene_id, 如 hsa:1234)
            
        Returns:
            通路信息列表
        """
        pathways = []
        
        try:
            # 查询基因信息
            gene_url = f"{cls.KEGG_API_BASE}/get/{kegg_gene_id}"
            response = requests.get(gene_url, timeout=10)
            
            if response.status_code == 200:
                content = response.text
                
                # 提取PATHWAY信息
                pathway_pattern = r'PATHWAY\s+(.+?)(?=\n[A-Z]|\Z)'
                matches = re.findall(pathway_pattern, content, re.DOTALL)
                
                for match in matches:
                    # 解析通路ID和名称 (格式: ko00010  Glycolysis / Gluconeogenesis)
                    lines = match.strip().split('\n')
                    for line in lines:
                        parts = line.strip().split('  ', 1)
                        if len(parts) >= 2:
                            pathway_id = parts[0].strip()
                            pathway_name = parts[1].strip()
                            
                            pathways.append({
                                "id": pathway_id,
                                "name": pathway_name,
                                "database": "KEGG",
                                "gene_id": kegg_gene_id
                            })
            
            return pathways
            
        except Exception as e:
            logger.debug(f"获取KEGG基因通路失败: {str(e)}")
            return []
    
    @classmethod
    def _query_go_terms(cls, gene_ids: List[str]) -> List[Dict]:
        """
        查询GO注释
        
        Args:
            gene_ids: 基因ID列表（UniProt ID）
            
        Returns:
            GO术语列表
        """
        go_terms = []
        
        try:
            # 使用QuickGO API查询GO注释
            # 由于API限制，这里使用简化方法
            # 实际应用中可以使用更完整的GO API
            
            for gene_id in gene_ids[:2]:  # 只查询前2个
                try:
                    # QuickGO API: /annotation/search?geneProductId={uniprot_id}
                    go_url = f"{cls.GO_API_BASE}/annotation/search"
                    params = {
                        "geneProductId": gene_id,
                        "limit": 10
                    }
                    
                    response = requests.get(go_url, params=params, timeout=10)
                    
                    if response.status_code == 200:
                        data = response.json()
                        
                        if "results" in data:
                            for result in data["results"][:5]:  # 只取前5个
                                go_id = result.get("goId", "")
                                go_name = result.get("goName", "")
                                go_aspect = result.get("goAspect", "")
                                
                                if go_id:
                                    go_terms.append({
                                        "id": go_id,
                                        "name": go_name,
                                        "aspect": go_aspect,  # P: biological process, F: molecular function, C: cellular component
                                        "database": "GO",
                                        "gene_id": gene_id
                                    })
                    
                    time.sleep(0.5)
                    
                except Exception as e:
                    logger.debug(f"查询GO注释失败 (ID: {gene_id}): {str(e)}")
                    continue
            
            # 去重
            seen = set()
            unique_terms = []
            for term in go_terms:
                term_id = term.get("id")
                if term_id and term_id not in seen:
                    seen.add(term_id)
                    unique_terms.append(term)
            
            return unique_terms[:10]  # 最多返回10个GO术语
            
        except Exception as e:
            logger.warning(f"GO注释查询异常: {str(e)}")
            return []
    
    @classmethod
    def _generate_fallback_pathway_analysis(cls, sequence_info: Dict) -> Dict:
        """
        生成基于序列特征的简单通路分析（fallback方法）
        
        Args:
            sequence_info: 序列信息
            
        Returns:
            通路分析结果字典（总是返回，即使没有找到通路信息）
        """
        seq_type = sequence_info.get("type", "protein")
        length = sequence_info.get("length", 0)
        
        # 基于序列类型和长度进行简单推测
        pathways = []
        go_terms = []
        
        if seq_type == "protein":
            # 蛋白质序列：根据长度推测可能参与的通路
            if length > 500:
                pathways.append({
                    "id": "推测-大型蛋白",
                    "name": "可能参与复杂代谢通路或信号转导通路",
                    "database": "基于序列特征推测",
                    "note": "大型蛋白质可能参与多个生物学过程"
                })
                go_terms.append({
                    "id": "推测-功能",
                    "name": "可能具有多种酶活性或结构功能",
                    "aspect": "F",
                    "database": "基于序列特征推测",
                    "note": "大型蛋白质通常具有多个功能域"
                })
                go_terms.append({
                    "id": "推测-过程",
                    "name": "可能参与代谢过程或信号转导",
                    "aspect": "P",
                    "database": "基于序列特征推测",
                    "note": "基于序列长度和组成特征推测"
                })
            elif length > 100:
                pathways.append({
                    "id": "推测-中等蛋白",
                    "name": "可能参与代谢或信号转导通路",
                    "database": "基于序列特征推测",
                    "note": "建议通过BLAST比对获取更准确的通路信息"
                })
                go_terms.append({
                    "id": "推测-功能",
                    "name": "可能具有酶活性或结构功能",
                    "aspect": "F",
                    "database": "基于序列特征推测",
                    "note": "建议通过专业数据库查询获取准确GO注释"
                })
            else:
                pathways.append({
                    "id": "推测-小蛋白",
                    "name": "可能参与调节或信号通路",
                    "database": "基于序列特征推测",
                    "note": "小蛋白质可能作为调节因子或信号分子"
                })
                go_terms.append({
                    "id": "推测-功能",
                    "name": "可能具有调节或信号转导功能",
                    "aspect": "F",
                    "database": "基于序列特征推测",
                    "note": "建议通过专业数据库查询获取准确GO注释"
                })
        else:
            # DNA/RNA序列
            pathways.append({
                "id": "推测-核酸序列",
                "name": "可能编码参与多种通路的蛋白质",
                "database": "基于序列特征推测",
                "note": "核酸序列需要翻译为蛋白质后才能进行通路分析"
            })
            go_terms.append({
                "id": "推测-编码",
                "name": "可能编码功能蛋白质",
                "aspect": "F",
                "database": "基于序列特征推测",
                "note": "建议进行BLAST比对和蛋白质翻译分析"
            })
        
        # 确保至少有一些结果
        if not pathways:
            pathways.append({
                "id": "推测-通用",
                "name": "可能参与多种生物学通路",
                "database": "基于序列特征推测",
                "note": "建议通过BLAST比对获取更准确的通路信息"
            })
        
        if not go_terms:
            go_terms.append({
                "id": "推测-通用",
                "name": "可能具有生物学功能",
                "aspect": "F",
                "database": "基于序列特征推测",
                "note": "建议通过专业数据库查询获取准确GO注释"
            })
        
        return {
            "gene_ids": [],
            "kegg_pathways": pathways,
            "go_terms": go_terms,
            "pathway_count": len(pathways),
            "go_term_count": len(go_terms),
            "source": "序列特征推测（非真实通路分析）",
            "note": "⚠️ 重要提示：这是基于序列类型和长度的简单推测，不是真实的通路富集分析结果。真实的通路分析需要：1) 通过BLAST比对获取准确的基因/蛋白质ID（如UniProt ID、RefSeq ID等）；2) 使用KEGG、GO等专业数据库进行查询；3) 进行统计学显著性检验（如Fisher精确检验、超几何分布检验等）。建议进行更详细的BLAST比对以获取准确的通路信息。",
            "is_predicted": True,
            "reason": "无法从BLAST结果中提取基因ID或KEGG/GO查询失败，使用基于序列类型和长度的推测方法（非真实通路分析）"
        }

