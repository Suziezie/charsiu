"""
菜谱搜索工具 —— 搜索菜谱/食谱信息

通过联网搜索或内置数据库提供菜谱建议
"""
import logging
import random
from typing import Optional

import httpx

from app.config import settings

logger = logging.getLogger("charsiu.tools.recipe")

# 工具定义
RECIPE_TOOL_DEFINITION = {
    "type": "function",
    "function": {
        "name": "search_recipe",
        "description": "搜索菜谱或食谱。当用户询问如何做菜、想吃什么、菜谱推荐等与烹饪相关的问题时使用此工具。",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索关键词，如：红烧肉、番茄炒蛋、广东老火汤、台湾卤肉饭",
                },
            },
            "required": ["query"],
        },
    },
}

# 内置菜谱数据库 (包含粤菜和台菜)
RECIPE_DB = {
    "老火汤": {
        "name": "广东老火汤（莲藕排骨汤）",
        "ingredients": "排骨500g、莲藕300g、红枣5颗、姜3片、盐适量",
        "steps": "1.排骨焯水去血水；2.莲藕去皮切块；3.所有材料放入汤锅，加水没过食材；4.大火烧开转小火煲2小时；5.加盐调味即可。",
        "tips": "慢火煲出嚟先够味！",
    },
    "叉烧": {
        "name": "港式蜜汁叉烧",
        "ingredients": "猪梅花肉500g、叉烧酱3大匙、蜂蜜2大匙、蚝油1大匙、生抽1大匙、料酒1大匙、五香粉少许",
        "steps": "1.猪肉切条，用叉子扎孔；2.混合所有酱料，腌制4小时以上；3.烤箱200°C预热；4.铺锡纸，放肉条烤20分钟；5.翻面刷酱再烤15分钟；6.出炉前刷蜂蜜再烤5分钟。",
        "tips": "腌过夜更入味，烤嘅时候记得刷酱！",
    },
    "卤肉饭": {
        "name": "台湾卤肉饭",
        "ingredients": "五花肉300g、红葱头5个、酱油3大匙、冰糖1大匙、米酒1大匙、五香粉少许、白饭适量",
        "steps": "1.五花肉切小丁；2.红葱头切碎炸至金黄；3.炒五花肉出油；4.加酱油、冰糖、米酒、五香粉；5.加水小火卤40分钟；6.淋在白饭上。",
        "tips": "红葱酥是灵魂！卤越久越好食。",
    },
    "番茄炒蛋": {
        "name": "番茄炒蛋",
        "ingredients": "番茄2个、鸡蛋3个、葱花适量、盐适量、糖少许",
        "steps": "1.番茄切块，鸡蛋打散；2.热油先炒蛋，盛出；3.再放油炒番茄出汁；4.加盐和少许糖；5.倒回鸡蛋翻炒均匀；6.撒葱花出锅。",
        "tips": "番茄要炒出汁，加少少糖提鲜。",
    },
    "蚵仔煎": {
        "name": "台湾蚵仔煎",
        "ingredients": "鲜蚵150g、地瓜粉3大匙、太白粉1大匙、鸡蛋2个、青菜适量、甜辣酱",
        "steps": "1.蚵仔洗净沥干；2.地瓜粉加水调成粉浆；3.热油煎蚵仔至微熟；4.倒入粉浆摊平；5.打蛋在上面；6.放青菜翻面煎至金黄；7.淋甜辣酱。",
        "tips": "火要够大，外酥内软才好食！",
    },
    "煲仔饭": {
        "name": "广式煲仔饭",
        "ingredients": "米1.5杯、腊肠1根、腊肉适量、鸡蛋1个、生抽2大匙、老抽1小匙、糖少许、麻油少许",
        "steps": "1.米泡30分钟；2.砂锅内壁抹油，放米加水；3.大火煮开转小火；4.放腊肠腊肉；5.焖10分钟后打蛋；6.再焖5分钟；7.淋调好的酱油。",
        "tips": "关键系锅巴，小火慢慢焗出嚟！",
    },
}


async def search_recipe(query: str) -> str:
    """搜索菜谱"""
    # 先在内置数据库中查找
    result = _search_local(query)
    if result:
        return result

    # 内置库未命中，尝试联网搜索
    online_result = await _search_online(query)
    if online_result:
        return online_result

    # 兜底推荐
    return _recommend_random(query)


def _search_local(query: str) -> Optional[str]:
    """在内置菜谱库中搜索"""
    query_lower = query.lower()

    for key, recipe in RECIPE_DB.items():
        if key in query_lower or query_lower in recipe["name"]:
            return (
                f"【{recipe['name']}】\n"
                f"食材：{recipe['ingredients']}\n"
                f"做法：{recipe['steps']}\n"
                f"小贴士：{recipe['tips']}"
            )

    # 模糊搜索
    for key, recipe in RECIPE_DB.items():
        for keyword in query:
            if keyword in key or keyword in recipe["name"]:
                return (
                    f"【{recipe['name']}】\n"
                    f"食材：{recipe['ingredients']}\n"
                    f"做法：{recipe['steps']}\n"
                    f"小贴士：{recipe['tips']}"
                )

    return None


async def _search_online(query: str) -> Optional[str]:
    """联网搜索菜谱（使用免费 API）"""
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            # 使用 DuckDuckGo Instant Answer API (免费)
            resp = await client.get(
                "https://api.duckduckgo.com/",
                params={"q": f"{query} 菜谱 做法", "format": "json", "no_html": 1},
            )
            resp.raise_for_status()
            data = resp.json()

        abstract = data.get("AbstractText", "")
        if abstract:
            return f"关于「{query}」的菜谱信息：\n{abstract}"

    except Exception as e:
        logger.warning(f"联网搜索菜谱失败: {e}")

    return None


def _recommend_random(query: str) -> str:
    """随机推荐一道菜"""
    key = random.choice(list(RECIPE_DB.keys()))
    recipe = RECIPE_DB[key]
    return (
        f"没找到「{query}」的具体菜谱，给你推荐一道：\n"
        f"【{recipe['name']}】\n"
        f"食材：{recipe['ingredients']}\n"
        f"做法：{recipe['steps']}\n"
        f"小贴士：{recipe['tips']}"
    )
