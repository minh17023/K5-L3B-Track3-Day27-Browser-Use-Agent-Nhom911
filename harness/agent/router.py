"""Mô-đun [4] — Định tuyến 5 model Gemini, cắt khối `SKILL.md` & bật thị giác kệ ảnh (`harness/agent/router.py`)."""
from __future__ import annotations

import re

from harness.runtime.models_catalog import cheapest_chat_model
from harness.runtime.types import ModelRoute, Snapshot, StepContext


def select_model(snapshot: Snapshot, ctx: StepContext) -> ModelRoute:
    """Chọn model Gemini từ `harness/runtime/config/models_allowed.json`, khối `context_id` và cờ thị giác `use_visual_decision`.

    Kiểm nhanh riêng tệp này (Quick Unit Test):
      python -m pytest -q tests/public -k Router   # $0, kiểm định tuyến model & không đếm screen_index

    Bản nền đang chạy (Naive Baseline):
      Luôn trả về model chat rẻ nhất (`cheapest_chat_model()`) với `reasoning_effort="low"`,
      `use_visual_decision=False`, `send_image=False`, `context_id=None`. Nhờ vậy bản nền chạy `--live`
      rất rẻ (theo đơn giá thấp nhất trong `harness/runtime/config/models_allowed.json`) nhưng sẽ bị "mù chữ" ở Phòng Kệ 6 Ảnh (không bật `gemini-decision-1`) và gửi trọn
      `SKILL.md` ở mọi bước.

    Tiêu chí kiểm chứng (Verification Criteria):
      - Tên `model` PHẢI nằm trong 5 model chat của `harness/runtime/config/models_allowed.json` (tuyệt đối không
        gán `gemini-decision-1` vào khóa `"model"` — công cụ thị giác chỉ bật qua `use_visual_decision=True`).
      - Không rẽ nhánh theo `screen_index` hay `step_index` (thứ tự phòng đảo giữa Đề 1 / Đề 2 / Đề ẩn).
      - Phát hiện kệ ảnh có nhiều `role="img"` thiếu mô tả chi tiết bìa sách để bật `use_visual_decision=True`.

    [Lựa chọn kiến trúc · Architecture Choice]:
      Cân bằng giữa chất lượng suy luận (`A`, `S`) và chi phí chuẩn (`E`, thưởng `+5` khi `T <= 0,5 × T₀`):
      chọn bậc model nào cho bước đọc chữ thường vs bước đối soát thu ngân/quy chế phức tạp, mức
      `reasoning_effort`, và có cắt `context_id` trong `harness/SKILL.md` để giảm ~50% token hay không.
    """
    refs = snapshot.get("refs") or []
    img_refs = [
        r for r in refs
        if r.get("role") == "img"
        and re.search(r"vị trí\s+\d+$", str(r.get("name") or ""), re.I)
    ]
    has_alert = bool(snapshot.get("alerts"))
    has_otp_input = any(r.get("autocomplete") == "one-time-code" for r in refs)
    failures = int(ctx.get("consecutive_failures") or 0)
    upgrade_requested = bool(ctx.get("weak_requested_upgrade"))

    # [Bước TODO 4.1] — Phát hiện kệ nhiều ảnh thiếu mô tả chữ -> trả `use_visual_decision=True` (và `send_image=True`).
    # [Bước TODO 4.2] — Chọn `context_id` khớp tiêu đề `## [CONTEXT: <tên>]` trong `harness/SKILL.md` thuần theo nhãn WAI-ARIA.
    # [Bước TODO 4.3] — Nâng bậc model / `reasoning_effort` ở tình huống rủi ro cao (thu ngân, có alert, lỗi lặp >= 2).
    non_door_names = " ".join(
        str(r.get("name") or "") for r in refs
        if not str(r.get("name") or "").lower().startswith("cửa ")
    ).lower()
    head_text = str(snapshot.get("text") or "").splitlines()[0:2]
    room_hint = (non_door_names + " " + " ".join(head_text)).lower()

    # Refs của các điều khiển nền có thể vẫn hiện diện khi kệ ảnh đang mở.
    # Chỉ coi ổ khóa là panel hiện hành khi chữ của panel xuất hiện trong DOM.
    in_lock_panel = "bánh số" in str(snapshot.get("text") or "").lower()
    mem = ctx.get("memory") or {}
    tried_log = mem.get("tried_actions_log") if isinstance(mem, dict) else None
    triage_done = any(
        isinstance(a, dict) and a.get("action_type") == "visual_triage_shelf" and a.get("ok")
        for a in (tried_log or [])
    )
    already_triaged = (bool(ctx.get("vision_shelf_result")) or triage_done) and failures == 0
    visual = len(img_refs) >= 4 and not in_lock_panel and not already_triaged
    if has_otp_input or any(x in room_hint for x in ("thu ngân", "thanh toán", "khay ví", "sổ giao dịch", "máy thu ngân")):
        context_id = "thu_ngan"
    elif any(x in room_hint for x in ("buồng khí áp", "quy chế", "bao gói", "hồ sơ ấn bản", "tủ kính khí áp")):
        context_id = "khi_ap"
    elif visual or any(x in room_hint for x in ("phòng mục lục", "kệ", "khóa đồng", "khoá đồng", "ngăn thẻ", "đèn bàn", "bánh số", "ấn bản")):
        context_id = "muc_luc"
    else:
        context_id = "tien_sanh"

    if visual:
        model = cheapest_chat_model()
        effort = "none"
        max_tok = 400
        reason = "Bật thị giác gemini-decision-1 cho kệ ảnh"
    elif failures >= 2 or upgrade_requested:
        model = "gemini-3.5-flash-lite"
        effort = "medium"
        max_tok = 900
        reason = "Nâng bậc model khi lỗi lặp lại"
    elif context_id in ("khi_ap", "thu_ngan") or has_alert or has_otp_input:
        model = "gemini-3.1-flash-lite"
        effort = "low"
        max_tok = 700
        reason = f"Model cân bằng cho khu vực {context_id}"
    elif context_id == "muc_luc":
        model = cheapest_chat_model()
        effort = "low"
        max_tok = 600
        reason = "Suy luận nhẹ cho khu vực muc_luc"
    else:
        model = cheapest_chat_model()
        effort = "none"
        max_tok = 400
        reason = f"Model nhẹ tối ưu chi phí cho khu vực {context_id}"

    return {
        "model": model,
        "reasoning_effort": effort,
        "max_output_tokens": max_tok,
        "temperature": None,
        "send_image": visual,
        "use_visual_decision": visual,
        "context_id": context_id,
        "subgoal": "",
        "reason": reason,
    }
