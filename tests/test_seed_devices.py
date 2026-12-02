from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.database import Base
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService
from scripts.seed_devices import DEMO_DEVICES, seed_devices


def test_seed_devices_is_idempotent_and_preserves_existing_device(tmp_path) -> None:
    engine = create_engine(
        f"sqlite:///{tmp_path / 'seed-test.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)

    with Session(engine) as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        original = service.register(
            DeviceCreate(
                name="Original device",
                device_type="server",
                ip_address="192.168.1.99",
                status="online",
            )
        )

        first_run = seed_devices(session)
        session.flush()
        second_run = seed_devices(session)
        devices = service.list()

    engine.dispose()

    assert len(DEMO_DEVICES) == 15
    assert first_run == (15, 0)
    assert second_run == (0, 15)
    assert len(devices) == 16
    assert next(device for device in devices if device.device_id == original.device_id) == original
    assert {device.name for device in devices} >= {
        row["name"] for row in DEMO_DEVICES
    }
    assert sum(device.status == "online" for device in devices) == 12
    assert sum(device.status == "offline" for device in devices) == 4