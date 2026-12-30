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


#triển khai thuật toán AC-3 (Arc Consistency Algorithm #3)
def ac3(
    domains: Domains,
    stats: SolverStats,
    logger: TraceLogger,
    initial_queue: Optional[Iterable[Arc]] = None,
) -> bool:
    """Thuật toán lan truyền ràng buộc AC-3. Trả về False nếu phát hiện miền rỗng."""
    #Khởi tạo hàng đợi cung
    arc_list = ALL_ARCS if initial_queue is None else list(initial_queue)
    queue: Deque[Arc] = deque(arc_list)
    in_queue: Set[Arc] = set(arc_list)

    #Vòng lặp kiểm tra
    while queue:
        xi, xj = queue.popleft()
        in_queue.discard((xi, xj))
        stats.arcs_checked += 1

        if revise(domains, xi, xj, stats, logger):
            #Xử lý khi domains[xi] bị thu hẹp (revise trả về True):
            #ghi log mâu thuẫn và trả về False ngay để cắt nhánh.
            if not domains[xi]:
                logger.log(
                    f"AC-3 phát hiện mâu thuẫn: miền ({xi[0] + 1},{xi[1] + 1}) rỗng -> cắt nhánh!"
                )
                return False
            #Ngược lại, đẩy các cung lân cận, vào hàng đợi nếu chưa có trong in_queue, nhằm lan truyền tiếp hệ quả sang các ô liên quan.
            for xk in PEERS[xi]:
                if xk != xj and (xk, xi) not in in_queue:
                    queue.append((xk, xi))
                    in_queue.add((xk, xi))
    return True


#dùng để chọn ô Sudoku chưa được chốt giá trị (tức là miền giá trị vẫn còn > 1 ứng viên) cho bước tiếp theo của thuật toán backtrack, với hai chế độ điều khiển bởi use_mrv.
def _select_unassigned_var(domains: Domains, use_mrv: bool) -> Optional[Cell]:
    #Duyệt tuần tự qua ALL_CELLS: khi false - Cách này giữ nguyên thứ tự chọn biến giống Backtracking thuần để so sánh công bằng trong benchmark
    if not use_mrv:
        for cell in ALL_CELLS:
            #trả về ô đầu tiên có miền giá trị > 1 (tức là chưa được gán giá trị duy nhất).
            if len(domains[cell]) > 1:
                return cell
        return None

    #Khởi tạo best_size = 10 (lớn hơn kích thước miền tối đa 9 của Sudoku chuẩn) rồi tìm ô có 1 < size < best_size, tức là ô ít lựa chọn còn lại nhất để phát hiện mâu thuẫn sớm hơn
    best_cell: Optional[Cell] = None
    best_size = 10
    for cell in ALL_CELLS:
        size = len(domains[cell])
        if 1 < size < best_size:
            best_size = size
            best_cell = cell
            #Dừng sớm Đúng về mặt thuật toán nhưng hơi tham lam — nó lấy ô đầu tiên có 2 ứng viên theo ALL_CELLS thay vì so sánh thêm các ô có kích thước 2 khác (ví dụ phá vỡ thế hòa theo Degree heuristic).
            if best_size == 2:
                break
    return best_cell