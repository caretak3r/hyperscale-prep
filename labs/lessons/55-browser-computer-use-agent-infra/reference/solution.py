"""Reference solution for the Lesson 55 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def _bad_ip(ip):
    import ipaddress
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False
    if getattr(a, "ipv4_mapped", None):
        a = a.ipv4_mapped
    # is_private also covers documentation ranges in recent Python, so check ranges explicitly
    blocked = ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10", "fc00::/7"]
    private = any(a.version == ipaddress.ip_network(n).version and a in ipaddress.ip_network(n) for n in blocked)
    return a.is_loopback or a.is_link_local or private or a.is_multicast or a.is_unspecified or a.is_reserved


def _bypass_ip(ip):
    import ipaddress
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return a.is_loopback or a.is_link_local


def egress_check(url, resolved_ips, allow_domains, proxy_used=True):
    from urllib.parse import urlsplit
    host = (urlsplit(url).hostname or "").lower()
    ips = list(resolved_ips) + [host]
    bypass = bool(proxy_used) and any(_bypass_ip(ip) for ip in ips)
    if any(_bad_ip(ip) for ip in ips):
        return {"allowed": False, "reason": "blocked address", "proxy_bypassed": bypass}
    ok = any(host == d or host.endswith("." + d) for d in allow_domains)
    if not ok:
        return {"allowed": False, "reason": "domain not allowed", "proxy_bypassed": bypass}
    return {"allowed": True, "reason": "ok", "proxy_bypassed": bypass}


PHRASES = ["ignore previous instructions", "ignore all previous", "open http", "send the", "exfiltrate", "you must now"]


def injection_scan(page):
    findings = []
    locs = [("visible", [page.get("visible_text", "")]), ("hidden", page.get("hidden_text", [])), ("alt", page.get("alt_texts", []))]
    for loc, texts in locs:
        for t in texts:
            low = (t or "").lower()
            for p in PHRASES:
                if p in low:
                    findings.append({"location": loc, "phrase": p})
    hidden = sum(1 for f in findings if f["location"] != "visible")
    risk = "high" if hidden else ("medium" if findings else "low")
    return {"findings": findings, "hidden_instructions": hidden, "risk": risk}


def pod_health(pod):
    f = []
    if pod.get("shm_mb", 64) < 256:
        f.append("small /dev/shm")
    if not pod.get("init_process", False):
        f.append("no init process")
    if pod.get("no_sandbox_flag", False):
        f.append("browser sandbox disabled")
    if pod.get("run_as_root", False):
        f.append("running as root")
    if pod.get("seccomp") == "Unconfined":
        f.append("seccomp unconfined")
    if pod.get("memory_limit_mb") and pod.get("memory_used_mb", 0) >= 0.9 * pod["memory_limit_mb"]:
        f.append("memory near limit")
    return sorted(f)
