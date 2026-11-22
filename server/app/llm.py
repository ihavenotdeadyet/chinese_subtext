# -*- coding: utf-8 -*-
import os
import requests
from dotenv import load_dotenv
from app import config

load_dotenv(config.ENV)

API_KEY = os.getenv("BUPT_API_KEY", "").strip()
BASE_URL = os.getenv("BUPT_BASE_URL", "").strip().rstrip("/")
CHAT_MODEL = os.getenv("BUPT_CHAT_MODEL", "").strip()
TIMEOUT = 60


def has_key():
    return bool(API_KEY and BASE_URL and CHAT_MODEL)


def chat(messages, temperature=0.1, timeout=TIMEOUT):
    if not has_key():
        raise RuntimeError("未配置模型密钥：请在 <server>/.env 填写 BUPT_API_KEY / BUPT_BASE_URL / BUPT_CHAT_MODEL")
    headers = {"Authorization": "Bearer " + API_KEY, "Content-Type": "application/json"}
    payload = {"model": CHAT_MODEL, "messages": messages, "temperature": temperature}
    resp = requests.post(BASE_URL + "/chat/completions", headers=headers, json=payload, timeout=timeout)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def availability():
    return {"configured": has_key(),
            "base_url": BASE_URL if has_key() else None,
            "model": CHAT_MODEL if has_key() else None}
