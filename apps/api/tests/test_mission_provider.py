import pytest
from unittest.mock import patch
from app.services.mission_provider import CachedMissionProvider
from app.core.config import settings

@pytest.fixture
def provider():
    p = CachedMissionProvider()
    p.clear()
    return p

@pytest.mark.asyncio
@patch('app.services.mission_provider.run_mission_orchestration')
async def test_second_call_returns_cached_state(mock_run, mock_state, provider):
    mock_run.return_value = mock_state
    
    # First call - should invoke orchestration
    state1 = await provider.get_state("m-001")
    assert mock_run.call_count == 1
    
    # Second call - should hit cache
    state2 = await provider.get_state("m-001")
    assert mock_run.call_count == 1
    assert state1 is state2

@pytest.mark.asyncio
@patch('app.services.mission_provider.run_mission_orchestration')
async def test_invalidate_clears_cache_entry(mock_run, mock_state, provider):
    mock_run.return_value = mock_state
    
    await provider.get_state("m-001")
    assert mock_run.call_count == 1
    
    provider.invalidate("m-001")
    
    await provider.get_state("m-001")
    assert mock_run.call_count == 2

@pytest.mark.asyncio
@patch('app.services.mission_provider.run_mission_orchestration')
async def test_expired_entry_triggers_re_execution(mock_run, mock_state, provider):
    mock_run.return_value = mock_state
    
    # Temporarily set TTL to 0 to simulate instant expiration
    original_ttl = settings.mission_cache_ttl_seconds
    settings.mission_cache_ttl_seconds = 0
    try:
        await provider.get_state("m-001")
        assert mock_run.call_count == 1
        
        await provider.get_state("m-001")
        assert mock_run.call_count == 2
    finally:
        settings.mission_cache_ttl_seconds = original_ttl
