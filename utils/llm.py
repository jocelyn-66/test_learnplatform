import os
from langchain_openai import ChatOpenAI

api_key = os.getenv("DASHSCOPE_API_KEY")

chat_model = ChatOpenAI(
    model="qwen3-max",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    # base_url="https://dashscope.aliyuncs.com/compatible-mode/v",
    api_key=api_key
)

deepseek_model = ChatOpenAI(
    model="deepseek-v3.2",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    api_key=api_key
)

image_model = ChatOpenAI(
    model=os.getenv("DASHSCOPE_IMAGE_MODEL", "wan2.7-image"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    api_key=api_key
)
