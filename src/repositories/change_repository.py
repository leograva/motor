"""Repositório para persistência de ChangeRequests."""
import uuid
from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.database.models import ChangeRequest, ChangeStatus
import structlog

logger = structlog.get_logger(__name__)


class ChangeRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, data: dict) -> ChangeRequest:
        record = ChangeRequest(**data)
        self.db.add(record)
        await self.db.commit()
        await self.db.refresh(record)
        logger.info("change_request_created", change_id=str(record.id))
        return record

    async def get_by_id(self, change_id: uuid.UUID) -> Optional[ChangeRequest]:
        result = await self.db.execute(
            select(ChangeRequest).where(ChangeRequest.id == change_id)
        )
        return result.scalar_one_or_none()

    async def list_all(
        self,
        limit: int = 50,
        offset: int = 0,
        status: Optional[ChangeStatus] = None,
    ) -> List[ChangeRequest]:
        query = select(ChangeRequest).order_by(ChangeRequest.created_at.desc())
        if status:
            query = query.where(ChangeRequest.status == status)
        query = query.limit(limit).offset(offset)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def update_status(
        self,
        change_id: uuid.UUID,
        status: ChangeStatus,
        rejection_reason: Optional[str] = None,
    ) -> Optional[ChangeRequest]:
        record = await self.get_by_id(change_id)
        if not record:
            return None
        record.status = status
        if rejection_reason:
            record.rejection_reason = rejection_reason
        await self.db.commit()
        await self.db.refresh(record)
        return record
