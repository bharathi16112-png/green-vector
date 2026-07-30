"""
Database Seed — Module 07

Populates the database with representative seed data when tables are empty.
Called from the FastAPI lifespan after create_all_tables().

Idempotency: uses fixed UUIDs and counts existing records before inserting.
"""
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import MissionRecord, UserRecord
from app.database.session import SessionLocal
from app.services.auth.auth_service import auth_service

logger = logging.getLogger(__name__)

# Fixed departure base for reproducibility
_BASE_TIME = datetime(2025, 8, 1, 6, 0, 0, tzinfo=timezone.utc)


_MISSION_SEEDS = [
    MissionRecord(
        id="mission-001",
        flight_number="BA117",
        origin="EGLL",
        destination="KJFK",
        aircraft_model="A350-1000",
        tail_number="G-XWBA",
        scheduled_departure=_BASE_TIME + timedelta(hours=2),
        scheduled_arrival=_BASE_TIME + timedelta(hours=9),
        status="PENDING_REVIEW",
        priority="High",
        assigned_dispatcher="alice.dispatcher",
        contrail_risk="HIGH",
        contrail_impact_score=85.0,
        weather_summary="Clear at EGLL, strong headwinds over North Atlantic.",
    ),
    MissionRecord(
        id="mission-002",
        flight_number="BA213",
        origin="EGLL",
        destination="KBOS",
        aircraft_model="B787-8",
        tail_number="G-ZBJB",
        scheduled_departure=_BASE_TIME + timedelta(hours=3),
        scheduled_arrival=_BASE_TIME + timedelta(hours=10),
        status="IN_PROGRESS",
        priority="Medium",
        assigned_dispatcher="alice.dispatcher",
        contrail_risk="MEDIUM",
        contrail_impact_score=45.0,
        weather_summary="Slight turbulence expected mid-Atlantic.",
    ),
    MissionRecord(
        id="mission-003",
        flight_number="BA1482",
        origin="EGLL",
        destination="EGPH",
        aircraft_model="A320",
        tail_number="G-EUUX",
        scheduled_departure=_BASE_TIME + timedelta(hours=1),
        scheduled_arrival=_BASE_TIME + timedelta(hours=2),
        status="DISPATCHED",
        priority="Low",
        assigned_dispatcher="bob.dispatcher",
        contrail_risk="LOW",
        contrail_impact_score=10.0,
        weather_summary="Clear skies across UK.",
    ),
    MissionRecord(
        id="mission-004",
        flight_number="BA5",
        origin="EGLL",
        destination="RJTT",
        aircraft_model="B777-300ER",
        tail_number="G-STBA",
        scheduled_departure=_BASE_TIME + timedelta(hours=5),
        scheduled_arrival=_BASE_TIME + timedelta(hours=19),
        status="ANALYZING",
        priority="High",
        assigned_dispatcher="alice.dispatcher",
        contrail_risk="UNKNOWN",
        contrail_impact_score=0.0,
        weather_summary="Typhoon advisory near RJTT — reroute under evaluation.",
    ),
    MissionRecord(
        id="mission-005",
        flight_number="BA269",
        origin="EGLL",
        destination="KLAX",
        aircraft_model="A350-1000",
        tail_number="G-XWBB",
        scheduled_departure=_BASE_TIME + timedelta(hours=2),
        scheduled_arrival=_BASE_TIME + timedelta(hours=12),
        status="PENDING_REVIEW",
        priority="Critical",
        assigned_dispatcher="bob.dispatcher",
        contrail_risk="HIGH",
        contrail_impact_score=92.5,
        weather_summary="Severe storm system over US Midwest — reroute likely.",
    ),
    MissionRecord(
        id="mission-006",
        flight_number="BA295",
        origin="EGLL",
        destination="KORD",
        aircraft_model="B787-8",
        tail_number="G-ZBJC",
        scheduled_departure=_BASE_TIME + timedelta(hours=6),
        scheduled_arrival=_BASE_TIME + timedelta(hours=14),
        status="DRAFT",
        priority="Medium",
        assigned_dispatcher="bob.dispatcher",
        contrail_risk="LOW",
        contrail_impact_score=15.0,
        weather_summary="Standard conditions across the Atlantic.",
    ),
    MissionRecord(
        id="mission-007",
        flight_number="BA11",
        origin="EGLL",
        destination="WSSS",
        aircraft_model="B777-300ER",
        tail_number="G-STBB",
        scheduled_departure=_BASE_TIME + timedelta(hours=4),
        scheduled_arrival=_BASE_TIME + timedelta(hours=17),
        status="PENDING_REVIEW",
        priority="Medium",
        assigned_dispatcher="alice.dispatcher",
        contrail_risk="HIGH",
        contrail_impact_score=75.0,
        weather_summary="Clear route via Gulf of Oman.",
    ),
    MissionRecord(
        id="mission-008",
        flight_number="BA902",
        origin="EGLL",
        destination="EDDF",
        aircraft_model="A320",
        tail_number="G-EUUY",
        scheduled_departure=_BASE_TIME + timedelta(hours=1),
        scheduled_arrival=_BASE_TIME + timedelta(hours=2, minutes=30),
        status="DISPATCHED",
        priority="Low",
        assigned_dispatcher="bob.dispatcher",
        contrail_risk="LOW",
        contrail_impact_score=5.0,
        weather_summary="Light rain at EDDF on arrival.",
    ),
]


async def _seed_missions(session: AsyncSession) -> int:
    count_stmt = select(func.count()).select_from(MissionRecord)
    result = await session.execute(count_stmt)
    count = result.scalar_one()
    if count > 0:
        logger.info("Mission seed skipped — table already populated", extra={"count": count})
        return 0
    for record in _MISSION_SEEDS:
        session.add(record)
    await session.flush()
    logger.info("Mission seed complete", extra={"count": len(_MISSION_SEEDS)})
    return len(_MISSION_SEEDS)


async def _seed_users(session: AsyncSession) -> int:
    count_stmt = select(func.count()).select_from(UserRecord)
    result = await session.execute(count_stmt)
    count = result.scalar_one()
    if count > 0:
        logger.info("User seed skipped — table already populated", extra={"count": count})
        return 0
    users = [
        UserRecord(
            username="alice.dispatcher",
            hashed_password=auth_service.hash_password("dispatcher123"),
            role="DISPATCHER",
            is_active=True,
        ),
        UserRecord(
            username="bob.dispatcher",
            hashed_password=auth_service.hash_password("dispatcher123"),
            role="DISPATCHER",
            is_active=True,
        ),
        UserRecord(
            username="admin",
            hashed_password=auth_service.hash_password("admin123"),
            role="ADMINISTRATOR",
            is_active=True,
        ),
    ]
    for user in users:
        session.add(user)
    await session.flush()
    logger.info("User seed complete", extra={"count": len(users)})
    return len(users)


async def seed_database() -> None:
    """
    Entry point called from main.py lifespan.
    Seeds missions and users only when their tables are empty.
    """
    async with SessionLocal() as session:
        missions_seeded = await _seed_missions(session)
        users_seeded = await _seed_users(session)
        await session.commit()
        logger.info(
            "Database seed finished",
            extra={"missions_seeded": missions_seeded, "users_seeded": users_seeded},
        )
