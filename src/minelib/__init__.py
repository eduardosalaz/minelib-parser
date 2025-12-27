"""MineLib Parser - A library for parsing MineLib open pit mining problem instances.

MineLib is a library of publicly available test problem instances for three
classical types of open pit mining problems:

- **UPIT** (Ultimate Pit Limit Problem): Maximum-weight closure problem,
  polynomial time solvable.
- **CPIT** (Constrained Pit Limit Problem): NPV maximization with resource
  constraints, NP-hard.
- **PCPSP** (Precedence Constrained Production Scheduling Problem): Variable
  cutoff grades with multiple destinations, NP-hard.

Basic Usage:
    >>> from minelib import parse_upit, parse_precedences
    >>> prec = parse_precedences("instance.prec")
    >>> data = parse_upit("instance.upit", prec_source=prec)
    >>> print(f"Blocks: {data.num_blocks}")

For more information on the MineLib library, see:
    http://mansci.uai.cl/minelib

References:
    Espinoza, D., Goycoolea, M., Moreno, E., & Newman, A. (2012).
    MineLib: A Library of Open Pit Mining Problems.
    Annals of Operations Research.
"""

__version__ = "0.1.0"
__author__ = "Eduardo Salazar"

# Data models
# Exceptions
from .exceptions import (
    FileFormatError,
    MineLibError,
    ParseError,
    ValidationError,
)
from .models import (
    BlockModel,
    BoundType,
    CPITData,
    PCPSPData,
    Precedences,
    ProblemType,
    ResourceLimits,
    UPITData,
)

# Parsers
from .parsers import (
    parse_block_model,
    parse_cpit,
    parse_pcpsp,
    parse_precedences,
    parse_upit,
)

__all__ = [
    # Version
    "__version__",
    # Models
    "BlockModel",
    "BoundType",
    "CPITData",
    "PCPSPData",
    "Precedences",
    "ProblemType",
    "ResourceLimits",
    "UPITData",
    # Parsers
    "parse_block_model",
    "parse_cpit",
    "parse_pcpsp",
    "parse_precedences",
    "parse_upit",
    # Exceptions
    "FileFormatError",
    "MineLibError",
    "ParseError",
    "ValidationError",
]
