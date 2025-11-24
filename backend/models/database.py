"""数据库模型"""
import sqlite3
import json
from datetime import datetime
from typing import Optional, Dict, List
import os
import logging

logger = logging.getLogger(__name__)


class Database:
    """SQLite数据库操作类"""
    
    def __init__(self, db_path: str = "./gene_insight.db"):
        """
        初始化数据库连接
        
        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """初始化数据库表结构"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 创建分析历史表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS analysis_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sequence_id TEXT NOT NULL,
                    sequence_preview TEXT,
                    analysis_result TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 创建索引
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_sequence_id 
                ON analysis_history(sequence_id)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_created_at 
                ON analysis_history(created_at)
            """)
            
            conn.commit()
            conn.close()
            logger.info("数据库初始化成功")
            
        except Exception as e:
            logger.error(f"数据库初始化失败: {str(e)}")
            raise
    
    def save_analysis(self, sequence_id: str, sequence_preview: str, 
                     analysis_result: Dict) -> int:
        """
        保存分析结果到数据库
        
        Args:
            sequence_id: 序列ID
            sequence_preview: 序列预览（前100字符）
            analysis_result: 分析结果字典
            
        Returns:
            插入记录的ID
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 将分析结果转换为JSON字符串
            result_json = json.dumps(analysis_result, ensure_ascii=False)
            
            cursor.execute("""
                INSERT INTO analysis_history 
                (sequence_id, sequence_preview, analysis_result)
                VALUES (?, ?, ?)
            """, (sequence_id, sequence_preview, result_json))
            
            record_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            logger.info(f"分析结果已保存: ID={record_id}")
            return record_id
            
        except Exception as e:
            logger.error(f"保存分析结果失败: {str(e)}")
            raise
    
    def get_analysis(self, record_id: int) -> Optional[Dict]:
        """
        根据ID获取分析结果
        
        Args:
            record_id: 记录ID
            
        Returns:
            分析结果字典，如果不存在返回None
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT sequence_id, sequence_preview, analysis_result, created_at
                FROM analysis_history
                WHERE id = ?
            """, (record_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    "id": record_id,
                    "sequence_id": row[0],
                    "sequence_preview": row[1],
                    "analysis_result": json.loads(row[2]),
                    "created_at": row[3]
                }
            
            return None
            
        except Exception as e:
            logger.error(f"获取分析结果失败: {str(e)}")
            return None
    
    def get_recent_analyses(self, limit: int = 10) -> List[Dict]:
        """
        获取最近的分析记录
        
        Args:
            limit: 返回记录数量限制
            
        Returns:
            分析记录列表
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, sequence_id, sequence_preview, created_at
                FROM analysis_history
                ORDER BY created_at DESC
                LIMIT ?
            """, (limit,))
            
            rows = cursor.fetchall()
            conn.close()
            
            return [
                {
                    "id": row[0],
                    "sequence_id": row[1],
                    "sequence_preview": row[2],
                    "created_at": row[3]
                }
                for row in rows
            ]
            
        except Exception as e:
            logger.error(f"获取最近分析记录失败: {str(e)}")
            return []

