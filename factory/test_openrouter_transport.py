import io
import json
import unittest
from openrouter_transport import OpenRouterTransport,ENDPOINT,NoRedirect

BODY={"model":"fixture","messages":[],"max_tokens":10,"stream":False,"provider":{"allow_fallbacks":False}}

class Response(io.BytesIO):
    status=200

class FakeOpener:
    def __init__(self): self.requests=[]
    def open(self,req,timeout):
        self.requests.append(req)
        return Response(b'{"usage":{"cost":0},"choices":[]}')

class TransportTests(unittest.TestCase):
    def test_disabled_by_default(self):
        with self.assertRaises(PermissionError): OpenRouterTransport("fixture")
    def test_fixed_endpoint(self):
        opener=FakeOpener()
        transport=OpenRouterTransport("fixture",enabled=True,opener=opener)
        self.assertEqual(transport(BODY)["usage"]["cost"],0)
        req=opener.requests[0]
        self.assertEqual(req.full_url,ENDPOINT)
        self.assertEqual(req.get_header("Authorization"),"Bearer fixture")
        self.assertEqual(json.loads(req.data),BODY)
        self.assertNotIn(b"Bearer",req.data)
    def test_reject_override(self):
        opener=FakeOpener()
        transport=OpenRouterTransport("fixture",enabled=True,opener=opener)
        with self.assertRaises(ValueError): transport(dict(BODY,url="https://example.invalid"))
        self.assertEqual(opener.requests,[])
    def test_no_redirect(self):
        self.assertIsNone(NoRedirect().redirect_request(None,None,302,"",{}, "https://example.invalid"))
    def test_error_redaction(self):
        class Broken:
            def open(self,*args,**kwargs): raise RuntimeError("fixture-secret")
        transport=OpenRouterTransport("fixture-secret",enabled=True,opener=Broken())
        with self.assertRaisesRegex(RuntimeError,"settlement uncertain") as error:
            transport(BODY)
        self.assertNotIn("fixture-secret",str(error.exception))
