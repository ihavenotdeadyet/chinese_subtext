# -*- coding: utf-8 -*-
import json
import os
import re
from app import config

SCENES = {"宿舍", "课堂", "自习", "小组", "社团", "校园",
          "职场", "家庭", "恋爱", "朋友", "线上", "消费"}
DEVICES = {"false_agreement", "understatement", "deflection", "over_politeness",
           "self_deprecation", "silence_ending", "ironic_praise",
           "external_excuse", "hedging", "modest_humility", "sincere"}
RELATIONS = {"同宿舍室友", "同学", "同组组员", "同组同事", "上下级", "情侣",
             "夫妻", "父母与子女", "家人", "师生", "朋友", "亲戚",
             "班干部与同学", "社团负责人与成员", "顾客与服务者", "求职者与面试官"}
FIELDS = ["id", "scene", "relation", "dialogue", "target_phrase", "target_speaker",
          "core_word", "literal", "intent", "emotion", "alternative", "device", "source"]
SOURCE_RE = re.compile(r"^(v2|c27|p100)#\d+$")
DROP = " \t\r\n，。！？、；：”“‘’（）()…—～~.,!?;:"


def norm(s):
    return "".join(ch for ch in s if ch not in DROP)


def run(corpus_path=config.CORPUS, v2_path=config.V2, annot_path=config.ANNOT_V2):
    failures = []
    with open(corpus_path, encoding="utf-8") as f:
        data = json.load(f)

    if [x["id"] for x in data] != list(range(1, len(data) + 1)):
        failures.append("id 不是 1..N 连续")

    seen_src = set()
    for x in data:
        tag = "#%d(%s)" % (x["id"], x.get("source", "?"))
        if list(x.keys()) != FIELDS:
            failures.append("%s 字段或顺序不对" % tag)
        if x["scene"] not in SCENES:
            failures.append("%s scene 非法: %s" % (tag, x["scene"]))
        if len(x["dialogue"]) < 2:
            failures.append("%s 对话不足 2 轮" % tag)
        for t in x["dialogue"]:
            if (t["speaker"], t["role"]) not in (("我", "self"), ("对方", "other")):
                failures.append("%s 说话人与角色不匹配: %s/%s" % (tag, t["speaker"], t["role"]))
            if not str(t["text"]).strip():
                failures.append("%s 存在空台词" % tag)
        hit = [t["role"] for t in x["dialogue"] if norm(x["target_phrase"]) in norm(t["text"])]
        if not hit:
            failures.append("%s target 不在对话中: %s" % (tag, x["target_phrase"]))
        elif x["target_speaker"] not in hit:
            failures.append("%s target_speaker=%s 但实际出现在 %s" % (tag, x["target_speaker"], hit))
        if not (x.get("core_word") and len(x["core_word"]) <= 8):
            failures.append("%s core_word 为空或过长" % tag)
        if x["device"] not in DEVICES:
            failures.append("%s device 非法: %s" % (tag, x["device"]))
        if x["relation"] not in RELATIONS:
            failures.append("%s relation 非法: %s" % (tag, x["relation"]))
        for k in ("literal", "intent", "emotion", "alternative"):
            if not str(x[k]).strip():
                failures.append("%s %s 为空" % (tag, k))
        if not str(x["literal"]).strip().endswith((".", "!", "?")):
            failures.append("%s literal 句末缺句号: %s" % (tag, x["literal"]))
        parts = [p for p in x["emotion"].split("、") if p.strip()]
        if not (2 <= len(parts) <= 4):
            failures.append("%s emotion 不是 2–4 个词: %s" % (tag, x["emotion"]))
        if any("。" in p for p in parts):
            failures.append("%s emotion 写成了句子" % tag)
        if not (8 <= len(x["intent"]) <= 70):
            failures.append("%s intent 长度 %d 字，超出 8–70" % (tag, len(x["intent"])))
        if not SOURCE_RE.match(x["source"]):
            failures.append("%s source 格式不对: %s" % (tag, x["source"]))
        if x["source"] in seen_src:
            failures.append("%s source 重复: %s" % (tag, x["source"]))
        seen_src.add(x["source"])

    v2_checked = os.path.exists(v2_path)
    if v2_checked:
        with open(v2_path, encoding="utf-8") as f:
            v2 = json.load(f)
        annot = {}
        if os.path.exists(annot_path):
            with open(annot_path, encoding="utf-8") as f:
                annot = json.load(f)
        by_src = {x["source"]: x for x in data}
        for it in v2:
            src = "v2#%d" % it["id"]
            cur = by_src.get(src)
            if not cur:
                failures.append("v2 有 %d 条没进 v3: %s" % (src, src))
                continue
            a = annot.get(str(it["id"]), {})
            for k in ("target_phrase", "intent", "emotion", "literal", "alternative"):
                if cur[k] != a.get(k, it[k]):
                    failures.append("%s %s 被改" % (src, k))
            if [t["text"] for t in cur["dialogue"]] != [t["text"] for t in it["dialogue"]]:
                failures.append("%s 对话原文被改" % src)

    stats = {
        "entries": len(data),
        "scenes": len({x["scene"] for x in data}),
        "relations": len({x["relation"] for x in data}),
        "core_words": len({x["core_word"] for x in data}),
        "device": {k: sum(1 for x in data if x["device"] == k) for k in sorted(DEVICES)},
        "target_self": sum(1 for x in data if x["target_speaker"] == "self"),
        "target_other": sum(1 for x in data if x["target_speaker"] == "other"),
        "v2_baseline_checked": v2_checked,
    }
    return {"passed": not failures, "entries": len(data),
            "failures": failures, "stats": stats}
