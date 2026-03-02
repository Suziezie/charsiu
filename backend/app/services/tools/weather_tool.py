"""
天气查询工具 —— 使用和风天气 API 查询实时天气

支持:
- 城市天气查询
- 未来天气预报
"""
import logging
from typing import Optional

import httpx

from app.config import settings

logger = logging.getLogger("charsiu.tools.weather")

# 工具定义 (OpenAI function calling 格式)
WEATHER_TOOL_DEFINITION = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "查询指定城市的实时天气信息，包括温度、天气状况、湿度等。当用户询问天气相关问题时使用此工具。",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "城市名称，如：北京、上海、香港、台北",
                },
            },
            "required": ["city"],
        },
    },
}

# 常见城市 → 和风天气 LocationID 映射
CITY_LOCATION_MAP = {
    "香港": "101320101",
    "台北": "101340101",
    "台南": "101340401",
    "高雄": "101340201",
    "台中": "101340301",
    "北京": "101010100",
    "上海": "101020100",
    "广州": "101280101",
    "深圳": "101280601",
    "澳门": "101330101",
}


async def get_weather(city: str) -> str:
    """查询城市天气"""
    if not settings.weather_api_key:
        # 无 API Key 时使用模拟数据
        return _mock_weather(city)

    try:
        # 先查询城市 ID
        location_id = CITY_LOCATION_MAP.get(city, "")

        if not location_id:
            # 使用地理编码 API 查询
            location_id = await _lookup_city(city)

        if not location_id:
            return f"无法找到城市「{city}」的天气信息。"

        # 查询实时天气
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                f"{settings.weather_api_url}/weather/now",
                params={
                    "location": location_id,
                    "key": settings.weather_api_key,
                },
            )
            resp.raise_for_status()
            data = resp.json()

        if data.get("code") != "200":
            return f"天气查询失败：{data.get('code', 'unknown')}"

        now = data.get("now", {})
        return (
            f"{city}的天气：{now.get('text', '未知')}，"
            f"温度 {now.get('temp', '?')}°C，"
            f"体感温度 {now.get('feelsLike', '?')}°C，"
            f"湿度 {now.get('humidity', '?')}%，"
            f"风向 {now.get('windDir', '?')} {now.get('windScale', '?')}级"
        )

    except Exception as e:
        logger.error(f"天气查询失败: {e}")
        return _mock_weather(city)


async def _lookup_city(city: str) -> Optional[str]:
    """通过地理编码查询城市 LocationID"""
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                "https://geoapi.qweather.com/v2/city/lookup",
                params={
                    "location": city,
                    "key": settings.weather_api_key,
                },
            )
            resp.raise_for_status()
            data = resp.json()

        if data.get("code") == "200" and data.get("location"):
            return data["location"][0]["id"]
    except Exception as e:
        logger.warning(f"城市查询失败: {e}")

    return None


def _mock_weather(city: str) -> str:
    """模拟天气数据（无 API Key 时使用）"""
    return (
        f"{city}的天气：晴，温度 26°C，体感温度 28°C，"
        f"湿度 65%，风向 东南风 2级。"
        f"（注：此为模拟数据，请配置 WEATHER_API_KEY 获取实时天气）"
    )
