
import sqlite3
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_FILE = PROJECT_ROOT / "data" / "database" / "ridewise.db"


def fetch_all(query: str, parameters: tuple = ()):
    """Execute a read-only query and return rows as dictionaries."""
    connection = sqlite3.connect(DATABASE_FILE)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.execute(query, parameters)
        return [dict(row) for row in cursor.fetchall()]
    finally:
        connection.close()


def fetch_one(query: str, parameters: tuple = ()):
    """Execute a read-only query and return one row."""
    connection = sqlite3.connect(DATABASE_FILE)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.execute(query, parameters)
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        connection.close()


def get_customer(customer_id: str):
    # Deliberately exclude phone, email, DOB and driving license.
    return fetch_one(
        """
        SELECT customer_id, full_name, city, kyc_status, customer_tier
        FROM customers
        WHERE customer_id = ?
        """,
        (customer_id,),
    )


def get_customer_bookings(customer_id: str):
    return fetch_all(
        """
        SELECT
            b.booking_id,
            b.booking_status,
            b.scheduled_start,
            b.scheduled_end,
            b.actual_return_at,
            v.model,
            v.registration_no,
            v.vehicle_type
        FROM bookings AS b
        JOIN vehicles AS v ON v.vehicle_id = b.vehicle_id
        WHERE b.customer_id = ?
        ORDER BY b.booked_at DESC
        """,
        (customer_id,),
    )


def get_customer_payments(customer_id: str):
    return fetch_all(
        """
        SELECT
            p.payment_id,
            p.booking_id,
            p.payment_type,
            p.amount,
            p.gst_amount,
            p.payment_method,
            p.payment_status,
            p.paid_at
        FROM payments AS p
        JOIN bookings AS b ON b.booking_id = p.booking_id
        WHERE b.customer_id = ?
        ORDER BY p.paid_at DESC
        """,
        (customer_id,),
    )


def get_customer_damage_reports(customer_id: str):
    return fetch_all(
        """
        SELECT
            d.report_id,
            d.booking_id,
            d.damage_category,
            d.severity,
            d.description,
            d.assessed_cost,
            d.claim_status,
            d.reported_at
        FROM damage_reports AS d
        JOIN bookings AS b ON b.booking_id = d.booking_id
        WHERE b.customer_id = ?
        ORDER BY d.reported_at DESC
        """,
        (customer_id,),
    )


def get_agent_summary():
    """Return operational aggregates without customer contact information."""
    return {
        "booking_statuses": fetch_all(
            """
            SELECT booking_status, COUNT(*) AS total
            FROM bookings
            GROUP BY booking_status
            ORDER BY booking_status
            """
        ),
        "payment_statuses": fetch_all(
            """
            SELECT payment_status, COUNT(*) AS total
            FROM payments
            GROUP BY payment_status
            ORDER BY payment_status
            """
        ),
        "vehicle_statuses": fetch_all(
            """
            SELECT status, COUNT(*) AS total
            FROM vehicles
            GROUP BY status
            ORDER BY status
            """
        ),
        "damage_claim_statuses": fetch_all(
            """
            SELECT claim_status, COUNT(*) AS total
            FROM damage_reports
            GROUP BY claim_status
            ORDER BY claim_status
            """
        ),
    }
