
"""
FitBridge AI
Health Data Transformation Engine

Converts Google Health API records into
normalized relational data structures.
"""

import hashlib
import json
from datetime import datetime, timedelta, timezone


def to_int(value):
    return int(value) if value is not None else None


def to_float(value):
    return float(value) if value is not None else None


def duration_seconds(value):
    if value is None:
        return None

    return float(value.removesuffix("s"))


def parse_timestamp(value):
    return datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )


def get_local_date(timestamp, offset=None, civil=None):

    if civil and civil.get("date"):
        date = civil["date"]

        return datetime(
            date["year"],
            date["month"],
            date["day"]
        ).date().isoformat()

    if not timestamp:
        return None

    dt = parse_timestamp(timestamp)

    if offset is not None:
        local_timezone = timezone(
            timedelta(seconds=duration_seconds(offset))
        )
        dt = dt.astimezone(local_timezone)

    return dt.date().isoformat()


def generate_id(data_type, *values):

    identity = json.dumps(
        [data_type, *values],
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()


def get_source(record):

    source = record.get("dataSource", {})
    device = source.get("device", {})

    return {
        "device_name": device.get("displayName"),
        "platform": source.get("platform"),
        "recording_method": source.get("recordingMethod")
    }


def transform_steps(record):

    data = record["steps"]
    interval = data["interval"]

    start = interval["startTime"]
    end = interval["endTime"]
    offset = interval.get("startUtcOffset")

    source = get_source(record)

    return {
        "record_id": record.get("name") or generate_id(
            "steps",
            start,
            end,
            record.get("dataSource", {})
        ),
        "start_time": start,
        "end_time": end,
        "local_date": get_local_date(
            start,
            offset,
            interval.get("civilStartTime")
        ),
        "utc_offset": offset,
        "step_count": to_int(data["count"]),
        **source
    }


def transform_heart_rate(record):

    data = record["heartRate"]
    sample = data["sampleTime"]

    timestamp = sample["physicalTime"]
    offset = sample.get("utcOffset")

    source = get_source(record)

    return {
        "record_id": record.get("name") or generate_id(
            "heart-rate",
            timestamp,
            record.get("dataSource", {})
        ),
        "sample_time": timestamp,
        "local_date": get_local_date(
            timestamp,
            offset,
            sample.get("civilTime")
        ),
        "utc_offset": offset,
        "beats_per_minute": to_int(
            data["beatsPerMinute"]
        ),
        **source
    }


def transform_sleep(record):

    data = record["sleep"]
    interval = data["interval"]
    summary = data.get("summary", {})
    metadata = data.get("metadata", {})

    start = interval["startTime"]
    end = interval["endTime"]

    main_sleep = metadata.get("mainSleep")

    return {
        "record_id": record.get("name") or generate_id(
            "sleep",
            start,
            end,
            record.get("dataSource", {})
        ),
        "start_time": start,
        "end_time": end,
        "start_utc_offset": interval.get("startUtcOffset"),
        "end_utc_offset": interval.get("endUtcOffset"),
        "sleep_date": get_local_date(
            end,
            interval.get("endUtcOffset")
        ),
        "sleep_type": data.get("type"),
        "minutes_asleep": to_int(
            summary.get("minutesAsleep")
        ),
        "minutes_awake": to_int(
            summary.get("minutesAwake")
        ),
        "minutes_in_sleep_period": to_int(
            summary.get("minutesInSleepPeriod")
        ),
        "minutes_to_fall_asleep": to_int(
            summary.get("minutesToFallAsleep")
        ),
        "minutes_after_wake_up": to_int(
            summary.get("minutesAfterWakeUp")
        ),
        "main_sleep": (
            int(main_sleep)
            if main_sleep is not None else None
        ),
        "source_updated_at": data.get("updateTime"),
        **get_source(record)
    }


def transform_sleep_stages(record, sleep_id):

    stages = record["sleep"].get("stages", [])
    results = []

    for stage in stages:

        start = stage["startTime"]
        end = stage["endTime"]
        stage_type = stage["type"]

        duration = (
            parse_timestamp(end)
            - parse_timestamp(start)
        ).total_seconds()

        results.append({
            "stage_id": generate_id(
                "sleep-stage",
                sleep_id,
                start,
                end,
                stage_type
            ),
            "sleep_id": sleep_id,
            "stage_type": stage_type,
            "start_time": start,
            "end_time": end,
            "duration_seconds": duration
        })

    return results


def transform_exercise(record):

    data = record["exercise"]
    interval = data["interval"]

    metrics = data.get("metricsSummary", {})
    metadata = data.get("exerciseMetadata", {})
    zones = metrics.get("heartRateZoneDurations", {})

    start = interval["startTime"]
    end = interval["endTime"]

    return {
        "record_id": record.get("name") or generate_id(
            "exercise",
            start,
            end,
            record.get("dataSource", {})
        ),
        "start_time": start,
        "end_time": end,
        "start_utc_offset": interval.get("startUtcOffset"),
        "end_utc_offset": interval.get("endUtcOffset"),
        "exercise_date": get_local_date(
            start,
            interval.get("startUtcOffset")
        ),
        "exercise_type": data.get("exerciseType"),
        "display_name": metadata.get("displayName"),
        "calories_kcal": to_float(
            metrics.get("caloriesKcal")
        ),
        "distance_mm": to_int(
            metrics.get("distanceMillimeters")
        ),
        "steps": to_int(metrics.get("steps")),
        "average_pace_seconds_per_meter": to_float(
            metrics.get("averagePaceSecondsPerMeter")
        ),
        "average_heart_rate": to_int(
            metrics.get("averageHeartRateBeatsPerMinute")
        ),
        "active_duration_seconds": duration_seconds(
            metadata.get("activeDuration")
        ),
        "light_seconds": duration_seconds(
            zones.get("lightTime")
        ),
        "moderate_seconds": duration_seconds(
            zones.get("moderateTime")
        ),
        "vigorous_seconds": duration_seconds(
            zones.get("vigorousTime")
        ),
        "peak_seconds": duration_seconds(
            zones.get("peakTime")
        ),
        "source_updated_at": metadata.get("updateTime"),
        **get_source(record)
    }


TRANSFORMERS = {
    "steps": transform_steps,
    "heart-rate": transform_heart_rate,
    "sleep": transform_sleep,
    "exercise": transform_exercise
}
