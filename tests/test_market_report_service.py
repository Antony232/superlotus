import unittest
from unittest.mock import AsyncMock, patch

from services.market_report_service import MarketReportService
from services.service_models import ServiceError


class MarketReportServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_build_report_payload_returns_text(self) -> None:
        service = MarketReportService()
        fake_report = {
            "formatted_text": {
                "volume": "交易量排名内容",
                "price": "均价排名内容",
                "gain": "涨幅排名内容",
                "loss": "跌幅排名内容",
            },
        }

        with patch.object(
            service, "get_report_payload_data", new=AsyncMock(return_value=fake_report)
        ):
            payload = await service.build_report_payload()

        self.assertIn("交易量排名内容", payload.text)
        self.assertIn("跌幅排名内容", payload.text)

    async def test_build_report_payload_raises_when_no_report(self) -> None:
        service = MarketReportService()

        with patch.object(
            service, "get_report_payload_data", new=AsyncMock(return_value=None)
        ):
            with self.assertRaisesRegex(ServiceError, "暂无市场数据"):
                await service.build_report_payload()
