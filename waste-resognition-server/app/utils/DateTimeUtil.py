from datetime import datetime, timedelta, timezone

def get_current_timestamp() -> int:
    return int(datetime.now(timezone.utc).timestamp())


def get_future_timestamp(hours: int = 0, minutes: int = 0, seconds: int = 0) -> int:
    future_time = datetime.now(timezone.utc) + timedelta(
        hours=hours,
        minutes=minutes,
        seconds=seconds
    )
    return int(future_time.timestamp())

def is_timestamp_has_expired(timestamp: int) -> bool:
    return timestamp <= get_current_timestamp()