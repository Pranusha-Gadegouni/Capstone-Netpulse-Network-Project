import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = ROOT / "netpulse.db"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, sessionmaker

DEMO_PREFIX = "DEMO-HO7:"
DEMO_ALERTS = (
    ("DEMO-HO7: Packet loss detected", 60),
    ("DEMO-HO7: Interface errors increasing", 30),
    ("DEMO-HO7: Link instability persists", 15),
    ("DEMO-HO7: Connectivity probe missed", 5),
)


def verify_alert_schema(database_path: Path) -> None:
    if not database_path.is_file():
        raise FileNotFoundError(f"SQLite database not found: {database_path}")
    with sqlite3.connect(database_path) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        required = {"devices", "alerts"}
        if not required.issubset(tables):
            raise RuntimeError(
                f"Expected existing devices and alerts tables; found {sorted(tables)}."
            )
        alert_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(alerts)")
        }
        device_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(devices)")
        }
        if not {"id", "device_id", "message", "timestamp"}.issubset(alert_columns):
            raise RuntimeError("The alerts table does not match the supported schema.")
        if not {"device_id", "name", "device_type", "status"}.issubset(device_columns):
            raise RuntimeError("The devices table does not match the supported schema.")


def backup_database(database_path: Path, backup_dir: Path) -> Path:
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup_path = backup_dir / (
        f"netpulse-before-hands-on-7-alerts-{datetime.now().strftime('%Y%m%d-%H%M%S-%f')}.db"
    )
    with sqlite3.connect(database_path) as source, sqlite3.connect(backup_path) as backup:
        source.backup(backup)
    return backup_path


def seed_demo_alerts(session: Session) -> tuple[int, int]:
    from app.db.models import AlertRow, DeviceRow

    primary_device = session.scalar(
        select(DeviceRow)
        .where(DeviceRow.device_type == "router")
        .order_by(DeviceRow.name, DeviceRow.device_id)
    )
    if primary_device is None:
        primary_device = session.scalar(
            select(DeviceRow).order_by(
                DeviceRow.device_type, DeviceRow.name, DeviceRow.device_id
            )
        )
    if primary_device is None:
        raise RuntimeError("No existing devices are available to reference.")

    targets = [primary_device, primary_device]
    targets.extend(
        session.scalars(
            select(DeviceRow)
            .where(DeviceRow.device_id != primary_device.device_id)
            .order_by(DeviceRow.device_type, DeviceRow.name, DeviceRow.device_id)
            .limit(2)
        ).all()
    )
    existing = {
        (row.device_id, row.message)
        for row in session.scalars(
            select(AlertRow).where(AlertRow.message.like(f"{DEMO_PREFIX}%"))
        )
    }
    inserted = 0
    skipped = 0
    now = datetime.now(timezone.utc)
    for (message, minutes_ago), device in zip(
        DEMO_ALERTS[: len(targets)], targets, strict=True
    ):
        key = (device.device_id, message)
        if key in existing:
            skipped += 1
            continue
        session.add(
            AlertRow(
                device_id=device.device_id,
                message=message,
                timestamp=now - timedelta(minutes=minutes_ago),
            )
        )
        existing.add(key)
        inserted += 1
    session.flush()
    return inserted, skipped


def cleanup_demo_alerts(session: Session) -> int:
    from app.db.models import AlertRow

    result = session.execute(
        delete(AlertRow).where(AlertRow.message.like(f"{DEMO_PREFIX}%"))
    )
    return result.rowcount or 0


def run(database_path: Path, backup_dir: Path, *, cleanup: bool = False) -> None:
    verify_alert_schema(database_path)
    backup_path = backup_database(database_path, backup_dir)

    from app.db.models import AlertRow
    from sqlalchemy import create_engine

    database_engine = create_engine(f"sqlite:///{database_path.as_posix()}")
    session_factory = sessionmaker(bind=database_engine, expire_on_commit=False)
    try:
        with session_factory.begin() as session:
            if cleanup:
                removed = cleanup_demo_alerts(session)
                print(f"Removed {removed} marked demo alerts.")
            else:
                inserted, skipped = seed_demo_alerts(session)
                total = session.scalar(select(func.count(AlertRow.id)))
                print(
                    f"Inserted {inserted} demo alerts; skipped {skipped} existing; "
                    f"total alerts now {total}."
                )
    finally:
        database_engine.dispose()
    print(f"Database backup: {backup_path}")
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Back up NetPulse SQLite and seed or remove marked Hands-on 7 alerts."
    )
    parser.add_argument(
        "--database",
        type=Path,
        default=DATABASE_PATH,
        help="Existing NetPulse SQLite database (default: repository netpulse.db)",
    )
    parser.add_argument(
        "--backup-dir",
        type=Path,
        default=ROOT / "local-backups",
        help="Directory for a SQLite backup made before the write",
    )
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="Remove only alerts whose message starts with DEMO-HO7:",
    )
    args = parser.parse_args()
    run(args.database, args.backup_dir, cleanup=args.cleanup)


if __name__ == "__main__":
    main()
