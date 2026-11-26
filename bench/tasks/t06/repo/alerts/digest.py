"""The weekly digest for the subscribers of the status page."""

from alerts.notify import Notification, send


def digest_text(incidents: list[str]) -> str:
    """The body of the digest, one line per incident of the week."""
    if not incidents:
        return "No incidents this week."
    return "Incidents this week:\n" + "\n".join(f"- {incident}" for incident in incidents)


def send_weekly_digest(subscribers: list[str], incidents: list[str]) -> Notification:
    """Send the week's incidents to the subscribers."""
    return send(digest_text(incidents), subscribers)
