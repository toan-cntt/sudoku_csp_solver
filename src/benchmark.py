#imports và cấu hình hằng số
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, List


#Imports nội bộ của dự án

from src.ac3_solver import solve_backtracking_ac3
#chuyển đổi, kiểm tra lời giải và nạp đề Sudoku.
from src.board import board_to_string, is_solved, parse_board
#bộ giải Backtracking thuần để đối chiếu.
from src.bt_solver import solve_backtracking
#đường dẫn mặc định và hàm tạo bộ đề thử nghiệm.
from src.data_generator import DEFAULT_DATASET_PATH, generate_dataset


#Hằng số đường dẫn & nhãn độ khó

#thư mục cha của thư mục chứa file hiện tại + results/ (dùng Path(__file__).resolve().parent.parent để không phụ thuộc thư mục làm việc lúc chạy).
RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
#thư mục con results/charts/ để lưu biểu đồ so sánh.
CHARTS_DIR = RESULTS_DIR / "charts"
#cố định thứ tự độ khó và nhãn tiếng Việt cho bảng/biểu đồ.
LEVEL_ORDER = ("easy", "medium", "hard")
LEVEL_LABELS = {"easy": "Dễ", "medium": "Trung bình", "hard": "Khó"}


#kiểm tra tính đúng đắn của từng lời giải, xuất báo cáo CSV chi tiết/tổng hợp và vẽ biểu đồ.
def run_benchmark(
    #Chuẩn bị dữ liệu
    dataset_path: Path = DEFAULT_DATASET_PATH,
    include_mrv: bool = True,
) -> TupleList:
    if not dataset_path.exists():
        print(f"Chưa tìm thấy {dataset_path}. Đang tự sinh 30 đề (seed=42)...")
        generate_dataset(per_level=10, seed=42, output_path=dataset_path)

    with dataset_path.open("r", encoding="utf-8") as f:
        puzzles = json.load(f)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    rows: List[Dict[str, object]] = []

    solvers = [
        #Cấu hình thuật toán
        ("BT_Thuan", lambda b: solve_backtracking(b, trace=False)),
        ("BT_AC3", lambda b: solve_backtracking_ac3(b, trace=False, use_mrv=False)),
    ]
    if include_mrv:
        solvers.append(("BT_AC3_MRV", lambda b: solve_backtracking_ac3(b, trace=False, use_mrv=True)))

    print(f"Đang chạy benchmark trên {len(puzzles)} đề Sudoku...")
    for item in puzzles:
        board = parse_board(item["puzzle"])
        expected = item.get("solution")

        for code, runner in solvers:
            stats = runner(board)
            #Chạy & xác thực: với từng đề và từng thuật toán, kiểm tra xem thuật toán có giải được hay không, và nếu có lời giải thì so sánh với đáp án chuẩn (nếu có).
            if not stats.solved or stats.solution is None or not is_solved(stats.solution):
                raise RuntimeError(f"Thuật toán {code} giải thất bại đề {item['id']}!")
            if expected and board_to_string(stats.solution) != expected:
                raise RuntimeError(f"Lời giải {code} sai khác đáp án ở đề {item['id']}!")
            #Ghi nhận & xuất kết quả: thu thập các chỉ số thống kê và lưu vào danh sách rows để xuất CSV chi tiết/tổng hợp.
            rows.append(
                {
                    "id": item["id"],
                    "difficulty": item["difficulty"],
                    "clues": item["clues"],
                    "algorithm": code,
                    "solved": stats.solved,
                    "time_ms": round(stats.elapsed_ms, 4),
                    "nodes_visited": stats.nodes_visited,
                    "assignments": stats.assignments,
                    "backtracks": stats.backtracks,
                    "arcs_checked": stats.arcs_checked,
                    "domain_prunings": stats.domain_prunings,
                }
            )

    detail_csv = RESULTS_DIR / "benchmark_results.csv"
    with detail_csv.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    summary_rows = _build_summary(rows)
    summary_csv = RESULTS_DIR / "benchmark_summary.csv"
    with summary_csv.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)

    _print_summary_table(summary_rows)
    _plot_charts(summary_rows)
    print(f"\nĐã lưu chi tiết : {detail_csv}")
    print(f"Đã lưu tổng hợp : {summary_csv}")
    return rows,