
import json
import unittest
from unittest.mock import Mock, patch

import requests

from src.ingestion.finnhub_client import FinnhubClient


def create_response(status_code, data=None):
    """Create a simulated HTTP response."""

    response = requests.Response()
    response.status_code = status_code
    response._content = json.dumps(data or {}).encode("utf-8")
    response.headers["Content-Type"] = "application/json"

    return response


class TestFinnhubClient(unittest.TestCase):

    def setUp(self):
        self.client = FinnhubClient(
            api_key="test-key",
            max_retries=3,
            base_delay=1
        )

    def tearDown(self):
        self.client.close()

    @patch("src.ingestion.finnhub_client.time.sleep")
    def test_success_after_retries(self, mock_sleep):

        self.client.session.get = Mock(
            side_effect=[
                create_response(503),
                create_response(503),
                create_response(200, {"c": 356.27})
            ]
        )

        result = self.client.get(
            "quote",
            {"symbol": "AAPL"}
        )

        self.assertEqual(result, {"c": 356.27})

        self.assertEqual(
            self.client.session.get.call_count,
            3
        )

        self.assertEqual(
            mock_sleep.call_args_list,
            [unittest.mock.call(1), unittest.mock.call(2)]
        )

    @patch("src.ingestion.finnhub_client.time.sleep")
    def test_no_retry_for_401(self, mock_sleep):

        self.client.session.get = Mock(
            return_value=create_response(401)
        )

        with self.assertRaises(requests.HTTPError):
            self.client.get("quote", {"symbol": "AAPL"})

        self.assertEqual(
            self.client.session.get.call_count,
            1
        )

        mock_sleep.assert_not_called()

    
    @patch("src.ingestion.finnhub_client.time.sleep")
    def test_connection_error_retry(self, mock_sleep):

        self.client.session.get = Mock(
            side_effect=[
                requests.ConnectionError("Temporary network failure"),
                create_response(200, {"c": 356.27})
            ]
        )

        result = self.client.get(
            "quote",
            {"symbol": "AAPL"}
        )

        self.assertEqual(result, {"c": 356.27})

        self.assertEqual(
            self.client.session.get.call_count,
            2
        )

        mock_sleep.assert_called_once_with(1)



if __name__ == "__main__":
    unittest.main()
