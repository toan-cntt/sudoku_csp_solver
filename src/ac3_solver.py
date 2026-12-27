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


#hàm sao chép miền giá trị
def _clone_domains(domains: Domains) -> Domains:
    return {cell: values.copy() for cell, values in domains.items()}


#hàm revise
#bước kiểm tra tính nhất quán cung (arc consistency)
def revise(
    domains: Domains,
    xi: Cell,
    xj: Cell,
    stats: SolverStats,
    logger: TraceLogger,
) -> bool:
    """
    Loại bỏ giá trị trong D(Xi) không có giá trị hỗ trợ ở D(Xj) với ràng buộc Xi != Xj.
    Với ràng buộc khác nhau, một giá trị x bị loại khi và chỉ khi D(Xj) = {x}.
    """
    if len(domains[xj]) != 1:
        return False

    #lấy phần tử duy nhất trong set của xj mà không cần chuyển thành list.
    only_val = next(iter(domains[xj]))
    #Khi xj có từ 2 giá trị trở lên (hoặc rỗng), mọi giá trị trong domains[xi] đều có ít nhất một giá trị khác ở domains[xj] để thỏa Xi != Xj, nên không cần cắt gì.
    if only_val in domains[xi]:
        #Cắt trực tiếp tại chỗ (in-place) trên domains[xi], tăng stats.domain_prunings, ghi log tọa độ 1-based (+ 1) và trả về True.
        domains[xi].remove(only_val)
        stats.domain_prunings += 1
        logger.log(
            f"AC-3 cắt miền ({xi[0] + 1},{xi[1] + 1}): loại {only_val} "
            f"(do ({xj[0] + 1},{xj[1] + 1})={only_val}) -> còn {sorted(domains[xi])}"
        )
        return True
    return False