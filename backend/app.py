"""FastAPI主应用"""
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from datetime import datetime
import logging
import os
import json
from pathlib import Path
from dotenv import load_dotenv
from typing import Dict
import asyncio

from services.sequence_parser import SequenceParser
from services.blast_service import BlastService
from services.biopython_service import BiopythonService
from services.report_generator import ReportGenerator
from services.domain_service import DomainService
from services.pathway_service import PathwayService
from services.export_service import ExportService
from models.database import Database
from utils.helpers import validate_fasta_file

# 加载环境变量
# 确保从 backend 目录加载 .env 文件
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 创建FastAPI应用
app = FastAPI(
    title="智能基因功能解读器",
    description="基于BLAST和LLM的基因序列分析工具",
    version="1.0.0"
)

# 配置CORS（允许前端访问）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应该限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化服务
db = Database()


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "智能基因功能解读器 API",
        "version": "1.0.0",
        "endpoints": {
            "analyze": "/api/analyze - 上传FASTA文件进行分析",
            "health": "/api/health - 健康检查",
            "history": "/api/history - 获取分析历史"
        }
    }


@app.get("/api/health")
async def health_check():
    """健康检查"""
    # 检查当前使用的LLM提供商
    llm_provider = os.getenv("LLM_PROVIDER", "huggingface").lower()
    hf_token = os.getenv("HF_API_TOKEN")
    deepseek_key = os.getenv("DEEPSEEK_API_KEY")
    
    # 检查配置是否正确
    config_status = "ok"
    config_error = None
    
    if llm_provider == "deepseek":
        if not deepseek_key:
            config_status = "error"
            config_error = "LLM_PROVIDER设置为deepseek，但DEEPSEEK_API_KEY未配置"
    elif llm_provider == "huggingface":
        if not hf_token:
            config_status = "error"
            config_error = "LLM_PROVIDER设置为huggingface，但HF_API_TOKEN未配置"
    
    return {
        "status": "healthy",
        "service": "gene_insight_api",
        "llm_config": {
            "provider": llm_provider,
            "status": config_status,
            "error": config_error,
            "huggingface_configured": bool(hf_token),
            "deepseek_configured": bool(deepseek_key)
        }
    }


def _send_progress_event(step: int, message: str, status: str = "progress"):
    """发送SSE进度事件"""
    event_data = {
        "step": step,
        "message": message,
        "status": status
    }
    return f"data: {json.dumps(event_data, ensure_ascii=False)}\n\n"

async def _analyze_sequence_stream(file_content: str, filename: str):
    """流式分析序列，生成SSE事件"""
    try:
        # 步骤1: 解析序列
        yield _send_progress_event(1, "正在解析序列...", "progress")
        logger.info("开始解析FASTA文件...")
        sequence_info = SequenceParser.get_first_sequence(file_content)
        logger.info(f"序列解析成功: ID={sequence_info['id']}, 长度={sequence_info['length']}")
        yield _send_progress_event(1, "序列解析完成", "completed")
        
        # 步骤2: 分析序列基本信息
        yield _send_progress_event(2, "正在分析序列基本信息...", "progress")
        logger.info("开始序列分析...")
        seq_analysis = BiopythonService.analyze_sequence(
            sequence_info['sequence'],
            sequence_info['type']
        )
        sequence_info['statistics'] = seq_analysis['statistics']
        yield _send_progress_event(2, "序列分析完成", "completed")
        
        # 步骤3: BLAST比对
        yield _send_progress_event(3, "正在进行BLAST比对，这可能需要30秒-2分钟...", "progress")
        logger.info("开始BLAST比对（这可能需要30秒-2分钟）...")
        
        # 在后台线程运行BLAST（避免阻塞）
        loop = asyncio.get_event_loop()
        blast_result = await loop.run_in_executor(
            None,
            BlastService.run_blast,
            sequence_info['sequence'],
            sequence_info['type']
        )
        
        # 确保blast_result不为None（即使失败也要返回结果对象）
        if blast_result is None:
            logger.error("BLAST比对失败: 返回None（可能是网络错误、超时或API调用失败）")
            blast_result = {
                "query_length": sequence_info.get('length', 0),
                "database": "nr",
                "alignments": [],
                "best_hit": None,
                "blast_executed": False,
                "error": "BLAST比对失败: 返回None",
                "message": "BLAST比对未执行或失败"
            }
        else:
            if blast_result.get("best_hit"):
                logger.info(f"BLAST比对完成: 找到匹配 - {blast_result['best_hit'].get('title', '未知')[:100]}")
            elif blast_result.get("blast_executed") is False:
                logger.error(f"BLAST比对失败: {blast_result.get('error', '未知错误')}")
            else:
                logger.warning("BLAST比对完成: 未找到显著匹配（E-value > 0.001）")
        
        yield _send_progress_event(3, "BLAST比对完成", "completed")
        
        # 步骤4: 功能域识别（仅对蛋白质序列）
        domain_result = None
        if sequence_info['type'] == 'protein':
            yield _send_progress_event(4, "正在识别功能域...", "progress")
            logger.info("开始功能域识别...")
            loop = asyncio.get_event_loop()
            # 传入BLAST结果以便提取UniProt ID
            domain_result = await loop.run_in_executor(
                None,
                DomainService.identify_domains,
                sequence_info['sequence'],
                sequence_info['type'],
                blast_result  # 传入BLAST结果
            )
            if domain_result:
                logger.info(f"功能域识别完成: 找到 {domain_result.get('domain_count', 0)} 个功能域")
            else:
                logger.warning("功能域识别失败或未找到功能域")
            yield _send_progress_event(4, "功能域识别完成", "completed")
        else:
            logger.info("跳过功能域识别（仅支持蛋白质序列）")
            yield _send_progress_event(4, "跳过功能域识别（仅支持蛋白质序列）", "completed")
        
        # 步骤5: 通路富集分析
        yield _send_progress_event(5, "正在进行通路富集分析...", "progress")
        logger.info("开始通路富集分析...")
        loop = asyncio.get_event_loop()
        pathway_result = await loop.run_in_executor(
            None,
            PathwayService.analyze_pathways,
            blast_result,
            sequence_info
        )
        if pathway_result:
            logger.info(f"通路分析完成: 找到 {pathway_result.get('pathway_count', 0)} 个KEGG通路, {pathway_result.get('go_term_count', 0)} 个GO术语")
        else:
            logger.warning("通路分析失败或未找到通路信息")
        yield _send_progress_event(5, "通路分析完成", "completed")
        
        # 步骤6: 生成报告
        yield _send_progress_event(6, "正在生成智能分析报告...", "progress")
        logger.info("开始生成分析报告...")
        report_generator = ReportGenerator()
        analysis_result = report_generator.generate_report(sequence_info, blast_result, domain_result, pathway_result)
        yield _send_progress_event(6, "报告生成完成", "completed")
        
        # 保存到数据库
        sequence_preview = sequence_info['sequence'][:100] + "..." if len(sequence_info['sequence']) > 100 else sequence_info['sequence']
        record_id = db.save_analysis(
            sequence_info['id'],
            sequence_preview,
            analysis_result
        )
        
        # 发送最终结果
        final_result = {
            "success": True,
            "record_id": record_id,
            "result": {
                "sequence_info": analysis_result.get("sequence_info", {}),
                "blast_result": analysis_result.get("blast_result"),
                "domain_result": domain_result,
                "pathway_result": pathway_result,
                "llm_report": analysis_result.get("llm_report", ""),
                "summary": analysis_result.get("summary", {}),
                "is_ai_generated": analysis_result.get("is_ai_generated", False),
                "llm_provider": analysis_result.get("llm_provider", "unknown")
            }
        }
        yield _send_progress_event(5, "分析完成", "done")
        yield f"data: {json.dumps(final_result, ensure_ascii=False)}\n\n"
        
    except ValueError as e:
        logger.error(f"输入验证错误: {str(e)}")
        error_data = {"error": str(e), "status": "error"}
        yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
    
    except Exception as e:
        logger.error(f"分析过程出错: {str(e)}", exc_info=True)
        error_data = {"error": f"分析失败: {str(e)}", "status": "error"}
        yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"


