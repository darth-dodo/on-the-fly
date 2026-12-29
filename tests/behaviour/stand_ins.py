"""Small local servers that answer in place of nod and OpenRouter, so a scenario costs nothing.

They know only what the real ones would see: the messages that the game sends them. Known limits:

- They read the wording of brief.md, of a repair and of the question to the second AI. New words there need new stand-ins.
- nod's chat is never busy here, so nothing notices two briefs sent at the same moment. The real nod would merge them.
"""

import copy
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Answers(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        self.server.owner.get(self)

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.server.owner.post(self, self.server.owner.understood(body))

    def reply(self, body, code=200, cookie=None):
        body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)


class StandIn:
    def __init__(self):
        self.web = ThreadingHTTPServer(("127.0.0.1", 0), Answers)
        self.web.owner = self
        self.address = f"http://127.0.0.1:{self.web.server_port}"
        self.closed = threading.Event()
        threading.Thread(target=self.web.serve_forever, args=(0.05,), daemon=True).start()

    def understood(self, body):
        return json.loads(body)

    def close(self):
        self.closed.set()
        self.web.shutdown()
        self.web.server_close()


class Nod(StandIn):
    """Writes the example case again, with the thief and the clues about the thief that its brief asks for."""

    def __init__(self, folder, example):
        self.folder, self.example = folder, example
        (folder / "workspaces").mkdir(parents=True)
        (folder / "access-key").write_text("key")
        self.messages = []
        self.drafts = {}  # file name to the case that nod is writing
        self.saved = set()
        self.slow = False  # keeps its cases until finish()
        self.down = False
        self.names_the_thief = False
        self.thought = "Comparing two old towns"
        super().__init__()

    def finish(self):
        self.slow = False
        for file in list(self.drafts):
            self.save(file)

    def finish_one(self):
        self.save(next(iter(self.drafts)))

    def save(self, file):
        (self.folder / "workspaces" / file).write_text(json.dumps(self.drafts[file]))
        self.saved.add(file)

    def write(self, brief):
        c = copy.deepcopy(self.example)
        c["thief"] = re.search(r"THE THIEF IS: (\w+)", brief)[1]
        c["win"] = "The bag is found, and nobody spills a drop."
        if self.names_the_thief:
            name = re.search(rf"^{c['thief']}, (.+?):", brief, re.M)[1]
            c["briefing"] = f"A brass nightingale has vanished. Everybody suspects {name}."
        clues = re.findall(r"^City \d: .* about (\w+) and says `(.+?)`", brief, re.M)
        for city, (trait, words) in zip(c["cities"], clues, strict=True):
            for w in city["witnesses"]:
                if w["kind"] == "person":
                    w.update(trait=trait, says=f"I noticed the {words}.")
        for w in c["cities"][4]["witnesses"]:
            if w["kind"] == "place":
                w["says"] = "They are close by."
        return c

    def refuses(self, request):
        """Like the real one, nod answers only somebody who has logged in."""
        code = 503 if self.down else 401 if request.headers["Cookie"] != "nod=1" else None
        if code:
            request.reply({}, code)
        return code

    def get(self, request):
        if self.refuses(request):
            return
        if request.path == "/api/events":
            return self.events(request)
        tasks = [
            {"title": file, "status": "done" if file in self.saved else "working"}
            for file in list(self.drafts)
        ]
        request.reply({"turns": [], "tasks": tasks})

    def events(self, request):
        """What nod is doing on each case, told once to every listener."""
        request.send_response(200)
        request.end_headers()
        told = set()
        while not self.closed.wait(0.05):
            for file in set(self.drafts) - told:
                told.add(file)
                item = {"title": file, "tool": "Reading example.org", "step": self.thought}
                request.wfile.write(f"data: {json.dumps({'items': [item]})}\n\n".encode())

    def post(self, request, body):
        if request.path == "/api/access" and not self.down:
            known = body["key"] == "key"
            return request.reply({}, *((200, "nod=1; Path=/") if known else (401,)))
        if self.refuses(request):
            return
        if request.path == "/api/messages":
            text = body["text"]
            file = re.search(r"case-[0-9a-f-]{36}\.json", text)[0]
            if file not in self.drafts:
                self.drafts[file] = self.write(text)
            self.messages.append(text)
            if not self.slow:
                self.save(file)
        request.reply({})


class Sentry(StandIn):
    """Keeps what it is told."""

    def __init__(self):
        self.told = []
        self.stuck = False  # takes the call and never answers
        super().__init__()

    def understood(self, body):
        return body.decode()

    def post(self, request, body):
        self.told.append(body)
        if self.stuck:
            self.closed.wait()
            return
        request.reply({})


class OpenRouter(StandIn):
    """The credit, the second AI that tests the clues, and the painter."""

    def __init__(self, example):
        self.example = example
        self.credit = 10.0
        self.second_ai = "agrees"  # or "doubts", or "is down"
        self.paintings_refused = 0
        self.stuck = False  # takes the call and never answers
        super().__init__()

    def get(self, request):
        if self.stuck:
            self.closed.wait()
            return
        if request.path == "/credits":
            return request.reply({"data": {"total_credits": self.credit, "total_usage": 0}})
        request.reply({"data": {"limit_remaining": None}})

    def post(self, request, body):
        if request.path == "/images":  # no scenario needs a real picture
            self.paintings_refused += 1
            return request.reply({}, 500)
        if self.second_ai == "is down":
            return request.reply({}, 503)
        prompt = body["messages"][0]["content"]
        words = json.dumps(self.verdict(prompt)) if "You are testing" in prompt else ""
        request.reply({"choices": [{"message": {"content": words}}]})

    def verdict(self, prompt):
        """The fact that proves each fit: every wrong route fits one of the two, or both if this AI doubts the case."""
        puzzle = json.loads(next(line for line in prompt.split("\n") if line.startswith("[{")))
        right = {city["name"] for city in self.example["cities"]}
        answers = []
        for leg in puzzle:
            fits = {}
            for name, facts in leg["options"].items():
                both = name in right or self.second_ai == "doubts"
                fits[name] = [facts[0], facts[1] if both else None]
            answers.append({"fits": fits, "givesAway": False})
        return answers
