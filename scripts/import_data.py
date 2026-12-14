
import sqlite3
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXCEL_FILE = PROJECT_ROOT / "data" / "raw" / "ridewise_data.xlsx"
DATABASE_DIR = PROJECT_ROOT / "data" / "database"
DATABASE_FILE = DATABASE_DIR / "ridewise.db"

TABLES = [
    "customers",
    "vehicles",
    "bookings",
    "payments",
    "damage_reports",
]

SCHEMA = """
CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT NOT NULL,
    city TEXT NOT NULL,
    date_of_birth TEXT NOT NULL,
    driving_license_no TEXT NOT NULL,
    kyc_status TEXT NOT NULL,
    customer_tier TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE vehicles (
    vehicle_id TEXT PRIMARY KEY,
    registration_no TEXT NOT NULL,
    vehicle_type TEXT NOT NULL,
    model TEXT NOT NULL,
    hub_name TEXT NOT NULL,
    hourly_rate REAL NOT NULL,
    daily_rate REAL NOT NULL,
    battery_capacity_kwh REAL,
    status TEXT NOT NULL,
    commissioned_on TEXT NOT NULL
);

CREATE TABLE bookings (
    booking_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    vehicle_id TEXT NOT NULL,
    booked_at TEXT NOT NULL,
    scheduled_start TEXT NOT NULL,
    scheduled_end TEXT NOT NULL,
    actual_return_at TEXT,
    cancelled_at TEXT,
    booking_status TEXT NOT NULL,
    return_battery_pct INTEGER,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (vehicle_id) REFERENCES vehicles(vehicle_id)
);

CREATE TABLE payments (
    payment_id TEXT PRIMARY KEY,
    booking_id TEXT NOT NULL,
    payment_type TEXT NOT NULL,
    amount REAL NOT NULL,
    gst_amount REAL NOT NULL,
    payment_method TEXT NOT NULL,
    payment_status TEXT NOT NULL,
    transaction_ref TEXT NOT NULL,
    paid_at TEXT NOT NULL,
    remarks TEXT,
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id)
);

CREATE TABLE damage_reports (
    report_id TEXT PRIMARY KEY,
    booking_id TEXT NOT NULL,
    vehicle_id TEXT NOT NULL,
    reported_by TEXT NOT NULL,
    damage_category TEXT NOT NULL,
    severity TEXT NOT NULL,
    description TEXT NOT NULL,
    assessed_cost REAL NOT NULL,
    claim_status TEXT NOT NULL,
    reported_at TEXT NOT NULL,
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id),
    FOREIGN KEY (vehicle_id) REFERENCES vehicles(vehicle_id)
);

CREATE INDEX idx_bookings_customer
ON bookings(customer_id);

CREATE INDEX idx_bookings_vehicle
ON bookings(vehicle_id);

CREATE INDEX idx_payments_booking
ON payments(booking_id);

CREATE INDEX idx_damage_booking
ON damage_reports(booking_id);
"""


def convert_value(value):
    """Convert pandas values into SQLite-compatible values."""

    if pd.isna(value):
        return None

    if isinstance(value, (pd.Timestamp,)):
        return value.isoformat(sep=" ")

    if hasattr(value, "item"):
        value = value.item()

    if hasattr(value, "isoformat"):
        return value.isoformat(sep=" ") if isinstance(value, pd.Timestamp) else value.isoformat()

    return value


def import_data():
    if not EXCEL_FILE.exists():
        raise FileNotFoundError(f"Excel file not found: {EXCEL_FILE}")

    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    # Never overwrite an existing database.
    if DATABASE_FILE.exists():
        raise FileExistsError(
            f"Database already exists: {DATABASE_FILE}\n"
            "Stop here and inspect it before importing again."
        )

    print("Reading Excel workbook...")

    data = {
        table: pd.read_excel(EXCEL_FILE, sheet_name=table)
        for table in TABLES
    }

    print("Creating SQLite database...")

    with sqlite3.connect(DATABASE_FILE) as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        # Create all tables and relationships.
        connection.executescript(SCHEMA)

        # Import in foreign-key dependency order.
        for table in TABLES:
            dataframe = data[table]

            columns = list(dataframe.columns)
            placeholders = ", ".join(["?"] * len(columns))
            column_names = ", ".join(columns)

            sql = (
                f"INSERT INTO {table} ({column_names}) "
                f"VALUES ({placeholders})"
            )

            records = [
                tuple(convert_value(value) for value in row)
                for row in dataframe.itertuples(index=False, name=None)
            ]

            connection.executemany(sql, records)

            print(f"Imported {len(records)} records into {table}")

        # Verify foreign-key integrity.
        violations = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if violations:
            raise RuntimeError(f"Foreign-key violations: {violations}")

        connection.commit()

    print("\nDATABASE CREATED SUCCESSFULLY")
    print(f"Location: {DATABASE_FILE}")

    # Verify imported record counts.
    with sqlite3.connect(DATABASE_FILE) as connection:
        for table in TABLES:
            count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            print(f"{table}: {count} records")


if __name__ == "__main__":
    import_data()
