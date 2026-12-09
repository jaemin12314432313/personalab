"""DB 테스트는 `alembic upgrade head` 가 적용된 DB 를 전제로 한다.

각 테스트는 트랜잭션 안에서 돌고 끝나면 롤백되므로 데이터가 남지 않는다.
"""

from collections.abc import AsyncIterator

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.config import settings


@pytest.fixture(autouse=True)
def pin_llm_engine(monkeypatch):
    """
    기본 설정은 규칙 기반(비용 없음)이지만, 기존 테스트는 모델 경로를 가정한다. 규칙 기반은 따로
    켠다.
    """
    from app.core.config import settings

    monkeypatch.setattr(settings, "agent_engine", "llm")
    monkeypatch.setattr(settings, "rule_step_delay_ms", 0)
    monkeypatch.setattr(settings, "run_concurrency", 1)


@pytest.fixture(autouse=True)
def no_heuristic_eval_by_default(monkeypatch):
    """
    휴리스틱 평가는 사람마다 LLM 호출을 더한다. 기존 테스트가 외부 모델을 부르지 않도록 기본은 끄고,
    평가를 확인하는 테스트만 켠다(그때도 평가 함수를 모의 객체로 바꾼다).
    """
    from app.core.config import settings

    monkeypatch.setattr(settings, "heuristic_eval", False)


@pytest.fixture(autouse=True)
def clear_auth_rate_state():
    from app.services.auth import _attempts

    _attempts.clear()


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    engine = create_async_engine(settings.database_url)
    async with engine.connect() as conn:
        trans = await conn.begin()
        # expire_on_commit=False 는 앱 세션(core/db.py SessionLocal)과 맞춘 것
        async with AsyncSession(
            bind=conn, join_transaction_mode="create_savepoint", expire_on_commit=False
        ) as s:
            yield s
        await trans.rollback()
    await engine.dispose()
