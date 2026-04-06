"""Bootstrap helpers for loading command handlers."""

from importlib import import_module

HANDLER_MODULES = [
    "handlers.interaction.help_handler",
    "handlers.price.wm_handler",
    "handlers.price.market_report_handler",
    "handlers.interaction.at_handler",
    "handlers.game_status.game_status_handler",
    "handlers.game_status.endless_road_handler",
    "handlers.game_status.nightwave_handler",
    "handlers.subscription.fissure_subscription_handler",
    "handlers.subscription.bounty_handler",
    "handlers.archimedea.archimedea_handler",
    "handlers.temporal_archimedea.temporal_archimedea_handler",
    "handlers.research.research_handler",
    "handlers.game_status.calendar_handler",
    "handlers.game_status.void_trader_handler",
]


def load_handlers() -> None:
    """Import all handler modules so NoneBot can register them."""
    for module_name in HANDLER_MODULES:
        import_module(module_name)
