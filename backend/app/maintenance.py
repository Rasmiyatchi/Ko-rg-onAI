"""Background maintenance loop (runs as its own container):

* suspend pharmacies whose license expired (TZ 7.2)
* auto-reject orders not accepted in time (TZ 7.4)
* generate last week's payout rows every Monday (TZ 7.5)
"""

from __future__ import annotations

import logging
import time
from datetime import date

from app.config import get_settings
from app.db import session_factory
from app.services.pharmacy import auto_reject_expired, expire_licenses, generate_payouts, last_full_week

log = logging.getLogger("korgon.maintenance")


def tick() -> None:
    if not get_settings().pharmacy_enabled:
        return
    db = session_factory()()
    try:
        n = expire_licenses(db)
        if n:
            log.info("suspended %d pharmacies with expired license", n)
        rejected = auto_reject_expired(db)
        if rejected:
            log.info("auto-rejected orders: %s", rejected)
        if date.today().weekday() == 0:
            d_from, d_to = last_full_week()
            created = generate_payouts(db, d_from, d_to)
            if created:
                log.info("generated %d payouts for %s..%s", len(created), d_from, d_to)
    finally:
        db.close()


def main(interval_sec: int = 60) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    log.info("maintenance loop started (every %ss)", interval_sec)
    while True:
        try:
            tick()
        except Exception:  # noqa: BLE001
            log.exception("maintenance tick failed")
        time.sleep(interval_sec)


if __name__ == "__main__":
    main()
