"""Physiology tools: 'what is my body telling me'."""
from __future__ import annotations

from garminconnect import Garmin

from garmin_mcp.schemas import (
    BodyBatteryPoint,
    HrvSnapshot,
    LoadStatusSnapshot,
    RacePredictions,
    ReadinessSnapshot,
    RhrSnapshot,
    SleepSnapshot,
)


def get_hrv_status(client: Garmin, date: str) -> HrvSnapshot:
    raw = client.get_hrv_data(date) or {}
    summary = raw.get("hrvSummary") or {}
    baseline = summary.get("baseline") or {}
    return HrvSnapshot(
        date=date,
        last_night_avg=summary.get("lastNightAvg"),
        weekly_avg=summary.get("weeklyAvg"),
        status=summary.get("status"),
        baseline_low=baseline.get("balancedLow"),
        baseline_high=baseline.get("balancedUpper"),
    )


def get_sleep_summary(client: Garmin, date: str) -> SleepSnapshot:
    raw = client.get_sleep_data(date) or {}
    daily = raw.get("dailySleepDTO") or {}
    return SleepSnapshot(
        date=date,
        total_sleep_secs=daily.get("sleepTimeSeconds"),
        deep_sleep_secs=daily.get("deepSleepSeconds"),
        light_sleep_secs=daily.get("lightSleepSeconds"),
        rem_sleep_secs=daily.get("remSleepSeconds"),
        awake_secs=daily.get("awakeSleepSeconds"),
        sleep_score_feedback=daily.get("sleepScoreFeedback"),
        avg_overnight_hrv=raw.get("avgOvernightHrv"),
        resting_hr=daily.get("avgHeartRate"),
    )


def get_resting_hr(client: Garmin, date: str) -> RhrSnapshot:
    raw = client.get_rhr_day(date) or {}
    metrics = (raw.get("allMetrics") or {}).get("metricsMap") or {}
    series = metrics.get("WELLNESS_RESTING_HEART_RATE") or []
    value = series[0].get("value") if series else None
    return RhrSnapshot(date=date, resting_hr=value)


def get_training_readiness(client: Garmin, date: str) -> ReadinessSnapshot:
    raw = client.get_training_readiness(date) or []
    latest = raw[0] if raw else {}
    return ReadinessSnapshot(
        date=date,
        score=latest.get("score"),
        level=latest.get("level"),
        feedback=latest.get("feedbackLong"),
        sleep_score_factor_pct=latest.get("sleepScoreFactorPercent"),
        recovery_time_factor_pct=latest.get("recoveryTimeFactorPercent"),
        acwr_readiness_factor_pct=latest.get("acwrFactorPercent"),
        hrv_factor_pct=latest.get("hrvFactorPercent"),
        stress_history_factor_pct=latest.get("stressHistoryFactorPercent"),
        recovery_time_minutes=latest.get("recoveryTime"),
    )


def get_training_load_status(client: Garmin, date: str) -> LoadStatusSnapshot:
    raw = client.get_training_status(date) or {}

    status_by_device = (raw.get("mostRecentTrainingStatus") or {}).get(
        "latestTrainingStatusData"
    ) or {}
    status = next(iter(status_by_device.values()), {}) if status_by_device else {}
    acute = status.get("acuteTrainingLoadDTO") or {}

    balance_by_device = (raw.get("mostRecentTrainingLoadBalance") or {}).get(
        "metricsTrainingLoadBalanceDTOMap"
    ) or {}
    balance = next(iter(balance_by_device.values()), {}) if balance_by_device else {}

    vo2max = ((raw.get("mostRecentVO2Max") or {}).get("generic") or {}).get("vo2MaxValue")

    return LoadStatusSnapshot(
        date=date,
        training_status_feedback=status.get("trainingStatusFeedbackPhrase"),
        vo2max=vo2max,
        acute_load=acute.get("dailyTrainingLoadAcute"),
        chronic_load=acute.get("dailyTrainingLoadChronic"),
        acwr=acute.get("dailyAcuteChronicWorkloadRatio"),
        acwr_status=acute.get("acwrStatus"),
        load_balance_feedback=balance.get("trainingBalanceFeedbackPhrase"),
    )


def get_body_battery(client: Garmin, start_date: str, end_date: str) -> list[BodyBatteryPoint]:
    raw = client.get_body_battery(start_date, end_date) or []
    return [
        BodyBatteryPoint(date=day.get("date"), charged=day.get("charged"), drained=day.get("drained"))
        for day in raw
    ]


def get_race_predictions(client: Garmin) -> RacePredictions:
    raw = client.get_race_predictions() or {}
    return RacePredictions(
        date=raw.get("calendarDate", ""),
        time_5k_secs=raw.get("time5K"),
        time_10k_secs=raw.get("time10K"),
        time_half_marathon_secs=raw.get("timeHalfMarathon"),
        time_marathon_secs=raw.get("timeMarathon"),
    )
