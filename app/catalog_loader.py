import json
from functools import lru_cache


@lru_cache(maxsize=1)
def load_catalog():
    with open("data/shl_catalog.json", "r", encoding="utf-8") as file:
        return json.load(file)