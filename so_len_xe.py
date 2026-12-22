"""Sổ lên xe điện tử FUTA: hợp nhất bản ghi quét vé của nhiều máy quét."""


def merge_two(left, right):
    """Có sẵn. Trộn hai list (thời điểm, mã vé) đã xếp theo thời điểm; cùng thời điểm thì left trước; trả list mới."""
    result, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if left[i][0] <= right[j][0]:
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result


def merge_scans(sources):
    """Trộn k list bản ghi quét (mỗi list đã xếp theo thời điểm); cùng thời điểm thì máy đứng trước trong sources trước.

    Ý tưởng: trộn từng đôi máy LIỀN KỀ nhau, lặp lại cho đến khi còn một list (như các mức của merge sort).
    Thứ tự quyết định: luôn truyền (máy đứng trước, máy đứng sau) vào merge_two, mà merge_two cho bản ghi
    bên trái đi trước khi cùng thời điểm; và chỉ trộn hai máy liền kề nên mọi bản ghi của máy đứng trước
    vẫn nằm bên trái mọi bản ghi của máy đứng sau ở mọi mức. Vì vậy quy định cùng thời điểm được giữ.
    Độ phức tạp: mỗi mức chép N bản ghi, có ceil(log2 k) mức: thời gian O(N log k), bộ nhớ phụ O(N).
    Trộn lần lượt từng máy vào kết quả thì chép khoảng N(k + 1)/2 bản ghi: O(N k).
    """
    level = [list(source) for source in sources]      # sao chép để không sửa sources
    if not level:
        return []
    while len(level) > 1:
        next_level = []
        for k in range(0, len(level) - 1, 2):
            next_level.append(merge_two(level[k], level[k + 1]))   # máy trước là left
        if len(level) % 2 == 1:
            next_level.append(level[-1])              # máy lẻ cuối đi tiếp lên mức sau, giữ nguyên vị trí
        level = next_level
    return level[0]


def boarding_report(sources, manifest):
    """Các dòng báo cáo lên xe của một chuyến; manifest là list mã vé đã bán theo thứ tự bán.

    Ý tưởng: trộn các máy theo thời điểm, duyệt một lần; dùng set để tra "vé đã bán" và dict để nhớ
    "đã lên xe" (dict giữ thứ tự thêm vào, nên cũng là thứ tự lên xe).
    Độ phức tạp: thời gian O(N log k + m); bộ nhớ phụ O(N + m) (list đã trộn, set và dict).
    """
    sold = set(manifest)                    # tra vé đã bán O(1)
    boarded = {}                            # mã vé -> True, theo thứ tự lên xe
    repeats = 0                             # số lần quét lại vé của chuyến
    strangers = {}                          # vé ngoài manifest, mỗi mã ghi một lần theo thứ tự gặp
    for _, ticket in merge_scans(sources):
        if ticket in sold:
            if ticket in boarded:
                repeats += 1                # quét lần thứ hai trở đi
            else:
                boarded[ticket] = True      # quét lần đầu là lên xe
        else:
            strangers[ticket] = True
    lines = [f"Lên xe: {len(boarded)}/{len(sold)}"]
    if boarded:
        lines.append("Thứ tự lên xe: " + ", ".join(boarded))
    not_boarded, listed = [], set()
    for ticket in manifest:                 # theo thứ tự trong manifest; mỗi mã một lần
        if ticket not in boarded and ticket not in listed:
            listed.add(ticket)
            not_boarded.append(ticket)
    if not_boarded:
        lines.append("Chưa lên xe: " + ", ".join(not_boarded))
    if repeats:
        lines.append(f"Quét lặp: {repeats} lần")
    if strangers:
        lines.append("Vé không thuộc chuyến: " + ", ".join(strangers))
    return lines


if __name__ == "__main__":
    door_front = [("21:40:05", "V101"), ("21:41:10", "V104"), ("21:44:00", "V101")]
    door_back = [("21:40:05", "V102"), ("21:42:30", "V909"), ("21:43:00", "V105")]
    conductor = [("21:41:10", "V103")]
    manifest = ["V101", "V102", "V103", "V104", "V105", "V106"]
    print("\n".join(boarding_report([door_front, door_back, conductor], manifest)))
    print(boarding_report([], ["V201"]), boarding_report([[], []], []))