@app.post("/api/analyze")
async def analyze_sequence(file: UploadFile = File(...)):
    """
    分析基因序列（使用SSE流式响应推送进度）
    
    Args:
        file: 上传的FASTA文件
        
    Returns:
        SSE流式响应，包含进度更新和最终结果
    """
    # 验证文件格式
    if not validate_fasta_file(file.filename):
        raise HTTPException(
            status_code=400,
            detail="不支持的文件格式。请上传FASTA格式文件（.fasta, .fa, .fas等）"
        )
    
    logger.info(f"收到文件上传请求: {file.filename}")
    
    # 读取文件内容
    content = await file.read()
    content_str = content.decode('utf-8')
    
    # 返回SSE流式响应
    return StreamingResponse(
        _analyze_sequence_stream(content_str, file.filename),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"  # 禁用nginx缓冲
        }
    )


@app.get("/api/history")
async def get_history(limit: int = 10):
    """
    获取分析历史
    
    Args:
        limit: 返回记录数量限制
        
    Returns:
        分析历史列表
    """
    try:
        history = db.get_recent_analyses(limit=limit)
        return JSONResponse(content={
            "success": True,
            "count": len(history),
            "history": history
        })
    except Exception as e:
        logger.error(f"获取历史记录失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analysis/{record_id}")
async def get_analysis_by_id(record_id: int):
    """
    根据ID获取分析结果
    
    Args:
        record_id: 记录ID
        
    Returns:
        分析结果
    """
    try:
        analysis = db.get_analysis(record_id)
        if not analysis:
            raise HTTPException(status_code=404, detail="分析记录不存在")
        
        return JSONResponse(content={
            "success": True,
            "analysis": analysis
        })
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取分析结果失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/export")
async def export_report(data: Dict):
    """
    导出分析报告
    
    Args:
        data: 包含分析结果和导出格式的字典
            - result: 分析结果字典
            - format: 导出格式 ('html' 或 'txt')
        
    Returns:
        导出的文件内容
    """
    try:
        result = data.get("result")
        export_format = data.get("format", "html").lower()
        
        if not result:
            raise HTTPException(status_code=400, detail="缺少分析结果数据")
        
        sequence_info = result.get("sequence_info", {})
        analysis_result = {
            "blast_result": result.get("blast_result"),
            "domain_result": result.get("domain_result"),
            "pathway_result": result.get("pathway_result"),
            "llm_report": result.get("llm_report", "")
        }
        
        if export_format == "html":
            content = ExportService.export_html(analysis_result, sequence_info)
            media_type = "text/html"
            filename = f"gene_analysis_{sequence_info.get('id', 'unknown')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        elif export_format == "txt":
            content = ExportService.export_text(analysis_result, sequence_info)
            media_type = "text/plain"
            filename = f"gene_analysis_{sequence_info.get('id', 'unknown')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        else:
            raise HTTPException(status_code=400, detail=f"不支持的导出格式: {export_format}")
        
        from fastapi.responses import Response
        return Response(
            content=content,
            media_type=media_type,
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"导出报告失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    
    uvicorn.run(
        "app:app",
        host=host,
        port=port,
        reload=True
    )

