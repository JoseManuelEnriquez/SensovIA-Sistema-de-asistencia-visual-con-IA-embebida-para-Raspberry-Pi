import pytest
import sys
from unittest.mock import MagicMock

# Mock de GPIO a nivel de módulo, antes de cualquier import
sys.modules["RPi.GPIO"] = MagicMock()

