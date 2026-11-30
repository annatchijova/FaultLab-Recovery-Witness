"""Worker-slot lifecycle tests without opening a network listener."""

from pathlib import Path
import socketserver
import sys
from threading import BoundedSemaphore
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from serve_review import BoundedThreadingHTTPServer, MAX_HTTP_WORKERS


class BoundedHTTPServerTests(unittest.TestCase):
    def setUp(self):
        self.server = BoundedThreadingHTTPServer.__new__(BoundedThreadingHTTPServer)
        self.server._worker_slots = BoundedSemaphore(MAX_HTTP_WORKERS)
        self.server.shutdown_request = Mock()

    def test_worker_limit_rejects_next_request_and_closes_it(self):
        requests = [Mock() for _ in range(MAX_HTTP_WORKERS + 1)]
        with patch.object(socketserver.ThreadingMixIn, "process_request") as start_worker:
            for request in requests[:MAX_HTTP_WORKERS]:
                self.server.process_request(request, ("127.0.0.1", 1))
            self.server.process_request(requests[-1], ("127.0.0.1", 2))

        self.assertEqual(start_worker.call_count, MAX_HTTP_WORKERS)
        busy_response = requests[-1].sendall.call_args.args[0]
        self.assertTrue(busy_response.startswith(b"HTTP/1.1 503 Service Unavailable\r\n"))
        self.assertIn(b"Connection: close\r\n", busy_response)
        headers, body = busy_response.split(b"\r\n\r\n", 1)
        self.assertEqual(body, b'{"error":"Workspace is busy."}')
        self.assertIn(f"Content-Length: {len(body)}".encode("ascii"), headers)
        self.server.shutdown_request.assert_called_once_with(requests[-1])

    def test_worker_slot_releases_after_request_thread_finishes(self):
        request = Mock()
        self.server._worker_slots.acquire()
        with patch.object(socketserver.ThreadingMixIn, "process_request_thread") as handle:
            self.server.process_request_thread(request, ("127.0.0.1", 1))

        handle.assert_called_once_with(request, ("127.0.0.1", 1))
        self.assertTrue(self.server._worker_slots.acquire(blocking=False))

    def test_worker_slot_releases_when_request_handler_raises(self):
        request = Mock()
        self.server._worker_slots.acquire()
        with patch.object(socketserver.ThreadingMixIn, "process_request_thread",
                          side_effect=RuntimeError("handler failed")):
            with self.assertRaisesRegex(RuntimeError, "handler failed"):
                self.server.process_request_thread(request, ("127.0.0.1", 1))

        self.assertTrue(self.server._worker_slots.acquire(blocking=False))

    def test_worker_slot_releases_when_thread_start_fails(self):
        request = Mock()
        with patch.object(socketserver.ThreadingMixIn, "process_request",
                          side_effect=RuntimeError("thread start failed")):
            with self.assertRaisesRegex(RuntimeError, "thread start failed"):
                self.server.process_request(request, ("127.0.0.1", 1))

        self.server.shutdown_request.assert_called_once_with(request)
        self.assertTrue(self.server._worker_slots.acquire(blocking=False))


if __name__ == "__main__":
    unittest.main()
