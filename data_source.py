import os
import asyncio
from typing import List
import pandas as pd
import aiohttp

def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()

class DataSource:
    async def fetch_latest(self) -> List[float]:
        raise NotImplementedError
    def describe(self) -> str:
        return "Generic DataSource"

class CSVFileSource(DataSource):
    def __init__(self, url_or_path: str):
        self.url_or_path = url_or_path

    async def fetch_latest(self) -> List[float]:
        try:
            if self.url_or_path.startswith("http"):
                async with aiohttp.ClientSession() as sess:
                    async with sess.get(self.url_or_path, timeout=6) as r:
                        text = await r.text()
                from io import StringIO
                df = pd.read_csv(StringIO(text))
            else:
                df = pd.read_csv(self.url_or_path)
            return [float(x) for x in df["multiplier"].tolist()][-400:]
        except Exception:
            return []

    def describe(self) -> str:
        return f"CSVFileSource({self.url_or_path})"

class JSONEndpointSource(DataSource):
    def __init__(self, url: str):
        self.url = url

    async def fetch_latest(self) -> List[float]:
        try:
            async with aiohttp.ClientSession() as sess:
                async with sess.get(self.url, timeout=6) as r:
                    js = await r.json()
            if isinstance(js, dict) and "multipliers" in js:
                arr = js["multipliers"]
            else:
                arr = js
            return [float(x) for x in arr][-400:]
        except Exception:
            return []

    def describe(self) -> str:
        return f"JSONEndpointSource({self.url})"

class RandomWalkSource(DataSource):
    def __init__(self):
        self.last = 1.5

    async def fetch_latest(self) -> List[float]:
        import random
        # Ține o fereastră glisantă simulată (400 valori)
        n_new = 5  # „cad” 5 rezultate noi / fetch
        try:
            self.window
        except AttributeError:
            self.window = []

        for _ in range(n_new):
            drift = 0.005
            shock = random.gauss(0, 0.12)
            v = max(1.0, self.last * (1 + drift + shock))
            if random.random() < 0.02:
                v *= random.choice([5, 8, 12, 20, 50, 100])
            self.last = v
            self.window.append(v)

        self.window = self.window[-400:]
        return list(self.window)

    def describe(self) -> str:
        return "RandomWalkSource(mock)"

def build_data_source() -> DataSource:
    kind = _env("DATA_SOURCE_KIND", "random").lower()
    if kind == "csv":
        return CSVFileSource(_env("DATA_SOURCE_URL", "multipliers.csv"))
    if kind == "json":
        return JSONEndpointSource(_env("DATA_SOURCE_URL", ""))
    return RandomWalkSource()
