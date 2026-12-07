"""D3-S2 consecutive readiness, missing samples, one delivery and recovery."""
import sqlite3
import unittest

from collector import save


class ReadinessNotifications(unittest.TestCase):
    def test_one_delivery_per_incident_with_recovery_and_missing_samples(self):
        with sqlite3.connect(":memory:") as db:
            db.executescript("""
                CREATE TABLE samples(time INTEGER PRIMARY KEY, ready INTEGER, failures INTEGER, metrics TEXT);
                CREATE TABLE alerts(id INTEGER PRIMARY KEY, fired INTEGER, recovered INTEGER);
            """)
            for stamp in (15, 30, 90, 105):
                save(db, stamp, False, None)
            self.assertEqual(db.execute("SELECT count(*) FROM alerts").fetchone()[0], 0)
            for stamp, ready in ((120, False), (135, False), (150, True), (165, False), (180, False), (195, False)):
                save(db, stamp, ready, None)
            self.assertEqual(db.execute("SELECT fired, recovered FROM alerts ORDER BY id").fetchall(),
                             [(120, 150), (195, None)])
