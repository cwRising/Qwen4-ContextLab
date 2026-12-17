"""Local llama-server HTTP adapter. Do not send prompts to a public endpoint."""

import json
from urllib.request import Request, urlopen


class Server:
    def __init__(self, url, timeout):
        self.url = url.rstrip("/")
        self.timeout = timeout

    def post(self, path, body):
        request = Request(
            self.url + path,
            data=json.dumps(body, ensure_ascii=False).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=self.timeout) as r:
            return json.load(r)

    def measure(self, text):
        return len(
            self.post("/tokenize", dict(content=text, add_special=False))["tokens"]
        )

    def complete(self, text):
        reply = self.post(
            "/v1/chat/completions",
            dict(
                model="contextlab",
                messages=[dict(role="user", content=text)],
                temperature=0,
                max_tokens=96,
                cache_prompt=False,
                chat_template_kwargs=dict(enable_thinking=False),
                response_format=dict(type="json_object"),
            ),
        )
        return reply["choices"][0]["message"]["content"], reply["usage"]
