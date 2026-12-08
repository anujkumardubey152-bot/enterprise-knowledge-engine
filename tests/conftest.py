import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import config


@pytest.fixture(scope="session")
def engine():
    if not (config.ART / "chunks.jsonl").exists():
        from src.ingest.build import build
        build()
    from src.retrieve.engine import Engine
    return Engine()
