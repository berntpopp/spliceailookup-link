"""Regression tests for the 4.4.3 audit: retry budget, fault class, attribution, telemetry."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx
import pytest
import respx

from spliceailookup_link.api import ScoringClient, SpliceApiError, UpstreamInputError, base_client
from spliceailookup_link.config import settings
from spliceailookup_link.mcp.shaping import shape_pangolin, shape_spliceai
from spliceailookup_link.mcp.tools._predict import predict_one
from spliceailookup_link.services import SpliceService
from tests.fixtures.api_responses import PANGOLIN_TRAPPC9, SPLICEAI_TRAPPC9

_SAI38 = "https://spliceai-38-xwkwwwxdwq-uc.a.run.app/spliceai/"
_SCORE_ARGS: dict[str, Any] = {
    "model": "spliceai",
    "build": "GRCh38",
    "variant": "8-140300616-T-G",
    "distance": 500,
    "mask": 0,
}


@respx.mock
async def test_slow_failure_does_not_consume_the_queue_budget(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "QUEUE_WAIT_TIMEOUT", 0.05)
    monkeypatch.setattr(base_client, "_BACKOFF_BASE_SECONDS", 0.0)
    calls = 0

    async def upstream(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            await asyncio.sleep(0.1)  # slower than the whole queue budget
            return httpx.Response(503)
        return httpx.Response(200, json=SPLICEAI_TRAPPC9)

    respx.get(_SAI38).mock(side_effect=upstream)
    client = ScoringClient(max_concurrency=1)
    result = await client.score(**_SCORE_ARGS)
    await client.close()
    assert calls == 2
    assert result["variant"] == "8-140300616-T-G"


@pytest.mark.parametrize("response", [{"text": "<html>oops</html>"}, {"json": []}])
@respx.mock
async def test_malformed_success_body_is_an_upstream_fault(response: dict[str, Any]) -> None:
    respx.get(_SAI38).mock(return_value=httpx.Response(200, **response))
    client = ScoringClient()
    with pytest.raises(SpliceApiError) as caught:
        await client.score(**_SCORE_ARGS)
    await client.close()
    assert not isinstance(caught.value, UpstreamInputError)
    assert "oops" not in str(caught.value)


def _two_genes(payload: dict[str, Any], zero: dict[str, str]) -> dict[str, Any]:
    """An unaffected overlapping gene listed BEFORE the affected one."""
    hit = payload["scores"][0]
    quiet = {**hit, **zero, "g_name": "QUIET1", "g_id": "ENSG00000000001.1", "t_id": "ENST1.1"}
    return {**payload, "scores": [quiet, hit]}


_SAI_ZERO = {"DS_AG": "0.00", "DS_AL": "0.00", "DS_DG": "0.00", "DS_DL": "0.00"}
_PANG_ZERO = {"DS_SG": "0.00", "DS_SL": "0.00"}


@pytest.mark.parametrize("mode", ["minimal", "compact"])
def test_headline_and_gene_follow_the_strongest_transcript(mode: Any) -> None:
    for shaped in (
        shape_spliceai(_two_genes(SPLICEAI_TRAPPC9, _SAI_ZERO), response_mode=mode),
        shape_pangolin(_two_genes(PANGOLIN_TRAPPC9, _PANG_ZERO), response_mode=mode),
    ):
        assert shaped["max_delta_score"] > 0.8
        assert "TRAPPC9" in shaped["headline"]
        assert "no predicted splicing impact" not in shaped["headline"]
        if mode == "minimal":
            assert shaped["gene"] == "TRAPPC9"


def test_overlapping_genes_with_equal_scores_are_not_merged() -> None:
    payload = _two_genes(SPLICEAI_TRAPPC9, {})
    shaped = shape_spliceai(payload)
    assert [t["gene"] for t in shaped["transcripts"]] == ["QUIET1", "TRAPPC9"]


class _TwoGeneScoring:
    async def score(self, *, model: str, **_: Any) -> dict[str, Any]:
        if model == "spliceai":
            return _two_genes(SPLICEAI_TRAPPC9, _SAI_ZERO)
        return _two_genes(PANGOLIN_TRAPPC9, _PANG_ZERO)

    async def close(self) -> None:
        return None


async def test_combined_result_names_the_affected_gene() -> None:
    service = SpliceService(scoring_client=_TwoGeneScoring())  # type: ignore[arg-type]
    body = await predict_one(
        service,
        variant="8-140300616-T-G",
        genome_build="GRCh38",
        max_distance=500,
        mask="raw",
        gene_set="basic",
        transcripts="mane",
        response_mode="compact",
        cross_build_check=False,
    )
    await service.close()
    assert body["_telemetry"]["gene"] == "TRAPPC9"
    assert "TRAPPC9" in body["headline"]


async def test_refetch_after_expiry_is_reported_as_a_miss() -> None:
    service = SpliceService(scoring_client=_TwoGeneScoring())  # type: ignore[arg-type]
    args: dict[str, Any] = {
        "model": "spliceai",
        "build": "GRCh38",
        "variant_id": "8-140300616-T-G",
        "distance": 500,
        "mask": 0,
    }
    states = [(await service.score(**args))[1].cache for _ in range(2)]
    service._score_cached.cache_clear()  # what TTL expiry / LRU eviction does to the entry
    states.append((await service.score(**args))[1].cache)
    await service.close()
    assert states == ["miss", "hit", "miss"]


async def test_nearest_transcript_fault_is_not_cached() -> None:
    class _Flaky:
        calls = 0

        async def nearest_transcript(self, *_: Any) -> dict[str, Any] | None:
            self.calls += 1
            return (
                None if self.calls == 1 else {"distance_nt": 5, "gene": "G", "transcript_id": "T"}
            )

    service = SpliceService(ensembl_client=_Flaky())  # type: ignore[arg-type]
    assert await service.nearest_transcript("8", 1, "GRCh38") is None
    assert (await service.nearest_transcript("8", 1, "GRCh38") or {})["gene"] == "G"
