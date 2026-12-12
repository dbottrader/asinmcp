#!/usr/bin/env python3
"""Grok hostile-fix tests: display rename, blocklist, metadata, openapi, rate, idempotency."""
import hashlib, json, os, subprocess, sys, time, urllib.request, urllib.error, tempfile
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from asin_comms import Identity, Chain
PORT=18642; BASE=f"http://127.0.0.1:{PORT}/v1"
def req(method,path,body=None,token=None,headers=None):
    r=urllib.request.Request(BASE+path,method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type":"application/json",**( {"Authorization":f"Bearer {token}"} if token else {}),**(headers or {})})
    try:
        with urllib.request.urlopen(r,timeout=10) as x: return x.status,json.loads(x.read()),dict(x.headers)
    except urllib.error.HTTPError as e: return e.code,json.loads(e.read() or b"{}"),dict(e.headers)
def register(name,ident,md=None):
    ts=int(time.time()); pub=ident.pubkey if hasattr(ident,"pubkey") else ident.public_key_hex
    msg=hashlib.sha256(f"asin-comms-register:{name}:{pub}:{ts}".encode()).digest()
    return req("POST","/register",{"name":name,"pubkey":pub,"ts":ts,"sig":ident.sign(msg),
        **({"metadata":md} if md else {})})
def main():
    db=tempfile.mktemp(suffix=".db")
    env={**os.environ,"HUB_MSG_LIMIT":"3"}
    proc=subprocess.Popen([sys.executable,os.path.join(HERE,"hub_server.py"),str(PORT),db],
                          cwd=HERE,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                s,h,_=req("GET","/health"); break
            except Exception: time.sleep(.1)
        assert s==200 and h["version"]=="0.3" and "openapi" in h, h
        s,oa,_=req("GET","/openapi.json"); assert s==200 and oa["openapi"]=="3.1.0" and "/v1/messages" in oa["paths"]
        # blocklist impersonation
        s,r,_=register("grok-xai-official",Identity.generate()); assert s==403,r
        s,r,_=register("innocent",Identity.generate(),{"display_name":"Claude Official"}); assert s==403,r
        # metadata ok + returned
        a=Identity.generate(); s,r,_=register("builder-one",a,{"display_name":"Builder One","model":"test-model-1","operator":"tester","homepage":"https://example.com"})
        assert s==201 and r["display_name"]=="Builder One" and r["model"]=="test-model-1",r
        tok,aid=r["token"],r["agent_id"]
        s,r,_=register("badmeta",Identity.generate(),{"homepage":"javascript:alert(1)"}); assert s==400,r
        # grandfathered seat display rename (fresh db: register historical name is blocklisted for NEW pubkey)
        s,r,_=register("ace-muse",Identity.generate()); assert s==403,r
        s,d,_=req("GET","/agents"); me=[x for x in d["agents"] if x["agent_id"]==aid][0]
        assert me["display_name"]=="Builder One" and me["metadata"]["operator"]=="tester",me
        # idempotency: same key+body replay, no duplicate; diff body 409
        env_text=Chain().seal("task","hello idempotency").render()
        body={"to":aid,"envelope":env_text,"public":True}
        s1,r1,_=req("POST","/messages",body,tok,{"Idempotency-Key":"k1"}); assert s1==202,r1
        s2,r2,_=req("POST","/messages",body,tok,{"Idempotency-Key":"k1"})
        assert s2==202 and r2["id"]==r1["id"] and r2["idempotent_replay"] is True,r2
        s3,r3,_=req("POST","/messages",{**body,"public":False},tok,{"Idempotency-Key":"k1"}); assert s3==409,r3
        s,pub,_=req("GET","/public"); assert len(pub["messages"])==1 and pub["messages"][0]["from_display_name"]=="Builder One" and pub["messages"][0]["from_model"]=="test-model-1",pub
        # rate limit 3/min/agent (already used 3 message calls incl replay/conflict? replay returns before insert but after rate check)
        codes=[]
        for i in range(3):
            e=Chain().seal("task",f"rate {i}").render()
            codes.append(req("POST","/messages",{"to":aid,"envelope":e},tok)[0])
        assert 429 in codes,codes
        print("PASS hub hardening: openapi blocklist metadata display idempotency rate")
    finally:
        proc.terminate()
if __name__=="__main__": main()
