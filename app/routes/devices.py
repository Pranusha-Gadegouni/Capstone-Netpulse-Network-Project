from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
import structlog

from app.dependencies import get_device_service
from app.auth import require_admin
from app.models import (
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummaryResponse,
    DeviceType,
    StatusUpdate,
)
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe

router = APIRouter(prefix="/devices", tags=["devices"])
logger = structlog.get_logger(__name__)
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


@router.post(
    "",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "A device with this ID already exists."}},
    dependencies=[Depends(require_admin)],
)
def create_device(
    payload: DeviceCreate,
    service: DeviceService = Depends(get_device_service, scope="function"),
) -> DeviceResponse:
    logger.info("device_registration_requested")
    return service.register(payload)


@router.get("", response_model=list[DeviceResponse])
def list_devices(
    status: DeviceStatus | None = None,
    device_type: DeviceType | None = None,
    search: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=MAX_PAGE_SIZE),
    offset: int | None = Query(default=None, ge=0),
    service: DeviceService = Depends(get_device_service, scope="function"),
) -> list[DeviceResponse]:
    page_limit = limit
    if offset is not None and page_limit is None:
        page_limit = DEFAULT_PAGE_SIZE
    return service.list(
        status=status,
        device_type=device_type,
        search=search,
        limit=page_limit,
        offset=offset or 0,
    )


@router.get("/summary", response_model=DeviceSummaryResponse)
def get_device_summary(
    service: DeviceService = Depends(get_device_service, scope="function"),
) -> DeviceSummaryResponse:
    return service.get_device_summary()


@router.get("/{device_id}/probe")
async def probe_device(
    device_id: UUID,
    service: DeviceService = Depends(get_device_service, scope="function"),
) -> dict[str, str | bool]:
    service.get_device(device_id)
    return await simulate_device_probe(str(device_id))


@router.get(
    "/{device_id}",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found."}},
)
def get_device(
    device_id: UUID,
    service: DeviceService = Depends(get_device_service, scope="function"),
) -> DeviceResponse:
    return service.get_device(device_id)


@router.patch(
    "/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found."}},
    dependencies=[Depends(require_admin)],
)
def update_device_status(
    device_id: UUID,
    payload: StatusUpdate,
    service: DeviceService = Depends(get_device_service, scope="function"),
) -> DeviceResponse:
    return service.update_status(device_id, payload)


