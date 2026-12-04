from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import UUID

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, func, inspect, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.schema import CreateTable

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from app.main import create_app
from scripts.seed_demo_alerts import (
    DEMO_PREFIX,
    backup_database,
    cleanup_demo_alerts,
    seed_demo_alerts,
    verify_alert_schema,
)


@contextmanager
def make_session(tmp_path) -> Generator[tuple[Session, Engine], None, None]:
    engine = create_engine(f"sqlite:///{tmp_path / 'alerts-test.db'}")
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = factory()
    session.add_all(
        [
            DeviceRow(
                device_id=UUID("11111111-1111-4111-8111-111111111111"),
                name="RTR-101",
                device_type="router",
                ip_address="192.0.2.1",
                status="online",
            ),
            DeviceRow(
                device_id=UUID("22222222-2222-4222-8222-222222222222"),
                name="RTR-102",
                device_type="router",
                ip_address="192.0.2.2",
                status="offline",
            ),
            DeviceRow(
                device_id=UUID("33333333-3333-4333-8333-333333333333"),
                name="SW-101",
                device_type="switch",
                ip_address="192.0.2.3",
                status="online",
            ),
        ]
    )
    session.commit()
    try:
        yield session, engine
    finally:
        session.close()
        engine.dispose()


def test_demo_alert_seed_is_repeatable_and_creates_repeat_device(tmp_path) -> None:
    with make_session(tmp_path) as (session, _engine):
        assert seed_demo_alerts(session) == (4, 0)
        assert seed_demo_alerts(session) == (0, 4)
        alerts = session.scalars(
            select(AlertRow).where(AlertRow.message.like(f"{DEMO_PREFIX}%"))
        ).all()
        assert len(alerts) == 4
        counts = session.execute(
            select(AlertRow.device_id, func.count(AlertRow.id))
            .group_by(AlertRow.device_id)
        ).all()
        assert sorted(count for _device_id, count in counts) == [1, 1, 2]


def test_cleanup_removes_only_marked_demo_alerts(tmp_path) -> None:
    with make_session(tmp_path) as (session, _engine):
        device_id = session.scalar(select(DeviceRow.device_id).limit(1))
        session.add(
            AlertRow(
                device_id=device_id,
                message="Existing operational alert",
                timestamp=datetime(2026, 12, 1, tzinfo=timezone.utc),
            )
        )
        seed_demo_alerts(session)
        session.commit()

        assert cleanup_demo_alerts(session) == 4
        session.commit()
        messages = session.scalars(select(AlertRow.message)).all()
        assert messages == ["Existing operational alert"]


def test_backup_is_a_valid_copy_and_schema_is_checked_first(tmp_path) -> None:
    with make_session(tmp_path) as (_session, _engine):
        database_path = tmp_path / "alerts-test.db"
        backup_path = backup_database(database_path, tmp_path / "backups")
        verify_alert_schema(backup_path)

        backup_engine = create_engine(f"sqlite:///{backup_path}")
        try:
            with backup_engine.connect() as connection:
                assert connection.scalar(
                    select(func.count()).select_from(DeviceRow)
                ) == 3
        finally:
            backup_engine.dispose()

    invalid_database = tmp_path / "no-alerts.db"
    invalid_database.touch()
    with pytest.raises(RuntimeError, match="devices and alerts tables"):
        verify_alert_schema(invalid_database)


def test_app_startup_adds_indexes_to_existing_alert_table(tmp_path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'existing-schema.db'}")
    with engine.begin() as connection:
        connection.execute(CreateTable(DeviceRow.__table__))
        connection.execute(CreateTable(AlertRow.__table__))

    app = create_app(database_engine=engine)
    with TestClient(app):
        indexes = {index["name"] for index in inspect(engine).get_indexes("alerts")}

    engine.dispose()
    assert indexes >= {"ix_alerts_device_id", "ix_alerts_timestamp_id"}
