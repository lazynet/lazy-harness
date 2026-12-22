"""Tests for model pricing."""

from __future__ import annotations

import json
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    ("fixture", "context_class", "on", "expected"),
    [
        ("gpt-5.6-sol.jsonl", "short", "2026-09-19", 0.0991112),
        ("gpt-6-astra.jsonl", "short", "2026-09-19", 0.21051),
        ("gpt-6-sol.jsonl", "short", "2026-09-22", 0.0447672),
        ("gpt-5.6-luna.jsonl", "short", "2026-09-19", 0.00419224),
        ("gpt-6-luna.jsonl", "short", "2026-09-22", 0.00205468),
        ("gpt-6.1-sol.jsonl", "short", "2026-10-05", 0.0557096),
    ],
)
def test_api_equivalent_prices_one_observed_response(
    fixture: str, context_class: str, on: str, expected: float
) -> None:
    from lazy_harness.monitoring.pricing import price_api_response

    lines = [
        json.loads(line)
        for line in (Path("specs/gates/fixtures/codex-pricing") / fixture).read_text().splitlines()
    ]
    model = lines[0]["payload"]["model"]
    usage = lines[1]["payload"]["info"]["last_token_usage"]

    result = price_api_response(
        model,
        {
            "input": usage["input_tokens"],
            "output": usage["output_tokens"],
            "cache_read": usage["cached_input_tokens"],
            "cache_create": usage["cache_write_input_tokens"],
        },
        service_tier="standard",
        context_class=context_class,
        on=on,
    )

    assert result.amount == pytest.approx(expected)
    assert result.status == "priced"
    assert result.basis is not None
    assert result.basis.rate_table_version == "openai-2026-12-11"


def test_api_equivalent_fails_closed_without_an_evidenced_service_tier() -> None:
    """The tier is still awaited: nothing in a response reveals it."""
    from lazy_harness.monitoring.pricing import price_api_response

    result = price_api_response(
        "gpt-5.6-sol",
        {"input": 100, "output": 10},
        service_tier=None,
        context_class="short",
        on="2026-09-19",
    )

    assert result.amount is None
    assert result.status == "unknown_tier"
    assert result.basis is None


