from fastapi import APIRouter, Depends

from app.dependencies import get_device_service
from app.models import DeviceAnalyticsResponse
from app.services.device_service import DeviceService

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/devices", response_model=DeviceAnalyticsResponse)
def get_device_analytics(
    service: DeviceService = Depends(get_device_service, scope="function"),
) -> DeviceAnalyticsResponse:
    return service.get_analytics()