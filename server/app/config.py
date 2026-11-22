# -*- coding: utf-8 -*-
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # server/
APP = os.path.join(ROOT, "app")
DATA = os.path.join(APP, "data")
STATIC = os.path.join(ROOT, "static")
CORPUS = os.path.join(DATA, "corpus_v3.json")
V2 = os.path.join(DATA, "v3", "src", "corpus_v2.json")
ANNOT_V2 = os.path.join(DATA, "v3", "annot_v2.json")
ENV = os.path.join(ROOT, ".env")
