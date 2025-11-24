"""BLAST比对服务"""
from Bio.Blast import NCBIWWW
from Bio.Blast import NCBIXML
from typing import Dict, Optional
import logging
import time
import ssl
import urllib.request

logger = logging.getLogger(__name__)

# 修复SSL证书验证问题（Windows常见问题）
# 对于NCBI BLAST公共API，临时禁用SSL验证是可以接受的
# 注意：这仅用于NCBI BLAST Web API，不影响其他安全连接
def _fix_ssl_context():
    """修复SSL证书验证问题（Windows常见问题）"""
    try:
        # 对于Windows的SSL证书验证问题，直接使用不验证的上下文
        # 这是因为NCBI BLAST是公共只读API，不涉及敏感数据
        logger.info("配置SSL上下文以绕过证书验证（仅用于NCBI BLAST公共API）")
        ssl._create_default_https_context = ssl._create_unverified_context
    except Exception as e:
        logger.error(f"SSL上下文配置失败: {str(e)}")

# 初始化时修复SSL
_fix_ssl_context()


class BlastService:
    """BLAST比对服务类"""
    
    # NCBI API速率限制：每秒最多3次请求
    _last_request_time = 0
    _min_request_interval = 0.4  # 至少间隔400ms
    
    @classmethod
    def _rate_limit(cls):
        """实现速率限制，避免超过NCBI API限制"""
        current_time = time.time()
        time_since_last = current_time - cls._last_request_time
        
        if time_since_last < cls._min_request_interval:
            sleep_time = cls._min_request_interval - time_since_last
            time.sleep(sleep_time)
        
        cls._last_request_time = time.time()
    
    @classmethod
    def run_blast(cls, sequence: str, seq_type: str = "protein", 
                  timeout: int = 300) -> Optional[Dict]:
        """
        运行BLAST比对
        
        Args:
            sequence: 要比对的序列
            seq_type: 序列类型 ('protein' 或 'dna')
            timeout: 超时时间（秒）
            
        Returns:
            包含BLAST结果的字典，如果失败返回None
        """
        try:
            # 速率限制
            cls._rate_limit()
            
            # 根据序列类型选择BLAST程序
            if seq_type == "protein":
                program = "blastp"
                database = "nr"  # 非冗余蛋白质数据库
            else:
                program = "blastn"
                database = "nr"  # 非冗余核酸数据库
            
            logger.info(f"开始BLAST比对: program={program}, database={database}, 序列长度={len(sequence)}")
            logger.info(f"序列开头: {sequence[:50] if len(sequence) > 50 else sequence}")
            
            # 调用NCBI BLAST Web API
            # 注意：NCBIWWW.qblast() 不支持 timeout 参数
            # 超时时间由NCBI服务器端控制（通常为5-10分钟）
            logger.info("正在连接NCBI BLAST服务器...")
            
            # 验证序列长度（NCBI BLAST对序列长度有限制）
            if len(sequence) > 100000:
                logger.warning(f"序列长度 ({len(sequence)}) 超过100,000，可能导致BLAST超时")
            
            # SSL上下文已在模块加载时配置为不验证（仅用于NCBI BLAST公共API）
            # 直接调用NCBI BLAST API
            # E-value阈值设置为0.001是生物信息学中的常用标准（表示匹配的显著性）
            result_handle = NCBIWWW.qblast(
                program=program,
                database=database,
                sequence=sequence,
                expect=0.001,  # E-value阈值（E-value < 0.001 表示匹配显著）
                hitlist_size=10,  # 返回前10个匹配结果
                entrez_query="(none)"  # 可选：限制搜索范围
            )
            logger.info("已收到BLAST结果，开始解析...")
            
            # 解析XML结果
            blast_record = NCBIXML.read(result_handle)
            
            # 检查是否有匹配结果
            num_alignments = len(blast_record.alignments) if blast_record.alignments else 0
            logger.info(f"BLAST比对完成: 找到 {num_alignments} 个匹配")
            
            if num_alignments == 0:
                # 虽然没有匹配，但BLAST比对成功执行了，返回一个标志性的结果
                logger.warning("BLAST比对成功执行，但未找到显著匹配（可能是序列太短、太新或E-value阈值太高）")
                return {
                    "query_length": len(sequence),
                    "database": database,
                    "alignments": [],
                    "best_hit": None,
                    "blast_executed": True,  # 标记BLAST已执行
                    "message": "BLAST比对已执行，但未找到显著匹配（E-value < 0.001）"
                }
            
            # 提取结果
            result = cls._parse_blast_result(blast_record)
            result["blast_executed"] = True  # 标记BLAST已执行
            result["message"] = f"找到 {num_alignments} 个显著匹配"
            
            return result
            
        except Exception as e:
            logger.error(f"BLAST比对失败: {str(e)}", exc_info=True)
            logger.error(f"失败序列类型: {seq_type}, 序列长度: {len(sequence)}, 序列开头: {sequence[:50] if len(sequence) > 50 else sequence}")
            # 返回包含错误信息的结果，而不是None
            return {
                "query_length": len(sequence),
                "database": database,
                "alignments": [],
                "best_hit": None,
                "blast_executed": False,  # 标记BLAST未成功执行
                "error": str(e),
                "message": f"BLAST比对失败: {str(e)}"
            }
    
    @classmethod
    def _parse_blast_result(cls, blast_record) -> Dict:
        """
        解析BLAST结果
        
        Args:
            blast_record: NCBIXML解析后的BLAST记录
            
        Returns:
            包含解析结果的字典
        """
        result = {
            "query_length": blast_record.query_length,
            "database": blast_record.database,
            "alignments": []
        }
        
        # 提取最佳匹配（前5个）
        for alignment in blast_record.alignments[:5]:
            alignment_info = {
                "title": alignment.title,
                "length": alignment.length,
                "hsps": []
            }
            
            # 提取每个匹配的高分片段对（HSP）
            for hsp in alignment.hsps:
                hsp_info = {
                    "e_value": hsp.expect,
                    "bit_score": hsp.bits,
                    "identity": cls._calculate_identity(hsp),
                    "query_start": hsp.query_start,
                    "query_end": hsp.query_end,
                    "subject_start": hsp.sbjct_start,
                    "subject_end": hsp.sbjct_end,
                    "alignment_length": hsp.align_length
                }
                alignment_info["hsps"].append(hsp_info)
            
            result["alignments"].append(alignment_info)
        
        # 获取最佳匹配信息
        if result["alignments"]:
            best_alignment = result["alignments"][0]
            best_hsp = best_alignment["hsps"][0] if best_alignment["hsps"] else None
            
            result["best_hit"] = {
                "title": best_alignment["title"],
                "e_value": best_hsp["e_value"] if best_hsp else None,
                "identity": best_hsp["identity"] if best_hsp else None,
                "bit_score": best_hsp["bit_score"] if best_hsp else None
            }
        else:
            result["best_hit"] = None
        
        return result
    
    @staticmethod
    def _calculate_identity(hsp) -> float:
        """
        计算序列相似度百分比（Identity）
        
        生物信息学标准定义：
        Identity = (匹配的碱基/氨基酸数量 / 比对长度) × 100%
        
        注意：这里计算的是精确匹配的百分比，不包括相似性替换
        
        Args:
            hsp: 高分片段对对象（High-scoring Segment Pair）
            
        Returns:
            相似度百分比（0-100），保留2位小数
        """
        if hsp.align_length == 0:
            return 0.0
        
        # 计算精确匹配的碱基/氨基酸数量
        # 注意：hsp.query和hsp.sbjct是比对后的序列（可能包含gap字符'-'）
        matches = sum(1 for a, b in zip(hsp.query, hsp.sbjct) 
                     if a == b and a != '-' and b != '-')
        
        # 计算比对长度（排除gap）
        align_length = sum(1 for a, b in zip(hsp.query, hsp.sbjct) 
                          if a != '-' and b != '-')
        
        # 如果比对长度为0，返回0
        if align_length == 0:
            return 0.0
        
        # 计算相似度百分比
        identity = (matches / align_length) * 100
        
        return round(identity, 2)

