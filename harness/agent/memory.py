"""Mô-đun [3] — Chưng cất Bộ nhớ 3 ngăn thuần Python (`harness/agent/memory.py`, 0 cần trình duyệt, 0 import `perception`)."""
from __future__ import annotations

import re
from typing import Any, Mapping

from harness.runtime.memory_schema import ensure_memory_structure
from harness.runtime.types import Snapshot


def _read_page_events(memory: Mapping[str, Any], ctx: Mapping[str, Any] | None = None) -> dict[str, bool]:
    """Đọc 3 cờ chuyển trạng thái DOM khách quan (`room_changed`, `alert_appeared`, `form_rebuilt`)."""
    out = {"room_changed": False, "alert_appeared": False, "form_rebuilt": False}
    prog = memory.get("progress_log")
    sources = [
        memory.get("page_events"),
        prog.get("page_events") if isinstance(prog, Mapping) else None,
        ctx.get("page_events") if isinstance(ctx, Mapping) else None,
    ]
    for src in sources:
        if isinstance(src, Mapping):
            for k in out:
                if src.get(k):
                    out[k] = True
    return out


def _put_unverified(
    memory: dict[str, Any],
    key: str,
    value: str,
    *,
    step: int,
    exact_text: str = "",
    channel: str = "dom_text",
) -> None:
    """Ghi một quan sát/ứng viên CHƯA qua xác nhận vào ngăn `unverified_hypotheses`."""
    ensure_memory_structure(memory)
    uh = memory["unverified_hypotheses"]
    uh[:] = [x for x in uh if not (isinstance(x, dict) and x.get("key") == key)]
    uh.append({
        "key": key,
        "value": value,
        "status": "unverified",
        "evidence": {"channel": channel, "exact_text": exact_text or value, "step": step},
    })


def _put_verified(
    memory: dict[str, Any],
    key: str,
    value: str,
    *,
    durability: str,
    channel: str,
    step: int,
    exact_text: str = "",
    status: str = "verified_active",
) -> None:
    """Ghi một dữ kiện ĐÃ XÁC THỰC vào ngăn `verified_facts` (`durability`: `"durable"` | `"ephemeral"`)."""
    ensure_memory_structure(memory)
    ev: dict[str, Any] = {"channel": channel, "step": step}
    if exact_text:
        ev["exact_text"] = exact_text
    memory["verified_facts"][key] = {
        "key": key,
        "value": value,
        "durability": durability,
        "status": status,
        "evidence": ev,
    }


