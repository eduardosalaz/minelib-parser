# MineLib Parser

A Python library for parsing [MineLib](http://mansci.uai.cl/minelib) open pit mining optimization problem instances.

[![PyPI version](https://badge.fury.io/py/minelib.svg)](https://badge.fury.io/py/minelib)
[![Python versions](https://img.shields.io/pypi/pyversions/minelib.svg)](https://pypi.org/project/minelib/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Overview

MineLib is a library of publicly available test problem instances for three classical types of open pit mining problems:

- **UPIT** (Ultimate Pit Limit Problem): Determines the optimal pit boundary to maximize undiscounted value. This is a maximum-weight closure problem, solvable in polynomial time.

- **CPIT** (Constrained Pit Limit Problem): Extends UPIT with time periods and resource constraints to maximize discounted NPV. This problem is NP-hard.

- **PCPSP** (Precedence Constrained Production Scheduling Problem): Further extends CPIT with variable cutoff grades and multiple destinations (e.g., processing plant vs. waste dump). Also NP-hard.

## Installation

```bash
pip install minelib
```

## Quick Start

### Parsing Local Files

```python
from minelib import parse_upit, parse_cpit, parse_pcpsp, parse_precedences

# Parse precedence relationships
precedences = parse_precedences("instance.prec")

# Parse UPIT instance
upit_data = parse_upit("instance.upit", prec_source=precedences)
print(f"UPIT: {upit_data.num_blocks} blocks")
print(f"Total positive value: {upit_data.total_positive_value():,.0f}")

# Parse CPIT instance
cpit_data = parse_cpit("instance.cpit", prec_source=precedences)
print(f"CPIT: {cpit_data.num_periods} periods, {cpit_data.num_resources} resources")

# Parse PCPSP instance
pcpsp_data = parse_pcpsp("instance.pcpsp", prec_source=precedences)
print(f"PCPSP: {pcpsp_data.num_destinations} destinations")
```

### Working with Data

```python
# Access block values
for block_id, profit in upit_data.objective.items():
    print(f"Block {block_id}: ${profit:,.2f}")

# Access precedence relationships
for block_id in range(upit_data.num_blocks):
    preds = upit_data.precedences.get_predecessors(block_id)
    if preds:
        print(f"Block {block_id} requires blocks {preds}")

# Calculate discounted profits for CPIT
for period in range(cpit_data.num_periods):
    profit = cpit_data.get_discounted_profit(block=0, period=period)
    print(f"Block 0, Period {period}: ${profit:,.2f}")

# Get resource bounds for CPIT
for r in range(cpit_data.num_resources):
    for t in range(cpit_data.num_periods):
        lb, ub = cpit_data.resource_limits.get_bounds(r, t)
        print(f"Resource {r}, Period {t}: [{lb}, {ub}]")
```

## File Formats

### Block-Precedence Descriptor File (`.prec`)

```
% Comment line
<block_id> <num_predecessors> <pred_1> <pred_2> ...
```

Example:
```
0 0
1 1 0
2 1 0
3 2 1 2
```

### UPIT Optimization File (`.upit`)

```
NAME: instance_name
TYPE: UPIT
NBLOCKS: 100
OBJECTIVE_FUNCTION:
0 150.5
1 -25.0
...
EOF
```

### CPIT Optimization File (`.cpit`)

```
NAME: instance_name
TYPE: CPIT
NBLOCKS: 100
NPERIODS: 10
NRESOURCE SIDE CONSTRAINTS: 2
DISCOUNT RATE: 0.10
OBJECTIVE_FUNCTION:
...
RESOURCE CONSTRAINT LIMITS:
...
RESOURCE CONSTRAINT COEFFICIENTS:
...
EOF
```

### PCPSP Optimization File (`.pcpsp`)

```
NAME: instance_name
TYPE: PCPSP
NBLOCKS: 100
NPERIODS: 10
NDESTINATIONS: 2
NRESOURCE SIDE CONSTRAINTS: 2
NGENERAL SIDE CONSTRAINTS: 0
DISCOUNT RATE: 0.10
OBJECTIVE_FUNCTION:
...
RESOURCE CONSTRAINT LIMITS:
...
RESOURCE CONSTRAINT COEFFICIENTS:
...
EOF
```

## Data Models

### Precedences

```python
@dataclass
class Precedences:
    num_blocks: int
    predecessors: dict[int, list[int]]
    
    def get_predecessors(self, block_id: int) -> list[int]: ...
    def num_precedence_arcs(self) -> int: ...
```

### UPITData

```python
@dataclass
class UPITData:
    name: str
    num_blocks: int
    objective: dict[int, float]
    precedences: Precedences | None
    
    def total_positive_value(self) -> float: ...
    def total_negative_value(self) -> float: ...
```

### CPITData

```python
@dataclass
class CPITData:
    name: str
    num_blocks: int
    num_periods: int
    num_resources: int
    discount_rate: float
    objective: dict[int, float]
    resource_limits: ResourceLimits
    resource_coefficients: dict[int, dict[int, float]]
    precedences: Precedences | None
    
    def get_discounted_profit(self, block: int, period: int) -> float: ...
    def get_resource_coefficient(self, block: int, resource: int) -> float: ...
```

### PCPSPData

```python
@dataclass
class PCPSPData:
    name: str
    num_blocks: int
    num_periods: int
    num_destinations: int
    num_resources: int
    num_general_constraints: int
    discount_rate: float
    objective: dict[int, dict[int, float]]
    resource_limits: ResourceLimits
    resource_coefficients: dict[int, dict[int, dict[int, float]]]
    general_coefficients: dict[...]
    general_limits: dict[int, tuple[float, float]]
    precedences: Precedences | None
    
    def get_discounted_profit(self, block: int, destination: int, period: int) -> float: ...
    def get_resource_coefficient(self, block: int, destination: int, resource: int) -> float: ...
```

## Exception Handling

```python
from minelib import ParseError, FileFormatError, MineLibError

try:
    data = parse_upit("corrupted.upit")
except ParseError as e:
    print(f"Parse error at line {e.line_number}: {e}")
except FileFormatError as e:
    print(f"Invalid file format: {e}")
except MineLibError as e:
    print(f"General MineLib error: {e}")
```

## Development

```bash
# Clone the repository
git clone https://github.com/yourusername/minelib-parser.git
cd minelib-parser

# Install in development mode with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run type checking
mypy src/minelib

# Run linter
ruff check src/minelib
```

## References

Espinoza, D., Goycoolea, M., Moreno, E., & Newman, A. (2012). MineLib: A Library of Open Pit Mining Problems. *Annals of Operations Research*.

## License

MIT License - see [LICENSE](LICENSE) for details.
