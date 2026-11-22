# -*- coding: utf-8 -*-
import os
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app import config
from app import llm
from app import verify as verify_mod
from app import retrieval
from app.decode import decode as do_decode

app = FastAPI(title="chinese_subtext 后端调试台", version="0.1.0", description="检索 + 解码 + 语料浏览 + 校验")


class QueryBody(BaseModel):
    query: str
    k: int = 3


class DecodeBody(BaseModel):
    query: str
    k: int = 3


@app.get("/")
def index():
    return FileResponse(os.path.join(config.STATIC, "index.html"))


@app.get("/api/meta")
def meta():
    cards = retrieval.load_cards()
    return {
        "entries": len(cards),
        "llm": llm.availability(),
        "scenes": sorted({c["scene"] for c in cards}),
        "devices": sorted({c["device"] for c in cards}),
        "target_speakers": sorted({c["target_speaker"] for c in cards}),
        "sources": sorted({c["source"].split("#")[0] for c in cards}),
    }


@app.get("/api/corpus")
def list_corpus(q: Optional[str] = None, scene: Optional[str] = None,
                device: Optional[str] = None, target_speaker: Optional[str] = None,
                source: Optional[str] = None, page: int = 1, size: int = 20):
    cards = retrieval.load_cards()

    def match(c):
        if q:
            hay = (c["target_phrase"] + c["core_word"] + c["intent"] + c["scene"]
                   + c["relation"] + "".join(t["text"] for t in c["dialogue"]))
            if q not in hay:
                return False
        if scene and c["scene"] != scene:
            return False
        if device and c["device"] != device:
            return False
        if target_speaker and c["target_speaker"] != target_speaker:
            return False
        if source and not c["source"].startswith(source + "#"):
            return False
        return True

    filtered = [c for c in cards if match(c)]
    total = len(filtered)
    start = (page - 1) * size
    items = [{"id": c["id"], "scene": c["scene"], "relation": c["relation"],
              "target_phrase": c["target_phrase"], "target_speaker": c["target_speaker"],
              "core_word": c["core_word"], "device": c["device"], "source": c["source"],
              "intent": c["intent"], "emotion": c["emotion"], "literal": c["literal"],
              "alternative": c["alternative"], "dialogue": c["dialogue"]}
             for c in filtered[start:start + size]]
    return {"total": total, "page": page, "size": size, "pages": (total + size - 1) // size, "items": items}


@app.get("/api/corpus/{cid}")
def detail(cid: int):
    for c in retrieval.load_cards():
        if c["id"] == cid:
            return c
    raise HTTPException(404, "无此 id: %d" % cid)


@app.get("/api/stats")
def stats():
    return verify_mod.run()["stats"]


@app.post("/api/retrieve")
def api_retrieve(body: QueryBody):
    try:
        top, total = retrieval.retrieve_top_k(body.query, k=body.k)
        return {"query": body.query, "total_scored": total, "top": top, "llm": llm.availability()}
    except RuntimeError as e:
        raise HTTPException(503, str(e))


@app.post("/api/decode")
def api_decode(body: DecodeBody):
    try:
        return do_decode(body.query, k=body.k)
    except RuntimeError as e:
        raise HTTPException(503, str(e))


@app.get("/api/verify")
def api_verify():
    return verify_mod.run()
