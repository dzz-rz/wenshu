import jieba
import jieba.analyse

from agent.schema import StepSchema, WSAgentContext, WSAgentState
from langgraph.runtime import Runtime


async def keywords_injest(state: WSAgentState, runtime: Runtime[WSAgentContext]):
    """关键字提取节点"""
    writer = runtime.stream_writer
    writer(StepSchema(node="keywords_injest", status="running"))
    try:
        query = state.messages[-1].content
        # 使用 jieba 进行关键字提取
        allow_pos = (
            "n",  # 名词: 数据、服务器、表格
            "nr",  # 人名: 张三、李四
            "ns",  # 地名: 北京、上海
            "nt",  # 机构团体名: 政府、学校、某公司
            "nz",  # 其他专有名词: Unicode、哈希算法、诺贝尔奖
            "v",  # 动词: 运行、开发
            "vn",  # 名动词: 工作、研究
            "a",  # 形容词: 美丽、快速
            "an",  # 名形词: 难度、合法性、复杂度
            "eng",  # 英文
            "i",  # 成语
            "l",  # 常用固定短语
            "m",  # 数量词
            "t",  # 时间
        )
        keywords = jieba.analyse.extract_tags(query, allowPOS=allow_pos)
        keywords = list(set(keywords + [query]))

        writer(StepSchema(node="keywords_injest", status="success"))
        return {"should_continue": True, "keywords": keywords}
    except Exception as e:
        writer(StepSchema(node="keywords_injest", status="failed", error=str(e)))
        return {"should_continue": False, "error": str(e)}
