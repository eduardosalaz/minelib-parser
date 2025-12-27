"""Parsers for MineLib file formats.

This module provides parsers for the three MineLib file types:

- Block-Model Descriptor Files (.blocks)
- Block-Precedence Descriptor Files (.prec)
- Optimization-Model Descriptor Files (.upit, .cpit, .pcpsp)

Example:
    >>> from minelib import parse_upit, parse_precedences
    >>> prec = parse_precedences("instance.prec")
    >>> data = parse_upit("instance.upit", prec_source=prec)
    >>> print(f"Blocks: {data.num_blocks}, Value: {data.total_positive_value()}")
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import TextIO, Union

from .exceptions import FileFormatError, ParseError
from .models import (
    BlockModel,
    CPITData,
    PCPSPData,
    Precedences,
    UPITData,
)
from .utils import (
    is_comment_or_empty,
    open_source,
    parse_float,
    parse_key_value,
    read_next_data_line,
)

FileSource = Union[str, Path, TextIO]


def parse_block_model(
    file_source: FileSource,
    column_names: list[str] | None = None,
) -> BlockModel:
    """Parse a MineLib block-model descriptor file.

    Block model files contain one line per block with ID, coordinates,
    and optional attributes.

    Args:
        file_source: File path or file-like object.
        column_names: Names for columns beyond x, y, z (e.g., ['tonnage', 'grade']).
            If None, columns are named 'attr_0', 'attr_1', etc.

    Returns:
        BlockModel with parsed block data.

    File format:
        <id> <x> <y> <z> [<attr1> <attr2> ...]

    Example:
        >>> model = parse_block_model(
        "mine.blocks", column_names=["tonnage", "cu_grade"]
        )
        >>> block = model.get_block(0)
        >>> print(block["tonnage"], block["cu_grade"])
    """
    data = BlockModel()
    line_num = 0

    with open_source(file_source) as f:
        for line in f:
            line_num += 1
            line = line.strip()
            if is_comment_or_empty(line):
                continue

            parts = line.split()
            if len(parts) < 4:
                raise ParseError(
                    f"Block line requires at least 4 fields (id, x, y, z), "
                    f"got {len(parts)}",
                    line_num,
                )

            try:
                block_id = int(parts[0])
                x, y, z = int(parts[1]), int(parts[2]), int(parts[3])

                block_data: dict[str, float | int | str] = {
                    "x": x,
                    "y": y,
                    "z": z,
                }

                # Parse additional attributes
                for i, val in enumerate(parts[4:]):
                    if column_names and i < len(column_names):
                        col_name = column_names[i]
                    else:
                        col_name = f"attr_{i}"

                    # Try to parse as number
                    try:
                        block_data[col_name] = parse_float(val)
                    except ValueError:
                        block_data[col_name] = val

                data.blocks[block_id] = block_data
                data.num_blocks = max(data.num_blocks, block_id + 1)

            except ValueError as e:
                raise ParseError(f"Failed to parse block data: {e}", line_num) from e

    return data


def parse_precedences(file_source: FileSource) -> Precedences:
    """Parse a MineLib block-precedence descriptor file.

    Args:
        file_source: File path or file-like object.

    Returns:
        Precedences object with parsed relationships.

    File format:
        <block_id> <num_predecessors> <pred_1> <pred_2> ...

    Example:
        >>> prec = parse_precedences("instance.prec")
        >>> print(f"Block 10 requires: {prec.get_predecessors(10)}")
    """
    predecessors: dict[int, list[int]] = {}
    num_blocks = 0
    line_num = 0

    with open_source(file_source) as f:
        for line in f:
            line_num += 1
            line = line.strip()
            if is_comment_or_empty(line):
                continue

            parts = line.split()
            if len(parts) < 2:
                raise ParseError(
                    f"Precedence line requires at least 2 fields, got {len(parts)}",
                    line_num,
                )

            try:
                block_id = int(parts[0])
                num_preds = int(parts[1])

                if len(parts) < 2 + num_preds:
                    raise ParseError(
                        f"Expected {num_preds} predecessors but only "
                        f"{len(parts) - 2} provided",
                        line_num,
                    )

                preds = [int(parts[i]) for i in range(2, 2 + num_preds)]
                predecessors[block_id] = preds
                num_blocks = max(num_blocks, block_id + 1)

            except ValueError as e:
                raise ParseError(f"Failed to parse precedence data: "
                                 f"{e}", line_num) from e

    return Precedences(num_blocks=num_blocks, predecessors=predecessors)


def parse_upit(
    opt_source: FileSource,
    prec_source: FileSource | Precedences | None = None,
) -> UPITData:
    """Parse a UPIT optimization file.

    Args:
        opt_source: Path or file-like object for the .upit file.
        prec_source: Optional precedence source - can be a file path,
            file-like object, or pre-parsed Precedences object.

    Returns:
        UPITData with parsed problem instance.

    Example:
        >>> data = parse_upit("newman1.upit", prec_source="newman1.prec")
        >>> print(f"Optimal pit value upper bound: {data.total_positive_value()}")
    """
    data = UPITData(name="", num_blocks=0)

    with open_source(opt_source) as f:
        for line in f:
            line = line.strip()
            if is_comment_or_empty(line):
                continue

            kv = parse_key_value(line)
            if kv is None:
                continue

            key, value = kv

            if key == "NAME":
                data.name = value
            elif key == "NBLOCKS":
                data.num_blocks = int(value)
            elif key == "OBJECTIVE_FUNCTION":
                for _ in range(data.num_blocks):
                    obj_line = read_next_data_line(f)
                    if obj_line is None:
                        raise FileFormatError(
                            "Unexpected EOF while reading objective function"
                        )
                    parts = obj_line.split()
                    block_id = int(parts[0])
                    data.objective[block_id] = parse_float(parts[1])

    # Handle precedences
    if prec_source is not None:
        if isinstance(prec_source, Precedences):
            data.precedences = prec_source
        else:
            data.precedences = parse_precedences(prec_source)

    return data


def parse_cpit(
    opt_source: FileSource,
    prec_source: FileSource | Precedences | None = None,
) -> CPITData:
    """Parse a CPIT optimization file.

    Args:
        opt_source: Path or file-like object for the .cpit file.
        prec_source: Optional precedence source.

    Returns:
        CPITData with parsed problem instance.

    Example:
        >>> data = parse_cpit("newman1.cpit", prec_source="newman1.prec")
        >>> print(f"Periods: {data.num_periods}, Resources: {data.num_resources}")
    """
    data = CPITData(
        name="",
        num_blocks=0,
        num_periods=0,
        num_resources=0,
        discount_rate=0.0,
    )

    with open_source(opt_source) as f:
        for line in f:
            line = line.strip()
            if is_comment_or_empty(line):
                continue

            kv = parse_key_value(line)
            if kv is None:
                continue

            key, value = kv

            if key == "NAME":
                data.name = value
            elif key == "NBLOCKS":
                data.num_blocks = int(value)
            elif key == "NPERIODS":
                data.num_periods = int(value)
            elif key == "NRESOURCE_SIDE_CONSTRAINTS":
                data.num_resources = int(value)
            elif key == "DISCOUNT_RATE":
                data.discount_rate = parse_float(value)
            elif key == "OBJECTIVE_FUNCTION":
                for _ in range(data.num_blocks):
                    obj_line = read_next_data_line(f)
                    if obj_line is None:
                        raise FileFormatError(
                            "Unexpected EOF while reading objective function"
                        )
                    parts = obj_line.split()
                    data.objective[int(parts[0])] = parse_float(parts[1])

            elif key == "RESOURCE_CONSTRAINT_LIMITS":
                data.resource_limits.lower_bounds = {
                    r: {} for r in range(data.num_resources)
                }
                data.resource_limits.upper_bounds = {
                    r: {} for r in range(data.num_resources)
                }

                for _ in range(data.num_resources * data.num_periods):
                    lim_line = read_next_data_line(f)
                    if lim_line is None:
                        raise FileFormatError(
                            "Unexpected EOF while reading resource limits"
                        )
                    parts = lim_line.split()
                    r, t, ctype = int(parts[0]), int(parts[1]), parts[2].upper()

                    if ctype == "L":
                        data.resource_limits.lower_bounds[r][t] = -math.inf
                        data.resource_limits.upper_bounds[r][t] = parse_float(parts[3])
                    elif ctype == "G":
                        data.resource_limits.lower_bounds[r][t] = parse_float(parts[3])
                        data.resource_limits.upper_bounds[r][t] = math.inf
                    elif ctype == "I":
                        data.resource_limits.lower_bounds[r][t] = parse_float(parts[3])
                        data.resource_limits.upper_bounds[r][t] = parse_float(parts[4])

            elif key == "RESOURCE_CONSTRAINT_COEFFICIENTS":
                while True:
                    coef_line = f.readline()
                    if not coef_line:
                        break
                    coef_line = coef_line.strip()
                    if is_comment_or_empty(coef_line):
                        continue
                    if coef_line.upper() == "EOF":
                        break
                    parts = coef_line.split()
                    if len(parts) < 3:
                        break

                    block_id, resource_id = int(parts[0]), int(parts[1])
                    coef_value = parse_float(parts[2])

                    if block_id not in data.resource_coefficients:
                        data.resource_coefficients[block_id] = {}
                    data.resource_coefficients[block_id][resource_id] = coef_value

    # Handle precedences
    if prec_source is not None:
        if isinstance(prec_source, Precedences):
            data.precedences = prec_source
        else:
            data.precedences = parse_precedences(prec_source)

    return data


def parse_pcpsp(
    opt_source: FileSource,
    prec_source: FileSource | Precedences | None = None,
) -> PCPSPData:
    """Parse a PCPSP optimization file.

    Args:
        opt_source: Path or file-like object for the .pcpsp file.
        prec_source: Optional precedence source.

    Returns:
        PCPSPData with parsed problem instance.

    Example:
        >>> data = parse_pcpsp("newman1.pcpsp", prec_source="newman1.prec")
        >>> print(f"Destinations: {data.num_destinations}")
    """
    data = PCPSPData(
        name="",
        num_blocks=0,
        num_periods=0,
        num_destinations=0,
        num_resources=0,
        num_general_constraints=0,
        discount_rate=0.0,
    )

    with open_source(opt_source) as f:
        for line in f:
            line = line.strip()
            if is_comment_or_empty(line):
                continue

            kv = parse_key_value(line)
            if kv is None:
                continue

            key, value = kv

            if key == "NAME":
                data.name = value
            elif key == "NBLOCKS":
                data.num_blocks = int(value)
            elif key == "NPERIODS":
                data.num_periods = int(value)
            elif key == "NDESTINATIONS":
                data.num_destinations = int(value)
            elif key == "NRESOURCE_SIDE_CONSTRAINTS":
                data.num_resources = int(value)
            elif key == "NGENERAL_SIDE_CONSTRAINTS":
                data.num_general_constraints = int(value)
            elif key == "DISCOUNT_RATE":
                data.discount_rate = parse_float(value)

            elif key == "OBJECTIVE_FUNCTION":
                for _ in range(data.num_blocks):
                    obj_line = read_next_data_line(f)
                    if obj_line is None:
                        raise FileFormatError(
                            "Unexpected EOF while reading objective function"
                        )
                    parts = obj_line.split()
                    block_id = int(parts[0])
                    data.objective[block_id] = {}
                    for d in range(data.num_destinations):
                        data.objective[block_id][d] = parse_float(parts[1 + d])

            elif key == "RESOURCE_CONSTRAINT_LIMITS":
                data.resource_limits.lower_bounds = {
                    r: {} for r in range(data.num_resources)
                }
                data.resource_limits.upper_bounds = {
                    r: {} for r in range(data.num_resources)
                }

                for _ in range(data.num_resources * data.num_periods):
                    lim_line = read_next_data_line(f)
                    if lim_line is None:
                        raise FileFormatError(
                            "Unexpected EOF while reading resource limits"
                        )
                    parts = lim_line.split()
                    r, t, ctype = int(parts[0]), int(parts[1]), parts[2].upper()

                    if ctype == "L":
                        data.resource_limits.lower_bounds[r][t] = -math.inf
                        data.resource_limits.upper_bounds[r][t] = parse_float(parts[3])
                    elif ctype == "G":
                        data.resource_limits.lower_bounds[r][t] = parse_float(parts[3])
                        data.resource_limits.upper_bounds[r][t] = math.inf
                    elif ctype == "I":
                        data.resource_limits.lower_bounds[r][t] = parse_float(parts[3])
                        data.resource_limits.upper_bounds[r][t] = parse_float(parts[4])

            elif key == "RESOURCE_CONSTRAINT_COEFFICIENTS":
                while True:
                    coef_line = f.readline()
                    if not coef_line:
                        break
                    coef_line = coef_line.strip()
                    if is_comment_or_empty(coef_line):
                        continue
                    if coef_line.upper() == "EOF":
                        break

                    # Check if this looks like a new section header
                    if ":" in coef_line:
                        # Put this line back for the main loop to handle
                        # by breaking and letting the next iteration pick it up
                        break

                    parts = coef_line.split()
                    if len(parts) < 4:
                        break

                    block_id = int(parts[0])
                    dest_id = int(parts[1])
                    resource_id = int(parts[2])
                    coef_value = parse_float(parts[3])

                    if block_id not in data.resource_coefficients:
                        data.resource_coefficients[block_id] = {}
                    if dest_id not in data.resource_coefficients[block_id]:
                        data.resource_coefficients[block_id][dest_id] = {}
                    data.resource_coefficients[block_id][dest_id][resource_id] = coef_value # noqa: E501

            elif key == "GENERAL_CONSTRAINT_COEFFICIENTS":
                while True:
                    coef_line = f.readline()
                    if not coef_line:
                        break
                    coef_line = coef_line.strip()
                    if is_comment_or_empty(coef_line):
                        continue
                    if coef_line.upper() == "EOF":
                        break
                    if ":" in coef_line:
                        break

                    parts = coef_line.split()
                    if len(parts) < 5:
                        break

                    block_id = int(parts[0])
                    dest_id = int(parts[1])
                    period = int(parts[2])
                    row = int(parts[3])
                    coef_value = parse_float(parts[4])

                    if block_id not in data.general_coefficients:
                        data.general_coefficients[block_id] = {}
                    if dest_id not in data.general_coefficients[block_id]:
                        data.general_coefficients[block_id][dest_id] = {}
                    if period not in data.general_coefficients[block_id][dest_id]:
                        data.general_coefficients[block_id][dest_id][period] = {}
                    data.general_coefficients[block_id][dest_id][period][row] = coef_value # noqa: E501

            elif key == "GENERAL_CONSTRAINT_LIMITS":
                for _ in range(data.num_general_constraints):
                    lim_line = read_next_data_line(f)
                    if lim_line is None:
                        raise FileFormatError(
                            "Unexpected EOF while reading general constraint limits"
                        )
                    parts = lim_line.split()
                    row, ctype = int(parts[0]), parts[1].upper()

                    if ctype == "L":
                        data.general_limits[row] = (-math.inf, parse_float(parts[2]))
                    elif ctype == "G":
                        data.general_limits[row] = (parse_float(parts[2]), math.inf)
                    elif ctype == "I":
                        data.general_limits[row] = (
                            parse_float(parts[2]),
                            parse_float(parts[3]),
                        )

    # Handle precedences
    if prec_source is not None:
        if isinstance(prec_source, Precedences):
            data.precedences = prec_source
        else:
            data.precedences = parse_precedences(prec_source)

    return data

