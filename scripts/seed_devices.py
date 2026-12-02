from pathlib import Path
import sys

from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import app.db.models
from app.db.database import Base, SessionLocal, engine
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService

DEMO_DEVICES: tuple[dict[str, str], ...] = (
    {"name": "Cisco-Core-Router-01", "device_type": "router", "ip_address": "192.168.60.11", "status": "online"},
    {"name": "Branch-Router-02", "device_type": "router", "ip_address": "192.168.60.12", "status": "offline"},
    {"name": "Office-Router-03", "device_type": "router", "ip_address": "192.168.60.13", "status": "online"},
    {"name": "Edge-Router-04", "device_type": "router", "ip_address": "192.168.60.14", "status": "online"},
    {"name": "Lab-Router-05", "device_type": "router", "ip_address": "192.168.60.15", "status": "offline"},
    {"name": "Cisco-Edge-Switch-01", "device_type": "switch", "ip_address": "10.20.60.21", "status": "online"},
    {"name": "Floor-Switch-02", "device_type": "switch", "ip_address": "10.20.60.22", "status": "online"},
    {"name": "Branch-Switch-03", "device_type": "switch", "ip_address": "10.20.60.23", "status": "offline"},
    {"name": "Lab-Switch-04", "device_type": "switch", "ip_address": "10.20.60.24", "status": "online"},
    {"name": "Access-Switch-05", "device_type": "switch", "ip_address": "10.20.60.25", "status": "online"},
    {"name": "App-Server-01", "device_type": "server", "ip_address": "172.16.60.31", "status": "online"},
    {"name": "Database-Server-02", "device_type": "server", "ip_address": "172.16.60.32", "status": "online"},
    {"name": "Backup-Server-03", "device_type": "server", "ip_address": "172.16.60.33", "status": "offline"},
    {"name": "File-Server-04", "device_type": "server", "ip_address": "172.16.60.34", "status": "online"},
    {"name": "Monitoring-Server-05", "device_type": "server", "ip_address": "172.16.60.35", "status": "online"},
)


def seed_devices(session: Session) -> tuple[int, int]:
    service = DeviceService(SQLAlchemyDeviceRepository(session))
    existing_ips = {device.ip_address for device in service.list()}
    inserted = 0
    skipped = 0

    for row in DEMO_DEVICES:
        if row["ip_address"] in existing_ips:
            skipped += 1
            continue
        service.register(DeviceCreate(**row))
        existing_ips.add(row["ip_address"])
        inserted += 1

    return inserted, skipped


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal.begin() as session:
        inserted, skipped = seed_devices(session)
    print(f"Inserted {inserted} demo devices; skipped {skipped} existing devices.")


if __name__ == "__main__":
    main()