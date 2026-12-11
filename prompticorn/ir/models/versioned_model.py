"""Base class giving every IR model an explicit ``ir_version``."""

from pydantic import BaseModel, ConfigDict, Field, field_validator

from prompticorn.ir.versioning.ir_version import IRVersion


class VersionedModel(BaseModel):
    """Base for all IR models.

    ``ir_version`` is always present on serialised IR. Content that omits it is
    v1.0 by definition, so the default is "1.0". Extra fields are kept (not
    discarded); the loaders decide, per the compatibility policy, whether
    unknown fields are acceptable at all.
    """

    model_config = ConfigDict(frozen=True, extra="allow")

    ir_version: str = Field(default="1.0", description="Agent IR schema version (MAJOR.MINOR)")

    @field_validator("ir_version", mode="before")
    @classmethod
    def _normalise_ir_version(cls, value: object) -> str:
        return str(IRVersion.parse(value))
