"""测试用的 LangChain 结构化输出替身，不访问任何真实模型服务。"""

from langchain_core.runnables import RunnableLambda


class FakeStructuredChatModel:
    """只实现 ``with_structured_output`` 的模型替身。

    ``responses`` 可以放：Pydantic 实例、dict、JSON 字符串或异常实例。
    字符串和 dict 会按当前 schema 校验，用来模拟模型不合格输出的场景。
    """

    def __init__(self, responses=()):
        self.responses = list(responses)
        self.structured_calls = []
        self.prompts = []

    def with_structured_output(self, schema, **kwargs):
        self.structured_calls.append({"schema": schema, "kwargs": kwargs})

        def reply(prompt):
            messages = prompt.to_messages() if hasattr(prompt, "to_messages") else prompt
            self.prompts.append(messages)
            if not self.responses:
                raise AssertionError("测试替身没有更多模拟响应。")
            response = self.responses.pop(0)
            if isinstance(response, BaseException):
                raise response
            if isinstance(response, schema):
                return response
            if isinstance(response, str):
                return schema.model_validate_json(response)
            if isinstance(response, dict):
                return schema.model_validate(response)
            return response

        return RunnableLambda(reply)
