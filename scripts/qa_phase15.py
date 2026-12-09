"""HTTP integration and bounded read performance test for a disposable local stack."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--output", default="/tmp/modastock-qa.json")
    args = parser.parse_args()
    base=args.base_url.rstrip("/")
    assert urlparse(base).hostname in {"127.0.0.1","localhost","::1"}, "Disposable loopback only"
    def get(path, token=None, payload=None, method=None, expected=200):
        headers={"Content-Type":"application/json"}
        if token: headers["Authorization"]="Bearer "+token
        req=Request(base+path, data=json.dumps(payload).encode() if payload is not None else None, headers=headers, method=method)
        try:
            with urlopen(req,timeout=10) as r:
                assert r.status==expected,(path,r.status,expected)
                return json.load(r)
        except HTTPError as exc:
            assert exc.code==expected,(path,exc.code,expected)
            return json.load(exc)
    assert get("/health/version")["version"]=="0.15.0"
    assert get("/health/ready")["status"]=="ready"
    token=get("/api/v1/auth/login",payload={"email":"demo@modastock.app","password":"qa-only-not-production-2026"})["access_token"]
    assert get("/api/v1/auth/me",token)["role"]=="MANAGER"
    first=get("/api/v1/reports/dashboard",token)
    assert first["units"]>=0 and first["variants"]>=5
    stock=get("/api/v1/reports/stock?limit=1",token)
    assert stock["metrics"]["total"]>=5 and len(stock["rows"])==1
    get("/api/v1/reports/dashboard",expected=401)
    get("/api/v1/admin/audit-events",token,expected=403)
    routes=["/api/v1/reports/dashboard","/api/v1/reports/stock?limit=20","/api/v1/reports/movements?limit=20","/api/v1/inventory/stock?limit=20","/api/v1/notifications?limit=20"]
    for path in routes: get(path,token)
    def timed(path):
        t=time.perf_counter()
        get(path,token)
        return path, round((time.perf_counter()-t)*1000,2)
    with ThreadPoolExecutor(max_workers=4) as pool:
        measurements=list(pool.map(timed,routes*10))
    by_route={}
    for path,ms in measurements: by_route.setdefault(path,[]).append(ms)
    stats={}
    for path,values in by_route.items():
        values.sort()
        stats[path]={"samples":len(values),"p95_ms":values[math.ceil(.95*len(values))-1],"max_ms":max(values)}
    assert all(m["p95_ms"]<2000 for m in stats.values()), stats
    result={"version":"0.15.0","requests":len(measurements),"concurrency":4,"scope":"seeded ephemeral demo inventory; not production load","routes":stats}
    Path(args.output).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
