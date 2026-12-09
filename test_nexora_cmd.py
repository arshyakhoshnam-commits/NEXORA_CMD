import unittest
from unittest.mock import patch

import nexora_cmd


class ParsePortsTests(unittest.TestCase):
    def test_parses_single_ports_and_ranges(self):
        self.assertEqual(
            nexora_cmd.parse_ports("22,80-82,443"),
            [22, 80, 81, 82, 443],
        )

    def test_rejects_empty_and_malformed_tokens(self):
        for value in ("", "22,", ",22", "22,,80", "abc", "80-"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    nexora_cmd.parse_ports(value)

    def test_rejects_invalid_ranges_and_limits(self):
        for value in ("80-79", "0-1", "65535-65536", "1-129", "1-2-3"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    nexora_cmd.parse_ports(value)


class PublicIpTests(unittest.TestCase):
    @patch.object(nexora_cmd, "_http_get_text", side_effect=["not an IP", " 8.8.8.8\n"])
    @patch.object(nexora_cmd, "_http_get", side_effect=OSError("service unavailable"))
    def test_uses_text_fallback_and_validates_the_response(self, _json_get, _text_get):
        self.assertEqual(nexora_cmd.my_public_ip(), "8.8.8.8")

    @patch.object(nexora_cmd, "_http_get_text", side_effect=OSError("offline"))
    @patch.object(nexora_cmd, "_http_get", side_effect=OSError("offline"))
    def test_returns_none_when_all_services_fail(self, _json_get, _text_get):
        self.assertIsNone(nexora_cmd.my_public_ip())


class NetworkSafetyTests(unittest.TestCase):
    def test_port_scan_refuses_public_addresses_before_connecting(self):
        with patch.object(nexora_cmd, "resolve_host", return_value="8.8.8.8"):
            with patch.object(nexora_cmd, "tcp_check") as tcp_check:
                with self.assertRaises(PermissionError):
                    nexora_cmd.port_scan("example.invalid", [443])
                tcp_check.assert_not_called()

    def test_tcp_ping_rejects_invalid_port_and_count(self):
        for port, count in ((0, 1), (65536, 1), (443, 0), (443, 11)):
            with self.subTest(port=port, count=count):
                with self.assertRaises(ValueError):
                    nexora_cmd.tcp_ping("localhost", port=port, count=count)


if __name__ == "__main__":
    unittest.main()
