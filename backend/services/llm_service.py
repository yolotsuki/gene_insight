"""LLM服务模块 - 支持Hugging Face和DeepSeek两种方案"""
import os
import requests
import logging
from typing import Optional, Dict
import time

logger = logging.getLogger(__name__)


class LLMService:
    """LLM服务类 - 封装不同LLM提供商的API调用"""
    
    def __init__(self):
        """初始化LLM服务"""
        self.provider = os.getenv("LLM_PROVIDER", "huggingface").lower().strip()
        logger.info(f"初始化LLM服务，配置的提供商: {self.provider}")
        
        if self.provider == "huggingface":
            self._init_huggingface()
        elif self.provider == "deepseek":
            self._init_deepseek()
        elif self.provider == "openai_compatible":
            self._init_openai_compatible()
        else:
            raise ValueError(f"不支持的LLM提供商: {self.provider}。支持的提供商: huggingface, deepseek, openai_compatible")
    
    def _init_huggingface(self):
        """初始化Hugging Face配置（方案B - 主要使用）"""
        self.hf_token = os.getenv("HF_API_TOKEN")
        self.hf_model = os.getenv("HF_MODEL", "meta-llama/Llama-3.1-8B-Instruct")
        
        if not self.hf_token:
            raise ValueError("HF_API_TOKEN环境变量未设置")
        
        self.api_url = f"https://api-inference.huggingface.co/models/{self.hf_model}"
        logger.info(f"使用Hugging Face LLM: {self.hf_model}")
    
    def _init_deepseek(self):
        """初始化DeepSeek配置（方案C - 备选方案）"""
        self.deepseek_api_key = os.getenv("DEEPSEEK_API_KEY")
        self.deepseek_api_url = os.getenv(
            "DEEPSEEK_API_URL", 
            "https://api.deepseek.com/v1/chat/completions"
        )
        
        if not self.deepseek_api_key:
            raise ValueError("DEEPSEEK_API_KEY环境变量未设置")
        
        logger.info("使用DeepSeek LLM")
    
    def _init_openai_compatible(self):
        """初始化OpenAI兼容API配置（支持智谱AI、通义千问等）"""
        self.compatible_api_key = os.getenv("OPENAI_COMPATIBLE_API_KEY")
        self.compatible_api_url = os.getenv("OPENAI_COMPATIBLE_API_URL")
        self.compatible_model = os.getenv("OPENAI_COMPATIBLE_MODEL", "gpt-3.5-turbo")
        
        if not self.compatible_api_key:
            raise ValueError("OPENAI_COMPATIBLE_API_KEY环境变量未设置")
        
        if not self.compatible_api_url:
            raise ValueError("OPENAI_COMPATIBLE_API_URL环境变量未设置（例如：智谱AI、通义千问等的API地址）")
        
        logger.info(f"使用OpenAI兼容API: {self.compatible_api_url}, 模型: {self.compatible_model}")
    
    def generate_text(self, prompt: str, max_retries: int = 3) -> Optional[str]:
        """
        生成文本
        
        Args:
            prompt: 输入提示词
            max_retries: 最大重试次数
            
        Returns:
            生成的文本，如果失败返回None
        """
        logger.info(f"开始调用 {self.provider.upper()} API 生成文本...")
        if self.provider == "huggingface":
            result = self._call_huggingface(prompt, max_retries)
        elif self.provider == "deepseek":
            result = self._call_deepseek(prompt, max_retries)
        elif self.provider == "openai_compatible":
            result = self._call_openai_compatible(prompt, max_retries)
        else:
            logger.error(f"未知的LLM提供商: {self.provider}")
            return None
        
        if result:
            logger.info(f"{self.provider.upper()} API 调用成功，生成了 {len(result)} 个字符的报告")
        else:
            logger.warning(f"{self.provider.upper()} API 调用失败，返回None")
        
        return result
    
    def _call_huggingface(self, prompt: str, max_retries: int = 3) -> Optional[str]:
        """
        调用Hugging Face Inference API（方案B）
        
        Args:
            prompt: 输入提示词
            max_retries: 最大重试次数
            
        Returns:
            生成的文本
        """
        headers = {
            "Authorization": f"Bearer {self.hf_token}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "inputs": prompt,
            "parameters": {
                "max_new_tokens": 1000,
                "temperature": 0.3,  # 降低随机性，提高科学性
                "return_full_text": False
            }
        }
        
        for attempt in range(max_retries):
            try:
                logger.info(f"调用Hugging Face API (尝试 {attempt + 1}/{max_retries})")
                
                response = requests.post(
                    self.api_url,
                    headers=headers,
                    json=payload,
                    timeout=60
                )
                
                if response.status_code == 200:
                    result = response.json()
                    
                    # Hugging Face返回格式可能是列表或字典
                    if isinstance(result, list) and len(result) > 0:
                        generated_text = result[0].get("generated_text", "")
                    elif isinstance(result, dict):
                        generated_text = result.get("generated_text", "")
                    else:
                        generated_text = str(result)
                    
                    logger.info("Hugging Face API调用成功")
                    return generated_text.strip()
                
                elif response.status_code == 503:
                    # 模型正在加载，等待后重试
                    wait_time = 10 * (attempt + 1)
                    logger.warning(f"模型正在加载，等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)
                    continue
                
                else:
                    logger.error(f"Hugging Face API错误: {response.status_code} - {response.text}")
                    if attempt < max_retries - 1:
                        time.sleep(2)
                        continue
                    return None
                    
            except requests.exceptions.Timeout:
                logger.warning(f"请求超时 (尝试 {attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    time.sleep(5)
                    continue
                return None
                
            except Exception as e:
                logger.error(f"Hugging Face API调用异常: {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(2)
                    continue
                return None
        
        return None
    
    def _call_deepseek(self, prompt: str, max_retries: int = 3) -> Optional[str]:
        """
        调用DeepSeek API（方案C - 备选方案）
        
        Args:
            prompt: 输入提示词
            max_retries: 最大重试次数
            
        Returns:
            生成的文本
        """
        headers = {
            "Authorization": f"Bearer {self.deepseek_api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "deepseek-chat",
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": 1000
        }
        
        for attempt in range(max_retries):
            try:
                logger.info(f"调用DeepSeek API (尝试 {attempt + 1}/{max_retries})")
                
                response = requests.post(
                    self.deepseek_api_url,
                    headers=headers,
                    json=payload,
                    timeout=60
                )
                
                if response.status_code == 200:
                    result = response.json()
                    generated_text = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                    
                    logger.info("DeepSeek API调用成功")
                    return generated_text.strip()
                
                else:
                    logger.error(f"DeepSeek API错误: {response.status_code} - {response.text}")
                    if attempt < max_retries - 1:
                        time.sleep(2)
                        continue
                    return None
                    
            except requests.exceptions.Timeout:
                logger.warning(f"请求超时 (尝试 {attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    time.sleep(5)
                    continue
                return None
                
            except Exception as e:
                logger.error(f"DeepSeek API调用异常: {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(2)
                    continue
                return None
        
        return None
    
    def _call_openai_compatible(self, prompt: str, max_retries: int = 3) -> Optional[str]:
        """
        调用OpenAI兼容API（支持智谱AI、通义千问等）
        
        Args:
            prompt: 输入提示词
            max_retries: 最大重试次数
            
        Returns:
            生成的文本
        """
        headers = {
            "Authorization": f"Bearer {self.compatible_api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.compatible_model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": 1000
        }
        
        for attempt in range(max_retries):
            try:
                logger.info(f"调用OpenAI兼容API (尝试 {attempt + 1}/{max_retries}): {self.compatible_api_url}")
                
                response = requests.post(
                    self.compatible_api_url,
                    headers=headers,
                    json=payload,
                    timeout=60
                )
                
                if response.status_code == 200:
                    result = response.json()
                    generated_text = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                    
                    logger.info("OpenAI兼容API调用成功")
                    return generated_text.strip()
                
                else:
                    error_data = response.json() if response.text else {}
                    error_msg = error_data.get("error", {}).get("message", response.text)
                    
                    logger.error(f"OpenAI兼容API错误: {response.status_code} - {error_msg}")
                    
                    # 401/403 表示认证错误，不需要重试
                    if response.status_code in [401, 403]:
                        logger.error("API密钥错误，请检查配置")
                        return None
                    
                    # 402 表示余额不足，不需要重试
                    if response.status_code == 402:
                        logger.error("API账户余额不足，请充值后再试")
                        return None
                    
                    if attempt < max_retries - 1:
                        time.sleep(2)
                        continue
                    return None
                    
            except requests.exceptions.Timeout:
                logger.warning(f"请求超时 (尝试 {attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    time.sleep(5)
                    continue
                return None
                
            except Exception as e:
                logger.error(f"OpenAI兼容API调用异常: {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(2)
                    continue
                return None
        
        return None

