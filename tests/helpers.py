"""Home Assistant test helpers, from whichever test package is installed.

``pytest-homeassistant`` is the official package and follows current Home
Assistant releases. ``pytest-homeassistant-custom-component`` covers the older
ones. They cannot be installed together, and each registers its own pytest
plugin, so the only difference for the tests is where the helpers live.
"""

try:
    from pytest_homeassistant.common import (
        MockConfigEntry,
        mock_restore_cache,
        mock_restore_cache_with_extra_data,
    )
except ImportError:
    from pytest_homeassistant_custom_component.common import (
        MockConfigEntry,
        mock_restore_cache,
        mock_restore_cache_with_extra_data,
    )

__all__ = ["MockConfigEntry", "mock_restore_cache", "mock_restore_cache_with_extra_data"]
