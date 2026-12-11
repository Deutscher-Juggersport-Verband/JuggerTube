import json

import responses

from importers import telegram


def test_short_message_is_one_part():
    assert telegram.split_message("Kopfzeile\nKeine Fehler.") == ["Kopfzeile\nKeine Fehler."]


def test_long_message_split_at_line_breaks():
    lines = [f"Zeile {i:04d} " + "x" * 90 for i in range(200)]
    parts = telegram.split_message("\n".join(lines))
    assert len(parts) > 1
    assert all(len(p) <= telegram.MAX_LENGTH for p in parts)
    assert "\n".join(parts) == "\n".join(lines)  # nichts geht verloren
    assert all(not p.startswith("\n") for p in parts)


def test_single_overlong_line_is_cut():
    parts = telegram.split_message("a\n" + "b" * 9000)
    assert [len(p) for p in parts] == [1, 4096, 4096, 808]


@responses.activate
def test_send_posts_each_part_as_plain_text():
    url = "https://api.telegram.org/bot123:abc/sendMessage"
    responses.post(url, json={"ok": True})
    telegram.send("123:abc", "42", "x" * 5000)
    bodies = [json.loads(call.request.body) for call in responses.calls]
    assert [len(b["text"]) for b in bodies] == [4096, 904]
    assert all(b["chat_id"] == "42" and "parse_mode" not in b for b in bodies)
