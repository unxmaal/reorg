import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, Field, ValidationError, field_validator


class Relation(BaseModel):
    ref: str
    kind: Literal["duplicates", "extends", "conflicts"]
    note: str


class Idea(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9-]{3,60}$")
    title: str
    designs: list[Annotated[int, Field(ge=1)]] = Field(min_length=1)
    original_does: str
    proposal: str
    why_better: str
    adoption_cost: Literal["S", "M", "L"]
    risk: str
    evidence: list[str] = Field(min_length=1)
    related: list[Relation]

    @field_validator("designs")
    @classmethod
    def _unique_designs(cls, v: list[int]) -> list[int]:
        if len(set(v)) != len(v):
            raise ValueError("designs must be unique")
        return v


class DesignShape(BaseModel):
    design: int = Field(ge=1)
    shape: str


class Architecture(BaseModel):
    original: str
    designs: list[DesignShape] = Field(min_length=1)
    verdict: Literal["rebuild", "migrate", "keep"]
    why: str


class IdeaList(BaseModel):
    architecture: Architecture
    ideas: list[Idea] = Field(max_length=30)

    @field_validator("ideas")
    @classmethod
    def _unique_ids(cls, v: list[Idea]) -> list[Idea]:
        ids = [i.id for i in v]
        if len(set(ids)) != len(ids):
            raise ValueError("idea ids must be unique")
        return v


class SchemaError(Exception):
    pass


def load[T: BaseModel](path: Path, model: type[T]) -> T:
    try:
        return model.model_validate_json(Path(path).read_text())
    except (ValidationError, json.JSONDecodeError, OSError) as e:
        first = e.errors()[0] if isinstance(e, ValidationError) else e
        raise SchemaError(f"{path}: {first}") from e
