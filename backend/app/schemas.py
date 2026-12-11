"""Pydantic request and response models.

One pair per entity in the approved data model, plus the placeholder every
generated route returns until it has been implemented. Every model is an ApiModel,
so its JSON uses camelCase names (app/api_model.py).
"""

from app.api_model import ApiModel


class StubResponse(ApiModel):
    """What a generated route returns until someone implements it.

    A stub that returns a typed body rather than raising keeps the service
    startable and its OpenAPI document complete, so the frontend can be built
    against the agreed shape while the handlers are still being written.
    """

    endpoint: str
    status: str = "not_implemented"
    detail: str = "Scaffolded from the approved API spec; no behaviour yet."


class UserCreate(ApiModel):
    email: str
    role: str


class UserRead(ApiModel):
    id: str
    email: str
    role: str


class IngestResponse(ApiModel):
    """What POST /personas/{id}/ingest returns once the pipeline is enqueued."""

    job_id: str
    status: str


class SkippedResourceCount(ApiModel):
    """One unsupported FHIR resource type found in the bundle, and how many entries of it."""

    resource_type: str
    count: int


class IngestSummaryResponse(ApiModel):
    """What GET /personas/{id}/ingest-summary returns: counts by resource type, the
    unsupported resources skipped, and record- vs claim-sourced entries counted
    separately.
    """

    by_resource_type: dict[str, int]
    skipped: list[SkippedResourceCount]
    record_count: int
    claim_count: int
