import json
import os
from pathlib import Path
import secrets
import tempfile
import threading
import unittest
from unittest.mock import patch

import ai_game as game
import ai_providers as api

SAMPLE = """
function create(){return {x:100,y:250,score:0}}
function update(g,dt,keys,pointer){
 if(keys.ArrowRight)g.x+=200*dt;
 if(pointer.click){g.x=pointer.x;g.y=pointer.y;g.score++}
}
function draw(g,ctx){
 ctx.fillStyle="#101729";ctx.fillRect(0,0,960,540);
 ctx.fillStyle="#80e1c8";ctx.fillRect(g.x,g.y,45,45)
}
function hud(g,ctx){ctx.fillStyle="white";ctx.font="24px sans-serif";ctx.fillText("Click to move "+g.score,42,42)}
"""


class TestAI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "My Game"
        self.secret = secrets.token_hex(24)

    def job(self, lanes=2, idea="Build a garden"):
        team = {r: ("OpenAI", r.replace(" ", "-")) for r in game.roles(lanes)}
        return game.Build("My Game", idea, team, {"OpenAI": self.secret}, 4096, lambda text: None)

    def test_four_concurrent_lanes_and_key_isolation(self):
        sync = threading.Barrier(4, timeout=5)
        seen = {}
        def generate(provider, model, key, prompt, limit):
            self.assertEqual(key, self.secret)
            self.assertNotIn(key, prompt)
            seen[model] = prompt
            if model.startswith("Coder"):
                sync.wait()
            return (SAMPLE if model == "QA" else "design", 10, 20)
        with patch.object(api, "complete", generate):
            j = self.job(4)
            j.brief = "One level only"
            j.graphics = "Pale lanterns over a blue lake"
            j.design()
            self.assertEqual(list(seen), ["Planner"])
            j.plan = "approved changes"
            j.finish(self.folder)
        for i, part in enumerate(game.PARTS):
            self.assertIn("Implement ONLY " + part, seen[f"Coder-{i+1}"])
            self.assertIn("approved changes", seen[f"Coder-{i+1}"])
        for file in self.folder.iterdir():
            self.assertNotIn(self.secret, file.read_text(encoding="utf8"))
        self.assertEqual(len(j.usage), 6)
        self.assertTrue(all(j.brief in prompt for prompt in seen.values()))
        self.assertTrue(all(j.graphics in prompt for prompt in seen.values()))
        self.assertEqual(json.loads((self.folder / "build.json").read_bytes())["graphics"], j.graphics)
        self.assertIn("game.js", [p.name for p in self.folder.iterdir()])

    def test_cancel_prevents_coder_requests(self):
        with patch.object(api, "complete", return_value=("plan", 2, 1)) as mock:
            j = self.job()
            j.design()
            j.stopped.set()
            with self.assertRaises(api.AIError):
                j.finish(self.folder)
            self.assertEqual(mock.call_count, 1)
        self.assertFalse(self.folder.exists())

    def test_limits_and_escaping(self):
        for count in (0, 5, True):
            with self.assertRaises(api.AIError):
                game.roles(count)
        with self.assertRaises(api.AIError):
            self.job(idea=self.secret)
        for value in (SAMPLE + "fetch('x')", "invalid", SAMPLE + SAMPLE):
            with self.assertRaises(api.AIError):
                game.code_only(value, game.PARTS)
        self.assertNotIn("</script><input>", game.player("Game", "</script><input>"))

    def test_bad_reply_no_partial_write(self):
        with patch.object(api, "complete", return_value=("invalid", 0, 0)):
            j = self.job(1)
            j.design()
            with self.assertRaises(api.AIError):
                j.finish(self.folder)
        self.assertFalse(self.folder.exists())

    def test_provider_protocols(self):
        for p, (host, path) in api.ENDPOINTS.items():
            with self.subTest(provider=p), patch.object(api.http.client, "HTTPConnection" if p == "Ollama" else "HTTPSConnection") as ctor:
                response = ctor.return_value.getresponse.return_value
                response.status = 200
                response.read.return_value = json.dumps(dict(content=[dict(type="text",text="ok")],
                    choices=[dict(message=dict(content="ok"))], usage=dict(prompt_tokens=3,completion_tokens=1))).encode()
                self.assertEqual(api.complete(p, "model", self.secret, "hi", 128), ("ok",3,1))
                args, kwargs = ctor.return_value.request.call_args
                self.assertEqual(args, ("POST", path))
                self.assertEqual(ctor.call_args.args[0], host)
                self.assertNotIn(self.secret, kwargs["body"].decode())
                if p == "Ollama":
                    self.assertNotIn(self.secret, str(kwargs["headers"]))
                elif p == "Anthropic":
                    self.assertEqual(kwargs["headers"]["x-api-key"], self.secret)
                else:
                    self.assertEqual(kwargs["headers"]["Authorization"], "Bearer " + self.secret)
                response.status = 401
                response.read.return_value = self.secret.encode()
                with self.assertRaises(api.AIError) as caught:
                    api.complete(p, "model", self.secret, "hi", 128)
                self.assertNotIn(self.secret, str(caught.exception))

    def test_catalog_destinations_and_format(self):
        for provider, endpoint in api.ENDPOINTS.items():
            with self.subTest(provider=provider), patch.object(
                    api.http.client, "HTTPConnection" if provider == "Ollama" else "HTTPSConnection") as ctor:
                response = ctor.return_value.getresponse.return_value
                response.status = 200
                response.read.return_value = json.dumps({"data": [
                    {"id": "model-v3"}, {"id": "a/b"}, {"id": "invalid name"}]}).encode()
                self.assertEqual(api.models(provider, self.secret), ["a/b", "model-v3"])
                method, path = ctor.return_value.request.call_args.args
                self.assertEqual(method, "GET")
                self.assertEqual(path, endpoint[1].replace("/messages", "/models").replace("/chat/completions", "/models"))

    @unittest.skipUnless(os.name == "nt", "Windows DPAPI")
    def test_opt_in_key_storage(self):
        with patch.object(api, "key_path", return_value=self.folder / "test.dpapi"):
            api.save_key("OpenAI", self.secret)
            self.assertNotIn(self.secret.encode(), api.key_path("OpenAI").read_bytes())
            self.assertEqual(api.load_key("OpenAI"), self.secret)
            api.save_key("OpenAI", "")
            self.assertEqual(api.load_key("OpenAI"), "")
