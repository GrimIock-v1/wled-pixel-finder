import importlib.util
import pathlib
import unittest

SPEC = importlib.util.spec_from_file_location("server", pathlib.Path(__file__).parents[1] / "app" / "server.py")
server = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(server)


class ServerTests(unittest.TestCase):
    def test_frame_places_rgb(self):
        self.assertEqual(server.frame(3, {1: (1, 2, 3)}), bytes([0, 0, 0, 1, 2, 3, 0, 0, 0]))

    def test_ddp_header_and_payload(self):
        packets = list(server.ddp_packets(bytes(range(12))))
        self.assertEqual(len(packets), 1)
        self.assertEqual(packets[0][0], 0x41)
        self.assertEqual(packets[0][10:], bytes(range(12)))

    def test_rejects_public_and_malformed_hosts(self):
        for host in ("8.8.8.8", "bad/name", ""):
            with self.assertRaises(ValueError):
                server.valid_host(host)

    def test_accepts_private_hosts(self):
        self.assertEqual(server.valid_host("192.168.1.10"), "192.168.1.10")
        self.assertEqual(server.valid_host("wled.local"), "wled.local")


if __name__ == "__main__":
    unittest.main()
