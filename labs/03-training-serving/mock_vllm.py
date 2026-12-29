"""CPU-only server for practicing the serving clients. Not a model benchmark."""
import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from data import target_sql


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({"data": [{"id": "soc-model"}]} if self.path == "/v1/models" else {"status": "ok"}).encode()
        self.send_response(200 if self.path in ("/health", "/v1/models") else 404)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        prompt = body["messages"][-1]["content"]
        alert_text = prompt.split("Alert: ", 1)[1].splitlines()[0]
        text = target_sql(json.loads(alert_text))
        time.sleep(float(os.environ.get("MOCK_DELAY", "0.01")))
        usage = {"prompt_tokens": len(prompt.split()), "completion_tokens": len(text.split())}
        if not body.get("stream"):
            data = json.dumps({"choices": [{"message": {"role": "assistant", "content": text}}], "usage": usage}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Connection", "close")
        self.end_headers()
        for event in [
            {"choices": [{"delta": {"role": "assistant"}}]},
            {"choices": [{"delta": {"content": text}}]},
            {"choices": [], "usage": usage},
        ]:
            self.wfile.write(("data: " + json.dumps(event) + "\n\n").encode())
            self.wfile.flush()
        self.wfile.write(b"data: [DONE]\n\n")
        self.close_connection = True

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("PORT", "8001"))), Handler).serve_forever()
