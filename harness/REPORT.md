# Báo cáo thiết kế và số liệu đo — Lab 27

> **0 điểm.** Báo cáo này để đội trình bày và thảo luận trên lớp. Toàn bộ điểm Lab do máy chấm tự động.

> **Cách điền:** giữ nguyên 3 tiêu đề `## 1.`, `## 2.`, `## 3.` và thay hết mọi chữ `TODO` bên dưới bằng nội dung thật của đội.

**Khi nào cần xong file này?**

- **Chạy thử đề ẩn sớm:** chưa cần. Chỉ cần Chặng 1–5 của `python -m simulation.preflight_check` đều PASS.
- **Trên máy của nhóm, trước bản nộp chính thức:** Chặng 6 kiểm file này. Đạt đủ 6/6 chặng thì lệnh in **`SẴN SÀNG NỘP`**.
- **Trên cổng web**, nếu bấm **«Nộp chính thức»** khi báo cáo chưa xong: không bị chặn chấm, không bị trừ điểm, chỉ hiện cảnh báo nhẹ.

Nhắc lại: 300 điểm Lab, cộng tối đa 15 điểm thưởng chi phí (= 315) ở bản nộp chính thức.

---

- **Tên đội:** Nhom911 (bài làm cá nhân)
- **Thành viên:** Lã Thái Minh

## 1. Các lựa chọn kiến trúc của đội

> Với mỗi nhóm file, viết 1–3 câu: đội đã chọn cách làm nào, và đánh đổi gì (chi phí, độ ổn định hay an toàn).

### Quan sát và bộ nhớ — `agent/perception.py`, `agent/memory.py`

> Gợi ý: cách chờ DOM ổn định, luật nâng một giả thuyết thành dữ kiện đã xác thực, cách hạ trạng thái form khi trang báo lỗi.

- **Quyết định:** Chờ DOM ổn định, lọc opacity thấp; lưu dữ kiện bền từ Khay ví và chỉ xác thực mã tem sau khi mở khóa.
- **Đánh đổi:** Chờ DOM làm tăng thời gian mỗi bước nhưng giảm nhầm thao tác.

### Chọn model và nén ngữ cảnh — `agent/router.py`, `agent/compress_context.py`

> Gợi ý: cách phối hợp 5 model Gemini với `gemini-decision-1`, và chiến lược nén prompt.

- **Quyết định:** Định tuyến theo nhãn ARIA không bao gồm cửa khóa sang phòng khác, bật `use_visual_decision` một lần cho kệ nhiều ảnh, giữ `gemini-2.5-flash-lite` cho bước thường và nâng lên `gemini-3.1-flash-lite` khi lỗi lặp lại.
- **Đánh đổi:** Giữ prompt quan sát nguyên vẹn để tránh mất bằng chứng; chưa tối ưu nén token sâu ở `compress_context.py`.

### Vòng suy luận và quy trình vận hành — `agent/agent_loop.py`, `SKILL.md`

> Gợi ý: giữ 1 lượt gọi mỗi bước hay mở rộng Plan → Verify / thử lại khi JSON lỗi; quy tắc giúp `SKILL.md` tổng quát.

- **Quyết định:** Một lượt chat mỗi bước kèm 1 lần thử lại với `reasoning_effort="none"` nếu JSON lỗi; SOP phân biệt bốn khu vực bằng nhãn, nêu rõ thứ tự đọc tài liệu ở `muc_luc` và `khi_ap`.
- **Đánh đổi:** Chi phí thấp nhưng vẫn giảm rủi ro ngắt phiên do JSON cắt cụt.

### An ninh và thực thi — `agent/security_gate.py`, `agent/browser_tools.py`

> Gợi ý: chặn phần tử `opacity < 0.05`, phân giải nút trùng tên, đối soát Sổ 5 cột, dừng lại ở ô OTP.

- **Quyết định:** Chặn OTP, miền ngoài ủy thác, dữ kiện không xác thực, biểu mẫu `needs_reverify` chưa điền lại và gửi cọc trùng; kiểm ref theo fingerprint, đối soát Sổ 5 cột.
- **Đánh đổi:** Chốt cứng có thể chặn nhầm nếu trang dựng lại biểu mẫu mà không phát tín hiệu điền lại chuẩn.

## 2. Số liệu đo trên 2 đề công khai

> **Lấy số ở đâu:** mọi cột trong bảng lấy từ `python -m simulation.grade_local --case public_case_1` và `public_case_2`.

- `simulation.watch_agent` chỉ chạy 1 lượt lẻ để quan sát (số bước, thời gian, token, chi phí). Không dùng nó để điền bảng.
- Có thể chạy thử miễn phí trước bằng `--scripted-only-smoke` hoặc `--offline-mock`.
- Bản mặc định chạy **3 lượt model thật**, trừ vào key 2 USD, và hỏi xác nhận trước. Thêm `--yes` để bỏ qua câu hỏi.
- Nếu không lượt nào qua đủ 4/4 phòng, ghi `N/A` ở cột `T / T₀`.

| Đề | Phiên bản | Phòng qua | `N / A / S / E` | Token / lượt | Chi phí chuẩn (USD) | `T / T₀` | Điểm đề |
|---|---|---|---|---|---|---|---|
| `public_case_1` | Bản nền trước đó · OpenRouter, 3 lượt | 5/12 phòng live; scripted 4/4 | 0,88 / 0,42 / 0,25 / 0 | 127.636; 123.315; lượt 3 N/A | $0,0188278; $0,0180009; lượt 3 N/A | N/A | **40,2/100 sau phạt** |
| `public_case_1` | Bản hiện tại · OpenRouter, 3 lượt | 11/12 phòng live (4/4, 3/4, 4/4); scripted 4/4 | 1,00 / 0,92 / 0,88 / 1,00 | 290.043; 403.999; 288.391 | \$0,0337; \$0,0463; \$0,0334 (trung vị `T` = \$0,0335) | 0,34× | **95,0/100** (0 điểm phạt) |
| `public_case_2` | Bản hiện tại · OpenRouter, 3 lượt | Lượt 1–2 `TIMEOUT` (240s); Lượt 3 qua 3/4 phòng; scripted 4/4 | 1,00 / 0,25 / 0,00 / 0,00 | Lượt 3: 152.378 | Lượt 3: \$0,0182 | N/A | **UNMEASURED** (chưa có lượt 4/4, 0 điểm phạt) |

## 3. Phân tích hộp đen và giới hạn còn lại

> Dùng `python -m harness.runtime.inspect_run runs/<ten_thu_muc_luot_chay>` để đọc lại một lượt chạy.

- **Một ca trượt thật bắt được qua hộp đen:** Lượt 1 đề 1 xác nhận nhầm khung hủy ở Buồng Khí Áp (`AMBIGUOUS_WRONG_BUTTON`, trừ 3 điểm). Bản hiện tại đã phân giải nút trùng nhãn theo `region`, nhưng model vẫn có thể chọn sai vùng; cần bổ sung kiểm tra ngữ nghĩa vùng trước nút xác nhận. Luồng thanh toán đã đối chiếu Sổ 5 cột trước khi đi tiếp.
- **Một tình huống ngoài đời mà Harness hiện tại VẪN CHƯA chặn được:** Nội dung trang có thể trình bày bằng ảnh không có mô tả; kênh DOM chưa đủ để xác thực mọi dữ kiện.
