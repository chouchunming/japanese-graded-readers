from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from jgr.nemo import NemoClient, NemoHttpError, NemoProtocolError, NemoUnavailableError


def make_client(handler: Callable[[httpx.Request], httpx.Response]) -> tuple[NemoClient, httpx.Client]:
    http_client = httpx.Client(
        base_url="http://127.0.0.1:50121",
        timeout=httpx.Timeout(10.0),
        transport=httpx.MockTransport(handler),
    )
    return NemoClient(http_client, max_attempts=3), http_client


def test_default_client_uses_nemo_host_port_and_timeouts() -> None:
    client = NemoClient.create()
    try:
        assert client.http_client.base_url == httpx.URL("http://127.0.0.1:50121")
        assert client.http_client.timeout.connect == 10.0
        assert client.http_client.timeout.read == 60.0
    finally:
        client.close()


def test_version_and_speakers_follow_the_http_contract() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/version":
            return httpx.Response(200, json="0.26.0")
        if request.url.path == "/speakers":
            return httpx.Response(
                200,
                json=[
                    {
                        "name": "女性1",
                        "speaker_uuid": "speaker-uuid-1",
                        "styles": [{"name": "ノーマル", "id": 101}],
                    }
                ],
            )
        raise AssertionError(request.url)

    client, http_client = make_client(handler)
    try:
        assert client.health() is True
        assert client.engine_version() == "0.26.0"
        assert client.speakers()[0].speaker_uuid == "speaker-uuid-1"
        assert client.speakers()[0].styles[0].id == 101
    finally:
        http_client.close()


def test_audio_query_and_synthesis_send_utf8_text_and_style_id() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.url.path == "/audio_query":
            assert request.method == "POST"
            assert request.url.params["text"] == "朝です。"
            assert request.url.params["speaker"] == "101"
            return httpx.Response(200, json={"speedScale": 1.0, "kana": "アサデス'"})
        if request.url.path == "/synthesis":
            assert request.method == "POST"
            assert request.url.params["speaker"] == "101"
            assert request.headers["content-type"] == "application/json"
            return httpx.Response(200, content=b"RIFF\x00\x00\x00\x00WAVEpayload")
        raise AssertionError(request.url)

    client, http_client = make_client(handler)
    try:
        query = client.audio_query("朝です。", 101)
        assert query["kana"] == "アサデス'"
        assert client.synthesize(query, 101).startswith(b"RIFF")
        assert [request.url.path for request in requests] == ["/audio_query", "/synthesis"]
    finally:
        http_client.close()


def test_client_does_not_retry_4xx_and_raises_typed_message() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(400, text="bad text")

    client, http_client = make_client(handler)
    try:
        with pytest.raises(NemoHttpError, match=r"400.*audio_query.*bad text"):
            client.audio_query("朝です。", 101)
        assert attempts == 1
    finally:
        http_client.close()


@pytest.mark.parametrize("first_failure", ["connection", "502"])
def test_client_retries_connection_reset_and_502(first_failure: str) -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            if first_failure == "connection":
                raise httpx.ReadError("connection reset", request=request)
            return httpx.Response(502, text="starting")
        return httpx.Response(200, json="0.26.0")

    client, http_client = make_client(handler)
    try:
        assert client.engine_version() == "0.26.0"
        assert attempts == 2
    finally:
        http_client.close()


def test_retry_budget_is_bounded() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        raise httpx.ConnectError("engine unavailable", request=request)

    client, http_client = make_client(handler)
    try:
        with pytest.raises(NemoUnavailableError, match=r"3 attempts.*version"):
            client.engine_version()
        assert attempts == 3
    finally:
        http_client.close()


def test_synthesis_rejects_non_riff_payload() -> None:
    client, http_client = make_client(lambda request: httpx.Response(200, content=b"not audio"))
    try:
        with pytest.raises(NemoProtocolError, match="RIFF/WAVE"):
            client.synthesize({"speedScale": 1.0}, 101)
    finally:
        http_client.close()
