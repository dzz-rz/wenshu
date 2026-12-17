from typing import Any, Type
from langchain_core.output_parsers import JsonOutputParser, StrOutputParser
from pydantic import BaseModel
from agent.prompts import read_prompt
from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
from agent.model import llm


async def ainvoke_output_schema_json(
    prompt_name: str, query: str, output_schema: Type[BaseModel]
):
    """
    prompt_name:提示词文件名
    query: 消息
    output_schema：输出格式类型
    """

    prompt = await read_prompt(prompt_name)
    # ChatPromptTemplate 专门用于聊天模型的提示词模板
    prompt_template = ChatPromptTemplate.from_messages(
        [("system", prompt), ("user", "{query}")]
    )
    chain = prompt_template | llm.with_structured_output(
        output_schema, method="json_mode"
    )
    return await chain.ainvoke({"query": query})


async def ainvoke_json(prompt_name: str, query: str, **kwargs: Any):
    """

    prompt_name:提示词文件名
    query: 消息
    kwargs:其他模板参数
    """

    prompt_text = await read_prompt(prompt_name)
    prompt_template = PromptTemplate.from_template(template=prompt_text)
    chain = prompt_template | llm | JsonOutputParser()
    return await chain.ainvoke({"query": query, **kwargs})


async def ainvoke_str(prompt_name: str, query: str, **kwargs: Any):
    """
    prompt_name:提示词文件名
    query: 消息
    kwargs:其他模板参数
    """

    prompt_text = await read_prompt(prompt_name)
    prompt_template = PromptTemplate.from_template(template=prompt_text)
    chain = prompt_template | llm | StrOutputParser()
    return await chain.ainvoke({"query": query, **kwargs})
