import json
import pathlib
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit


PIXLET = sys.argv.pop(1)
APP = pathlib.Path(__file__).resolve().parents[1] / "eth_gas.star"
PROVIDER = "https://api.etherscan.io"
PRICES = {
    "SafeGasPrice": "0.496839934",
    "ProposeGasPrice": "0.496840168",
    "FastGasPrice": "0.55411917",
}


class GasOracleTest(unittest.TestCase):
    def render(self, status, payload):
        requests = []

        class FixtureHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                requests.append(urlsplit(self.path))
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(payload).encode())

            def log_message(self, *_args):
                pass

        with HTTPServer(("127.0.0.1", 0), FixtureHandler) as server:
            worker = threading.Thread(target=server.serve_forever)
            worker.start()
            try:
                with tempfile.TemporaryDirectory() as directory:
                    source = APP.read_text()
                    self.assertEqual(source.count(PROVIDER), 1)
                    self.assertEqual(source.count('ETHERSCAN_API_KEY=""'), 1)
                    fixture = pathlib.Path(directory) / "eth_gas.star"
                    fixture.write_text(
                        source.replace(PROVIDER, f"http://127.0.0.1:{server.server_port}")
                        .replace('ETHERSCAN_API_KEY=""', 'ETHERSCAN_API_KEY="fixture&key"')
                    )
                    output = fixture.with_suffix(".webp")
                    result = subprocess.run(
                        [PIXLET, "render", str(fixture), "-o", str(output)],
                        capture_output=True,
                        text=True,
                        timeout=10,
                    )
                    if result.returncode == 0:
                        self.assertEqual(output.read_bytes()[8:12], b"WEBP")
            finally:
                server.shutdown()
                worker.join()

        self.assertEqual(len(requests), 1, result.stderr)
        return result, requests[0]

    def test_success_uses_ethereum_mainnet_v2_and_encodes_key(self):
        result, request = self.render(200, {"status": "1", "result": PRICES})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(request.path, "/v2/api")
        self.assertEqual(parse_qs(request.query), {
            "chainid": ["1"],
            "module": ["gastracker"],
            "action": ["gasoracle"],
            "apikey": ["fixture&key"],
        })

    def test_http_error_reports_actual_status(self):
        result, _ = self.render(429, {})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("HTTP 429", result.stderr)

    def test_provider_rejection_omits_response_details(self):
        result, _ = self.render(200, {"status": "0", "result": "private detail"})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Etherscan rejected the gas oracle request", result.stderr)
        self.assertNotIn("private detail", result.stderr)

    def test_invalid_payload_reports_the_contract_failure(self):
        cases = [
            ([], "Invalid Etherscan gas oracle response"),
            ({"status": "1", "result": []}, "Invalid Etherscan gas oracle result"),
            ({"status": "1", "result": {}}, "Invalid Etherscan gas price for SafeGasPrice"),
            (
                {"status": "1", "result": {**PRICES, "FastGasPrice": 2}},
                "Invalid Etherscan gas price for FastGasPrice",
            ),
            (
                {"status": "1", "result": {**PRICES, "FastGasPrice": " "}},
                "Invalid Etherscan gas price for FastGasPrice",
            ),
        ]
        for payload, message in cases:
            with self.subTest(payload=payload):
                result, _ = self.render(200, payload)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)


if __name__ == "__main__":
    unittest.main()
