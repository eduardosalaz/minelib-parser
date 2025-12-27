"""Tests for MineLib parsers."""

import math
from io import StringIO

import pytest

from minelib import (
    parse_block_model,
    parse_cpit,
    parse_pcpsp,
    parse_precedences,
    parse_upit,
)
from minelib.exceptions import ParseError


class TestParsePrecedences:
    """Tests for parse_precedences function."""

    def test_parse_basic(self, sample_precedence_data: str) -> None:
        """Test parsing basic precedence data."""
        prec = parse_precedences(StringIO(sample_precedence_data))

        assert prec.num_blocks == 5
        assert prec.get_predecessors(0) == []
        assert prec.get_predecessors(1) == [0]
        assert prec.get_predecessors(2) == [0]
        assert prec.get_predecessors(3) == [1, 2]
        assert prec.get_predecessors(4) == [1, 2, 3]

    def test_num_arcs(self, sample_precedence_data: str) -> None:
        """Test counting precedence arcs."""
        prec = parse_precedences(StringIO(sample_precedence_data))
        # 0 + 1 + 1 + 2 + 3 = 7 arcs
        assert prec.num_precedence_arcs() == 7

    def test_nonexistent_block(self, sample_precedence_data: str) -> None:
        """Test that nonexistent blocks return empty list."""
        prec = parse_precedences(StringIO(sample_precedence_data))
        assert prec.get_predecessors(999) == []

    def test_empty_file(self) -> None:
        """Test parsing empty file."""
        prec = parse_precedences(StringIO(""))
        assert prec.num_blocks == 0
        assert prec.num_precedence_arcs() == 0

    def test_comments_ignored(self) -> None:
        """Test that comment lines are ignored."""
        data = """% This is a comment
        % Another comment
        0 0
        % Inline comment
        1 1 0
        """
        prec = parse_precedences(StringIO(data))
        assert prec.num_blocks == 2


class TestParseUPIT:
    """Tests for parse_upit function."""

    def test_parse_basic(self, sample_upit_data: str) -> None:
        """Test parsing basic UPIT data."""
        data = parse_upit(StringIO(sample_upit_data))

        assert data.name == "test_instance"
        assert data.num_blocks == 5
        assert data.objective[0] == -100.0
        assert data.objective[1] == 50.0
        assert data.objective[3] == 200.0

    def test_with_precedences(
        self, sample_upit_data: str, sample_precedence_data: str
    ) -> None:
        """Test parsing UPIT with precedences."""
        prec = parse_precedences(StringIO(sample_precedence_data))
        data = parse_upit(StringIO(sample_upit_data), prec_source=prec)

        assert data.precedences is not None
        assert data.precedences.num_blocks == 5
        assert data.precedences.get_predecessors(4) == [1, 2, 3]

    def test_total_values(self, sample_upit_data: str) -> None:
        """Test value calculation methods."""
        data = parse_upit(StringIO(sample_upit_data))

        # Positive: 50 + 75 + 200 = 325
        assert data.total_positive_value() == 325.0
        # Negative: -100 + -25 = -125
        assert data.total_negative_value() == -125.0


class TestParseCPIT:
    """Tests for parse_cpit function."""

    def test_parse_basic(self, sample_cpit_data: str) -> None:
        """Test parsing basic CPIT data."""
        data = parse_cpit(StringIO(sample_cpit_data))

        assert data.name == "test_cpit"
        assert data.num_blocks == 5
        assert data.num_periods == 3
        assert data.num_resources == 2
        assert data.discount_rate == 0.1

    def test_objective(self, sample_cpit_data: str) -> None:
        """Test objective coefficients."""
        data = parse_cpit(StringIO(sample_cpit_data))

        assert data.objective[0] == -100.0
        assert data.objective[3] == 200.0

    def test_resource_limits(self, sample_cpit_data: str) -> None:
        """Test resource constraint limits."""
        data = parse_cpit(StringIO(sample_cpit_data))

        # Resource 0 has upper bound only (L type)
        assert data.resource_limits.lower_bounds[0][0] == -math.inf
        assert data.resource_limits.upper_bounds[0][0] == 1000.0

        # Resource 1 has interval (I type)
        assert data.resource_limits.lower_bounds[1][0] == 0.0
        assert data.resource_limits.upper_bounds[1][0] == 500.0

    def test_resource_coefficients(self, sample_cpit_data: str) -> None:
        """Test resource constraint coefficients."""
        data = parse_cpit(StringIO(sample_cpit_data))

        assert data.resource_coefficients[0][0] == 10.0
        assert data.resource_coefficients[0][1] == 5.0
        assert data.resource_coefficients[3][0] == 15.0

    def test_get_resource_coefficient(self, sample_cpit_data: str) -> None:
        """Test resource coefficient getter method."""
        data = parse_cpit(StringIO(sample_cpit_data))

        assert data.get_resource_coefficient(0, 0) == 10.0
        assert data.get_resource_coefficient(999, 0) == 0.0  # Nonexistent

    def test_discounted_profit(self, sample_cpit_data: str) -> None:
        """Test discounted profit calculation."""
        data = parse_cpit(StringIO(sample_cpit_data))

        # Block 3 has profit 200.0, discount rate 0.1
        # Period 0: 200 / 1.1^0 = 200
        # Period 1: 200 / 1.1^1 = 181.818...
        # Period 2: 200 / 1.1^2 = 165.289...
        assert data.get_discounted_profit(3, 0) == pytest.approx(200.0)
        assert data.get_discounted_profit(3, 1) == pytest.approx(200.0 / 1.1)
        assert data.get_discounted_profit(3, 2) == pytest.approx(200.0 / 1.21)


