"""FASTA序列解析服务"""
from Bio import SeqIO
from io import StringIO
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class SequenceParser:
    """序列解析器"""
    
    @staticmethod
    def parse_fasta(content: str) -> List[Dict]:
        """
        解析FASTA格式的序列内容
        
        Args:
            content: FASTA格式的字符串内容
            
        Returns:
            包含序列信息的字典列表
        """
        sequences = []
        try:
            # 使用StringIO将字符串转换为文件对象
            fasta_io = StringIO(content)
            
            for record in SeqIO.parse(fasta_io, "fasta"):
                seq_info = {
                    "id": record.id,
                    "description": record.description,
                    "sequence": str(record.seq),
                    "length": len(record.seq),
                    "type": SequenceParser._detect_sequence_type(str(record.seq))
                }
                sequences.append(seq_info)
                
        except Exception as e:
            logger.error(f"解析FASTA文件失败: {str(e)}")
            raise ValueError(f"无法解析FASTA文件: {str(e)}")
        
        if not sequences:
            raise ValueError("FASTA文件中没有找到有效序列")
        
        return sequences
    
    @staticmethod
    def _detect_sequence_type(sequence: str) -> str:
        """
        检测序列类型（DNA/RNA/Protein）
        
        使用生物信息学标准方法：
        1. 蛋白质序列：包含20种标准氨基酸中的非核酸字符
        2. RNA序列：包含U但不包含T，且主要包含A, U, G, C
        3. DNA序列：主要包含A, T, G, C，不包含U
        
        Args:
            sequence: 序列字符串
            
        Returns:
            序列类型: 'dna', 'rna', 或 'protein'
        """
        sequence = sequence.upper().strip()
        
        if not sequence:
            return 'protein'  # 默认值
        
        # 标准氨基酸字符集（20种标准氨基酸 + B, Z, X, *）
        standard_amino_acids = set('ACDEFGHIKLMNPQRSTVWY')
        extended_amino_acids = set('ACDEFGHIKLMNPQRSTVWYBZX*-')
        
        # 标准核酸字符集
        dna_bases = set('ATGC')
        rna_bases = set('AUGC')
        extended_nucleic = set('ATGCUWSMKRYBDHVN-')
        
        # 统计字符类型
        amino_acid_count = sum(1 for char in sequence if char in extended_amino_acids)
        nucleic_count = sum(1 for char in sequence if char in extended_nucleic)
        total_chars = len([c for c in sequence if c.isalpha() or c in '-*'])
        
        if total_chars == 0:
            return 'protein'  # 默认值
        
        # 计算比例
        amino_acid_ratio = amino_acid_count / total_chars if total_chars > 0 else 0
        nucleic_ratio = nucleic_count / total_chars if total_chars > 0 else 0
        
        # 方法1：如果包含标准氨基酸特有的字符（非核酸字符），很可能是蛋白质
        protein_specific_chars = set('EFILPQ')  # 这些氨基酸在核酸中不存在
        if any(char in sequence for char in protein_specific_chars):
            return 'protein'
        
        # 方法2：如果包含U但不包含T，且主要包含核酸字符，很可能是RNA
        if 'U' in sequence and 'T' not in sequence:
            # 进一步验证：检查是否主要包含核酸字符
            if nucleic_ratio > 0.8:
                return 'rna'
            # 如果U和氨基酸字符混合，可能是蛋白质（某些非标准表示）
            if amino_acid_ratio > 0.3:
                return 'protein'
            return 'rna'
        
        # 方法3：如果主要包含A, T, G, C且不包含U，很可能是DNA
        if 'U' not in sequence:
            # 检查是否主要包含标准核酸字符
            standard_nucleic_count = sum(1 for char in sequence if char in dna_bases)
            if standard_nucleic_count / total_chars > 0.8 if total_chars > 0 else False:
                return 'dna'
            # 如果包含很多非核酸字符，可能是蛋白质
            if amino_acid_ratio > 0.5:
                return 'protein'
            return 'dna'
        
        # 方法4：基于字符比例判断
        if amino_acid_ratio > 0.7:
            return 'protein'
        elif nucleic_ratio > 0.7:
            # 进一步区分DNA和RNA
            if 'U' in sequence and 'T' not in sequence:
                return 'rna'
            else:
                return 'dna'
        
        # 默认假设为蛋白质（保守选择）
        return 'protein'
    
    @staticmethod
    def get_first_sequence(content: str) -> Dict:
        """
        获取FASTA文件中的第一条序列（用于分析）
        
        Args:
            content: FASTA格式的字符串内容
            
        Returns:
            第一条序列的信息字典
        """
        sequences = SequenceParser.parse_fasta(content)
        if sequences:
            return sequences[0]
        raise ValueError("FASTA文件中没有找到序列")

