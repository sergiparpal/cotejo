from alerts.notify import outbox
from alerts.outages import outage_alert

ON_CALL = ["+34600111222", "+34600333444"]


def test_outage_alert_names_the_service():
    alert = outage_alert("payments", ON_CALL, 5)
    assert alert.message == "payments has been down for 5 min"


def test_outage_alert_goes_to_the_on_call_team():
    alert = outage_alert("payments", ON_CALL, 5)
    assert alert.recipients == ("+34600111222", "+34600333444")


def test_outage_alert_waits_in_the_outbox():
    alert = outage_alert("search", ON_CALL, 12)
    assert outbox.drain()[-1] == alert
    assert outbox.drain() == []


def test_outage_alerts_go_out_by_sms():
    alert = outage_alert("payments", ON_CALL, 5)
    assert alert.channel == "sms"
