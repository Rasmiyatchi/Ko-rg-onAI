from __future__ import annotations

import logging
import sys

from app.config import get_settings
from app.db import session_factory
from app.models.user import ROLE_ADMIN, ROLE_SUPERADMIN
from app.seed import create_admin, seed_core, seed_demo, seed_dev_users


def main(argv: list[str]) -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    db = session_factory()()
    try:
        if len(argv) >= 2 and argv[0] in ("create-admin", "create-superadmin"):
            role = ROLE_SUPERADMIN if argv[0] == "create-superadmin" else ROLE_ADMIN
            u = create_admin(db, argv[1], role)
            print(f"{role} ready: user id={u.id} ({u.email}). Log in with this e-mail; the code arrives by mail.")
            return
        seed_core(db)
        s = get_settings()
        if s.env == "dev":
            seed_dev_users(db)
        if s.seed_demo:
            seed_demo(db)
    finally:
        db.close()


if __name__ == "__main__":
    main(sys.argv[1:])
