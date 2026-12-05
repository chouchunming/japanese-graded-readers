from __future__ import annotations

from typing import Any, Self, cast

import httpx
from pydantic import BaseModel, ConfigDict

DEFAULT_NEMO_BASE_URL = "http://127.0.0.1:50121"
DEFAULT_MAX_ATTEMPTS = 3
PINNED_NEMO_IMAGE = "voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0"
PINNED_NEMO_IMAGE_DIGEST = "sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262"


class NemoError(RuntimeError):
    """Base error for a VOICEVOX Nemo client failure."""


class NemoHttpError(NemoError):
    def __init__(self, status_code: int, path: str, detail: str) -> None:
        self.status_code = status_code
        self.path = path
        self.detail = detail
        super().__init__(f"VOICEVOX Nemo returned HTTP {status_code} for {path}: {detail}")


class NemoUnavailableError(NemoError):
    """The engine did not answer within the bounded retry budget."""


class NemoProtocolError(NemoError):
    """The engine returned a successful but malformed response."""


class NemoStyle(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    name: str
    id: int
    type: str | None = None


class NemoSpeaker(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    name: str
    speaker_uuid: str
    styles: tuple[NemoStyle, ...]


class NemoClient:
    def __init__(self, http_client: httpx.Client, *, max_attempts: int = DEFAULT_MAX_ATTEMPTS) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least one")
        self.http_client = http_client
        self.max_attempts = max_attempts

    @classmethod
    def create(
        cls,
        base_url: str = DEFAULT_NEMO_BASE_URL,
        *,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    ) -> Self:
        timeout = httpx.Timeout(connect=10.0, read=60.0, write=60.0, pool=10.0)
        return cls(httpx.Client(base_url=base_url, timeout=timeout), max_attempts=max_attempts)

    def close(self) -> None:
        self.http_client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        last_failure = "unknown engine failure"
        for attempt in range(1, self.max_attempts + 1):
            try:
                response = self.http_client.request(method, path, **kwargs)
            except httpx.TransportError as error:
                last_failure = str(error)
                if attempt < self.max_attempts:
                    continue
                raise NemoUnavailableError(
                    f"VOICEVOX Nemo unavailable after {attempt} attempts for {path}: {last_failure}"
                ) from error

            detail = response.text[:500].strip()
            if response.status_code == 502:
                last_failure = f"HTTP 502: {detail}"
                if attempt < self.max_attempts:
                    continue
                raise NemoUnavailableError(
                    f"VOICEVOX Nemo unavailable after {attempt} attempts for {path}: {last_failure}"
                )
            if response.is_error:
                raise NemoHttpError(response.status_code, path, detail)
            return response
        raise NemoUnavailableError(
            f"VOICEVOX Nemo unavailable after {self.max_attempts} attempts for {path}: {last_failure}"
        )

    def health(self) -> bool:
        self.engine_version()
        return True

    def engine_version(self) -> str:
        value = self._request("GET", "/version").json()
        if not isinstance(value, str) or not value.strip():
            raise NemoProtocolError("VOICEVOX Nemo /version did not return a version string")
        return value

    def speakers(self) -> tuple[NemoSpeaker, ...]:
        value = self._request("GET", "/speakers").json()
        if not isinstance(value, list):
            raise NemoProtocolError("VOICEVOX Nemo /speakers did not return a list")
        return tuple(NemoSpeaker.model_validate(speaker) for speaker in value)

    def audio_query(self, text: str, style_id: int) -> dict[str, Any]:
        value = self._request(
            "POST",
            "/audio_query",
            params={"text": text, "speaker": style_id},
        ).json()
        if not isinstance(value, dict):
            raise NemoProtocolError("VOICEVOX Nemo /audio_query did not return an object")
        return cast(dict[str, Any], value)

    def synthesize(self, query: dict[str, Any], style_id: int) -> bytes:
        payload = self._request(
            "POST",
            "/synthesis",
            params={"speaker": style_id},
            json=query,
        ).content
        if len(payload) < 12 or payload[:4] != b"RIFF" or payload[8:12] != b"WAVE":
            raise NemoProtocolError("VOICEVOX Nemo synthesis did not return RIFF/WAVE audio")
        return payload