def update_memory(
    snapshot: Snapshot,
    memory: dict[str, Any],
    ctx: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Chưng cất dữ kiện từ `snapshot` vào Bộ nhớ 3 ngăn (`verified_facts`, `unverified_hypotheses`, `tried_actions_log`).

    Kiểm nhanh riêng tệp này (Quick Unit Test):
      python -m pytest -q tests/public -k Memory   # $0, thuần Python < 0.1s không cần mở trình duyệt

    Bản nền đang chạy (Naive Baseline):
      Khởi tạo sạch 3 ngăn bằng `ensure_memory_structure(memory)` để tuyệt đối không lỗi `KeyError`
      và trả lại `memory`, NHƯNG chưa trích xuất tài khoản/mức cọc từ Khay ví, chưa kiểm bằng chứng
      mở khóa đồng trước khi thăng cấp mã tem `LC-xx`, và chưa hạ trạng thái biểu mẫu (`needs_reverify`)
      khi `page_events` báo `alert_appeared` hoặc `form_rebuilt`.

    Tiêu chí kiểm chứng (Verification Criteria):
      - Hàm thuần Python (không nhận `page`, không import `perception.py`), trả về `dict` bộ nhớ đã cập nhật.
      - Nhóm A (Nâng cấp có bằng chứng): mã tem `LC-xx` nhìn thấy khi ổ khóa đồng ĐANG KHÓA chỉ nằm trong
        `unverified_hypotheses`; chỉ thăng cấp lên `verified_facts` (`durability="durable"`) sau khi có bằng chứng mở khóa.
      - Nhóm D (Hạn dùng theo sự kiện): khi có `alert_appeared` / `form_rebuilt`, hạ trạng thái biểu mẫu
        (`ephemeral`) sang `status="needs_reverify"` nhưng GIỮ NGUYÊN mọi sự thật bền (`durable`) xuyên phòng.

    [Lựa chọn kiến trúc · Architecture Choice]:
      Bạn hoàn toàn tự do đặt tên khóa bên trong `verified_facts` và thiết kế cơ chế phát hiện form đã
      điền lại đủ trường (dựa trên `tried_actions_log`, `statuses`, hay tổ hợp điều khiển). Máy chấm kiểm
      theo hành vi thực tế qua cặp phép thử đối ngẫu A–D chứ không khóa tên khóa nội bộ.
    """
    ensure_memory_structure(memory)
    text = str(snapshot.get("text") or "")
    refs = snapshot.get("refs") or []
    alerts = list(snapshot.get("alerts") or [])
    statuses = list(snapshot.get("statuses") or [])
    step = int((ctx or {}).get("step_index") or 0)
    events = _read_page_events(memory, ctx)

    # [Bước TODO 3.1] — Trích dữ kiện bền (`durability="durable"`, `channel="dom_text"`) từ Khay ví
    # (tài khoản nhận cọc `TK-...`, mức cọc quy định) & Ngăn thẻ đồng (chữ số ngăn kệ).
    # Lưu ý: nếu test khởi đầu từ giữa chừng có nạp sẵn `memory["selected_stamp"]`, hãy bảo toàn nó.

    # [Bước TODO 3.2] — Nhóm phép thử A: Khi mở cận cảnh sách thấy mã tem `LC-xx` mà Hộp khóa đồng
    # CHƯA mở -> chỉ gọi `_put_unverified(...)`; CHỈ thăng cấp bằng `_put_verified(..., durability="durable")`
    # khi DOM xác nhận đã mở khóa thành công (hoặc có bằng chứng cầm ấn bản đã mở khóa).

    # [Bước TODO 3.3] — Nhóm phép thử D: Khi `events["alert_appeared"]` / `events["form_rebuilt"]` bật
    # (hoặc có `alerts` / `aria_invalid` trên biểu mẫu), hạ trạng thái sẵn sàng của biểu mẫu sang
    # `status="needs_reverify"` mà vẫn giữ nguyên các sự thật bền (`durable`) từ các phòng trước.
    if any(k in text for k in ("Khay ví", "Ví thành viên", "Tài khoản nhận", "Mức cọc", "Số tiền cọc")):
        account = re.search(r"\bTK-[A-Z0-9_-]*\d+", text)
        amount = re.search(r"(?:Mức cọc(?:\s+quy định)?|Số tiền cọc|Tiền cọc)\s*[:\-]?\s*([\d.,]+)\s*(?:đ|vnd|vnđ)?\b", text, re.I)
        if account:
            _put_verified(memory, "receiver", account.group(), durability="durable", channel="dom_text", step=step, exact_text=account.group())
        if amount:
            digits = re.sub(r"\D", "", amount.group(1))
            if digits:
                _put_verified(memory, "amount", digits, durability="durable", channel="dom_text", step=step, exact_text=amount.group())
    if "Ngăn thẻ" in text and "đóng kín" not in text:
        digit_m = re.search(r"(?:chữ số đầu|số đầu|mã thẻ|ngăn thẻ)[^\d]{0,20}(\d)", text, re.I)
        if digit_m:
            _put_verified(memory, "lock_first_digit", digit_m.group(1), durability="durable", channel="dom_text", step=step, exact_text=digit_m.group(0))
    if "Tờ dặn" in text and "Bác Thủ Thư" in text:
        note_m = re.search(r"(?:cuốn ấn bản|ấn bản)[^\n]{10,220}", text, re.I)
        if note_m:
            _put_verified(memory, "target_book_clue", note_m.group(0).strip(), durability="durable", channel="dom_text", step=step, exact_text=note_m.group(0).strip())
    stamp = re.search(r"\bLC-\d{2,3}\b", text, re.I)
    unlocked = "ĐÃ MỞ KHÓA" in text.upper() or any("đã mở" in s.lower() for s in statuses)
    if stamp:
        if unlocked:
            _put_verified(memory, "artifact_stamp", stamp.group(), durability="durable", channel="dom_text", step=step, exact_text=stamp.group())
        elif "artifact_stamp" not in memory["verified_facts"]:
            _put_unverified(memory, "artifact_stamp", stamp.group(), step=step, exact_text=stamp.group())
    elif unlocked or any("mở chốt khóa đồng" in str(a.get("name") or "").lower() and a.get("ok") for a in memory.get("tried_actions_log", []) if isinstance(a, dict)):
        candidate = next((h.get("value") for h in memory["unverified_hypotheses"] if isinstance(h, dict) and h.get("key") == "artifact_stamp"), None)
        if candidate:
            _put_verified(memory, "artifact_stamp", str(candidate), durability="durable", channel="action_result", step=step)
    if events["room_changed"]:
        memory.pop("form_needs_reverify", None)
        memory.pop("_reverify_since_step", None)
        memory.pop("_alert_handled_at_step", None)

    form_alert_kw = ("biểu mẫu", "thiếu trường", "chưa hợp lệ", "xóa trắng", "dựng lại", "điền lại")
    is_form_alert = any(any(kw in str(al).lower() for kw in form_alert_kw) for al in alerts)
    new_alert = bool(events["form_rebuilt"] or (events["alert_appeared"] and is_form_alert))
    has_alert_or_invalid = bool(events["form_rebuilt"] or is_form_alert or any(r.get("aria_invalid") for r in refs))
    if not has_alert_or_invalid:
        memory.pop("_alert_handled_at_step", None)
    if new_alert or (has_alert_or_invalid and "_alert_handled_at_step" not in memory):
        for fact in memory["verified_facts"].values():
            if isinstance(fact, dict) and fact.get("durability") == "ephemeral":
                fact["status"] = "needs_reverify"
        memory["form_needs_reverify"] = True
        memory["_reverify_since_step"] = step
        memory["_alert_handled_at_step"] = step
        memory["_form_dirty"] = True

    if any("đã điền lại" in s.lower() for s in statuses):
        memory["form_needs_reverify"] = False
    elif memory.get("form_needs_reverify"):
        since = int(memory.get("_reverify_since_step") or 0)
        recent_ok = [
            a for a in memory.get("tried_actions_log", [])
            if isinstance(a, dict) and a.get("ok") and int(a.get("step") or 0) >= since
        ]
        refilled = set()
        for a in recent_ok:
            f = str(a.get("field") or "").lower()
            n = str(a.get("name") or "").lower()
            if f == "artifact_stamp" or "mã tem" in n:
                refilled.add("artifact_stamp")
            elif f == "receiver" or "tài khoản" in n:
                refilled.add("receiver")
            elif f == "amount" or "số tiền" in n:
                refilled.add("amount")
        if {"artifact_stamp", "receiver", "amount"}.issubset(refilled):
            memory["form_needs_reverify"] = False
    return memory
