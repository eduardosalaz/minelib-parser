"""Data models for MineLib problem instances.

This module defines dataclasses for representing the three main problem types
in the MineLib library:

- UPIT (Ultimate Pit Limit Problem)
- CPIT (Constrained Pit Limit Problem)
- PCPSP (Precedence Constrained Production Scheduling Problem)
"""

from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import dataclass, field
from enum import Enum


class ProblemType(Enum):
    """MineLib problem types."""

    UPIT = "UPIT"
    CPIT = "CPIT"
    PCPSP = "PCPSP"


class BoundType(Enum):
    """Constraint bound types."""

    LESS_THAN = "L"  # <= upper bound only
    GREATER_THAN = "G"  # >= lower bound only
    INTERVAL = "I"  # lower <= x <= upper


@dataclass
class Precedences:
    """Block precedence relationships.

    Represents the directed acyclic graph of precedence constraints where
    each block may have multiple predecessor blocks that must be extracted
    before it.

    Attributes:
        num_blocks: Total number of blocks in the model.
        predecessors: Mapping from block ID to list of predecessor block IDs.

    Example:
        >>> prec = Precedences(num_blocks=100)
        >>> prec.predecessors[10] = [1, 2, 3]  # Block 10 requires 1, 2, 3
        >>> prec.get_predecessors(10)
        [1, 2, 3]
    """

    num_blocks: int
    predecessors: dict[int, list[int]] = field(default_factory=dict)

    def get_predecessors(self, block_id: int) -> list[int]:
        """Get predecessor blocks for a given block.

        Args:
            block_id: The block identifier.

        Returns:
            List of predecessor block IDs, empty if none exist.
        """
        return self.predecessors.get(block_id, [])

    def num_precedence_arcs(self) -> int:
        """Count total number of precedence arcs.

        Returns:
            Total count of precedence relationships.
        """
        return sum(len(preds) for preds in self.predecessors.values())

    def blocks_with_predecessors(self) -> Iterator[int]:
        """Iterate over blocks that have predecessors.

        Yields:
            Block IDs that have at least one predecessor.
        """
        for block_id, preds in self.predecessors.items():
            if preds:
                yield block_id

    def __repr__(self) -> str:
        return (
            f"Precedences(num_blocks={self.num_blocks}, "
            f"num_arcs={self.num_precedence_arcs()})"
        )


@dataclass
class ResourceLimits:
    """Resource constraint bounds by resource and time period.

    Stores lower and upper bounds for operational resource constraints,
    indexed by resource ID and time period.

    Attributes:
        lower_bounds: Nested dict mapping resource -> period -> lower bound.
        upper_bounds: Nested dict mapping resource -> period -> upper bound.

    Note:
        Use -inf for no lower bound and +inf for no upper bound.
    """

    lower_bounds: dict[int, dict[int, float]] = field(default_factory=dict)
    upper_bounds: dict[int, dict[int, float]] = field(default_factory=dict)

    def get_bounds(
        self, resource: int, period: int
    ) -> tuple[float, float]:
        """Get bounds for a specific resource and period.

        Args:
            resource: Resource identifier.
            period: Time period.

        Returns:
            Tuple of (lower_bound, upper_bound).
        """
        lower = self.lower_bounds.get(resource, {}).get(period, -math.inf)
        upper = self.upper_bounds.get(resource, {}).get(period, math.inf)
        return (lower, upper)

    def set_bounds(
        self,
        resource: int,
        period: int,
        lower: float = -math.inf,
        upper: float = math.inf,
    ) -> None:
        """Set bounds for a specific resource and period.

        Args:
            resource: Resource identifier.
            period: Time period.
            lower: Lower bound (default: -inf).
            upper: Upper bound (default: +inf).
        """
        if resource not in self.lower_bounds:
            self.lower_bounds[resource] = {}
            self.upper_bounds[resource] = {}
        self.lower_bounds[resource][period] = lower
        self.upper_bounds[resource][period] = upper


@dataclass
class BlockModel:
    """Geological block model data.

    Stores block-level information including coordinates and arbitrary
    attributes like tonnage, grade, etc.

    Attributes:
        num_blocks: Total number of blocks.
        blocks: Mapping from block ID to block data dict containing
            'x', 'y', 'z' coordinates and any additional attributes.
    """

    num_blocks: int = 0
    blocks: dict[int, dict[str, float | int | str]] = field(default_factory=dict)

    def get_block(self, block_id: int) -> dict[str, float | int | str] | None:
        """Get data for a specific block.

        Args:
            block_id: The block identifier.

        Returns:
            Dict with block data or None if not found.
        """
        return self.blocks.get(block_id)

    def get_coordinates(self, block_id: int) -> tuple[int, int, int] | None:
        """Get (x, y, z) coordinates for a block.

        Args:
            block_id: The block identifier.

        Returns:
            Tuple of (x, y, z) coordinates or None if block not found.
        """
        block = self.blocks.get(block_id)
        if block is None:
            return None
        return (int(block["x"]), int(block["y"]), int(block["z"]))


