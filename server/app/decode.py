# -*- coding: utf-8 -*-
import json
import re
from app import llm
from app import retrieval

_DECODE_PROMPT = (
    "你是一个中文潜台词解码助手。用户给出一句话（可能是对方说的、也可能是我说的），"
    "结合下面检索到的最相关语料卡片作为参考，推断这句话背后的潜台词。\n\n"
    "用户输入：\n{query}\n\n最相关的语料卡片（参考，不一定是目标）：\n{ref}\n\n"
    "请输出严格的 JSON（不要多余文字、不要 markdown 代码块），字段如下：\n"
    '{{"literal": "该句字面英文直译，句末带句号",\n'
    ' "intent": "真实意图，中文，8-70字",\n'
    ' "emotion": "情绪，中文，顿号并列2-4个词",\n'
    ' "alternative": "同一处境下更得体的说法，一句台词",\n'
    ' "device": "潜台词策略，取值见下"}}\n'
    "device 只允许: false_agreement, understatement, deflection, over_politeness, "
    "self_deprecation, silence_ending, ironic_praise, external_excuse, hedging, "
    "modest_humility, sincere（sincere 表示真诚表达、本不需要解码）。"
)


def _extract_json(text):
    try:
        return json.loads(text)
    except Exception:
        i = text.find("{")
        j = text.rfind("}")
        if i == -1 or j <= i:
            raise ValueError("模型输出中未找到有效 JSON")
        return json.loads(text[i:j + 1])


def decode(query, k=3):
    if not llm.has_key():
        raise RuntimeError("未配置模型密钥，无法解码：请在 <server>/.env 填写 BUPT_API_KEY 等")
    top, total = retrieval.retrieve_top_k(query, k=k)
    ref_lines = []
    for t in top:
        dlg = " / ".join(x["speaker"] + "：" + x["text"] for x in t["dialogue"])
        ref_lines.append("#%d [%s] %s（%s）\n  对话：%s"
                         % (t["id"], t["scene"], t["target_phrase"], t["device"], dlg))
    ref = "\n\n".join(ref_lines) if ref_lines else "（无）"
    content = llm.chat([{"role": "user",
                         "content": _DECODE_PROMPT.format(query=query, ref=ref)}],
                       temperature=0.3)
    result = _extract_json(content)
    return {"retrieved": top, "result": result}
