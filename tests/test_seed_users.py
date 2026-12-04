import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import UserRow
from app.security import verify_password
from scripts.seed_users import seed_users


def test_seed_users_is_idempotent_and_preserves_accounts(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'seed-users.db'}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        assert seed_users(session, "admin-test-password", "viewer-test-password") == (2, 0)
        users = session.scalars(select(UserRow).order_by(UserRow.username)).all()
        hashes = [user.hashed_password for user in users]
        assert [(user.username, user.role, user.is_active) for user in users] == [("admin", "admin", True), ("viewer", "viewer", True)]
        assert verify_password("admin-test-password", hashes[0])
        assert verify_password("viewer-test-password", hashes[1])
        assert seed_users(session, "different-admin-password", "different-viewer-password") == (0, 2)
        assert [user.hashed_password for user in users] == hashes
        assert len(session.scalars(select(UserRow)).all()) == 2
    engine.dispose()


def test_seed_rejects_missing_or_short_passwords_before_writing(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'invalid-seed.db'}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        with pytest.raises(ValueError):
            seed_users(session, "admin-test-password", "short")
        assert session.scalars(select(UserRow)).all() == []
    engine.dispose()