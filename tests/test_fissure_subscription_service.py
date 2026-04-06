import unittest
from types import SimpleNamespace
from unittest.mock import patch

from services.fissure_subscription_service import FissureSubscriptionService


class FissureSubscriptionServiceTests(unittest.TestCase):
    def test_build_subscribe_response_requires_group(self) -> None:
        service = FissureSubscriptionService()
        payload = service.build_subscribe_response(
            user_id="1",
            group_id=None,
            raw_args="钢铁 防御",
        )
        self.assertIn("群聊", payload.response)

    def test_build_subscribe_response_adds_subscription(self) -> None:
        service = FissureSubscriptionService()
        with patch(
            "services.fissure_subscription_service.subscription_manager.add_subscription",
            return_value=True,
        ):
            payload = service.build_subscribe_response(
                user_id="1",
                group_id="100",
                raw_args="钢铁 防御 火星 古纪",
            )
        self.assertIn("订阅成功", payload.response)
        self.assertIn("防御", payload.response)

    def test_build_unsubscribe_response_handles_all(self) -> None:
        service = FissureSubscriptionService()
        with patch(
            "services.fissure_subscription_service.subscription_manager.remove_subscription",
            return_value=[object(), object()],
        ):
            payload = service.build_unsubscribe_response(
                user_id="1",
                group_id="100",
                raw_args="全部",
            )
        self.assertIn("2", payload.response)

    def test_build_list_response_for_group(self) -> None:
        service = FissureSubscriptionService()
        sub = SimpleNamespace(
            difficulty="steel",
            tier="古纪",
            planet="火星",
            mission_type="防御",
            created_time=0,
            group_id="100",
        )
        with patch(
            "services.fissure_subscription_service.subscription_manager.get_user_subscriptions",
            return_value=[sub],
        ):
            payload = service.build_list_response(user_id="1", group_id="100")
        self.assertIn("防御", payload.response)

