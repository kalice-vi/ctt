"""A chat sender prefix must not turn a continuation into new work.

Measured, not imagined. This session accumulated 253 missions for one conversation, 247 of
them created from single chat messages. The mechanism is the prefix a chat delivery adds:
`is_continuation` anchors its match at the start of the text, and

    'Tiep tuc'             -> norm 'tiep tuc'              -> True
    '[Kianii.tr] Tiep tuc' -> norm '[kianii.tr] tiep tuc'  -> False

so `pre()` computed fresh=True for every short message and `ensure` created a mission per
message. These tests fail on that behaviour and pass once the prefix is stripped.

The second half is the phrase list: even without a prefix, 'Xong chua' - the user's most
common message in this session - was not a continuation, so it made a mission of its own.
"""

import importlib.util
import pathlib

MODULE = pathlib.Path(__file__).resolve().parents[1] / "ctt_policy.py"


def _policy():
    spec = importlib.util.spec_from_file_location("ctt_policy_under_test", MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_sender_prefix_does_not_hide_a_continuation():
    policy = _policy()

    assert policy.is_continuation("Tiep tuc") is True
    assert policy.is_continuation("[Kianii.tr] Tiep tuc") is True, (
        "the sender prefix made a continuation look like new work, which created a mission for "
        "every short chat message in this session")
    assert policy.is_continuation("[Kianii.tr] continue") is True
    assert policy.is_continuation("[Kianii.tr] Tiếp tục") is True


def test_the_users_common_short_messages_are_continuations_not_new_goals():
    policy = _policy()

    for text in ("Xong chưa", "[Kianii.tr] Xong chưa", "Đã xong chưa", "tiếp tục", "Tiếp tục",
                 "duyệt", "ok", "làm tiếp"):
        assert policy.is_continuation(text) is True, f"{text!r} should continue the standing goal"


def test_real_new_work_is_still_new_work():
    policy = _policy()

    # Stripping the prefix must not swallow a genuine request.
    assert policy.is_continuation("[Kianii.tr] em đọc thinking của agent trong session ctt và báo cáo") is False
    assert policy.is_continuation("Sửa plugin CTT theo kiến trúc 3 tầng: (1) lõi bất biến") is False


def test_strip_sender_only_removes_the_leading_bracket():
    policy = _policy()

    assert policy.strip_sender("[Kianii.tr] Tiếp tục") == "Tiếp tục"
    assert policy.strip_sender("Tiếp tục") == "Tiếp tục"
    # A bracket that is part of the request itself must survive.
    assert policy.strip_sender("ok [Kianii.tr] giữ nguyên") == "ok [Kianii.tr] giữ nguyên"
