"""Connector Registry for managing job discovery connectors"""

from typing import Dict, List, Optional, Type
import importlib

from .base_connector import BaseConnector
from ...schemas.connector_schemas import JobSourceConfigRead


class ConnectorRegistry:
    """
    Registry for all available job discovery connectors.

    Manages connector registration, discovery, and lifecycle.
    """

    _registry: Dict[str, Type[BaseConnector]] = {}
    _instances: Dict[str, BaseConnector] = {}

    @classmethod
    def register(cls, name: str, connector_class: Type[BaseConnector]) -> None:
        """Register a connector class"""
        cls._registry[name] = connector_class

    @classmethod
    def get_connector_class(cls, name: str) -> Optional[Type[BaseConnector]]:
        """Get a connector class by name"""
        return cls._registry.get(name)

    @classmethod
    def get_connector(cls, name: str, config: Optional[JobSourceConfigRead] = None) -> Optional[BaseConnector]:
        """Get an instance of a connector"""
        if name not in cls._instances:
            connector_class = cls.get_connector_class(name)
            if connector_class:
                cls._instances[name] = connector_class(config)
        return cls._instances.get(name)

    @classmethod
    def list_connectors(cls) -> List[str]:
        """List all registered connector names"""
        return list(cls._registry.keys())

    @classmethod
    def get_all_instances(cls) -> Dict[str, BaseConnector]:
        """Get all connector instances"""
        return cls._instances.copy()

    @classmethod
    def clear_instances(cls) -> None:
        """Clear all instances (useful for testing)"""
        cls._instances.clear()

    @classmethod
    def unregister(cls, name: str) -> bool:
        """Unregister a connector"""
        if name in cls._registry:
            del cls._registry[name]
            cls._instances.pop(name, None)
            return True
        return False


# Auto-discover connectors from the connectors directory
def _auto_discover_connectors() -> None:
    """Auto-discover and register connector implementations"""
    import os
    import re

    connectors_path = os.path.dirname(__file__)
    for filename in os.listdir(connectors_path):
        # Match files like {name}_connector.py
        match = re.match(r'(\w+)_connector\.py$', filename)
        if match:
            connector_name = match.group(1).lower()
            if connector_name != 'base':  # Skip base class
                try:
                    module = importlib.import_module(
                        f'.{connector_name}_connector',
                        package='backend.app.services.connectors'
                    )
                    class_name = ''.join(word.capitalize() for word in connector_name.split('_'))
                    if class_name not in ['Base', 'Connector']:
                        connector_class = getattr(module, f'{class_name}Connector', None)
                        if connector_class:
                            ConnectorRegistry.register(connector_name, connector_class)
                except (ImportError, AttributeError):
                    pass  # Skip if module can't be loaded


# Auto-discover on module load
_auto_discover_connectors()

