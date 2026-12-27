from __future__ import annotations

import time
from collections import deque
from typing import Deque, Iterable, Optional, Set, Tuple

from src.board import (
    ALL_ARCS,
    ALL_CELLS,
    Board,
    Cell,
    Domains,
    PEERS,
    build_domains,
    domains_to_board,
    is_valid_board,
)
from src.trace_logger import SolverStats, TraceLogger

Arc = Tuple[Cell, Cell]