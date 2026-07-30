from abc import ABC, abstractmethod
from enum import Enum
import logging
import time
from datetime import datetime

from app.schemas.domain import MissionState, AgentStatus, AgentStatusEnum

logger = logging.getLogger(__name__)


class ErrorStrategy(str, Enum):
    RETRY = "RETRY"
    PARTIAL_COMPLETION = "PARTIAL_COMPLETION"
    GRACEFUL_DEGRADATION = "GRACEFUL_DEGRADATION"
    STOP_WORKFLOW = "STOP_WORKFLOW"


class BaseAgent(ABC):
    name: str
    version: str = "1.0.0"
    description: str = "Base agent"
    error_strategy: ErrorStrategy = ErrorStrategy.STOP_WORKFLOW

    @property
    def input_type(self) -> type:
        return MissionState

    @property
    def output_type(self) -> type:
        return MissionState

    @abstractmethod
    async def execute(self, state: MissionState) -> MissionState:
        """Implement agent behaviour in subclasses."""
        raise NotImplementedError()

    async def run(self, state: MissionState) -> MissionState:
        """Wrapper that executes the agent with uniform error handling,
        structured logging, and an OpenTelemetry child span when available.

        Behaviour:
          - Starts a tracer span named after the agent (no-op if OTel not configured)
          - Calls `execute(state)`
          - On success: emits an info log with structured fields
          - On exception: appends a FAILED AgentStatus, emits structured log,
            and re-raises only if `error_strategy == STOP_WORKFLOW`.
        """
        # Lazy import of OTel to keep lightweight when not configured
        tracer = None
        try:
            from opentelemetry import trace as _trace

            tracer = _trace.get_tracer(__name__)
        except Exception:
            tracer = None

        started_at = datetime.utcnow()
        start_ts = time.time()

        correlation_id = getattr(state.execution_context, "correlation_id", "") if state.execution_context else ""
        execution_id = getattr(state.execution_context, "execution_id", "") if state.execution_context else ""
        mission_id = getattr(state, "mission_id", "")

        span_ctx = tracer.start_as_current_span(self.name) if tracer else None
        try:
            if span_ctx is not None:
                with span_ctx as span:
                    span.set_attribute("agent.name", self.name)
                    span.set_attribute("mission.id", mission_id)
                    span.set_attribute("execution.id", execution_id)
                    result = await self.execute(state)
            else:
                result = await self.execute(state)

            duration_ms = int((time.time() - start_ts) * 1000)
            logger.info(
                "Agent execution completed",
                extra={
                    "correlation_id": correlation_id,
                    "execution_id": execution_id,
                    "mission_id": mission_id,
                    "agent_name": self.name,
                    "duration_ms": duration_ms,
                    "status": "COMPLETED",
                },
            )
            return result

        except Exception as exc:
            duration_ms = int((time.time() - start_ts) * 1000)
            # Append FAILED status for visibility in MissionState
            try:
                state.agents.append(
                    AgentStatus(
                        agent_name=self.name,
                        status=AgentStatusEnum.FAILED,
                        started_at=started_at,
                        finished_at=datetime.utcnow(),
                        duration_ms=duration_ms,
                        summary=str(exc),
                    )
                )
            except Exception:
                # Best-effort: do not mask original exception
                logger.exception("Failed to append AgentStatus for %s", self.name)

            logger.warning(
                "Agent execution failed",
                extra={
                    "correlation_id": correlation_id,
                    "execution_id": execution_id,
                    "mission_id": mission_id,
                    "agent_name": self.name,
                    "duration_ms": duration_ms,
                    "status": "FAILED",
                    "error": str(exc),
                },
            )

            if self.error_strategy == ErrorStrategy.STOP_WORKFLOW:
                raise
            return state
