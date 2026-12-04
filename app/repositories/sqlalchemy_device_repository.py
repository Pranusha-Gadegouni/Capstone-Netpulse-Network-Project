from datetime import timezone
from uuid import UUID

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import (
    AlertResponse,
    DeviceAlertCount,
    DeviceAnalyticsResponse,
    DeviceResponse,
    DeviceStatus,
    DeviceType,
    DeviceTypeAnalytics,
    LatestAlertAnalytics,
)


class SQLAlchemyDeviceRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    @staticmethod
    def _to_device(row: DeviceRow) -> DeviceResponse:
        return DeviceResponse(
            device_id=row.device_id,
            name=row.name,
            device_type=row.device_type,
            ip_address=row.ip_address,
            status=row.status,
        )

    @staticmethod
    def _to_alert(row: AlertRow) -> AlertResponse:
        timestamp = row.timestamp
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        return AlertResponse(
            device_id=row.device_id,
            message=row.message,
            timestamp=timestamp,
        )

    def get_analytics(self) -> DeviceAnalyticsResponse:
        totals = self.session.execute(
            select(
                func.count(DeviceRow.device_id),
                func.coalesce(
                    func.sum(case((DeviceRow.status == "online", 1), else_=0)), 0
                ),
                func.coalesce(
                    func.sum(case((DeviceRow.status == "offline", 1), else_=0)), 0
                ),
            )
        ).one()

        grouped_devices = self.session.execute(
            select(
                DeviceRow.device_type,
                func.count(DeviceRow.device_id).label("total_count"),
                func.sum(case((DeviceRow.status == "online", 1), else_=0)).label(
                    "online_count"
                ),
                func.sum(case((DeviceRow.status == "offline", 1), else_=0)).label(
                    "offline_count"
                ),
            )
            .where(
                and_(
                    or_(
                        DeviceRow.device_type == "router",
                        DeviceRow.device_type == "switch",
                        DeviceRow.device_type == "server",
                    ),
                    or_(DeviceRow.status == "online", DeviceRow.status == "offline"),
                )
            )
            .group_by(DeviceRow.device_type)
            .order_by(
                case(
                    (DeviceRow.device_type == "router", 0),
                    (DeviceRow.device_type == "switch", 1),
                    else_=2,
                )
            )
        ).all()

        alert_counts_statement = (
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                DeviceRow.device_type,
                DeviceRow.status,
                func.count(AlertRow.id).label("alert_count"),
            )
            .select_from(DeviceRow)
            .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(
                DeviceRow.device_id,
                DeviceRow.name,
                DeviceRow.device_type,
                DeviceRow.status,
            )
            .order_by(DeviceRow.name, DeviceRow.device_id)
        )
        alerts_per_device = [
            DeviceAlertCount(
                device_id=row.device_id,
                device_name=row.name,
                device_type=row.device_type,
                status=row.status,
                alert_count=row.alert_count,
            )
            for row in self.session.execute(alert_counts_statement)
        ]

        repeated_alerts = self.session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                DeviceRow.device_type,
                DeviceRow.status,
                func.count(AlertRow.id).label("alert_count"),
            )
            .select_from(DeviceRow)
            .join(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(
                DeviceRow.device_id,
                DeviceRow.name,
                DeviceRow.device_type,
                DeviceRow.status,
            )
            .having(func.count(AlertRow.id) > 1)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.name)
        ).all()

        latest_alert_ids = (
            select(AlertRow.id)
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
            .limit(10)
            .subquery()
        )
        latest_alert_rows = self.session.execute(
            select(
                AlertRow.id,
                AlertRow.device_id,
                DeviceRow.name,
                AlertRow.message,
                AlertRow.timestamp,
            )
            .outerjoin(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
            .where(AlertRow.id.in_(select(latest_alert_ids.c.id)))
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
        ).all()

        latest_alerts = []
        for row in latest_alert_rows:
            timestamp = row.timestamp
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            latest_alerts.append(
                LatestAlertAnalytics(
                    id=row.id,
                    device_id=row.device_id,
                    device_name=row.name,
                    message=row.message,
                    timestamp=timestamp,
                )
            )

        return DeviceAnalyticsResponse(
            total_devices=totals[0],
            online_count=totals[1],
            offline_count=totals[2],
            devices_by_type=[
                DeviceTypeAnalytics(
                    device_type=row.device_type,
                    total_count=row.total_count,
                    online_count=row.online_count,
                    offline_count=row.offline_count,
                )
                for row in grouped_devices
            ],
            total_alerts=self.session.scalar(select(func.count(AlertRow.id))) or 0,
            alerts_per_device=alerts_per_device,
            repeated_alert_devices=[
                DeviceAlertCount(
                    device_id=row.device_id,
                    device_name=row.name,
                    device_type=row.device_type,
                    status=row.status,
                    alert_count=row.alert_count,
                )
                for row in repeated_alerts
            ],
            latest_alerts=latest_alerts,
        )

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        row = DeviceRow(
            device_id=device.device_id,
            name=device.name,
            device_type=device.device_type,
            ip_address=device.ip_address,
            status=device.status,
        )
        self.session.add(row)
        return self._to_device(row)

    def list_devices(
        self,
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[DeviceResponse]:
        statement = select(DeviceRow)
        if status is not None:
            statement = statement.where(DeviceRow.status == status)
        if device_type is not None:
            statement = statement.where(DeviceRow.device_type == device_type)
        if search and search.strip():
            pattern = f"%{search.strip()}%"
            statement = statement.where(
                or_(
                    DeviceRow.name.ilike(pattern),
                    DeviceRow.device_type.ilike(pattern),
                    DeviceRow.ip_address.ilike(pattern),
                )
            )
        statement = statement.order_by(DeviceRow.device_id)
        if limit is not None:
            statement = statement.limit(limit)
        if offset:
            statement = statement.offset(offset)
        rows = self.session.scalars(statement).all()
        return [self._to_device(row) for row in rows]

    def get_device(self, device_id: UUID) -> DeviceResponse | None:
        row = self.session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        return self._to_device(row) if row is not None else None

    def update_status(
        self, device_id: UUID, status: DeviceStatus
    ) -> DeviceResponse | None:
        row = self.session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        if row is None:
            return None

        row.status = status
        return self._to_device(row)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        row = AlertRow(
            device_id=alert.device_id,
            message=alert.message,
            timestamp=alert.timestamp,
        )
        self.session.add(row)
        return self._to_alert(row)

    def list_alerts(self, device_id: UUID | None = None) -> list[AlertResponse]:
        statement = select(AlertRow).order_by(AlertRow.id)
        if device_id is not None:
            statement = statement.where(AlertRow.device_id == device_id)
        rows = self.session.scalars(statement).all()
        return [self._to_alert(row) for row in rows]

    def delete_device(self, device_id: UUID) -> DeviceResponse | None:
        row = self.session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        if row is None:
            return None

        device = self._to_device(row)
        self.session.delete(row)
        return device