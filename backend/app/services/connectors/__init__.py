"""Job Discovery Connectors Package"""

from .base_connector import BaseConnector
from .connector_registry import ConnectorRegistry
from .adzuna_connector import AdzunaConnector
from .remotive_connector import RemotiveConnector
from .greenhouse_connector import GreenhouseConnector
from .lever_connector import LeverConnector

# Register built-in connectors (auto-discovery also picks these up)
ConnectorRegistry.register('adzuna', AdzunaConnector)
ConnectorRegistry.register('remotive', RemotiveConnector)
ConnectorRegistry.register('greenhouse', GreenhouseConnector)
ConnectorRegistry.register('lever', LeverConnector)

__all__ = [
    "BaseConnector",
    "ConnectorRegistry",
    "AdzunaConnector",
    "RemotiveConnector",
    "GreenhouseConnector",
    "LeverConnector",
]

