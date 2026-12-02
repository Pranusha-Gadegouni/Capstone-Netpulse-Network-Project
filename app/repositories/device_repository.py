from uuid import UUID

from app.models import AlertResponse, DeviceResponse, DeviceStatus, DeviceType


class InMemoryDeviceRepository:
    def __init__(self) -> None:
        self._devices: dict[UUID, DeviceResponse] = {}
        self._alerts: list[AlertResponse] = []

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        self._devices[device.device_id] = device.model_copy(deep=True)
        return self._devices[device.device_id].model_copy(deep=True)

    def list_devices(
        self,
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[DeviceResponse]:
        devices = sorted(
            self._devices.values(), key=lambda device: str(device.device_id)
        )
        if status is not None:
            devices = [device for device in devices if device.status == status]
        if device_type is not None:
            devices = [
                device for device in devices if device.device_type == device_type
            ]
        if search and search.strip():
            search_term = search.strip().casefold()
            devices = [
                device
                for device in devices
                if any(
                    search_term in value.casefold()
                    for value in (device.name, device.device_type, device.ip_address)
                )
            ]
        devices = devices[offset:]
        if limit is not None:
            devices = devices[:limit]
        return [device.model_copy(deep=True) for device in devices]

    def get_device(self, device_id: UUID) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        return device.model_copy(deep=True) if device is not None else None

    def update_status(
        self, device_id: UUID, status: DeviceStatus
    ) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        if device is None:
            return None

        updated_device = DeviceResponse.model_validate(
            {**device.model_dump(), "status": status}
        )
        self._devices[device_id] = updated_device
        return updated_device.model_copy(deep=True)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        stored_alert = alert.model_copy(deep=True)
        self._alerts.append(stored_alert)
        return stored_alert.model_copy(deep=True)

    def list_alerts(self, device_id: UUID | None = None) -> list[AlertResponse]:
        alerts = (
            alert for alert in self._alerts
            if device_id is None or alert.device_id == device_id
        )
        return [alert.model_copy(deep=True) for alert in alerts]

    def delete_device(self, device_id: UUID) -> DeviceResponse | None:
        device = self._devices.pop(device_id, None)
        return device.model_copy(deep=True) if device is not None else None
