"""Initial schema for SmartParking AI (12 tables + constraints)

Revision ID: 20261124_0001
Revises:
Create Date: 2026-11-24
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "20261124_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("username", sa.String(length=50), nullable=False),
        sa.Column("email", sa.String(length=120), nullable=True),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False, server_default="STAFF"),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("username"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_username", "users", ["username"])
    op.create_index("ix_users_role", "users", ["role"])

    op.create_table(
        "parking_lots",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("address", sa.String(length=255), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("total_capacity", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_index("ix_parking_lots_code", "parking_lots", ["code"])

    op.create_table(
        "parking_zones",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("lot_id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("vehicle_type", sa.String(length=20), nullable=False, server_default="MIXED"),
        sa.Column("capacity", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("floor", sa.String(length=30), nullable=True, server_default="Tầng 1"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["lot_id"], ["parking_lots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("lot_id", "code", name="uq_zone_lot_code"),
    )
    op.create_index("ix_parking_zones_lot_id", "parking_zones", ["lot_id"])

    op.create_table(
        "parking_spots",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("zone_id", sa.Integer(), nullable=False),
        sa.Column("spot_code", sa.String(length=30), nullable=False),
        sa.Column("vehicle_type", sa.String(length=20), nullable=False, server_default="MOTORBIKE"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="AVAILABLE"),
        sa.Column("row_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("col_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["zone_id"], ["parking_zones.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("zone_id", "spot_code", name="uq_spot_zone_code"),
    )
    op.create_index("ix_parking_spots_zone_id", "parking_spots", ["zone_id"])
    op.create_index("ix_parking_spots_spot_code", "parking_spots", ["spot_code"])
    op.create_index("ix_parking_spots_vehicle_type", "parking_spots", ["vehicle_type"])
    op.create_index("ix_parking_spots_status", "parking_spots", ["status"])

    op.create_table(
        "vehicles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("plate_number", sa.String(length=30), nullable=False),
        sa.Column("normalized_plate", sa.String(length=30), nullable=False),
        sa.Column("vehicle_type", sa.String(length=20), nullable=False, server_default="MOTORBIKE"),
        sa.Column("owner_name", sa.String(length=120), nullable=True),
        sa.Column("owner_phone", sa.String(length=30), nullable=True),
        sa.Column("color", sa.String(length=40), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="ACTIVE"),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("normalized_plate"),
    )
    op.create_index("ix_vehicles_normalized_plate", "vehicles", ["normalized_plate"])
    op.create_index("ix_vehicles_vehicle_type", "vehicles", ["vehicle_type"])
    op.create_index("ix_vehicles_status", "vehicles", ["status"])

    op.create_table(
        "pricing_rules",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("vehicle_type", sa.String(length=20), nullable=False),
        sa.Column("pricing_mode", sa.String(length=20), nullable=False, server_default="HOURLY"),
        sa.Column("base_price", sa.Float(), nullable=False, server_default="0"),
        sa.Column("hourly_price", sa.Float(), nullable=False, server_default="0"),
        sa.Column("first_hours_included", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("overnight_price", sa.Float(), nullable=False, server_default="0"),
        sa.Column("daily_price", sa.Float(), nullable=False, server_default="0"),
        sa.Column("max_daily_price", sa.Float(), nullable=True),
        sa.Column("rounding_rule", sa.String(length=20), nullable=False, server_default="CEIL_HOUR"),
        sa.Column("grace_period_minutes", sa.Integer(), nullable=False, server_default="15"),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_pricing_rules_vehicle_type", "pricing_rules", ["vehicle_type"])

    op.create_table(
        "cameras",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("camera_type", sa.String(length=20), nullable=False, server_default="WEBCAM"),
        sa.Column("gate_role", sa.String(length=20), nullable=False, server_default="ENTRY"),
        sa.Column("source_uri", sa.String(length=255), nullable=False, server_default="0"),
        sa.Column("lot_id", sa.Integer(), nullable=True),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="OFFLINE"),
        sa.Column("last_recognition_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["lot_id"], ["parking_lots.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_index("ix_cameras_code", "cameras", ["code"])

    op.create_table(
        "parking_sessions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("session_code", sa.String(length=40), nullable=False),
        sa.Column("vehicle_id", sa.Integer(), nullable=False),
        sa.Column("plate_number", sa.String(length=30), nullable=False),
        sa.Column("normalized_plate", sa.String(length=30), nullable=False),
        sa.Column("vehicle_type", sa.String(length=20), nullable=False),
        sa.Column("spot_id", sa.Integer(), nullable=True),
        sa.Column("entry_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("exit_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="ACTIVE"),
        sa.Column("entry_image_path", sa.String(length=255), nullable=True),
        sa.Column("exit_image_path", sa.String(length=255), nullable=True),
        sa.Column("entry_plate_crop_path", sa.String(length=255), nullable=True),
        sa.Column("exit_plate_crop_path", sa.String(length=255), nullable=True),
        sa.Column("entry_camera_id", sa.Integer(), nullable=True),
        sa.Column("exit_camera_id", sa.Integer(), nullable=True),
        sa.Column("entry_staff_id", sa.Integer(), nullable=True),
        sa.Column("exit_staff_id", sa.Integer(), nullable=True),
        sa.Column("pricing_rule_id", sa.Integer(), nullable=True),
        sa.Column("pricing_snapshot_json", sa.Text(), nullable=True),
        sa.Column("calculated_fee", sa.Float(), nullable=False, server_default="0"),
        sa.Column("discount_amount", sa.Float(), nullable=False, server_default="0"),
        sa.Column("final_fee", sa.Float(), nullable=False, server_default="0"),
        sa.Column("payment_status", sa.String(length=20), nullable=False, server_default="UNPAID"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["vehicle_id"], ["vehicles.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["spot_id"], ["parking_spots.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["entry_camera_id"], ["cameras.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["exit_camera_id"], ["cameras.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["entry_staff_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["exit_staff_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["pricing_rule_id"], ["pricing_rules.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("session_code"),
    )
    op.create_index("ix_parking_sessions_session_code", "parking_sessions", ["session_code"])
    op.create_index("ix_parking_sessions_vehicle_id", "parking_sessions", ["vehicle_id"])
    op.create_index("ix_parking_sessions_normalized_plate", "parking_sessions", ["normalized_plate"])
    op.create_index("ix_parking_sessions_vehicle_type", "parking_sessions", ["vehicle_type"])
    op.create_index("ix_parking_sessions_spot_id", "parking_sessions", ["spot_id"])
    op.create_index("ix_parking_sessions_entry_time", "parking_sessions", ["entry_time"])
    op.create_index("ix_parking_sessions_exit_time", "parking_sessions", ["exit_time"])
    op.create_index("ix_parking_sessions_status", "parking_sessions", ["status"])
    op.create_index("ix_parking_sessions_payment_status", "parking_sessions", ["payment_status"])
    op.execute(
        "CREATE UNIQUE INDEX uq_active_session_plate ON parking_sessions (normalized_plate) WHERE status = 'ACTIVE'"
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_active_session_spot ON parking_sessions (spot_id) WHERE status = 'ACTIVE' AND spot_id IS NOT NULL"
    )

    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("receipt_code", sa.String(length=40), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Float(), nullable=False, server_default="0"),
        sa.Column("discount_amount", sa.Float(), nullable=False, server_default="0"),
        sa.Column("net_amount", sa.Float(), nullable=False, server_default="0"),
        sa.Column("payment_method", sa.String(length=20), nullable=False, server_default="CASH"),
        sa.Column("payment_status", sa.String(length=20), nullable=False, server_default="PAID"),
        sa.Column("reference_note", sa.String(length=255), nullable=True),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("processed_by", sa.Integer(), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["parking_sessions.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["processed_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("receipt_code"),
    )
    op.create_index("ix_payments_receipt_code", "payments", ["receipt_code"])
    op.create_index("ix_payments_session_id", "payments", ["session_id"])
    op.create_index("ix_payments_payment_status", "payments", ["payment_status"])
    op.create_index("ix_payments_paid_at", "payments", ["paid_at"])

    op.create_table(
        "recognition_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("camera_id", sa.Integer(), nullable=True),
        sa.Column("mode", sa.String(length=20), nullable=False, server_default="UPLOAD"),
        sa.Column("raw_plate", sa.String(length=30), nullable=True),
        sa.Column("normalized_plate", sa.String(length=30), nullable=True),
        sa.Column("ocr_mode", sa.String(length=20), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0"),
        sa.Column("bbox_json", sa.Text(), nullable=True),
        sa.Column("full_image_path", sa.String(length=255), nullable=True),
        sa.Column("crop_image_path", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="SUCCESS"),
        sa.Column("was_corrected", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("corrected_plate", sa.String(length=30), nullable=True),
        sa.Column("confirmed_by", sa.Integer(), nullable=True),
        sa.Column("session_id", sa.Integer(), nullable=True),
        sa.Column("processing_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["camera_id"], ["cameras.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["confirmed_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["session_id"], ["parking_sessions.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_recognition_logs_camera_id", "recognition_logs", ["camera_id"])
    op.create_index("ix_recognition_logs_mode", "recognition_logs", ["mode"])
    op.create_index("ix_recognition_logs_normalized_plate", "recognition_logs", ["normalized_plate"])
    op.create_index("ix_recognition_logs_status", "recognition_logs", ["status"])
    op.create_index("ix_recognition_logs_created_at", "recognition_logs", ["created_at"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("username", sa.String(length=50), nullable=True),
        sa.Column("action", sa.String(length=60), nullable=False),
        sa.Column("entity_type", sa.String(length=50), nullable=True),
        sa.Column("entity_id", sa.String(length=50), nullable=True),
        sa.Column("details_json", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(length=60), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_logs_user_id", "audit_logs", ["user_id"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_entity_type", "audit_logs", ["entity_type"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])

    op.create_table(
        "system_settings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("key", sa.String(length=80), nullable=False),
        sa.Column("value", sa.Text(), nullable=False, server_default=""),
        sa.Column("value_type", sa.String(length=20), nullable=False, server_default="STRING"),
        sa.Column("category", sa.String(length=40), nullable=False, server_default="GENERAL"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("updated_by", sa.Integer(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["updated_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("key"),
    )
    op.create_index("ix_system_settings_key", "system_settings", ["key"])
    op.create_index("ix_system_settings_category", "system_settings", ["category"])


def downgrade() -> None:
    op.drop_table("system_settings")
    op.drop_table("audit_logs")
    op.drop_table("recognition_logs")
    op.drop_table("payments")
    op.drop_index("uq_active_session_spot", table_name="parking_sessions")
    op.drop_index("uq_active_session_plate", table_name="parking_sessions")
    op.drop_table("parking_sessions")
    op.drop_table("cameras")
    op.drop_table("pricing_rules")
    op.drop_table("vehicles")
    op.drop_table("parking_spots")
    op.drop_table("parking_zones")
    op.drop_table("parking_lots")
    op.drop_table("users")

