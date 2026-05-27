"""Background worker that polls for approved sessions and executes them."""
import asyncio
from datetime import datetime
import structlog

from app.config import settings
from app.models import async_session_factory, AgentSession, SessionStatus, init_db
from app.hermes_runner import run_session
from sqlalchemy import select, and_

log = structlog.get_logger()

_semaphore: asyncio.Semaphore | None = None


def get_semaphore() -> asyncio.Semaphore:
    global _semaphore
    if _semaphore is None:
        _semaphore = asyncio.Semaphore(settings.worker_max_concurrent)
    return _semaphore


async def claim_and_run(session: AgentSession):
    async with get_semaphore():
        async with async_session_factory() as db:
            # Re-fetch and claim
            result = await db.execute(
                select(AgentSession).where(
                    and_(AgentSession.id == session.id, AgentSession.status == SessionStatus.approved)
                )
            )
            s = result.scalar_one_or_none()
            if s is None:
                return  # already claimed

            s.status = SessionStatus.running
            s.started_at = datetime.utcnow()
            await db.commit()
            session_id = str(s.id)
            prompt = s.prompt
            capabilities = s.capabilities or []
            metadata = s.metadata or {}

        # Load owner email outside transaction
        async with async_session_factory() as db:
            from app.models import Employee
            result = await db.execute(select(Employee).where(Employee.id == session.owner_id))
            owner = result.scalar_one()
            email = owner.email

        output, error = await run_session(session_id, prompt, capabilities, email, metadata)

        async with async_session_factory() as db:
            result = await db.execute(select(AgentSession).where(AgentSession.id == session.id))
            s = result.scalar_one()
            s.output = output
            s.error = error
            s.status = SessionStatus.completed if not error else SessionStatus.failed
            s.completed_at = datetime.utcnow()
            await db.commit()

        log.info("session_executed", session_id=session_id, status="completed" if not error else "failed")


async def worker_loop():
    log.info("worker_starting", poll_interval=settings.worker_poll_interval)
    while True:
        try:
            async with async_session_factory() as db:
                result = await db.execute(
                    select(AgentSession)
                    .where(AgentSession.status == SessionStatus.approved)
                    .limit(settings.worker_max_concurrent * 2)
                )
                sessions = list(result.scalars())

            if sessions:
                log.info("worker_dispatching", count=len(sessions))
                await asyncio.gather(*(claim_and_run(s) for s in sessions), return_exceptions=True)

        except Exception as e:
            log.error("worker_loop_error", error=str(e))

        await asyncio.sleep(settings.worker_poll_interval)


if __name__ == "__main__":
    import asyncio

    async def main():
        await init_db()
        await worker_loop()

    asyncio.run(main())
