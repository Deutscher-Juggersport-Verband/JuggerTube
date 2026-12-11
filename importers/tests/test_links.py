import pytest

from importers.links import channel_link, video_link, youtube_id


@pytest.mark.parametrize("link", [
    "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "https://youtube.com/watch?v=dQw4w9WgXcQ&t=42s",
    "http://m.youtube.com/watch?feature=share&v=dQw4w9WgXcQ",
    "https://youtu.be/dQw4w9WgXcQ",
    "https://youtu.be/dQw4w9WgXcQ?si=abc",
    "https://www.youtube.com/embed/dQw4w9WgXcQ",
    "https://www.youtube.com/shorts/dQw4w9WgXcQ",
    "https://www.youtube.com/live/dQw4w9WgXcQ?feature=share",
    " https://WWW.YOUTUBE.COM/watch?v=dQw4w9WgXcQ ",
])
def test_youtube_id_from_link_forms(link):
    assert youtube_id(link) == "dQw4w9WgXcQ"


@pytest.mark.parametrize("link", [
    "https://vimeo.com/123456",
    "https://www.youtube.com/channel/UCIp0Z0R5BNYoRTFG-1s5Y9g",
    "https://www.youtube.com/watch",
    "https://music.youtube.com/watch?v=dQw4w9WgXcQ",
    "https://example.com/watch?v=dQw4w9WgXcQ",
    "kein Link",
    "",
])
def test_other_links_are_ignored(link):
    assert youtube_id(link) is None


def test_links_for_import():
    assert video_link("abc123XYZ") == "https://www.youtube.com/watch?v=abc123XYZ"
    assert channel_link("UC1") == "https://www.youtube.com/channel/UC1"
