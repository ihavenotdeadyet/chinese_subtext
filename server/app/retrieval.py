# -*- coding: utf-8 -*-
import json
from concurrent.futures import ThreadPoolExecutor
from app import config
from app import llm

_cached = {}


def load_cards():
    with open(config.CORPUS, encoding="utf-8") as f:
        return json.load(f)


def _card_text(card):
    dialogue = "\n".join(["%s：%s" % (t["speaker"], t["text"]) for t in card["dialogue"]])
    return ("场景：%s，人物关系：%s，目标短语：%s，意图：%s，备选表达：%s\n对话：\n%s"
            % (card["scene"], card["relation"], card["target_phrase"],
               card["intent"], card["alternative"], dialogue))


_SCORE_PROMPT = ("你现在是打分器，只输出 0-100 之间的整数，不要多余文字。\n"
                 "用户提问：{query}\n待判断卡片内容：\n{card}\n"
                 "判断这条卡片和用户提问的语义相关程度：\n"
                 "100=完全匹配语境，0=完全无关\n只返回数字！")


def score_one(query, card):
    text = _card_text(card)
    key = (query, text)
    if key in _cached:
        return _cached[key]
    try:
        content = llm.chat([{"role": "user", "content": _SCORE_PROMPT.format(query=query, card=text)}],
                           temperature=0.1)
        try:
            score = int(content)
        except Exception:
            score = 0
        res = (score, card, None)
    except Exception as e:
        res = (0, card, str(e))
    _cached[key] = res
    return res


def retrieve_top_k(query, k=3, concurrency=8):
    if not llm.has_key():
        raise RuntimeError("未配置模型密钥，无法打分：请在 <server>/.env 填写 BUPT_API_KEY 等")
    cards = load_cards()
    results = []
    with ThreadPoolExecutor(max_workers=concurrency) as ex:
        futures = [ex.submit(score_one, query, c) for c in cards]
        for fut in futures:
            results.append(fut.result())
    results.sort(key=lambda r: r[0], reverse=True)
    top = []
    for score, card, err in results[:k]:
        top.append({"score": score, "id": card["id"],
                    "scene": card["scene"], "relation": card["relation"],
                    "target_phrase": card["target_phrase"],
                    "target_speaker": card["target_speaker"],
                    "core_word": card["core_word"], "device": card["device"],
                    "source": card["source"], "dialogue": card["dialogue"],
                    "decoded": {"literal": card["literal"], "intent": card["intent"],
                                "emotion": card["emotion"], "alternative": card["alternative"]},
                    "error": err})
    return top, len(cards)
