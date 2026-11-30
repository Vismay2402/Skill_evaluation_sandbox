from dataclasses import dataclass
import os

@dataclass(frozen=True)
class Config:
    table_name: str

def load() -> Config:
    try:
        return Config(table_name=os.environ["TABLE_NAME"])
    except KeyError as missing:
        raise RuntimeError(f"Missing required environment variable: {missing}") from None
