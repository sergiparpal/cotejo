from httpclient.client import Client


def test_get_json_retries_a_dropped_connection():
    responses = [ConnectionError("reset by peer"), '{"status": "up"}']
    sleeps = []

    def transport(url):
        response = responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response

    client = Client(transport, sleep=sleeps.append)
    assert client.get_json("https://status.example.test/api") == {"status": "up"}
    assert sleeps == [0.5]
