
import logging
import time

import requests


logger = logging.getLogger(__name__)


class FinnhubClient:

    BASE_URL = "https://finnhub.io/api/v1"

    RETRYABLE_STATUS_CODES = {
        408, 429, 500, 502, 503, 504
    }

    def __init__(
        self,
        api_key: str,
        max_retries: int = 3,
        base_delay: float = 1,
        rate_limit_delay: float = 60,
        min_request_interval: float = 1.1,
    ):
        if not api_key:
            raise ValueError("Finnhub API key is required")

        self.api_key = api_key
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.rate_limit_delay = rate_limit_delay
        self.min_request_interval = min_request_interval

        self.session = requests.Session()
        self.last_request_time = 0.0

    def _wait_for_rate_limit(self):
        elapsed = time.monotonic() - self.last_request_time
        remaining = self.min_request_interval - elapsed

        if remaining > 0:
            time.sleep(remaining)

        self.last_request_time = time.monotonic()

    def get(self, endpoint: str, params: dict | None = None):

        request_params = params.copy() if params else {}
        request_params["token"] = self.api_key

        url = f"{self.BASE_URL}/{endpoint}"

        for attempt in range(self.max_retries + 1):

            try:
                self._wait_for_rate_limit()

                response = self.session.get(
                    url,
                    params=request_params,
                    timeout=20
                )

                response.raise_for_status()

                logger.info(
                    "Successfully retrieved data from endpoint: %s",
                    endpoint
                )

                return response.json()

            except requests.HTTPError as error:

                status_code = error.response.status_code

                if status_code not in self.RETRYABLE_STATUS_CODES:
                    logger.error(
                        "Non-retryable HTTP error %s on endpoint %s",
                        status_code,
                        endpoint
                    )
                    raise

                if attempt == self.max_retries:
                    logger.error(
                        "Maximum retries reached for endpoint %s",
                        endpoint
                    )
                    raise

                delay = self.base_delay * (2 ** attempt)

                if status_code == 429:
                    delay = self.rate_limit_delay

                    retry_after = error.response.headers.get(
                        "Retry-After"
                    )

                    if retry_after:
                        try:
                            delay = max(delay, float(retry_after))
                        except ValueError:
                            logger.warning(
                                "Invalid Retry-After header: %s",
                                retry_after
                            )

                logger.warning(
                    "HTTP %s on endpoint %s. "
                    "Retrying in %s seconds. Attempt %s/%s",
                    status_code,
                    endpoint,
                    delay,
                    attempt + 1,
                    self.max_retries
                )

                time.sleep(delay)

            except (requests.Timeout, requests.ConnectionError) as error:

                if attempt == self.max_retries:
                    logger.error(
                        "Network failure on endpoint %s. "
                        "Maximum retries reached: %s",
                        endpoint,
                        error
                    )
                    raise

                delay = self.base_delay * (2 ** attempt)

                logger.warning(
                    "Network failure on endpoint %s: %s. "
                    "Retrying in %s seconds. Attempt %s/%s",
                    endpoint,
                    error,
                    delay,
                    attempt + 1,
                    self.max_retries
                )

                time.sleep(delay)

        raise RuntimeError("Unexpected retry loop exit")

    def close(self):
        self.session.close()