def test_api_equivalent_fails_closed_with_no_threshold_to_classify_by(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Deriving the class needs a published boundary; absent one, refuse.

    ADR-067 replaced the demand for a caller-supplied class with a derivation.
    The fail-closed path it replaced has to survive for a table that carries
    long rows without the threshold that selects them.
    """
    from dataclasses import replace

    from lazy_harness.monitoring import pricing

    blind = replace(pricing.API_RATE_TABLES["openai"], long_context_threshold=None)
    monkeypatch.setitem(pricing.API_RATE_TABLES, "openai", blind)

    result = pricing.price_api_response(
        "gpt-5.6-sol",
        {"input": 100, "output": 10},
        service_tier="standard",
        context_class=None,
        on="2026-09-19",
    )

    assert result.amount is None
    assert result.status == "unknown_tier"
    assert result.basis is None


# 2026-08-20 is the day before Sol's reduction took effect; 2026-11-22 the
# day after the period the vendor committed to.
@pytest.mark.parametrize("on", [None, "2026-08-20", "2026-11-22", "not-a-date"])
def test_api_equivalent_fails_closed_outside_the_evidenced_rate_window(
    on: str | None,
) -> None:
    from lazy_harness.monitoring.pricing import price_api_response

    result = price_api_response(
        "gpt-5.6-sol",
        {"input": 100, "output": 10},
        service_tier="standard",
        context_class="short",
        on=on,
    )

    assert result.amount is None
    assert result.status == "unknown_tier"
    assert result.basis is None


@pytest.mark.parametrize(
    ("model", "on", "expected"),
    [
        # Sol's reduction took effect 2026-08-21, "at least through
        # November 21, 2026". The day before it is a rate we have no record of.
        ("gpt-5.6-sol", "2026-08-20", "unknown_tier"),
        ("gpt-5.6-sol", "2026-08-21", "priced"),
        ("gpt-5.6-sol", "2026-11-21", "priced"),
        ("gpt-5.6-sol", "2026-11-22", "unknown_tier"),
        # Astra was released 2026-09-03 and the changelog records no price
        # change since, so its rates stand with no announced end.
        ("gpt-6-astra", "2026-09-02", "unknown_tier"),
        ("gpt-6-astra", "2026-09-03", "priced"),
        ("gpt-6-astra", "2027-06-01", "priced"),
        # Sol 6 was released 2026-09-22 with no announced end.
        ("gpt-6-sol", "2026-09-21", "unknown_tier"),
        ("gpt-6-sol", "2026-09-22", "priced"),
        # Luna's 80% cut took effect 2026-07-30; nothing since changes it.
        ("gpt-5.6-luna", "2026-07-29", "unknown_tier"),
        ("gpt-5.6-luna", "2026-07-30", "priced"),
        # Luna 6 was released alongside Sol 6, with no announced end.
        ("gpt-6-luna", "2026-09-21", "unknown_tier"),
        ("gpt-6-luna", "2026-09-22", "priced"),
        # Sol 6.1 was released 2026-09-29, with no announced end.
        ("gpt-6.1-sol", "2026-09-28", "unknown_tier"),
        ("gpt-6.1-sol", "2026-09-29", "priced"),
        # Terra 6.1 was released 2026-10-26, Astra 6.2 and Sol 6.2 on
        # 2026-11-17 and Astra 6.3 on 2026-12-11, none with an announced end.
        ("gpt-6.1-terra", "2026-10-25", "unknown_tier"),
        ("gpt-6.1-terra", "2026-10-26", "priced"),
        ("gpt-6.2-astra", "2026-11-16", "unknown_tier"),
        ("gpt-6.2-astra", "2026-11-17", "priced"),
        ("gpt-6.2-sol", "2026-11-16", "unknown_tier"),
        ("gpt-6.2-sol", "2026-11-17", "priced"),
        ("gpt-6.3-astra", "2026-12-10", "unknown_tier"),
        ("gpt-6.3-astra", "2026-12-11", "priced"),
    ],
)
def test_a_rate_window_spans_the_dates_the_vendor_published(
    model: str, on: str, expected: str
) -> None:
    """Windows carry the published effective dates, not the observation date.

    `gpt-6-astra` previously opened and closed on 2026-09-19, the day its
    rates were first read off the page. That withheld a figure for every other
    date on the evidence that nobody had looked, which is not the same as the
    rate being unknown.
    """
    from lazy_harness.monitoring.pricing import price_api_response

    result = price_api_response(
        model,
        {"input": 100},
        service_tier="standard",
        context_class="short",
        on=on,
    )

    assert result.status == expected


@pytest.mark.parametrize(
    ("model", "short", "long"),
    [
        ("gpt-6.1-terra", (1.0, 0.05, 1.25, 5.0), (2.0, 0.1, 2.5, 7.5)),
        ("gpt-6.2-sol", (2.0, 0.1, 2.5, 10.0), (4.0, 0.2, 5.0, 15.0)),
        ("gpt-6.2-astra", (8.0, 0.4, 10.0, 40.0), (16.0, 0.8, 20.0, 60.0)),
        ("gpt-6.3-astra", (8.0, 0.4, 10.0, 40.0), (16.0, 0.8, 20.0, 60.0)),
    ],
)
def test_gpt_6_point_releases_bill_the_published_rates(
    model: str, short: tuple[float, ...], long: tuple[float, ...]
) -> None:
    """Read off the vendor's pricing page 2026-12-22, one bucket at a time."""
    from lazy_harness.monitoring.pricing import price_api_response

    for context_class, rates in (("short", short), ("long", long)):
        for bucket, rate in zip(
            ("input", "cache_read", "cache_create", "output"), rates, strict=True
        ):
            result = price_api_response(
                model,
                {bucket: 1_000_000},
                service_tier="standard",
                context_class=context_class,
                on="2026-12-22",
            )
            assert result.amount == pytest.approx(rate), (context_class, bucket)


def test_api_equivalent_keeps_sub_micro_response_costs() -> None:
    from lazy_harness.monitoring.pricing import price_api_response

    result = price_api_response(
        "gpt-5.6-sol",
        {"cache_read": 1},
        service_tier="standard",
        context_class="short",
        on="2026-09-19",
    )

    assert result.status == "priced"
    assert result.amount == pytest.approx(0.0000004)


def test_api_equivalent_keeps_sub_micro_anthropic_response_costs() -> None:
    """Rounding per response erased this; measured 0.0 on 2026-10-07."""
    from lazy_harness.monitoring.pricing import price_api_response

    result = price_api_response(
        "claude-opus-5", {"cache_read": 1}, service_tier="standard", context_class=None, on=None
    )
    assert result.status == "priced"
    assert result.amount == pytest.approx(0.0000005)


def test_codex_auto_review_is_not_aliased_for_api_equivalent_pricing() -> None:
    from lazy_harness.monitoring.pricing import price_api_response

    result = price_api_response(
        "codex-auto-review",
        {"input": 100, "output": 10},
        service_tier="standard",
        context_class="short",
        on="2026-09-19",
    )

    assert result.amount is None
    assert result.status == "unknown_model"
    assert result.basis is None


def test_api_equivalent_prices_an_anthropic_response() -> None:
    from lazy_harness.monitoring.pricing import price_api_response

    result = price_api_response(
        "claude-opus-5",
        {"input": 1000, "output": 100, "cache_read": 10000, "cache_create": 2000},
        service_tier="standard",
        context_class="short",
        on="2026-09-21",
    )

    assert result.status == "priced"
    assert result.amount == pytest.approx(0.025)
    assert result.basis is not None
    assert result.basis.provider == "anthropic"


def test_api_equivalent_prices_anthropic_without_tier_or_context_evidence() -> None:
    """Anthropic keys rates on the model alone, so neither dimension is demanded."""
    from lazy_harness.monitoring.pricing import price_api_response

    result = price_api_response(
        "claude-sonnet-5",
        {"input": 1_000_000},
        service_tier=None,
        context_class=None,
        on=None,
    )

    assert result.status == "priced"
    assert result.amount == pytest.approx(2.0)


def test_anthropic_cache_write_ttls_price_at_their_own_rates() -> None:
    """A 1-hour write bills at 2x input, a 5-minute write at 1.25x.

    Summing the two buckets prices the 1-hour half at 62.5% of its rate, so
    this asserts the split survives as far as the equivalent figure.
    """
    from lazy_harness.monitoring.pricing import price_api_response

    result = price_api_response(
        "claude-opus-5",
        {"cache_create": 1_000_000, "cache_create_1h": 1_000_000},
        service_tier="standard",
        context_class="short",
        on="2026-09-21",
    )

    assert result.status == "priced"
    assert result.amount == pytest.approx(16.25)


def test_a_declared_dimension_is_demanded_of_anthropic_too(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`dimensions` drives the gate; it does not merely describe it.

    Without this, the empty Anthropic declaration is a comment — someone can
    widen it the day Anthropic starts billing by context and every row keeps
    pricing at the single rate that is no longer the only one.
    """
    from dataclasses import replace

    from lazy_harness.monitoring import pricing

    widened = replace(pricing.API_RATE_TABLES["anthropic"], required=("context_class",))
    monkeypatch.setitem(pricing.API_RATE_TABLES, "anthropic", widened)

    result = pricing.price_api_response(
        "claude-opus-5",
        {"input": 1000},
        service_tier="standard",
        context_class=None,
        on="2026-09-21",
    )

    assert result.status == "unknown_tier"
    assert result.amount is None


def test_openai_context_class_is_derived_from_the_gross_prompt() -> None:
    """272K is the published boundary; the caller need not restate it."""
    from lazy_harness.monitoring.pricing import price_api_response

    short = price_api_response(
        "gpt-5.6-sol",
        {"input": 100_000},
        service_tier="standard",
        context_class=None,
        on="2026-09-19",
    )
    long = price_api_response(
        "gpt-5.6-sol",
        {"input": 1_000_000, "cache_read": 272_000},
        service_tier="standard",
        context_class=None,
        on="2026-09-19",
    )

    assert short.status == "priced"
    assert short.amount == pytest.approx(0.4)
    assert long.status == "priced"
    # 1_000_000 charged input at the long rate plus 272_000 cache reads at its.
    assert long.amount == pytest.approx(8.0 + 272_000 * 0.8 / 1_000_000)


def test_a_cache_heavy_prompt_is_classified_on_its_gross_size() -> None:
    """The trap ADR-067 names: 97% cache-read is this harness's common case.

    Charged input is 30K, but the provider counted a 300K prompt and prices
    the whole request at 2x. Classifying on the charged half calls it short.
    """
    from lazy_harness.monitoring.pricing import price_api_response

    result = price_api_response(
        "gpt-5.6-sol",
        {"input": 30_000, "cache_read": 270_000},
        service_tier="standard",
        context_class=None,
        on="2026-09-19",
    )

    assert result.status == "priced"
    assert result.amount == pytest.approx((30_000 * 8.0 + 270_000 * 0.8) / 1_000_000)


def test_an_explicit_context_class_beats_the_derivation() -> None:
    """A reader that observes the class is better evidence than a threshold."""
    from lazy_harness.monitoring.pricing import price_api_response

    result = price_api_response(
        "gpt-5.6-sol",
        {"input": 1_000_000, "cache_read": 500_000},
        service_tier="standard",
        context_class="short",
        on="2026-09-19",
    )

    assert result.amount == pytest.approx((1_000_000 * 4.0 + 500_000 * 0.4) / 1_000_000)


def test_every_openai_model_carries_its_published_threshold() -> None:
    """A long row without a boundary is a rate nothing can ever select."""
    from lazy_harness.monitoring.pricing import API_RATE_TABLES

    table = API_RATE_TABLES["openai"]
    long_models = {key[0] for key in table.rates if key[2] == "long"}
    assert long_models
    for model in long_models:
        assert table.long_context_threshold is not None


def test_each_rate_table_declares_the_dimensions_its_keys_carry() -> None:
    """The evidence gate is derived from the tables, never asserted about them.

    A provider whose rates gain a service tier or a context class widens its
    key, and this fails until the declaration widens with it — the carve-out
    cannot outlive the assumption that justified it.
    """
    from lazy_harness.monitoring.pricing import API_RATE_TABLES

    for provider, table in API_RATE_TABLES.items():
        for key in table.rates:
            carried = len(key) - 1 if isinstance(key, tuple) else 0
            assert carried == len(table.dimensions), (
                f"{provider} key {key!r} carries {carried} dimension(s), "
                f"but the table declares {table.dimensions!r}"
            )


def test_default_pricing_matches_litellm() -> None:
    """Defaults must mirror LiteLLM's model_prices_and_context_window.json.

    ccusage sources its pricing from LiteLLM; keeping ours aligned is the
    only way `lh status` cost numbers reconcile with `npx ccusage`. Values
    below are LiteLLM's per-million-token rates as of 2026-04 for the three
    Claude models the harness actively sees.
    """
    from lazy_harness.monitoring.pricing import default_pricing

    pricing = default_pricing()
    assert pricing["claude-opus-4-6"] == {
        "input": 5.0,
        "output": 25.0,
        "cache_read": 0.5,
        "cache_create": 6.25,
        "cache_create_1h": 10.0,
    }
    assert pricing["claude-sonnet-4-6"] == {
        "input": 3.0,
        "output": 15.0,
        "cache_read": 0.3,
        "cache_create": 3.75,
        "cache_create_1h": 6.0,
    }
    assert pricing["claude-haiku-4-5-20251001"] == {
        "input": 1.0,
        "output": 5.0,
        "cache_read": 0.1,
        "cache_create": 1.25,
        "cache_create_1h": 2.0,
    }


def test_calculate_cost() -> None:
    from lazy_harness.monitoring.pricing import calculate_cost, default_pricing

    pricing = default_pricing()
    tokens = {"input": 1000, "output": 500, "cache_read": 2000, "cache_create": 100}
    cost = calculate_cost("claude-opus-4-6", tokens, pricing)
    expected = (1000 * 5.0 + 500 * 25.0 + 2000 * 0.5 + 100 * 6.25) / 1_000_000
    assert abs(cost - expected) < 0.000001


def test_calculate_cost_unknown_model() -> None:
    from lazy_harness.monitoring.pricing import calculate_cost, default_pricing

    pricing = default_pricing()
    tokens = {"input": 1000, "output": 500, "cache_read": 0, "cache_create": 0}
    cost = calculate_cost("unknown-model", tokens, pricing)
    assert cost == 0.0


def test_default_pricing_includes_opus_4_7() -> None:
    """claude-opus-4-7 must carry the same per-token rates as claude-opus-4-6.

    Both models sit in the same Claude 4 Opus tier with identical LiteLLM
    rate cards as of 2026-04. Without this entry calculate_cost silently
    returns 0.0 for all opus-4-7 sessions.
    """
    from lazy_harness.monitoring.pricing import default_pricing

    pricing = default_pricing()
    assert pricing["claude-opus-4-7"] == {
        "input": 5.0,
        "output": 25.0,
        "cache_read": 0.5,
        "cache_create": 6.25,
        "cache_create_1h": 10.0,
    }


def test_default_pricing_includes_opus_4_8() -> None:
    """claude-opus-4-8 must carry the same per-token rates as the opus tier.

    Opus 4.8 (released 2026-05) sits in the same Claude 4 Opus tier with
    $5/$25 per-million input/output LiteLLM rates. Without this entry
    calculate_cost silently returns 0.0 for all opus-4-8 sessions.
    """
    from lazy_harness.monitoring.pricing import default_pricing

    pricing = default_pricing()
    assert pricing["claude-opus-4-8"] == {
        "input": 5.0,
        "output": 25.0,
        "cache_read": 0.5,
        "cache_create": 6.25,
        "cache_create_1h": 10.0,
    }


def test_load_pricing_with_config_overrides(config_dir: Path) -> None:
    from lazy_harness.monitoring.pricing import load_pricing

    pricing = load_pricing(
        overrides={
            "claude-opus-4-6": {
                "input": 20.0,
                "output": 100.0,
                "cache_read": 2.0,
                "cache_create": 25.0,
            }
        }
    )
    assert pricing["claude-opus-4-6"]["input"] == 20.0
    assert "claude-sonnet-4-6" in pricing


def test_default_pricing_includes_fable_5() -> None:
    """claude-fable-5 must carry the official $10/$50 per-million rates.

    Fable 5 is priced above the Opus tier at $10/$50 per-million
    input/output. Cache rates follow the table convention: read = 0.1x
    input, create = 1.25x input. Without this entry calculate_cost
    silently returns 0.0 for all fable-5 sessions.
    """
    from lazy_harness.monitoring.pricing import default_pricing

    pricing = default_pricing()
    assert pricing["claude-fable-5"] == {
        "input": 10.0,
        "output": 50.0,
        "cache_read": 1.0,
        "cache_create": 12.5,
        "cache_create_1h": 20.0,
    }


def test_sonnet_5_is_priced_at_its_own_rate_not_sonnet_4_6s() -> None:
    """claude-sonnet-5 bills $2/$10, not Sonnet 4.6's $3/$15.

    The default entry was a copy of the claude-sonnet-4-6 row. Anthropic's
    published table prices Sonnet 5 at $2 input / $10 output / $0.20 cache
    read / $2.50 5m write / $4 1h write — a tier below Sonnet 4.6, not the
    same one. The $2/$10 launch rate is now the standard price: the
    increase to $3/$15 scheduled for 2026-09-01 was cancelled.
    """
    from lazy_harness.monitoring.pricing import default_pricing

    pricing = default_pricing()
    assert pricing["claude-sonnet-5"] == {
        "input": 2.0,
        "output": 10.0,
        "cache_read": 0.2,
        "cache_create": 2.5,
        "cache_create_1h": 4.0,
    }
    assert pricing["claude-sonnet-5"] != pricing["claude-sonnet-4-6"]


def test_no_introductory_window_is_active() -> None:
    """Sonnet 5's launch discount became the standard price.

    Anthropic cancelled the 2026-09-01 increase to $3/$15, so the window
    has nothing left to express and the discounted rates moved into
    DEFAULT_PRICING. The IntroductoryRate mechanism stays for the next
    launch discount; the table it drives is empty.
    """
    from lazy_harness.monitoring.pricing import INTRODUCTORY_PRICING

    assert INTRODUCTORY_PRICING == {}


def _sonnet_cost(on: str | None) -> float:
    from lazy_harness.monitoring.pricing import calculate_cost, default_pricing

    return calculate_cost(
        "claude-sonnet-5",
        {"input": 1_000_000, "output": 0, "cache_read": 0, "cache_create": 0},
        default_pricing(),
        on=on,
    )


def test_sonnet_5_bills_the_same_rate_on_either_side_of_the_old_window() -> None:
    """The cancelled 2026-09-01 increase must not fire.

    An expiry that reverts to $3/$15 would silently inflate every reported
    sonnet-5 cost by 50% from the day after the old window closed.
    """
    assert _sonnet_cost("2026-08-31") == pytest.approx(2.0)
    assert _sonnet_cost("2026-09-01") == pytest.approx(2.0)


def test_a_session_before_the_old_window_bills_the_same_rate() -> None:
    assert _sonnet_cost("2026-06-01") == pytest.approx(2.0)


def test_an_undated_session_bills_the_standing_rate() -> None:
    """With no date, bill at the standing rate rather than under-charging."""
    assert _sonnet_cost(None) == pytest.approx(2.0)


def test_a_config_override_beats_the_shipped_default() -> None:
    """A user-supplied rate is the last word."""
    from lazy_harness.monitoring.pricing import calculate_cost, load_pricing

    pricing = load_pricing(
        overrides={
            "claude-sonnet-5": {
                "input": 99.0,
                "output": 0.0,
                "cache_read": 0.0,
                "cache_create": 0.0,
            }
        }
    )
    cost = calculate_cost(
        "claude-sonnet-5",
        {"input": 1_000_000, "output": 0, "cache_read": 0, "cache_create": 0},
        pricing,
        on="2026-08-12",
    )
    assert cost == pytest.approx(99.0)


def test_a_model_without_a_window_ignores_the_date() -> None:
    from lazy_harness.monitoring.pricing import calculate_cost, default_pricing

    tokens = {"input": 1_000_000, "output": 0, "cache_read": 0, "cache_create": 0}
    pricing = default_pricing()
    assert calculate_cost("claude-opus-5", tokens, pricing, on="2026-08-12") == pytest.approx(5.0)
    assert calculate_cost("claude-opus-5", tokens, pricing, on="2026-09-01") == pytest.approx(5.0)


def test_default_pricing_includes_opus_5() -> None:
    """claude-opus-5 must carry the standard $5/$25 Opus-tier rates.

    Opus 5 (released 2026-07) is a drop-in upgrade at Opus 4.8's pricing.
    Cache rates follow the table convention: read = 0.1x input, create =
    1.25x input. Without this entry calculate_cost silently returns 0.0 for
    all opus-5 sessions.
    """
    from lazy_harness.monitoring.pricing import default_pricing

    pricing = default_pricing()
    assert pricing["claude-opus-5"] == {
        "input": 5.0,
        "output": 25.0,
        "cache_read": 0.5,
        "cache_create": 6.25,
        "cache_create_1h": 10.0,
    }


def test_default_pricing_includes_opus_5_5() -> None:
    """Opus 5.5 is cheaper than Opus 5 and breaks the cache-read convention.

    Reads bill at 0.05x base input ($0.20), not the 0.1x the Opus 5 row
    carries. Copying that row would over-charge reads 2.5x.
    """
    from lazy_harness.monitoring.pricing import default_pricing

    assert default_pricing()["claude-opus-5-5"] == {
        "input": 4.0,
        "output": 20.0,
        "cache_read": 0.2,
        "cache_create": 5.0,
        "cache_create_1h": 8.0,
    }


def test_calculate_cost_opus_5_is_not_free() -> None:
    """An opus-5 session must produce a non-zero cost.

    Regression guard for the silent-zero path: calculate_cost returns 0.0
    for any model missing from the pricing table, so an unpriced opus-5
    session is indistinguishable from a free one on `lh status`.
    """
    from lazy_harness.monitoring.pricing import calculate_cost, default_pricing

    tokens = {"input": 1000, "output": 500, "cache_read": 2000, "cache_create": 100}
    cost = calculate_cost("claude-opus-5", tokens, default_pricing())
    expected = (1000 * 5.0 + 500 * 25.0 + 2000 * 0.5 + 100 * 6.25) / 1_000_000
    assert abs(cost - expected) < 0.000001


def test_default_pricing_includes_the_haiku_alias() -> None:
    """The dated Haiku id and its bare alias must both be priced.

    Every other model is keyed by its bare alias; Haiku is keyed only by
    `claude-haiku-4-5-20251001`. A session reported under the alias would
    price at 0.0 — and Haiku carries more sessions than any other model.
    """
    from lazy_harness.monitoring.pricing import default_pricing

    pricing = default_pricing()
    assert pricing["claude-haiku-4-5"] == pricing["claude-haiku-4-5-20251001"]


def test_default_pricing_includes_mythos_5() -> None:
    """claude-mythos-5 carries the same rates as claude-fable-5."""
    from lazy_harness.monitoring.pricing import default_pricing

    pricing = default_pricing()
    assert pricing["claude-mythos-5"] == pricing["claude-fable-5"]


def test_default_pricing_includes_fable_5_1() -> None:
    """claude-fable-5-1 is the model this profile actually runs on.

    It shares Fable 5's $10/$50 and both write rates, so the only number
    worth pinning is the cache read: 0.025x base input, not the 0.1x every
    other row uses. Without the entry the sessions price at 0.0 and the
    monthly total silently under-reports.
    """
    from lazy_harness.monitoring.pricing import default_pricing

    pricing = default_pricing()
    assert pricing["claude-fable-5-1"] == {
        "input": 10.0,
        "output": 50.0,
        "cache_read": 0.25,
        "cache_create": 12.5,
        "cache_create_1h": 20.0,
    }


def test_fable_5_1_cache_reads_are_cheaper_than_fable_5s() -> None:
    """The 0.025x read multiplier is Fable 5.1-only — don't copy the 5 row.

    Reads dominate token volume in a long session, so pricing them at
    Fable 5's $1 would over-charge the bucket that matters most by 4x.
    """
    from lazy_harness.monitoring.pricing import default_pricing

    pricing = default_pricing()
    assert pricing["claude-fable-5-1"]["cache_read"] < pricing["claude-fable-5"]["cache_read"]


def test_default_pricing_includes_sonnet_5_5() -> None:
    """claude-sonnet-5-5 is what the `sonnet` alias resolves to.

    Unpriced, every orchestrated implement lane ingests as `unknown_model`
    and drops out of the API-equivalent totals.
    """
    from lazy_harness.monitoring.pricing import default_pricing

    assert default_pricing()["claude-sonnet-5-5"] == {
        "input": 2.0,
        "output": 10.0,
        "cache_read": 0.1,
        "cache_create": 2.5,
        "cache_create_1h": 4.0,
    }


@pytest.mark.parametrize(
    ("model", "expected"),
    [
        ("claude-opus-5-6", (4.0, 20.0, 0.2, 5.0, 8.0)),
        ("claude-sonnet-5-6", (2.0, 10.0, 0.1, 2.5, 4.0)),
        ("claude-fable-5-2", (8.0, 40.0, 0.2, 10.0, 16.0)),
        ("claude-mythos-5-2", (8.0, 40.0, 0.2, 10.0, 16.0)),
    ],
)
def test_default_pricing_includes_the_december_2026_models(
    model: str, expected: tuple[float, ...]
) -> None:
    from lazy_harness.monitoring.pricing import default_pricing

    buckets = ("input", "output", "cache_read", "cache_create", "cache_create_1h")
    assert default_pricing()[model] == dict(zip(buckets, expected, strict=True))


def test_default_pricing_includes_mythos_5_1() -> None:
    """claude-mythos-5-1 carries the same rates as claude-fable-5-1.

    Including the 0.025x cache read — the published table lists the two
    models on one line.
    """
    from lazy_harness.monitoring.pricing import default_pricing

    pricing = default_pricing()
    assert pricing["claude-mythos-5-1"] == pricing["claude-fable-5-1"]


def test_synthetic_is_recognised_as_a_pseudo_model() -> None:
    """Claude Code emits `<synthetic>` for messages that consumed nothing.

    It has no rate and never will, so $0 is the right answer rather than a
    gap in the table — flagging it as unpriced turns the warning into noise
    on every single ingest.
    """
    from lazy_harness.monitoring.pricing import is_pseudo_model

    assert is_pseudo_model("<synthetic>")


def test_angle_bracketed_names_are_pseudo_models() -> None:
    """Claude Code marks non-model placeholders with angle brackets."""
    from lazy_harness.monitoring.pricing import is_pseudo_model

    assert is_pseudo_model("<none>")


def test_real_models_are_not_pseudo_models() -> None:
    from lazy_harness.monitoring.pricing import is_pseudo_model

    assert not is_pseudo_model("claude-opus-5")
    assert not is_pseudo_model("claude-future-model-99")
    assert not is_pseudo_model("")


# Five real `lh exec` calls from 2026-08-31, taken from the metrics
# pipeline and priced by hand against Anthropic's published table. Every
# cache write in this traffic carried a 1-hour TTL.
MEASURED_SESSIONS = [
    ("map-tasks", "claude-sonnet-5", 2, 141, 26168, 26038, 0.1108),
    ("map-findings", "claude-sonnet-5", 4, 628, 78923, 27386, 0.1316),
    ("map-articles", "claude-sonnet-5", 6, 4405, 134665, 50500, 0.2730),
    ("map-projects", "claude-sonnet-5", 6, 9594, 133239, 190048, 0.8828),
    ("reduce", "claude-opus-5", 10, 14607, 267362, 55875, 1.0577),
]


@pytest.mark.parametrize(
    ("item", "model", "inp", "out", "cache_read", "cache_create_1h", "expected"),
    MEASURED_SESSIONS,
)
def test_measured_sessions_price_at_their_verified_cost(
    item: str,
    model: str,
    inp: int,
    out: int,
    cache_read: int,
    cache_create_1h: int,
    expected: float,
) -> None:
    """Real traffic, priced by hand against the published rate card.

    These numbers are the reason the table changed: the harness reported
    $1.8052 for this batch against a true $2.4559, a 26.5% under-report
    caused entirely by billing 1-hour cache writes at the 5-minute rate.
    """
    from lazy_harness.monitoring.pricing import calculate_cost, default_pricing

    cost = calculate_cost(
        model,
        {
            "input": inp,
            "output": out,
            "cache_read": cache_read,
            "cache_create": 0,
            "cache_create_1h": cache_create_1h,
        },
        default_pricing(),
        on="2026-08-31",
    )
    assert cost == pytest.approx(expected, abs=0.00005)


def test_the_measured_batch_totals_the_verified_amount() -> None:
    """The whole batch, not just each row — the figure the report quoted."""
    from lazy_harness.monitoring.pricing import calculate_cost, default_pricing

    pricing = default_pricing()
    total = sum(
        calculate_cost(
            model,
            {
                "input": inp,
                "output": out,
                "cache_read": cache_read,
                "cache_create": 0,
                "cache_create_1h": cache_create_1h,
            },
            pricing,
            on="2026-08-31",
        )
        for _item, model, inp, out, cache_read, cache_create_1h, _expected in (MEASURED_SESSIONS)
    )
    assert total == pytest.approx(2.4559, abs=0.00005)


@pytest.mark.parametrize(
    ("model", "one_hour_rate"),
    [
        ("claude-opus-5", 10.0),
        ("claude-sonnet-5", 4.0),
        ("claude-sonnet-4-6", 6.0),
        ("claude-haiku-4-5", 2.0),
        ("claude-fable-5", 20.0),
        ("claude-fable-5-1", 20.0),
    ],
)
def test_one_hour_cache_writes_bill_at_twice_the_base_input_rate(
    model: str, one_hour_rate: float
) -> None:
    """Anthropic's multipliers: 1.25x for a 5m write, 2x for a 1h write."""
    from lazy_harness.monitoring.pricing import default_pricing

    assert default_pricing()[model]["cache_create_1h"] == one_hour_rate


def test_a_five_minute_and_a_one_hour_write_of_equal_size_differ() -> None:
    """The two buckets must reach different rates, not one shared column.

    A single flat `cache_create` rate is exactly the bug: it priced every
    write at 1.25x while 92.9% of measured write tokens were 1-hour.
    """
    from lazy_harness.monitoring.pricing import calculate_cost, default_pricing

    pricing = default_pricing()
    base = {"input": 0, "output": 0, "cache_read": 0}
    five_min = calculate_cost(
        "claude-sonnet-5", {**base, "cache_create": 1_000_000, "cache_create_1h": 0}, pricing
    )
    one_hour = calculate_cost(
        "claude-sonnet-5", {**base, "cache_create": 0, "cache_create_1h": 1_000_000}, pricing
    )
    assert five_min == pytest.approx(2.5)
    assert one_hour == pytest.approx(4.0)


def test_an_override_without_a_1h_rate_falls_back_to_twice_input() -> None:
    """A config override predates the 1h column and must not bill at zero.

    `load_pricing` replaces a model's whole rate dict, so an override
    written against the old four-key shape would leave 1-hour writes
    unpriced — a silent under-charge on the most expensive bucket.
    """
    from lazy_harness.monitoring.pricing import calculate_cost, load_pricing

    pricing = load_pricing(
        overrides={
            "claude-sonnet-5": {
                "input": 7.0,
                "output": 0.0,
                "cache_read": 0.0,
                "cache_create": 0.0,
            }
        }
    )
    cost = calculate_cost(
        "claude-sonnet-5",
        {"input": 0, "output": 0, "cache_read": 0, "cache_create": 0, "cache_create_1h": 1_000_000},
        pricing,
    )
    assert cost == pytest.approx(14.0)


# --- billing model (ADR-050) -------------------------------------------------


def test_flat_rate_short_circuits_pricing() -> None:
    """A flat_rate row costs 0.0 with cost_source='subscription', regardless
    of whether the model even has a rate — pricing is never consulted."""
    from lazy_harness.monitoring.pricing import cost_for_billing_model, default_pricing

    tokens = {"input": 1000, "output": 500, "cache_read": 0, "cache_create": 0}
    cost, cost_source = cost_for_billing_model(
        "claude-opus-4-6", tokens, default_pricing(), billing_model="flat_rate"
    )
    assert cost == 0.0
    assert cost_source == "subscription"


def test_flat_rate_short_circuits_even_for_an_unpriced_model() -> None:
    from lazy_harness.monitoring.pricing import cost_for_billing_model, default_pricing

    tokens = {"input": 1000, "output": 500, "cache_read": 0, "cache_create": 0}
    cost, cost_source = cost_for_billing_model(
        "some-model-with-no-rate", tokens, default_pricing(), billing_model="flat_rate"
    )
    assert cost == 0.0
    assert cost_source == "subscription"


def test_per_token_priced_row_carries_pricing_cost_source() -> None:
    from lazy_harness.monitoring.pricing import cost_for_billing_model, default_pricing

    tokens = {"input": 1000, "output": 500, "cache_read": 0, "cache_create": 0}
    cost, cost_source = cost_for_billing_model(
        "claude-opus-4-6", tokens, default_pricing(), billing_model="per_token"
    )
    assert cost > 0.0
    assert cost_source == "pricing"


def test_per_token_unpriced_row_carries_no_cost_source() -> None:
    """A per_token row with no rate still costs 0.0, but cost_source stays
    None — the unpriced gap this dimension exists to surface."""
    from lazy_harness.monitoring.pricing import cost_for_billing_model, default_pricing

    tokens = {"input": 1000, "output": 500, "cache_read": 0, "cache_create": 0}
    cost, cost_source = cost_for_billing_model(
        "unknown-model", tokens, default_pricing(), billing_model="per_token"
    )
    assert cost == 0.0
    assert cost_source is None


# --- flat-rate agents and the Codex model name (ADR-050 x ADR-053) ---------
#
# `gpt-5-codex` is the model string the Codex reader's `turn_context` line
# declares (measured 2026-09-17 in tests/unit/test_agent_codex_transcript.py
# and tests/unit/test_ingest.py:951, on live Codex CLI rollouts). It carries
# no DEFAULT_PRICING entry, deliberately: the current authoritative source
# (https://developers.openai.com/api/docs/pricing, checked 2026-09-17) lists
# only `gpt-5.3-codex` in its "Specialized models" table — a different,
# newer model id — so there is nothing to cite `gpt-5-codex`'s own rate
# against. Mapping one id's price onto the other would be a guess wearing a
# citation, exactly what this table's own convention (a public source URL
# and date beside every rate) exists to rule out. The two rows below are the
# registered expected behaviour in its place: a flat-rate Codex session
# never turns this gap into a false "unpriced" alarm, and a per-token one
# still surfaces it by name.


def test_gpt_5_codex_has_no_default_rate() -> None:
    """No entry exists for the model the Codex reader actually emits.

    Documented absence, not an oversight: see the module comment above this
    test for why no rate is citable yet.
    """
    from lazy_harness.monitoring.pricing import default_pricing

    assert "gpt-5-codex" not in default_pricing()


def test_a_flat_rate_codex_session_never_becomes_an_unpriced_gap() -> None:
    """billing_model='flat_rate' short-circuits pricing regardless of the
    model — a ChatGPT-plan Codex profile's real usage must not read as a
    pricing hole just because its model has no per-token rate."""
    from lazy_harness.monitoring.pricing import cost_for_billing_model, default_pricing

    tokens = {"input": 29_400, "output": 7, "cache_read": 0, "cache_create": 0}
    cost, cost_source = cost_for_billing_model(
        "gpt-5-codex", tokens, default_pricing(), billing_model="flat_rate"
    )
    assert cost == 0.0
    assert cost_source == "subscription"


@pytest.mark.parametrize(
    ("model", "billing_model"),
    [
        ("claude-opus-4-6", "per_token"),
        ("gpt-5-codex", "flat_rate"),
    ],
)
def test_a_named_cost_source_is_always_a_cost_sources_member(
    model: str, billing_model: str
) -> None:
    """Whenever `cost_for_billing_model` names a source at all, it is one of
    the two ADR-050 enum members — never a third spelling drifting in."""
    from lazy_harness.monitoring.pricing import (
        COST_SOURCES,
        cost_for_billing_model,
        default_pricing,
    )

    tokens = {"input": 1000, "output": 500, "cache_read": 0, "cache_create": 0}
    _cost, cost_source = cost_for_billing_model(
        model, tokens, default_pricing(), billing_model=billing_model
    )
    assert cost_source in COST_SOURCES


def test_a_per_token_codex_session_with_an_unrated_model_is_an_unpriced_gap() -> None:
    """billing_model='per_token' against the same unrated model is the one
    case cost_source exists to name: an API-key Codex profile with no rate
    for gpt-5-codex must surface in `unknown_models`, not render as $0.00."""
    from lazy_harness.monitoring.pricing import cost_for_billing_model, default_pricing

    tokens = {"input": 29_400, "output": 7, "cache_read": 0, "cache_create": 0}
    cost, cost_source = cost_for_billing_model(
        "gpt-5-codex", tokens, default_pricing(), billing_model="per_token"
    )
    assert cost == 0.0
    assert cost_source is None


# What each Claude Code model alias resolved to, probed 2026-12-22 with
# Claude Code 2.1.355: `claude -p --model <alias> --output-format json
# "Reply with ok"` reports the resolved id as the `modelUsage` key. Re-probe
# when Anthropic ships a model, and update this map: an alias that moves to an
# unpriced model drops every `flat_rate` row out of the API-equivalent total.
CLAUDE_CODE_ALIAS_TARGETS = {
    "fable": "claude-fable-5-2",
    "haiku": "claude-haiku-5-5",
    "sonnet": "claude-sonnet-5-6",
    "opus": "claude-opus-5-6",
}


@pytest.mark.parametrize(("alias", "model"), sorted(CLAUDE_CODE_ALIAS_TARGETS.items()))
def test_every_claude_code_alias_target_is_priced(alias: str, model: str) -> None:
    from lazy_harness.monitoring.pricing import DEFAULT_PRICING, price_api_response

    assert model in DEFAULT_PRICING, f"`{alias}` resolves to {model}, which has no rate"
    result = price_api_response(
        model, {"input": 1}, service_tier="standard", context_class=None, on="2026-10-07"
    )
    assert result.status == "priced"


def test_default_pricing_includes_haiku_5_5_short_rates() -> None:
    from lazy_harness.monitoring.pricing import default_pricing

    assert default_pricing()["claude-haiku-5-5"] == {
        "input": 0.10,
        "output": 0.50,
        "cache_read": 0.01,
        "cache_create": 0.125,
        "cache_create_1h": 0.20,
    }


def test_sonnet_5_5_cache_reads_bill_at_five_percent_of_input() -> None:
    """Published: "$0.10 / MTok", 0.05x base input, like Opus 5.5.

    The row was a copy of claude-sonnet-5 (0.1x) and charged every read twice.
    """
    from lazy_harness.monitoring.pricing import calculate_cost, default_pricing

    cost = calculate_cost("claude-sonnet-5-5", {"cache_read": 1_000_000}, default_pricing())
    assert cost == pytest.approx(0.10)


def test_haiku_5_5_carries_its_published_long_prompt_tier() -> None:
    from lazy_harness.monitoring.pricing import LONG_CONTEXT_PRICING, LongContextRate

    assert LONG_CONTEXT_PRICING == {
        "claude-haiku-5-5": LongContextRate(
            threshold=100_000,
            rates={
                "input": 0.50,
                "output": 2.50,
                "cache_read": 0.05,
                "cache_create": 0.625,
                "cache_create_1h": 1.0,
            },
        )
    }


@pytest.mark.parametrize("bucket", ["cache_create", "cache_create_1h", "cache_read"])
def test_anthropic_prompt_size_counts_every_cached_bucket(bucket: str) -> None:
    """Anthropic reports cache reads and writes beside `input_tokens`, not in it.

    The one Haiku 5.5 response observed so far is 2 input tokens and 47,703
    1-hour write tokens: the prompt is almost entirely cache write.
    """
    from lazy_harness.monitoring.pricing import anthropic_context_class

    assert anthropic_context_class("claude-haiku-5-5", {"input": 2, bucket: 120_000}) == "long"


def test_anthropic_context_boundary_is_strict() -> None:
    """Published as "over 100,000 tokens"."""
    from lazy_harness.monitoring.pricing import anthropic_context_class

    assert anthropic_context_class("claude-haiku-5-5", {"input": 100_000}) == "short"
    assert (
        anthropic_context_class("claude-haiku-5-5", {"input": 100_000, "cache_read": 1}) == "long"
    )


def test_a_flat_priced_anthropic_model_is_always_short() -> None:
    from lazy_harness.monitoring.pricing import anthropic_context_class

    assert anthropic_context_class("claude-opus-5-5", {"input": 900_000}) == "short"
    assert anthropic_context_class("claude-unknown-9", {"input": 900_000}) == "short"


_LONG_HAIKU = {"input": 2, "output": 1000, "cache_create_1h": 120_000}


def test_calculate_cost_bills_a_long_haiku_5_5_request_at_the_long_tier() -> None:
    """The whole request moves tier — output and writes included."""
    from lazy_harness.monitoring.pricing import calculate_cost, default_pricing

    pricing = default_pricing()
    assert calculate_cost(
        "claude-haiku-5-5", _LONG_HAIKU, pricing, context_class="long"
    ) == pytest.approx(0.122501, abs=1e-6)
    assert calculate_cost(
        "claude-haiku-5-5", _LONG_HAIKU, pricing, context_class="short"
    ) == pytest.approx(0.0245002, abs=1e-6)


def test_a_long_class_on_a_flat_model_bills_the_standing_rate() -> None:
    from lazy_harness.monitoring.pricing import calculate_cost, default_pricing

    assert calculate_cost(
        "claude-opus-5-5", {"input": 1_000_000}, default_pricing(), context_class="long"
    ) == pytest.approx(4.0)


def test_an_overridden_haiku_5_5_row_never_switches_to_the_shipped_long_tier() -> None:
    from lazy_harness.monitoring.pricing import calculate_cost, load_pricing

    pricing = load_pricing(
        {
            "claude-haiku-5-5": {
                "input": 0.3,
                "output": 1.0,
                "cache_read": 0.03,
                "cache_create": 0.375,
                "cache_create_1h": 0.6,
            }
        }
    )
    assert calculate_cost(
        "claude-haiku-5-5", {"input": 1_000_000}, pricing, context_class="long"
    ) == pytest.approx(0.3)


def test_an_unknown_context_class_is_refused() -> None:
    from lazy_harness.monitoring.pricing import calculate_cost, default_pricing

    with pytest.raises(ValueError, match="context_class"):
        calculate_cost("claude-haiku-5-5", {"input": 1}, default_pricing(), context_class="medium")


def test_cost_for_billing_model_forwards_the_context_class() -> None:
    from lazy_harness.monitoring.pricing import cost_for_billing_model, default_pricing

    assert cost_for_billing_model(
        "claude-haiku-5-5",
        {"input": 1_000_000},
        default_pricing(),
        billing_model="per_token",
        context_class="long",
    ) == (pytest.approx(0.5), "pricing")


def test_anthropic_table_declares_a_derived_context_class() -> None:
    from lazy_harness.monitoring.pricing import API_RATE_TABLES

    table = API_RATE_TABLES["anthropic"]
    assert table.dimensions == ("context_class",)
    assert table.required == ()
    assert table.version == "anthropic-2026-12-21"


def test_only_a_model_with_a_long_tier_has_distinct_long_rates() -> None:
    from lazy_harness.monitoring.pricing import (
        API_RATE_TABLES,
        DEFAULT_PRICING,
        LONG_CONTEXT_PRICING,
    )

    rates = API_RATE_TABLES["anthropic"].rates
    for model, row in DEFAULT_PRICING.items():
        assert rates[(model, "short")] == row
        expected_long = LONG_CONTEXT_PRICING[model].rates if model in LONG_CONTEXT_PRICING else row
        assert rates[(model, "long")] == expected_long


def test_api_equivalent_derives_the_haiku_5_5_class_from_the_prompt() -> None:
    from lazy_harness.monitoring.pricing import price_api_response

    result = price_api_response(
        "claude-haiku-5-5",
        _LONG_HAIKU,
        service_tier="standard",
        context_class=None,
        on="2026-10-07",
    )
    assert result.status == "priced"
    assert result.amount == pytest.approx(0.122501)
    assert result.basis is not None
    assert result.basis.rate_table_version == "anthropic-2026-12-21"


def test_an_explicit_anthropic_context_class_beats_the_derivation() -> None:
    from lazy_harness.monitoring.pricing import price_api_response

    result = price_api_response(
        "claude-haiku-5-5", _LONG_HAIKU, service_tier="standard", context_class="short", on=None
    )
    assert result.amount == pytest.approx(0.0245002)


def test_api_equivalent_and_calculate_cost_agree_on_every_anthropic_key() -> None:
    """Two paths answer one question; they must give one answer."""
    from lazy_harness.monitoring.pricing import (
        API_RATE_TABLES,
        DEFAULT_PRICING,
        calculate_cost,
        price_api_response,
    )

    tokens = dict.fromkeys(
        ("input", "output", "cache_read", "cache_create", "cache_create_1h"), 1_000_000
    )
    for (model, context_class), rates in API_RATE_TABLES["anthropic"].rates.items():
        equivalent = price_api_response(
            model, tokens, service_tier="standard", context_class=context_class, on=None
        )
        billed = calculate_cost(model, tokens, DEFAULT_PRICING, context_class=context_class)
        assert equivalent.amount == pytest.approx(billed) == pytest.approx(sum(rates.values()))
