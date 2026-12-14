"""Capacity, concurrency, and unit-economics estimates from explicit assumptions."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Load:
    """Traffic, token, latency, cache, and model-pricing assumptions."""

    users: int = 10000
    daily_active_share: float = 0.2
    questions_per_active_user: float = 5
    peak_hour_share: float = 0.15
    burst_factor: float = 5
    input_tokens: int = 3000
    output_tokens: int = 500
    model_seconds: float = 2.0
    cache_hit_share: float = 0.0
    price_input_per_million: float = 0.3
    price_output_per_million: float = 2.5


def estimate(load: Load) -> dict[str, float]:
    """Compute daily traffic, burst concurrency, token volume, and model spend."""
    # Total daily questions = licensed users * active fraction * questions per active user.
    questions = load.users * load.daily_active_share * load.questions_per_active_user
    # Average RPS spreads daily questions evenly across 86,400 seconds in a day.
    average = questions / 86_400
    # Peak-hour RPS concentrates peak_hour_share of daily traffic into 3,600 seconds.
    peak = questions * load.peak_hour_share / 3600
    # Burst RPS scales peak-hour arrival rate by burst_factor for short spikes.
    burst = peak * load.burst_factor
    # Only cache misses trigger upstream LLM calls and token billing.
    miss_share = 1 - load.cache_hit_share
    calls = questions * miss_share
    # Daily input and output tokens multiply billable calls by per-call token sizes.
    input_tokens = calls * load.input_tokens
    output_tokens = calls * load.output_tokens
    # Daily model cost converts token counts to millions and applies per-million rates.
    cost_day = (
        input_tokens * load.price_input_per_million
        + output_tokens * load.price_output_per_million
    ) / 1_000_000
    return {
        "questions_per_day": questions,
        "average_per_second": average,
        "peak_per_second": peak,
        "burst_per_second": burst,
        # Little's law: L = lambda * W (in-flight model calls = burst miss rate * latency).
        "model_calls_in_flight": burst * miss_share * load.model_seconds,
        "input_tokens_per_day": input_tokens,
        "output_tokens_per_day": output_tokens,
        "model_cost_per_day": cost_day,
        # Monthly model spend uses a 30-day billing month.
        "model_cost_per_month": cost_day * 30,
    }


def price_per_user(
    model_month: float, fixed_month: float, users: int, gross_margin: float
) -> dict[str, float]:
    """Compute monthly unit cost and price needed to achieve gross_margin."""
    if users <= 0:
        raise ValueError("users must be positive")
    if not 0 <= gross_margin < 1:
        raise ValueError("gross_margin must be in [0, 1)")
    # Unit cost spreads total monthly cost (variable model + fixed infra) across users.
    cost = (model_month + fixed_month) / users
    # Margin pricing: price - cost = gross_margin * price => price = cost / (1 - gross_margin).
    price = cost / (1 - gross_margin)
    return {"cost_per_user": cost, "price_per_user": price}
