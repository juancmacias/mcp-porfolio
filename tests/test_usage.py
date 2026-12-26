import io
import json
import unittest

from app.usage import UsageRecorder


class UsageRecorderTests(unittest.TestCase):
    def setUp(self):
        self.recorder = object.__new__(UsageRecorder)

    def test_capture_initialize_without_storing_arguments(self):
        message = {
            "jsonrpc": "2.0",
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "clientInfo": {"name": "Claude", "version": "1.2"},
                "secret": "must-not-be-captured",
            },
        }
        body = json.dumps(message).encode()
        environ = {
            "REQUEST_METHOD": "POST",
            "REQUEST_URI": "/mcp",
            "CONTENT_LENGTH": str(len(body)),
            "wsgi.input": io.BytesIO(body),
        }

        metadata = self.recorder.capture_request(environ)

        self.assertEqual(metadata["event"], "initialize")
        self.assertEqual(metadata["client_name"], "Claude")
        self.assertNotIn("secret", metadata)
        self.assertEqual(environ["wsgi.input"].read(), body)

    def test_capture_tool_name_without_arguments(self):
        message = {
            "method": "tools/call",
            "params": {
                "name": "search_articles",
                "arguments": {"query": "dato privado"},
            },
        }
        body = json.dumps(message).encode()
        environ = {
            "REQUEST_METHOD": "POST",
            "REQUEST_URI": "/mcp",
            "CONTENT_LENGTH": str(len(body)),
            "wsgi.input": io.BytesIO(body),
        }

        metadata = self.recorder.capture_request(environ)

        self.assertEqual(metadata, {"event": "tools/call", "tool": "search_articles"})
        self.assertNotIn("dato privado", json.dumps(metadata))


if __name__ == "__main__":
    unittest.main()
