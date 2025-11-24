"""功能域识别服务 - 使用InterProScan API"""
import requests
import logging
import time
from typing import Dict, Optional, List
import os

logger = logging.getLogger(__name__)


class DomainService:
    """功能域识别服务类"""
    
    # InterProScan API端点（使用公共API）
    INTERPRO_API_URL = "https://www.ebi.ac.uk/interpro/api/entry/protein/UniProt/{uniprot_id}"
    INTERPRO_SCAN_API = "https://www.ebi.ac.uk/Tools/services/rest/iprscan5"
    
    @classmethod
    def identify_domains(cls, sequence: str, seq_type: str = "protein", 
                        blast_result: Optional[Dict] = None) -> Optional[Dict]:
        """
        识别蛋白质功能域
        
        Args:
            sequence: 蛋白质序列
            seq_type: 序列类型（仅支持protein）
            blast_result: 可选的BLAST结果，用于提取UniProt ID
            
        Returns:
            包含功能域信息的字典，如果失败返回None
        """
        if seq_type != "protein":
            logger.info(f"功能域识别仅支持蛋白质序列，当前类型: {seq_type}")
            return None
        
        try:
            logger.info(f"开始识别功能域，序列长度: {len(sequence)}")
            
            # 首先尝试从BLAST结果中提取UniProt ID并查询真实功能域
            uniprot_id = None
            reason = None
            
            if blast_result and blast_result.get("best_hit"):
                uniprot_id = cls._extract_uniprot_id(blast_result)
                if uniprot_id:
                    logger.info(f"从BLAST结果中提取到UniProt ID: {uniprot_id}，尝试查询功能域")
                    result = cls.identify_domains_from_uniprot(uniprot_id)
                    if result and result.get("domains"):
                        logger.info(f"通过UniProt ID查询成功，找到 {len(result.get('domains', []))} 个功能域")
                        result["is_predicted"] = False
                        result["reason"] = f"通过UniProt ID ({uniprot_id}) 从InterPro数据库查询获得"
                        return result
                    else:
                        logger.info("通过UniProt ID查询未找到功能域，使用预测方法")
                        reason = f"已找到UniProt ID ({uniprot_id})，但InterPro数据库中未找到该蛋白质的功能域信息"
                else:
                    reason = "BLAST结果中未找到UniProt ID，无法查询InterPro数据库"
            else:
                if not blast_result:
                    reason = "BLAST比对结果为空，无法提取UniProt ID"
                elif not blast_result.get("best_hit"):
                    reason = "BLAST比对未找到匹配序列，无法提取UniProt ID"
            
            # 如果序列太长，截取前1000个氨基酸（InterPro API限制）
            if len(sequence) > 1000:
                sequence = sequence[:1000]
                logger.warning("序列过长，截取前1000个氨基酸进行功能域识别")
            
            # 使用预测方法（确保总是返回结果）
            result = cls._predict_domains_simple(sequence)
            
            # 添加预测原因说明
            if result:
                result["is_predicted"] = True
                if reason:
                    result["reason"] = reason
                else:
                    result["reason"] = "无法从BLAST结果中提取UniProt ID，使用基于序列长度的预测方法"
                logger.info(f"功能域识别完成（预测模式），找到 {len(result.get('domains', []))} 个功能域")
            else:
                logger.warning("功能域识别失败，返回空结果")
            
            return result
            
        except Exception as e:
            logger.error(f"功能域识别失败: {str(e)}", exc_info=True)
            # 即使出错也返回一个基本结果，而不是None
            return cls._predict_domains_simple(sequence[:1000] if len(sequence) > 1000 else sequence)
    
    @classmethod
    def _extract_uniprot_id(cls, blast_result: Dict) -> Optional[str]:
        """
        从BLAST结果中提取UniProt ID
        
        Args:
            blast_result: BLAST比对结果
            
        Returns:
            UniProt ID，如果未找到返回None
        """
        try:
            # 从最佳匹配的标题中提取
            if blast_result.get("best_hit"):
                title = blast_result["best_hit"].get("title", "")
                # 匹配格式: sp|P12345|PROTEIN_NAME
                import re
                match = re.search(r'sp\|([A-Z0-9]+)\|', title)
                if match:
                    return match.group(1)
            
            # 从所有匹配中提取
            alignments = blast_result.get("alignments", [])
            for alignment in alignments[:3]:  # 只检查前3个
                title = alignment.get("title", "")
                match = re.search(r'sp\|([A-Z0-9]+)\|', title)
                if match:
                    return match.group(1)
            
            return None
        except Exception as e:
            logger.debug(f"提取UniProt ID失败: {str(e)}")
            return None
        
        # 以下是InterProScan API调用的完整实现（注释掉，因为可能超时）
        # 如果需要使用，可以取消注释并配置适当的超时时间
        """
        try:
            # InterProScan API需要先提交任务
            submit_url = f"{cls.INTERPRO_SCAN_API}/run"
            
            # 提交任务
            response = requests.post(
                submit_url,
                data={
                    "sequence": sequence,
                    "email": "gene_insight@example.com"
                },
                timeout=30
            )
            
            if response.status_code != 200:
                logger.warning(f"InterProScan API提交失败: {response.status_code}")
                return cls._predict_domains_simple(sequence)
            
            job_id = response.text.strip()
            logger.info(f"InterProScan任务已提交，Job ID: {job_id}")
            
            # 轮询结果（最多等待30秒）
            max_wait = 30
            wait_interval = 2
            waited = 0
            
            while waited < max_wait:
                status_url = f"{cls.INTERPRO_SCAN_API}/status/{job_id}"
                status_response = requests.get(status_url, timeout=10)
                
                if status_response.status_code == 200:
                    status = status_response.text.strip()
                    
                    if status == "FINISHED":
                        result_url = f"{cls.INTERPRO_SCAN_API}/result/{job_id}/json"
                        result_response = requests.get(result_url, timeout=30)
                        
                        if result_response.status_code == 200:
                            return cls._parse_interproscan_result(result_response.json())
                        else:
                            break
                    elif status in ["RUNNING", "PENDING"]:
                        time.sleep(wait_interval)
                        waited += wait_interval
                        continue
                    else:
                        break
                else:
                    break
            
            return cls._predict_domains_simple(sequence)
            
        except Exception as e:
            logger.error(f"InterProScan API调用异常: {str(e)}")
            return cls._predict_domains_simple(sequence)
        """
    
    @classmethod
    def _parse_interproscan_result(cls, result_json: Dict) -> Dict:
        """
        解析InterProScan结果
        
        Args:
            result_json: InterProScan API返回的JSON结果
            
        Returns:
            格式化的功能域信息字典
        """
        domains = []
        
        try:
            # 解析InterProScan结果格式
            if isinstance(result_json, list):
                for match in result_json:
                    if "signature" in match and "locations" in match:
                        signature = match["signature"]
                        locations = match["locations"]
                        
                        for loc in locations:
                            domain_info = {
                                "name": signature.get("name", "未知功能域"),
                                "accession": signature.get("accession", ""),
                                "database": signature.get("database", {}).get("name", "未知"),
                                "start": loc.get("start", {}).get("value", 0),
                                "end": loc.get("end", {}).get("value", 0),
                                "description": signature.get("description", "")
                            }
                            domains.append(domain_info)
            
            return {
                "domains": domains,
                "domain_count": len(domains),
                "source": "InterProScan"
            }
            
        except Exception as e:
            logger.error(f"解析InterProScan结果失败: {str(e)}")
            return {
                "domains": [],
                "domain_count": 0,
                "source": "InterProScan",
                "error": str(e)
            }
    
    @classmethod
    def _predict_domains_simple(cls, sequence: str) -> Dict:
        """
        基于序列特征的简单功能域预测（fallback方法）
        
        这是一个简化的预测方法，基于序列长度和组成特征
        实际应用中应该使用专业的数据库（如InterPro、Pfam）
        
        Args:
            sequence: 蛋白质序列
            
        Returns:
            功能域信息字典（总是返回，即使没有预测到功能域）
        """
        domains = []
        seq_length = len(sequence)
        
        # 基于序列长度和组成进行简单预测
        # 对于较长的序列，可能包含多个结构域
        
        if seq_length > 300:
            # 长序列：可能包含多个结构域
            # 根据序列长度估算结构域数量（每150-300个氨基酸可能是一个结构域）
            num_domains = max(1, min(5, seq_length // 200))  # 最多5个结构域
            domain_length = seq_length // num_domains
            
            for i in range(num_domains):
                start = i * domain_length + 1
                end = min((i + 1) * domain_length, seq_length)
                
                # 根据位置给出不同的描述
                if i == 0:
                    domain_name = "N端结构域"
                    description = f"位于N端的预测结构域区域（位置 {start}-{end}），可能包含信号肽或功能域"
                elif i == num_domains - 1:
                    domain_name = "C端结构域"
                    description = f"位于C端的预测结构域区域（位置 {start}-{end}），可能包含调节或定位域"
                else:
                    domain_name = f"中间结构域 {i}"
                    description = f"位于序列中部的预测结构域区域（位置 {start}-{end}），可能包含核心功能域"
                
                domains.append({
                    "name": domain_name,
                    "accession": "",
                    "database": "序列特征预测",
                    "start": start,
                    "end": end,
                    "description": description
                })
        elif seq_length > 100:
            # 中等长度序列：可能包含1-2个结构域
            domains.append({
                "name": "预测功能域",
                "accession": "",
                "database": "序列特征预测",
                "start": 1,
                "end": seq_length,
                "description": f"基于序列长度和组成预测的功能域区域（位置 1-{seq_length}）"
            })
        else:
            # 短序列：可能是一个单一的功能域
            domains.append({
                "name": "完整序列功能域",
                "accession": "",
                "database": "序列特征预测",
                "start": 1,
                "end": seq_length,
                "description": f"短序列可能作为一个完整的功能域（位置 1-{seq_length}）"
            })
        
        # 确保总是返回至少一个结果
        if not domains:
            domains.append({
                "name": "完整序列",
                "accession": "",
                "database": "序列特征预测",
                "start": 1,
                "end": seq_length,
                "description": f"基于序列特征预测的功能域区域（位置 1-{seq_length}）"
            })
        
        return {
            "domains": domains,
            "domain_count": len(domains),
            "source": "序列特征预测（非真实功能域识别）",
            "note": "⚠️ 重要提示：这是基于序列长度和组成特征的简单预测，不是真实的功能域识别结果。真实的功能域识别需要使用InterProScan、Pfam、SMART等专业数据库进行序列比对和模式匹配。建议通过BLAST比对获取UniProt ID后，使用InterPro数据库进行准确的功能域查询。",
            "is_predicted": True,
            "reason": "无法从BLAST结果中提取UniProt ID或InterPro查询失败，使用基于序列长度和组成特征的预测方法（非真实功能域识别）"
        }
    
    @classmethod
    def identify_domains_from_uniprot(cls, uniprot_id: str) -> Optional[Dict]:
        """
        通过UniProt ID查询功能域信息（如果BLAST结果中有UniProt ID）
        
        Args:
            uniprot_id: UniProt ID
            
        Returns:
            功能域信息字典
        """
        try:
            # 从UniProt ID中提取（格式可能是 "sp|P12345|PROTEIN_NAME"）
            if "|" in uniprot_id:
                uniprot_id = uniprot_id.split("|")[1]
            
            # 查询InterPro数据库
            url = f"https://www.ebi.ac.uk/interpro/api/entry/protein/UniProt/{uniprot_id}"
            response = requests.get(url, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                domains = []
                
                # 解析InterPro结果
                if "results" in data:
                    for result in data["results"]:
                        if "metadata" in result and "locations" in result:
                            metadata = result["metadata"]
                            locations = result["locations"]
                            
                            for loc in locations:
                                domains.append({
                                    "name": metadata.get("name", {}).get("name", "未知"),
                                    "accession": metadata.get("accession", ""),
                                    "database": metadata.get("source_database", "InterPro"),
                                    "start": loc.get("fragments", [{}])[0].get("start", {}).get("value", 0),
                                    "end": loc.get("fragments", [{}])[0].get("end", {}).get("value", 0),
                                    "description": metadata.get("description", "")
                                })
                
                return {
                    "domains": domains,
                    "domain_count": len(domains),
                    "source": "InterPro (UniProt)"
                }
            
            return None
            
        except Exception as e:
            logger.error(f"通过UniProt ID查询功能域失败: {str(e)}")
            return None

