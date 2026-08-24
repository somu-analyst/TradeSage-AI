# -*- coding: utf-8 -*-
"""PHASE 0 — the only question that can kill this project.

    Does a DATACENTER IP still get option chain data?

Yahoo already blocks datacenter ranges (that is why the price lane moved to Finnhub). If
CBOE does the same, there is no options data in the cloud, and everything downstream —
scanners, GEX, spreads, the whole web app — has nothing to read. Answer this BEFORE
provisioning anything else.

DELIBERATELY STANDALONE. It does not import the engine, needs no database, and no API key.
Copy this one file to a fresh VM, install two packages, run it. The full `cloud_smoke.py`
comes later, once this says yes — testing the cheap fatal thing first is the entire point of
phase 0.

    pip install curl_cffi requests
    python3 chain_probe.py

Exit code 0 = chains came back, project is viable. 1 = blocked, stop and re-plan.
"""
import json
import socket
import sys
import time
import urllib.request

TICKERS = ["SPY", "AAPL", "MSFT", "NVDA", "TSLA"]
CDN = "https://cdn.cboe.com/api/global/delayed_quotes/options/{}.json"


def public_ip():
    try:
        with urllib.request.urlopen("https://api.ipify.org", timeout=10) as r:
            return r.read().decode().strip()
    except Exception:
        return "unknown"


def host_kind():
    """Is this actually a cloud VM? A pass on a laptop proves nothing."""
    try:
        for p in ("/sys/class/dmi/id/sys_vendor", "/sys/class/dmi/id/product_name"):
            try:
                v = open(p).read().strip().lower()
            except Exception:
                continue
            for k, name in (("oracle", "Oracle Cloud"), ("amazon", "AWS"),
                            ("google", "Google Cloud"), ("microsoft", "Azure"),
                            ("qemu", "KVM/QEMU"), ("kvm", "KVM")):
                if k in v:
                    return name, True
    except Exception:
        pass
    return ("Windows laptop" if sys.platform == "win32" else "unrecognised host"), False


def fetch(sym, get):
    """One chain, the same way the capture's fallback does it.

    Returns (contracts, spot, error_kind). `error_kind` matters more than it looks: a TLS
    certificate failure is NOT a block, and reporting it as one would kill the project over
    a local antivirus setting. This laptop runs Avast, which intercepts HTTPS, so curl needs
    Avast's CA and fails without it — a clean VM has no such interception.
    """
    kind = None
    for cand in dict.fromkeys([sym.replace("-", "."), sym, "_" + sym]):
        try:
            r = get(CDN.format(cand))
            code = getattr(r, "status_code", 0)
            if code != 200:
                kind = f"http{code}"
                continue
            j = r.json() if hasattr(r, "json") else json.loads(r.read())
            opts = (j or {}).get("data", {}).get("options")
            if opts:
                return len(opts), (j["data"].get("current_price")
                                   or j["data"].get("close")), None
            kind = "empty"
        except Exception as e:
            name = type(e).__name__
            kind = "tls" if ("Certificate" in name or "certificate" in str(e)) else name
            continue
    return 0, None, kind


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    host, is_cloud = host_kind()
    ip = public_ip()
    print("=" * 78)
    print("PHASE 0 PROBE — can this host get option chains?")
    print("=" * 78)
    print(f"  host      : {host}")
    print(f"  public IP : {ip}")
    print(f"  python    : {sys.version.split()[0]}  ({sys.platform})")

    # A browser HTTP fingerprint is the whole trick. Without curl_cffi the request is
    # obviously automated and gets rejected far more often, so report which one is in use --
    # a failure on plain requests is not the same finding as a failure on curl_cffi.
    # A host that intercepts TLS (corporate proxy, antivirus) needs its own CA or every
    # request fails verification -- which looks exactly like a block if you do not check.
    import os
    ca = os.environ.get("CURL_CA_BUNDLE") or os.environ.get("REQUESTS_CA_BUNDLE")
    if not ca:
        try:
            import certifi
            ca = certifi.where()
        except Exception:
            ca = None
    mode = "curl_cffi (browser fingerprint)"
    try:
        from curl_cffi import requests as rq

        def get(u):
            kw = {"verify": ca} if ca else {}
            return rq.get(u, impersonate="chrome", timeout=30, **kw)
    except Exception:
        mode = "plain requests (WEAKER — install curl_cffi for a real test)"
        import requests as rq
        hdr = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                             "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"}

        def get(u):
            kw = {"verify": ca} if ca else {}
            return rq.get(u, headers=hdr, timeout=30, **kw)
    print(f"  client    : {mode}")
    print(f"  CA bundle : {ca or 'system default'}")
    print("-" * 78)

    ok = rows = 0
    kinds = []
    for tk in TICKERS:
        t0 = time.time()
        n, spot, kind = fetch(tk, get)
        dt = time.time() - t0
        if n:
            ok += 1
            rows += n
            print(f"  [ OK ] {tk:<6} {n:>6,} contracts  spot {spot or 0:>10,.2f}  {dt:5.1f}s")
        else:
            kinds.append(kind)
            print(f"  [FAIL] {tk:<6} no data ({kind})".ljust(56) + f"{dt:5.1f}s")
        time.sleep(1)

    print("-" * 78)
    print(f"  {ok}/{len(TICKERS)} tickers · {rows:,} contracts total")
    print()

    if ok == len(TICKERS):
        verdict, code = "GATE PASSED — chains come back from this host.", 0
    elif ok:
        verdict, code = (f"PARTIAL — {ok}/{len(TICKERS)}. Could be throttling rather than a "
                         f"block; re-run in a few minutes before concluding."), 0
    elif kinds and all(k == "tls" for k in kinds):
        verdict, code = ("INCONCLUSIVE — every request failed TLS verification, which is a "
                         "CERTIFICATE problem on this host, not a block. Set CURL_CA_BUNDLE "
                         "to a bundle this machine trusts and re-run.", 0)
    else:
        verdict, code = ("GATE FAILED — no chains from this host "
                         f"(failure modes: {', '.join(sorted(set(k for k in kinds if k)))}).", 1)
    print(f"  {verdict}")

    if not is_cloud:
        print()
        print("  ⚠  This is NOT a cloud VM, so the result proves nothing about a datacenter")
        print("     IP. Residential IPs are rarely blocked. Re-run this ON the Oracle VM —")
        print("     that run is the one that decides the project.")
        code = 0
    elif code == 0:
        print()
        print("  This host IS a cloud VM, so the result is authoritative:")
        print("  proceed to phase 1 (copy the DB, run one nightly capture, diff it).")
    else:
        print()
        print("  This host IS a cloud VM and the data is blocked. Before abandoning:")
        print("    1. try a different Oracle region — blocks are per-IP-range")
        print("    2. try the OpenBB primary path (pip install openbb) — different endpoint")
        print("    3. if both fail, the options data must stay on a residential connection;")
        print("       consider keeping capture on the laptop and hosting only the web app.")
    return code


if __name__ == "__main__":
    sys.exit(main())
