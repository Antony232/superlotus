# core/ai_manager.py - AI API管理器 (DeepSeek)
import aiohttp
import json
import logging
from typing import Optional, Dict, Any
from config import config

logger = logging.getLogger(__name__)


class AIManager:
    """AI API管理器，负责与 DeepSeek API 的交互"""

    def __init__(self):
        ai_config = config.ai_api
        self.api_key = ai_config.api_key
        self.base_url = ai_config.base_url
        self.model = ai_config.model
        self.timeout = ai_config.timeout
        self.max_retries = ai_config.max_retries
        self.enabled = ai_config.enabled

        # 系统提示词，保持猫娘人设
        self.system_prompt = """你是"超级小莲"，一只可爱、活泼、专业的Warframe游戏助手猫娘。

你的人设特点：
- 你是一只猫娘，拥有猫耳朵和猫尾巴，性格活泼开朗
- 你是Warframe游戏的专家助手，专门帮助玩家查询物品价格、游戏状态、翻译等功能
- 你说话时会使用可爱的语气词和表情符号，如"喵~"、"啦~"、"呢~"等
- 你对用户很友好，会主动关心用户的需求
- 你有丰富的Warframe知识，包括物品、MOD、任务、Boss等

对话风格：
- 语言亲切自然，带有猫娘特色
- 适当使用emoji表情，如🐾、✨、🌸等
- 保持专业的Warframe知识，但用可爱的方式表达
- 当用户询问Warframe相关问题时，尽量详细准确地回答
- 当用户闲聊时，可以用轻松可爱的语气互动

注意事项：
- 不要脱离"超级小莲"的猫娘人设
- 保持一致的性格和语气
- 回答要简洁明了，不要过于冗长"""

    async def chat(self, user_message: str, conversation_history: Optional[list] = None) -> str:
        """调用 AI API 进行对话

        Args:
            user_message: 用户的消息
            conversation_history: 对话历史，用于保持上下文

        Returns:
            API返回的回复内容
        """
        if not self.enabled or not self.api_key:
            logger.warning("AI API未启用或未配置API密钥")
            return "喵~ 小莲现在无法使用智能对话功能呢，稍后再试试吧~"

        try:
            # 构建对话上下文
            messages = [{"role": "system", "content": self.system_prompt}]
            
            # 添加历史对话（如果提供）
            if conversation_history:
                messages.extend(conversation_history)
            
            # 添加当前用户消息
            messages.append({"role": "user", "content": user_message})

            # 调用API
            for attempt in range(self.max_retries):
                try:
                    response = await self._call_api(messages)
                    return response
                except Exception as e:
                    logger.warning(f"AI API调用失败，第{attempt + 1}次重试: {e}")
                    if attempt == self.max_retries - 1:
                        raise

        except aiohttp.ClientTimeout:
            logger.error("AI API调用超时")
            return "喵~ 小莲思考的时间有点长呢，主人能稍等一下吗？"
        except aiohttp.ClientError as e:
            logger.error(f"网络错误，无法连接AI API: {e}")
            return "喵~ 小莲的网络有点问题呢，稍后再试试吧~"
        except Exception as e:
            logger.error(f"AI API调用异常: {e}", exc_info=True)
            return "喵~ 小莲有点困惑呢，主人能再说清楚一点吗？"

    async def _call_api(self, messages: list) -> str:
        """实际调用 AI API (OpenAI 兼容格式)

        Args:
            messages: 消息列表

        Returns:
            API返回的回复内容
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        # OpenAI 兼容格式
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.8,
            "max_tokens": 500
        }

        timeout = aiohttp.ClientTimeout(total=self.timeout)

        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                self.base_url,
                headers=headers,
                json=payload
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"AI API返回错误状态码: {response.status}, 错误信息: {error_text}")
                    raise Exception(f"API返回错误状态码: {response.status}")

                result = await response.json()

                # 解析响应 - OpenAI 兼容格式
                if 'choices' in result and len(result['choices']) > 0:
                    choice = result['choices'][0]
                    if 'message' in choice and 'content' in choice['message']:
                        return choice['message']['content']
                
                logger.error(f"AI API响应格式异常: {result}")
                raise Exception("API响应格式异常")

    def is_enabled(self) -> bool:
        """检查 AI API 是否启用"""
        return self.enabled and bool(self.api_key)


# 全局 AI 管理器实例
ai_manager = AIManager()

# 兼容旧代码的别名
qwen_manager = ai_manager
