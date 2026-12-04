import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal, engine
from app.db.models import UserRow
from app.security import hash_password


def seed_users(session: Session, admin_password: str, viewer_password: str) -> tuple[int, int]:
    if any(not password or len(password) < 12 or len(password) > 1024 for password in (admin_password, viewer_password)):
        raise ValueError("Set both demo passwords to between 12 and 1024 characters.")
    inserted = 0
    skipped = 0
    for username, role, password in (
        ("admin", "admin", admin_password),
        ("viewer", "viewer", viewer_password),
    ):
        if session.scalar(select(UserRow).where(UserRow.username == username)):
            skipped += 1
            continue
        session.add(UserRow(username=username, role=role, hashed_password=hash_password(password), is_active=True))
        inserted += 1
    session.flush()
    return inserted, skipped


def main() -> None:
    admin_password = os.environ.get("DEMO_ADMIN_PASSWORD", "")
    viewer_password = os.environ.get("DEMO_VIEWER_PASSWORD", "")
    if any(not password or len(password) < 12 or len(password) > 1024 for password in (admin_password, viewer_password)):
        raise SystemExit("Set DEMO_ADMIN_PASSWORD and DEMO_VIEWER_PASSWORD locally in .env (12-1024 characters).")
    UserRow.__table__.create(bind=engine, checkfirst=True)
    with SessionLocal.begin() as session:
        inserted, skipped = seed_users(session, admin_password, viewer_password)
    print(f"Inserted {inserted} demo users; skipped {skipped} existing users.")


if __name__ == "__main__":
    main()