@dataclass
class UPITData:
    """Data for Ultimate Pit Limit Problem.

    The UPIT problem determines the set of blocks to extract to maximize
    value subject to precedence constraints. It is a maximum-weight closure
    problem solvable in polynomial time.

    Attributes:
        name: Instance name.
        num_blocks: Number of blocks.
        objective: Mapping from block ID to profit value.
        precedences: Block precedence relationships (optional).

    Mathematical formulation:
        max  sum_{b} p_b * x_b
        s.t. x_b <= x_{b'} for all b' in predecessors(b)
             x_b in {0, 1}
    """

    name: str
    num_blocks: int
    objective: dict[int, float] = field(default_factory=dict)
    precedences: Precedences | None = None

    def total_positive_value(self) -> float:
        """Sum of all positive block values."""
        return sum(v for v in self.objective.values() if v > 0)

    def total_negative_value(self) -> float:
        """Sum of all negative block values (waste cost)."""
        return sum(v for v in self.objective.values() if v < 0)


@dataclass
class CPITData:
    """Data for Constrained Pit Limit Problem.

    The CPIT problem extends UPIT by introducing time periods and resource
    constraints. It maximizes discounted NPV subject to precedence and
    operational resource constraints. This problem is NP-hard.

    Attributes:
        name: Instance name.
        num_blocks: Number of blocks.
        num_periods: Number of time periods.
        num_resources: Number of resource constraint types.
        discount_rate: Rate for NPV calculation.
        objective: Mapping from block ID to undiscounted profit.
        resource_limits: Resource bounds by period.
        resource_coefficients: Resource usage coefficients [block][resource].
        precedences: Block precedence relationships (optional).

    Note:
        The discounted profit for block b at time t is:
        p_bt = p_b / (1 + discount_rate)^t
    """

    name: str
    num_blocks: int
    num_periods: int
    num_resources: int
    discount_rate: float
    objective: dict[int, float] = field(default_factory=dict)
    resource_limits: ResourceLimits = field(default_factory=ResourceLimits)
    resource_coefficients: dict[int, dict[int, float]] = field(default_factory=dict)
    precedences: Precedences | None = None

    def get_discounted_profit(self, block: int, period: int) -> float:
        """Calculate discounted profit for a block at a given period.

        Args:
            block: Block identifier.
            period: Time period (0-indexed).

        Returns:
            Discounted profit value.
        """
        base_profit = self.objective.get(block, 0.0)
        return base_profit / ((1 + self.discount_rate) ** period)

    def get_resource_coefficient(self, block: int, resource: int) -> float:
        """Get resource consumption coefficient for a block.

        Args:
            block: Block identifier.
            resource: Resource identifier.

        Returns:
            Resource coefficient, 0.0 if not defined.
        """
        return self.resource_coefficients.get(block, {}).get(resource, 0.0)


@dataclass
class PCPSPData:
    """Data for Precedence Constrained Production Scheduling Problem.

    PCPSP extends CPIT by allowing variable cutoff grades through multiple
    destinations (e.g., processing plant vs waste dump). It determines both
    when to extract each block and where to send it.

    Attributes:
        name: Instance name.
        num_blocks: Number of blocks.
        num_periods: Number of time periods.
        num_destinations: Number of processing destinations.
        num_resources: Number of resource constraint types.
        num_general_constraints: Number of general side constraints.
        discount_rate: Rate for NPV calculation.
        objective: Profit by [block][destination].
        resource_limits: Resource bounds by period.
        resource_coefficients: Resource usage by [block][destination][resource].
        general_coefficients: General constraint coefficients.
        general_limits: General constraint bounds by row.
        precedences: Block precedence relationships (optional).

    Note:
        The y variables (continuous) represent what fraction of a block
        goes to each destination. The x variables (binary) indicate whether
        a block is extracted in a given period.
    """

    name: str
    num_blocks: int
    num_periods: int
    num_destinations: int
    num_resources: int
    num_general_constraints: int
    discount_rate: float
    objective: dict[int, dict[int, float]] = field(default_factory=dict)
    resource_limits: ResourceLimits = field(default_factory=ResourceLimits)
    resource_coefficients: dict[int, dict[int, dict[int, float]]] = field(
        default_factory=dict
    )
    general_coefficients: dict[int, dict[int, dict[int, dict[int, float]]]] = field(
        default_factory=dict
    )
    general_limits: dict[int, tuple[float, float]] = field(default_factory=dict)
    precedences: Precedences | None = None

    def get_discounted_profit(
        self, block: int, destination: int, period: int
    ) -> float:
        """Calculate discounted profit for a block-destination-period combination.

        Args:
            block: Block identifier.
            destination: Destination identifier.
            period: Time period (0-indexed).

        Returns:
            Discounted profit value.
        """
        base_profit = self.objective.get(block, {}).get(destination, 0.0)
        return base_profit / ((1 + self.discount_rate) ** period)

    def get_resource_coefficient(
        self, block: int, destination: int, resource: int
    ) -> float:
        """Get resource consumption coefficient.

        Args:
            block: Block identifier.
            destination: Destination identifier.
            resource: Resource identifier.

        Returns:
            Resource coefficient, 0.0 if not defined.
        """
        return (
            self.resource_coefficients.get(block, {})
            .get(destination, {})
            .get(resource, 0.0)
        )
