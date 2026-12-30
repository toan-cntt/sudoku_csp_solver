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

#Khoảng số ô gợi ý (clues) cho từng mức độ khó
#ánh xạ tên độ khó
DIFFICULTY_CLUE_RANGES: Dict[str, Tuple[int, int]] = {
    "easy": (42, 46),
    "medium": (33, 37),
    "hard": (26, 29),
}