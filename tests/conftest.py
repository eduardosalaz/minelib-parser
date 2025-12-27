"""Pytest configuration and fixtures."""

from io import StringIO

import pytest


@pytest.fixture
def sample_precedence_data() -> str:
    """Sample precedence file content."""
    return """% Sample precedence file
0 0
1 1 0
2 1 0
3 2 1 2
4 3 1 2 3
"""


@pytest.fixture
def sample_upit_data() -> str:
    """Sample UPIT optimization file content."""
    return """% Sample UPIT file
NAME: test_instance
TYPE: UPIT
NBLOCKS: 5
OBJECTIVE_FUNCTION:
0 -100.0
1 50.0
2 75.0
3 200.0
4 -25.0
EOF
"""


@pytest.fixture
def sample_cpit_data() -> str:
    """Sample CPIT optimization file content."""
    return """% Sample CPIT file
NAME: test_cpit
TYPE: CPIT
NBLOCKS: 5
NPERIODS: 3
NRESOURCE SIDE CONSTRAINTS: 2
DISCOUNT RATE: 0.1
OBJECTIVE_FUNCTION:
0 -100.0
1 50.0
2 75.0
3 200.0
4 -25.0
RESOURCE CONSTRAINT LIMITS:
0 0 L 1000.0
0 1 L 1000.0
0 2 L 1000.0
1 0 I 0.0 500.0
1 1 I 0.0 500.0
1 2 I 0.0 500.0
RESOURCE CONSTRAINT COEFFICIENTS:
0 0 10.0
0 1 5.0
1 0 8.0
1 1 4.0
2 0 12.0
2 1 6.0
3 0 15.0
3 1 7.0
4 0 9.0
4 1 3.0
EOF
"""


@pytest.fixture
def sample_pcpsp_data() -> str:
    """Sample PCPSP optimization file content."""
    return """% Sample PCPSP file
NAME: test_pcpsp
TYPE: PCPSP
NBLOCKS: 3
NPERIODS: 2
NDESTINATIONS: 2
NRESOURCE SIDE CONSTRAINTS: 1
NGENERAL SIDE CONSTRAINTS: 0
DISCOUNT RATE: 0.1
OBJECTIVE_FUNCTION:
0 -50.0 -100.0
1 100.0 25.0
2 150.0 50.0
RESOURCE CONSTRAINT LIMITS:
0 0 L 500.0
0 1 L 500.0
RESOURCE CONSTRAINT COEFFICIENTS:
0 0 0 10.0
0 1 0 10.0
1 0 0 15.0
1 1 0 15.0
2 0 0 20.0
2 1 0 20.0
EOF
"""


@pytest.fixture
def sample_block_model_data() -> str:
    """Sample block model file content."""
    return """% Sample block model
0 0 0 0 1000.0 0.5
1 1 0 0 1200.0 0.8
2 0 1 0 950.0 0.3
3 1 1 0 1100.0 1.2
4 0 0 1 1050.0 0.6
"""
