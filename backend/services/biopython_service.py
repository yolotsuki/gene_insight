"""BioPython序列分析服务"""
from typing import Dict
import logging

logger = logging.getLogger(__name__)


class BiopythonService:
    """BioPython序列分析服务类"""
    
    @staticmethod
    def analyze_sequence(sequence: str, seq_type: str) -> Dict:
        """
        使用BioPython分析序列的基本信息
        
        Args:
            sequence: 序列字符串
            seq_type: 序列类型 ('dna', 'rna', 'protein')
            
        Returns:
            包含序列分析结果的字典
        """
        analysis = {
            "length": len(sequence),
            "type": seq_type,
            "statistics": {}
        }
        
        if seq_type == "protein":
            analysis["statistics"] = BiopythonService._analyze_protein(sequence)
        elif seq_type in ["dna", "rna"]:
            analysis["statistics"] = BiopythonService._analyze_nucleic_acid(sequence)
        
        return analysis
    
    @staticmethod
    def _analyze_protein(sequence: str) -> Dict:
        """
        分析蛋白质序列
        
        计算标准生物信息学指标：
        - 氨基酸组成：20种标准氨基酸的分布
        - 理化性质：疏水性、亲水性、电荷、极性等
        
        Args:
            sequence: 蛋白质序列字符串
            
        Returns:
            包含分析结果的字典
        """
        from collections import Counter
        
        sequence = sequence.upper()
        
        # 过滤掉gap字符和终止符，只统计标准氨基酸
        # 标准氨基酸：ACDEFGHIKLMNPQRSTVWY（20种）
        # 扩展字符：B（Asn或Asp）、Z（Gln或Glu）、X（任意）、*（终止符）、-（gap）
        valid_amino_acids = [aa for aa in sequence if aa in 'ACDEFGHIKLMNPQRSTVWYBZX*-']
        amino_acids = Counter(valid_amino_acids)
        
        # 计算总氨基酸数（排除gap和终止符）
        total = len([aa for aa in valid_amino_acids if aa not in '-*'])
        
        # 基础统计
        # 注意：amino_acid_composition包含所有字符（包括B, Z, X等），这是合理的
        stats = {
            "total_residues": total,
            "unique_residues": len([aa for aa in amino_acids.keys() if aa not in '-*']),
            "amino_acid_composition": {k: v for k, v in amino_acids.items() if k not in '-*'},
            "most_common": [(aa, count) for aa, count in amino_acids.most_common(10) if aa not in '-*'][:5]
        }
        
        # 添加氨基酸组成分析（使用有效氨基酸序列）
        valid_sequence = ''.join([aa for aa in sequence if aa not in '-*'])
        valid_amino_acids = Counter(valid_sequence)
        stats["aa_analysis"] = BiopythonService._analyze_amino_acid_properties(valid_sequence, valid_amino_acids, total)
        
        return stats
    
    @staticmethod
    def _analyze_amino_acid_properties(sequence: str, amino_acids: Counter, total: int) -> Dict:
        """
        分析氨基酸的理化性质
        
        Args:
            sequence: 蛋白质序列
            amino_acids: 氨基酸计数
            total: 总氨基酸数
            
        Returns:
            包含氨基酸性质分析的字典
        """
        # 定义氨基酸分类（基于Kyte-Doolittle疏水性指数）
        # 疏水性氨基酸（疏水性指数 > 0）：A, V, I, L, M, F, W, P, G
        # 注意：G（甘氨酸）虽然疏水性指数接近0，但通常归类为疏水性
        hydrophobic = set(['A', 'V', 'I', 'L', 'M', 'F', 'W', 'P', 'G'])
        # 亲水性氨基酸（疏水性指数 < 0）：R, N, D, E, Q, H, K, S, T, Y
        hydrophilic = set(['R', 'N', 'D', 'E', 'Q', 'H', 'K', 'S', 'T', 'Y'])
        # 中性/特殊氨基酸（C, Cys可以形成二硫键，具有特殊性质）
        neutral = set(['C'])
        
        # 带正电荷氨基酸
        positive_charged = set(['R', 'H', 'K'])
        # 带负电荷氨基酸
        negative_charged = set(['D', 'E'])
        
        # 芳香族氨基酸
        aromatic = set(['F', 'W', 'Y'])
        
        # 极性氨基酸
        polar = set(['N', 'D', 'E', 'Q', 'H', 'K', 'R', 'S', 'T', 'Y'])
        # 非极性氨基酸
        nonpolar = set(['A', 'V', 'I', 'L', 'M', 'F', 'W', 'P', 'G'])
        
        # 小分子氨基酸（分子量小）
        small = set(['G', 'A', 'S', 'P', 'V', 'T', 'C'])
        
        # 计算各类氨基酸的数量和比例
        def calculate_property(aa_set):
            count = sum(amino_acids.get(aa, 0) for aa in aa_set)
            percentage = (count / total * 100) if total > 0 else 0
            return {
                "count": count,
                "percentage": round(percentage, 2),
                "amino_acids": sorted([aa for aa in aa_set if amino_acids.get(aa, 0) > 0])
            }
        
        analysis = {
            "hydrophobic": calculate_property(hydrophobic),
            "hydrophilic": calculate_property(hydrophilic),
            "neutral": calculate_property(neutral),
            "positive_charged": calculate_property(positive_charged),
            "negative_charged": calculate_property(negative_charged),
            "aromatic": calculate_property(aromatic),
            "polar": calculate_property(polar),
            "nonpolar": calculate_property(nonpolar),
            "small": calculate_property(small)
        }
        
        # 计算净电荷（简化计算，不考虑pH）
        net_charge = analysis["positive_charged"]["count"] - analysis["negative_charged"]["count"]
        analysis["net_charge"] = net_charge
        
        # 生成分析总结
        analysis["summary"] = BiopythonService._generate_aa_analysis_summary(analysis, total)
        
        return analysis
    
    @staticmethod
    def _generate_aa_analysis_summary(analysis: Dict, total: int) -> Dict:
        """
        生成氨基酸组成分析总结
        
        Args:
            analysis: 氨基酸性质分析结果
            total: 总氨基酸数
            
        Returns:
            包含分析总结的字典
        """
        summary = {
            "features": [],
            "observations": []
        }
        
        # 疏水性分析
        hydrophobic_pct = analysis["hydrophobic"]["percentage"]
        hydrophilic_pct = analysis["hydrophilic"]["percentage"]
        
        if hydrophobic_pct > 40:
            summary["features"].append("高疏水性")
            summary["observations"].append(f"疏水性氨基酸占{hydrophobic_pct}%，可能为膜蛋白或具有疏水核心")
        elif hydrophobic_pct < 25:
            summary["features"].append("高亲水性")
            summary["observations"].append(f"亲水性氨基酸占{hydrophilic_pct}%，可能为可溶性蛋白或表面蛋白")
        else:
            summary["observations"].append(f"疏水性氨基酸占{hydrophobic_pct}%，亲水性氨基酸占{hydrophilic_pct}%，组成较为平衡")
        
        # 电荷分析
        pos_pct = analysis["positive_charged"]["percentage"]
        neg_pct = analysis["negative_charged"]["percentage"]
        net_charge = analysis["net_charge"]
        
        if abs(net_charge) > total * 0.1:  # 净电荷超过10%
            if net_charge > 0:
                summary["features"].append("带正电荷")
                summary["observations"].append(f"带正电荷氨基酸占{pos_pct}%，净电荷为+{net_charge}，可能具有DNA/RNA结合能力")
            else:
                summary["features"].append("带负电荷")
                summary["observations"].append(f"带负电荷氨基酸占{neg_pct}%，净电荷为{net_charge}，可能参与离子相互作用")
        else:
            summary["observations"].append(f"电荷分布较为平衡（正电荷{pos_pct}%，负电荷{neg_pct}%）")
        
        # 芳香族氨基酸分析
        aromatic_pct = analysis["aromatic"]["percentage"]
        if aromatic_pct > 10:
            summary["features"].append("富含芳香族氨基酸")
            summary["observations"].append(f"芳香族氨基酸占{aromatic_pct}%，可能参与π-π堆积或疏水相互作用")
        elif aromatic_pct < 3:
            summary["observations"].append(f"芳香族氨基酸含量较低（{aromatic_pct}%）")
        
        # 小分子氨基酸分析
        small_pct = analysis["small"]["percentage"]
        if small_pct > 35:
            summary["features"].append("富含小分子氨基酸")
            summary["observations"].append(f"小分子氨基酸占{small_pct}%，可能具有较高的结构灵活性")
        
        # 极性分析
        polar_pct = analysis["polar"]["percentage"]
        if polar_pct > 50:
            summary["observations"].append(f"极性氨基酸占{polar_pct}%，可能为表面暴露区域较多的蛋白质")
        
        return summary
    
    @staticmethod
    def _analyze_nucleic_acid(sequence: str) -> Dict:
        """
        分析核酸序列（DNA或RNA）
        
        计算标准生物信息学指标：
        - GC含量：GC含量是核酸序列的重要特征，影响DNA的稳定性和转录效率
        - 碱基组成：A, T/U, G, C的分布
        
        Args:
            sequence: 核酸序列字符串
            
        Returns:
            包含分析结果的字典
        """
        from collections import Counter
        
        sequence = sequence.upper()
        
        # 过滤掉gap字符和未知字符，只统计标准碱基
        valid_bases = [b for b in sequence if b in 'ATGCU']
        bases = Counter(valid_bases)
        
        # 计算总碱基数（排除gap和未知字符）
        total = len(valid_bases)
        
        if total == 0:
            # 如果没有有效碱基，返回空统计
            return {
                "total_bases": 0,
                "unique_bases": 0,
                "base_composition": {},
                "gc_content": 0.0,
                "most_common": []
            }
        
        # 计算GC含量（标准公式：GC% = (G + C) / (A + T + G + C) × 100%）
        # 注意：对于RNA序列，使用U而不是T
        gc_count = bases.get('G', 0) + bases.get('C', 0)
        at_count = bases.get('A', 0) + bases.get('T', 0) + bases.get('U', 0)
        total_standard = gc_count + at_count
        
        # 如果总标准碱基数为0（只有N等未知字符），GC含量为0
        if total_standard > 0:
            gc_content = (gc_count / total_standard) * 100
        else:
            gc_content = 0.0
        
        stats = {
            "total_bases": total,
            "unique_bases": len(bases),
            "base_composition": dict(bases),
            "gc_content": round(gc_content, 2),
            "most_common": bases.most_common(5) if bases else []
        }
        
        return stats
    
    @staticmethod
    def get_sequence_summary(sequence_info: Dict) -> str:
        """
        生成序列摘要信息（用于LLM Prompt）
        
        Args:
            sequence_info: 序列信息字典
            
        Returns:
            格式化的摘要字符串
        """
        seq_type_map = {
            "protein": "蛋白质",
            "dna": "DNA",
            "rna": "RNA"
        }
        
        seq_type_cn = seq_type_map.get(sequence_info.get("type", "protein"), "未知")
        length = sequence_info.get("length", 0)
        seq_id = sequence_info.get("id", "未知")
        sequence = sequence_info.get("sequence", "")
        
        summary = f"序列ID: {seq_id}\n"
        summary += f"序列类型: {seq_type_cn}\n"
        summary += f"序列长度: {length} 个{'氨基酸' if seq_type_cn == '蛋白质' else '碱基'}\n"
        
        # 添加序列开头（帮助识别不同的序列）
        if sequence:
            seq_preview = sequence[:100] + "..." if len(sequence) > 100 else sequence
            summary += f"序列开头: {seq_preview}\n"
        
        stats = sequence_info.get("statistics", {})
        if stats:
            if "amino_acid_composition" in stats:
                # 蛋白质序列：显示主要氨基酸
                most_common = stats.get("most_common", [])[:5]
                if most_common:
                    aa_list = [f"{aa}({count})" for aa, count in most_common]
                    summary += f"主要氨基酸组成: {', '.join(aa_list)}\n"
            elif "gc_content" in stats:
                # 核酸序列：显示GC含量和碱基组成
                summary += f"GC含量: {stats['gc_content']}%\n"
                base_comp = stats.get("base_composition", {})
                if base_comp:
                    comp_items = sorted(base_comp.items())
                    comp_str = ", ".join([f"{base}: {count}" for base, count in comp_items])
                    summary += f"碱基组成: {comp_str}\n"
        
        return summary

