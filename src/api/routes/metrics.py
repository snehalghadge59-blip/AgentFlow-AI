"""System telemetry and executive metrics endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.schemas import SystemMetricsResponse
from src.database.connection import get_db
from src.database.crud import get_system_metrics

router = APIRouter(prefix="/api/v1/metrics", tags=["metrics"])


@router.get(
    "/summary",
    response_model=SystemMetricsResponse,
    summary="Get aggregated system and cost metrics",
)
async def get_metrics_summary(
    db: AsyncSession = Depends(get_db),
) -> SystemMetricsResponse:
    """Retrieve total tasks, token usage, cost, and latency analytics."""
    metrics = await get_system_metrics(db)
    return SystemMetricsResponse(**metrics)