class TestParsePCPSP:
    """Tests for parse_pcpsp function."""

    def test_parse_basic(self, sample_pcpsp_data: str) -> None:
        """Test parsing basic PCPSP data."""
        data = parse_pcpsp(StringIO(sample_pcpsp_data))

        assert data.name == "test_pcpsp"
        assert data.num_blocks == 3
        assert data.num_periods == 2
        assert data.num_destinations == 2
        assert data.num_resources == 1
        assert data.num_general_constraints == 0
        assert data.discount_rate == 0.1

    def test_objective_by_destination(self, sample_pcpsp_data: str) -> None:
        """Test objective coefficients by destination."""
        data = parse_pcpsp(StringIO(sample_pcpsp_data))

        # Block 1: destination 0 = 100, destination 1 = 25
        assert data.objective[1][0] == 100.0
        assert data.objective[1][1] == 25.0

    def test_resource_coefficients_3d(self, sample_pcpsp_data: str) -> None:
        """Test 3D resource coefficients [block][dest][resource]."""
        data = parse_pcpsp(StringIO(sample_pcpsp_data))

        assert data.resource_coefficients[0][0][0] == 10.0
        assert data.resource_coefficients[1][0][0] == 15.0
        assert data.resource_coefficients[2][1][0] == 20.0

    def test_discounted_profit_by_destination(self, sample_pcpsp_data: str) -> None:
        """Test discounted profit calculation with destinations."""
        data = parse_pcpsp(StringIO(sample_pcpsp_data))

        # Block 2, destination 0, period 1: 150 / 1.1 = 136.36...
        assert data.get_discounted_profit(2, 0, 1) == pytest.approx(150.0 / 1.1)


class TestParseBlockModel:
    """Tests for parse_block_model function."""

    def test_parse_basic(self, sample_block_model_data: str) -> None:
        """Test parsing basic block model data."""
        model = parse_block_model(
            StringIO(sample_block_model_data),
            column_names=["tonnage", "grade"],
        )

        assert model.num_blocks == 5
        assert len(model.blocks) == 5

    def test_coordinates(self, sample_block_model_data: str) -> None:
        """Test block coordinates."""
        model = parse_block_model(StringIO(sample_block_model_data))

        coords = model.get_coordinates(0)
        assert coords == (0, 0, 0)

        coords = model.get_coordinates(4)
        assert coords == (0, 0, 1)

    def test_attributes(self, sample_block_model_data: str) -> None:
        """Test block attributes with named columns."""
        model = parse_block_model(
            StringIO(sample_block_model_data),
            column_names=["tonnage", "grade"],
        )

        block = model.get_block(1)
        assert block is not None
        assert block["tonnage"] == 1200.0
        assert block["grade"] == 0.8

    def test_default_column_names(self, sample_block_model_data: str) -> None:
        """Test default column naming."""
        model = parse_block_model(StringIO(sample_block_model_data))

        block = model.get_block(0)
        assert block is not None
        assert "attr_0" in block
        assert "attr_1" in block

    def test_nonexistent_block(self, sample_block_model_data: str) -> None:
        """Test getting nonexistent block."""
        model = parse_block_model(StringIO(sample_block_model_data))
        assert model.get_block(999) is None
        assert model.get_coordinates(999) is None
