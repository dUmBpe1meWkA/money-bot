import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class RewriteRequest:
    event: str
    text: str
    facts: dict[str, Any] = field(default_factory=dict)


class RewriteBackend(Protocol):
    async def rewrite(self, request: RewriteRequest) -> str | None:
        pass


class DisabledRewriteBackend:
    async def rewrite(self, request: RewriteRequest) -> str | None:
        return None


class ResponseRewriter:
    def __init__(
        self,
        backend: RewriteBackend | None = None,
        enabled: bool = False,
        timeout_seconds: float = 1.5,
        max_chars: int = 1200,
        log_errors: bool = True,
    ) -> None:
        self.backend = backend or DisabledRewriteBackend()
        self.enabled = enabled
        self.timeout_seconds = timeout_seconds
        self.max_chars = max_chars
        self.log_errors = log_errors

    async def rewrite(self, request: RewriteRequest) -> str:
        if not self.enabled:
            return request.text
        try:
            rewritten = await asyncio.wait_for(
                self.backend.rewrite(request),
                timeout=self.timeout_seconds,
            )
        except TimeoutError:
            if self.log_errors:
                logging.warning("Response rewrite timed out")
            return request.text
        except Exception:
            if self.log_errors:
                logging.exception("Response rewrite failed")
            return request.text

        if not is_safe_rewrite(rewritten, self.max_chars):
            return request.text
        return rewritten.strip()


def is_safe_rewrite(value: str | None, max_chars: int = 1200) -> bool:
    if value is None:
        return False
    text = value.strip()
    if not text:
        return False
    if len(text) > max_chars:
        return False
    if "```" in text:
        return False
    return True


async def rewrite_response(
    rewriter: ResponseRewriter,
    event: str,
    text: str,
    facts: dict[str, Any] | None = None,
) -> str:
    return await rewriter.rewrite(
        RewriteRequest(
            event=event,
            text=text,
            facts=facts or {},
        )
    )
