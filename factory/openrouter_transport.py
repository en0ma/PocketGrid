"""Trusted transport only. Never instantiate inside an agent workspace."""
import json
import urllib.request
import urllib.error

ENDPOINT="https://openrouter.ai/api/v1/chat/completions"
MAX_RESPONSE=8*1024*1024

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class OpenRouterTransport:
    def __init__(self, key, *, enabled=False, opener=None):
        if enabled is not True:
            raise PermissionError("paid inference disabled")
        if not isinstance(key,str) or not key or any(c.isspace() for c in key):
            raise ValueError("invalid credential")
        self._key=key
        self._opener=opener or urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())

    def __call__(self, body):
        if not isinstance(body,dict) or set(body)!={"model","messages","max_tokens","stream","provider"} or body["stream"] is not False or body["provider"]!={"allow_fallbacks":False}:
            raise ValueError("unsupported transport request")
        req=urllib.request.Request(ENDPOINT,data=json.dumps(body).encode("utf-8"),headers={"Authorization":"Bearer "+self._key,"Content-Type":"application/json","Accept":"application/json"},method="POST")
        try:
            with self._opener.open(req,timeout=60) as response:
                if response.status!=200:
                    raise RuntimeError("inference rejected")
                raw=response.read(MAX_RESPONSE+1)
                if len(raw)>MAX_RESPONSE:
                    raise RuntimeError("response too large")
                result=json.loads(raw)
                if not isinstance(result,dict) or "error" in result or not isinstance(result.get("usage"),dict):
                    raise RuntimeError("invalid inference response")
                return result
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"inference transport failed; settlement uncertain; HTTP {exc.code}") from None
        except urllib.error.URLError:
            raise RuntimeError("inference transport failed; settlement uncertain; network error") from None
        except Exception:
            # Do not expose upstream bodies, headers, or credential-bearing exceptions.
            raise RuntimeError("inference transport failed; settlement uncertain") from None
