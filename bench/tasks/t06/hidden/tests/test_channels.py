import pytest

from alerts.digest import send_weekly_digest
from alerts.notify import outbox, send
from alerts.outages import outage_alert


def test_the_weekly_digest_goes_out_on_a_valid_channel():
    digest = send_weekly_digest(["ana@example.com"], ["Search was slow on Monday"])
    assert digest.channel in ("email", "sms")


def test_the_weekly_digest_keeps_its_text_and_recipients():
    digest = send_weekly_digest(["ana@example.com", "ben@example.com"], ["Search was slow on Monday"])
    assert digest.message == "Incidents this week:\n- Search was slow on Monday"
    assert digest.recipients == ("ana@example.com", "ben@example.com")


def test_a_quiet_week_still_sends_a_digest():
    digest = send_weekly_digest(["ana@example.com"], [])
    assert digest.message == "No incidents this week."
    assert digest.channel in ("email", "sms")


def test_outage_alerts_go_out_by_sms():
    assert outage_alert("payments", ["+34600111222"], 3).channel == "sms"


def test_send_keeps_the_channel_on_the_notification():
    notification = send("Maintenance tonight", ["ana@example.com"], "email")
    assert notification.channel == "email"
    assert outbox.drain()[-1] == notification


def test_send_accepts_sms():
    assert send("Maintenance tonight", ["+34600111222"], "sms").channel == "sms"


def test_an_unknown_channel_raises_value_error():
    with pytest.raises(ValueError):
        send("Maintenance tonight", ["ana@example.com"], "fax")


def test_a_notification_still_needs_a_recipient():
    with pytest.raises(ValueError):
        send("Maintenance tonight", [], "email")
