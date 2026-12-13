from datetime import datetime, timedelta


# Certificate expiration warning threshold

WARNING_WINDOW = timedelta(days=30)


def expiration_info(
    expires_at: str | None,
    now: datetime,
) -> tuple[int | None, str]:
    """Return whole days left and the saved certificate's expiration status."""

    if now.utcoffset() is None:
        raise ValueError("now must include a time zone")

    # Handle older records without expiration information

    if not expires_at:
        return None, "Unknown"

    # Convert the saved timestamp into a datetime object

    try:
        expiry = datetime.fromisoformat(expires_at)

    except ValueError:
        return None, "Unknown"

    # Reject timestamps without timezone information

    if expiry.utcoffset() is None:
        return None, "Unknown"

    # Calculate the remaining certificate lifetime

    remaining = expiry - now

    if remaining <= timedelta(0):
        return 0, "Expired"

    if remaining < timedelta(days=1):
        return 0, "Under 24 hours"

    if remaining <= WARNING_WINDOW:
        return remaining.days, "Expiring soon"

    return remaining.days, "Outside warning window"