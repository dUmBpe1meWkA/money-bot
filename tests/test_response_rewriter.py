import asyncio
import unittest

from app.services.response_rewriter import (
    ResponseRewriter,
    RewriteRequest,
    is_safe_rewrite,
    rewrite_response,
)


class ResponseRewriterTest(unittest.TestCase):
    def test_disabled_rewriter_returns_original_text(self) -> None:
        class Backend:
            async def rewrite(self, request: RewriteRequest) -> str | None:
                return "other text"

        result = asyncio.run(
            rewrite_response(
                ResponseRewriter(backend=Backend(), enabled=False),
                "expense_saved",
                "original text",
                {"amount": 700},
            )
        )

        self.assertEqual(result, "original text")

    def test_enabled_rewriter_uses_safe_backend_text(self) -> None:
        class Backend:
            async def rewrite(self, request: RewriteRequest) -> str | None:
                return " rewritten text "

        result = asyncio.run(
            rewrite_response(
                ResponseRewriter(backend=Backend(), enabled=True),
                "expense_saved",
                "original text",
            )
        )

        self.assertEqual(result, "rewritten text")

    def test_rewriter_falls_back_on_timeout(self) -> None:
        class SlowBackend:
            async def rewrite(self, request: RewriteRequest) -> str | None:
                await asyncio.sleep(0.05)
                return "late text"

        result = asyncio.run(
            rewrite_response(
                ResponseRewriter(
                    backend=SlowBackend(),
                    enabled=True,
                    timeout_seconds=0.01,
                    log_errors=False,
                ),
                "expense_saved",
                "original text",
            )
        )

        self.assertEqual(result, "original text")

    def test_rewriter_rejects_unsafe_text(self) -> None:
        class Backend:
            async def rewrite(self, request: RewriteRequest) -> str | None:
                return "```json\n{}\n```"

        result = asyncio.run(
            rewrite_response(
                ResponseRewriter(backend=Backend(), enabled=True),
                "expense_saved",
                "original text",
            )
        )

        self.assertEqual(result, "original text")
        self.assertFalse(is_safe_rewrite(""))
        self.assertFalse(is_safe_rewrite(None))


if __name__ == "__main__":
    unittest.main()
