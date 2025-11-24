"""工具函数模块"""
import os
from typing import Optional


def get_env(key: str, default: Optional[str] = None) -> str:
    """获取环境变量"""
    value = os.getenv(key, default)
    if value is None:
        raise ValueError(f"环境变量 {key} 未设置")
    return value


def validate_fasta_file(filename: str) -> bool:
    """验证文件是否为FASTA格式"""
    valid_extensions = ['.fasta', '.fa', '.fas', '.fna', '.ffn', '.faa', '.frn']
    return any(filename.lower().endswith(ext) for ext in valid_extensions)


def format_sequence_preview(sequence: str, max_length: int = 100) -> str:
    """格式化序列预览"""
    if len(sequence) <= max_length:
        return sequence
    return sequence[:max_length] + "..."


def sanitize_filename(filename: str) -> str:
    """清理文件名，移除不安全字符"""
    import re
    # 移除路径分隔符和其他不安全字符
    filename = re.sub(r'[<>:"/\\|?*]', '', filename)
    return filename[:255]  # 限制长度

