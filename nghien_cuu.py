"""Nghiên cứu heapq.merge thay cho merge_scans. Chạy: python nghien_cuu.py"""
import heapq
import itertools
import random
import timeit

from so_len_xe import merge_scans


def merge_with_heapq(sources):
    """Trộn k máy bằng heapq.merge: trả iterator, key lấy thời điểm của bản ghi."""
    return heapq.merge(*sources, key=lambda record: record[0])


def make_big_data():
    """Dữ liệu của bẫy 5: 64 máy x 3.000 bản ghi (cùng hạt giống 9 với test)."""
    rng = random.Random(9)
    return [sorted(("%05d" % rng.randint(0, 86399), "V%06d" % rng.randint(0, 99999)) for _ in range(3000))
            for _ in range(64)]


def best_ms(func, repeat=5):
    """Thời gian (ms) của lần chạy nhanh nhất trong repeat lần."""
    return min(timeit.repeat(func, number=1, repeat=repeat)) * 1000


def main():
    """Kiểm tra cùng kết quả rồi đo thời gian."""
    data = make_big_data()
    mine = merge_scans(data)
    theirs = list(merge_with_heapq(data))
    print("Cùng kết quả trên dữ liệu bẫy 5 (", len(mine), "bản ghi):", mine == theirs)
    front, back, conductor = [("21:40:05", "V101")], [("21:40:05", "V102")], [("21:40:05", "V103")]
    print("Cùng thời điểm theo thứ tự máy:", [t for _, t in merge_with_heapq([front, back, conductor])],
          [t for _, t in merge_with_heapq([conductor, front, back])])
    print("Cách | Thời gian (ms, lần nhanh nhất trong 5 lần)")
    print("Tự viết merge_scans, đủ", len(mine), "bản ghi |", round(best_ms(lambda: merge_scans(data)), 1))
    print("heapq.merge, list() đủ bản ghi |", round(best_ms(lambda: list(merge_with_heapq(data))), 1))
    print("heapq.merge, 10 bản ghi đầu |", round(best_ms(lambda: list(itertools.islice(merge_with_heapq(data), 10)), 20), 3))
    print("Tự viết merge_scans, lấy 10 bản ghi đầu (vẫn phải trộn hết) |", round(best_ms(lambda: merge_scans(data)[:10]), 1))


if __name__ == "__main__":
    main()
