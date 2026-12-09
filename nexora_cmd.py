"""
╔══════════════════════════════════════════════════════════════╗
║          NEXORA CMD  v1.0  —  نکسورا ترمینال               ║
║          IP · DNS · NET · SCAN · SYS · TOOLS                ║
╚══════════════════════════════════════════════════════════════╝
"""
from __future__ import annotations

import errno
import hashlib
import ipaddress
import json
import os
import platform
import re
import shutil
import socket
import ssl
import subprocess
import sys
import textwrap
import threading
import time
from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor, as_completed, wait as fut_wait
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, urlencode
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError

# ── Windows: UTF-8 output + ANSI ─────────────────────────────────────────────
if os.name == "nt":
    import ctypes
    try:
        ctypes.windll.kernel32.SetConsoleOutputCP(65001)
        ctypes.windll.kernel32.SetConsoleCP(65001)
        # Enable ANSI virtual terminal sequences on stdout
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_ulong()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass

# Force UTF-8 on stdout/stderr only (never touch stdin when attached to a real terminal)
import io as _io
def _rewrap(stream, name):
    try:
        if hasattr(stream, "buffer") and not stream.isatty():
            return _io.TextIOWrapper(stream.buffer, encoding="utf-8",
                                     errors="replace", line_buffering=True)
    except Exception:
        pass
    try:
        # Already a TextIOWrapper — just change encoding attr if possible
        stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    return stream

sys.stdout = _rewrap(sys.stdout, "stdout")
sys.stderr = _rewrap(sys.stderr, "stderr")
# stdin: only rewrap when it's a pipe/file, never when it's the real console
try:
    if hasattr(sys.stdin, "buffer") and not sys.stdin.isatty():
        sys.stdin = _io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8", errors="replace")
except Exception:
    pass

try:
    import dns.resolver, dns.reversename
    HAS_DNS = True
except ImportError:
    HAS_DNS = False

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

try:
    import requests as _req
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

# ══════════════════════════════════════════════════════════════════════════════
#  COLORS / THEME
# ══════════════════════════════════════════════════════════════════════════════
R  = "\033[0m"
B  = "\033[1m"
DIM= "\033[2m"
UL = "\033[4m"

CYAN   = "\033[96m"
BLUE   = "\033[94m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
MAGENTA= "\033[95m"
WHITE  = "\033[97m"
GRAY   = "\033[90m"

def c(text, color, bold=False):
    return f"{B if bold else ''}{color}{text}{R}"

def success(t): return c(t, GREEN)
def warn(t):    return c(t, YELLOW)
def err(t):     return c(t, RED)
def info(t):    return c(t, CYAN)
def hi(t):      return c(t, MAGENTA, bold=True)
def dim(t):     return c(t, GRAY)
def bold(t):    return c(t, WHITE, bold=True)

# ══════════════════════════════════════════════════════════════════════════════
#  RTL / FARSI HELPER
# ══════════════════════════════════════════════════════════════════════════════
FA_RANGE = re.compile(r'[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]')

def is_rtl(text: str) -> bool:
    fa = len(FA_RANGE.findall(text))
    return fa > len(text) * 0.3

def rtl_line(text: str, width: int = 72) -> str:
    """Right-align RTL text in a fixed-width field."""
    if not is_rtl(text):
        return text
    # Strip ANSI for width calculation
    plain = re.sub(r'\033\[[0-9;]*m', '', text)
    pad = max(0, width - len(plain))
    return ' ' * pad + text

def fa_label(fa: str, en: str, value) -> str:
    """Print   label : value  with the right label depending on locale."""
    global _LANG
    label = fa if _LANG == "fa" else en
    return f"  {c(label, CYAN, True):<28} {value}"

_LANG = "en"  # toggled by `lang` command

# ══════════════════════════════════════════════════════════════════════════════
#  BANNER
# ══════════════════════════════════════════════════════════════════════════════
BANNER_EN = f"""
{CYAN}{B}
  ███╗   ██╗███████╗██╗  ██╗ ██████╗ ██████╗  █████╗
  ████╗  ██║██╔════╝╚██╗██╔╝██╔═══██╗██╔══██╗██╔══██╗
  ██╔██╗ ██║█████╗   ╚███╔╝ ██║   ██║██████╔╝███████║
  ██║╚██╗██║██╔══╝   ██╔██╗ ██║   ██║██╔══██╗██╔══██║
  ██║ ╚████║███████╗██╔╝ ██╗╚██████╔╝██║  ██║██║  ██║
  ╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝{R}
{MAGENTA}{B}  ░  CMD  v1.0  ·  Network Intelligence Terminal  ░{R}
{GRAY}  ─────────────────────────────────────────────────────{R}
  {dim('type')} {bold('help')} {dim('for commands  |')}  {dim('type')} {bold('lang fa')} {dim('for Persian')}
"""

BANNER_FA = f"""
{CYAN}{B}
  ███╗   ██╗███████╗██╗  ██╗ ██████╗ ██████╗  █████╗
  ████╗  ██║██╔════╝╚██╗██╔╝██╔═══██╗██╔══██╗██╔══██╗
  ██╔██╗ ██║█████╗   ╚███╔╝ ██║   ██║██████╔╝███████║
  ██║╚██╗██║██╔══╝   ██╔██╗ ██║   ██║██╔══██╗██╔══██║
  ██║ ╚████║███████╗██╔╝ ██╗╚██████╔╝██║  ██║██║  ██║
  ╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝{R}
{MAGENTA}{B}  ░  نکسورا  ·  ترمینال هوشمند شبکه  ·  نسخه ۱.۰  ░{R}
{GRAY}  ─────────────────────────────────────────────────────{R}
  {dim('دستور')} {bold('help')} {dim('را بزنید  |')}  {dim('دستور')} {bold('lang en')} {dim('برای انگلیسی')}
"""

def print_banner():
    print(BANNER_FA if _LANG == "fa" else BANNER_EN)

# ══════════════════════════════════════════════════════════════════════════════
#  SPINNER
# ══════════════════════════════════════════════════════════════════════════════
class Spinner:
    FRAMES = ["⠋","⠙","⠸","⠴","⠦","⠇"]
    def __init__(self, msg=""):
        self.msg = msg
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._run, daemon=True)
    def __enter__(self):
        self._t.start(); return self
    def __exit__(self, *_):
        self._stop.set(); self._t.join()
        print(f"\r{' '*70}\r", end="", flush=True)
    def _run(self):
        i = 0
        while not self._stop.wait(0.1):
            print(f"\r {CYAN}{self.FRAMES[i%len(self.FRAMES)]}{R} {self.msg}", end="", flush=True)
            i += 1

# ══════════════════════════════════════════════════════════════════════════════
#  HTTP HELPERS (pure stdlib fallback)
# ══════════════════════════════════════════════════════════════════════════════
UA = "NEXORA-CMD/1.0"

def _http_get(url: str, timeout=6) -> dict:
    if HAS_REQUESTS:
        r = _req.get(url, timeout=timeout, headers={"User-Agent": UA, "Accept": "application/json"})
        r.raise_for_status()
        return r.json()
    req = Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())

def _http_get_text(url: str, timeout=6) -> str:
    if HAS_REQUESTS:
        response = _req.get(url, timeout=timeout, headers={"User-Agent": UA})
        response.raise_for_status()
        return response.text.strip()
    req = Request(url, headers={"User-Agent": UA})
    with urlopen(req, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="replace").strip()

def _http_get_safe(url: str, timeout=6) -> dict | None:
    try:
        return _http_get(url, timeout)
    except Exception:
        return None

# ══════════════════════════════════════════════════════════════════════════════
#  ENGINE — IP INTEL
# ══════════════════════════════════════════════════════════════════════════════
_CACHE: dict = {}
_CACHE_TTL = 120

def _cached(key, fn, ttl=_CACHE_TTL):
    hit = _CACHE.get(key)
    if hit and time.time() - hit[0] < ttl:
        import copy; return copy.deepcopy(hit[1])
    val = fn()
    _CACHE[key] = (time.time(), val)
    return val

def ip_intel(ip: str) -> dict:
    try:
        obj = ipaddress.ip_address(ip.strip())
    except ValueError:
        return {"ip": ip, "error": "آدرس IP معتبر نیست."}
    ip = str(obj)
    public = obj.is_global and not obj.is_multicast
    result = {"ip": ip, "version": obj.version, "is_global": public,
              "is_private": obj.is_private,
              "classification": "عمومی (Public)" if public else "خصوصی / خاص (Private/Special)",
              "reverse_dns": None, "geo": None, "rdap": None, "errors": {}}
    if not public:
        return result

    def _ptr():
        if HAS_DNS:
            try:
                ans = dns.resolver.resolve(dns.reversename.from_address(ip), "PTR", lifetime=2.5)
                return str(next(iter(ans))).rstrip(".")
            except Exception:
                pass
        try:
            return socket.gethostbyaddr(ip)[0]
        except Exception:
            return None

    def _geo():
        return _http_get_safe(f"https://ipwho.is/{ip}", 5)

    def _rdap():
        return _http_get_safe(f"https://rdap.org/ip/{ip}", 5)

    with ThreadPoolExecutor(max_workers=3, thread_name_prefix="nx-ip") as pool:
        fptr  = pool.submit(_ptr)
        fgeo  = pool.submit(_geo)
        frdap = pool.submit(_rdap)
        done, _ = fut_wait([fptr, fgeo, frdap], timeout=7)

    try:    result["reverse_dns"] = fptr.result() if fptr in done else None
    except: pass
    try:    result["geo"] = fgeo.result() if fgeo in done else None
    except: pass
    try:    result["rdap"] = frdap.result() if frdap in done else None
    except: pass
    return result

def my_public_ip() -> str | None:
    endpoints = [
        ("https://api.ipify.org?format=json", True),
        ("https://checkip.amazonaws.com", False),
        ("https://ifconfig.me/ip", False),
    ]
    for url, is_json in endpoints:
        try:
            response = _http_get(url, 4) if is_json else _http_get_text(url, 4)
            candidate = response.get("ip") if isinstance(response, dict) else response
            if candidate:
                return str(ipaddress.ip_address(str(candidate).strip()))
        except Exception:
            pass
    return None

# ══════════════════════════════════════════════════════════════════════════════
#  ENGINE — DNS
# ══════════════════════════════════════════════════════════════════════════════
def dns_query(host: str, rtype: str) -> list[dict]:
    rtype = rtype.upper()
    if HAS_DNS:
        try:
            ans = dns.resolver.resolve(host, rtype, lifetime=4)
            ttl = ans.rrset.ttl if ans.rrset else None
            return [{"value": str(r).strip(), "ttl": ttl} for r in ans]
        except Exception:
            return []
    if rtype in ("A", "AAAA"):
        fam = socket.AF_INET if rtype == "A" else socket.AF_INET6
        try:
            return [{"value": info[4][0], "ttl": None}
                    for info in socket.getaddrinfo(host, None, fam)]
        except Exception:
            pass
    return []

def dns_all(host: str) -> dict[str, list]:
    types = ("A","AAAA","MX","NS","TXT","CNAME","SOA","CAA")
    with ThreadPoolExecutor(max_workers=8) as pool:
        futs = {t: pool.submit(dns_query, host, t) for t in types}
        return {t: f.result() for t, f in futs.items()}

def subdomain_scan(domain: str) -> dict:
    prefixes = ["www","mail","api","dev","status","vpn","ftp","smtp","imap","ns1","ns2","cdn"]
    results = {}
    def _check(p):
        name = f"{p}.{domain}"
        recs = dns_query(name, "A")
        return name, [r["value"] for r in recs]
    with ThreadPoolExecutor(max_workers=12) as pool:
        for name, addrs in pool.map(lambda p: _check(p), prefixes):
            if addrs:
                results[name] = addrs
    return results

# ══════════════════════════════════════════════════════════════════════════════
#  ENGINE — HTTP / TLS / SITE
# ══════════════════════════════════════════════════════════════════════════════
SEC_HEADERS = ("Strict-Transport-Security","Content-Security-Policy",
               "X-Content-Type-Options","X-Frame-Options","Referrer-Policy")

def check_http(url: str, timeout=6) -> dict:
    if HAS_REQUESTS:
        try:
            r = _req.get(url, timeout=timeout, allow_redirects=True,
                         headers={"User-Agent": UA}, verify=True)
            hdrs = {k: v for k, v in r.headers.items()}
            sec  = {h: hdrs.get(h) for h in SEC_HEADERS}
            miss = [h for h in SEC_HEADERS if not hdrs.get(h)]
            return {"reachable": True, "status": r.status_code, "ms": int(r.elapsed.total_seconds()*1000),
                    "final_url": r.url, "server": hdrs.get("Server","—"),
                    "headers": sec, "missing_headers": miss}
        except Exception as e:
            return {"reachable": False, "error": str(e)}
    return {"reachable": False, "error": "requests not installed"}

def check_tls(host: str, port: int = 443) -> dict:
    try:
        ctx = ssl.create_default_context()
        with ctx.wrap_socket(socket.create_connection((host, port), timeout=5), server_hostname=host) as s:
            cert = s.getpeercert()
            cipher = s.cipher()
            na  = cert.get("notAfter","")
            nb  = cert.get("notBefore","")
            exp = datetime.strptime(na, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc) if na else None
            days_left = (exp - datetime.now(timezone.utc)).days if exp else None
            return {"available": True, "tls_version": s.version(),
                    "cipher": cipher[0] if cipher else "—",
                    "not_before": nb, "not_after": na, "days_left": days_left,
                    "subject": dict(x[0] for x in cert.get("subject",[]))}
    except Exception as e:
        return {"available": False, "error": str(e)}

def rdap_domain(domain: str) -> dict:
    d = _http_get_safe(f"https://rdap.org/domain/{domain}", 6)
    if not d:
        return {"error": "timeout_or_no_rdap"}
    if "error" in d or d.get("errorCode"):
        return {"error": d.get("error","rdap_error")}
    registrar = None
    for e in d.get("entities",[]):
        for r in e.get("roles",[]):
            if r == "registrar":
                vcard = e.get("vcardArray",[[]])[1] if e.get("vcardArray") else []
                for v in vcard:
                    if v[0] == "fn":
                        registrar = v[3]; break
    events = {e["eventAction"]: e["eventDate"] for e in d.get("events",[])}
    return {"domain": d.get("ldhName",""), "registrar": registrar,
            "registered": events.get("registration","—"),
            "expires": events.get("expiration","—"),
            "status": d.get("status",[]),
            "nameservers": [n.get("ldhName","") for n in d.get("nameservers",[])]}

def full_site(domain: str) -> dict:
    domain = domain.strip().lower().removeprefix("https://").removeprefix("http://").rstrip("/")
    result = {"domain": domain}
    with ThreadPoolExecutor(max_workers=4) as pool:
        fhttp  = pool.submit(check_http, f"https://{domain}")
        fhttp2 = pool.submit(check_http, f"http://{domain}")
        ftls   = pool.submit(check_tls, domain)
        fdns   = pool.submit(dns_all, domain)
        result["https"] = fhttp.result()
        result["http"]  = fhttp2.result()
        result["tls"]   = ftls.result()
        result["dns"]   = fdns.result()
    result["rdap"] = rdap_domain(domain)
    return result

# ══════════════════════════════════════════════════════════════════════════════
#  ENGINE — TCP PORT SCAN (local/private only)
# ══════════════════════════════════════════════════════════════════════════════
SERVICES = {21:"FTP",22:"SSH",23:"Telnet",25:"SMTP",53:"DNS",80:"HTTP",
            110:"POP3",143:"IMAP",443:"HTTPS",465:"SMTPS",587:"SMTP",
            993:"IMAPS",995:"POP3S",1433:"MSSQL",3306:"MySQL",3389:"RDP",
            5432:"PostgreSQL",6379:"Redis",8080:"HTTP-Alt",8443:"HTTPS-Alt",
            27017:"MongoDB",5900:"VNC",11211:"Memcached",2375:"Docker",2376:"Docker-TLS"}

LOCAL_NETS = [ipaddress.ip_network(n) for n in (
    "10.0.0.0/8","172.16.0.0/12","192.168.0.0/16",
    "127.0.0.0/8","169.254.0.0/16","::1/128","fc00::/7","fe80::/10")]

def _is_private(addr: str) -> bool:
    try:
        ip = ipaddress.ip_address(addr)
        return any(ip in net for net in LOCAL_NETS)
    except ValueError:
        return False

def resolve_host(host: str) -> str:
    infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    if not infos:
        raise ValueError("آدرس پیدا نشد.")
    return infos[0][4][0]

def tcp_check(addr: str, port: int, timeout=1.5) -> dict:
    t0 = time.monotonic()
    svc = SERVICES.get(port, "—")
    try:
        with socket.create_connection((addr, port), timeout=timeout):
            return {"port": port, "state": "open", "service": svc,
                    "ms": round((time.monotonic()-t0)*1000, 1)}
    except ConnectionRefusedError:
        return {"port": port, "state": "closed", "service": svc, "ms": None}
    except (TimeoutError, socket.timeout, OSError):
        return {"port": port, "state": "filtered", "service": svc, "ms": None}

def parse_ports(value: str, limit=128) -> list[int]:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("حداقل یک پورت وارد کنید.")
    if limit < 1:
        raise ValueError("محدودیت پورت باید مثبت باشد.")
    ports = set()
    for tok in value.split(","):
        token = tok.strip()
        if not token:
            raise ValueError("فهرست پورت نامعتبر است.")
        parts = token.split("-")
        if len(parts) == 1:
            try:
                p = int(parts[0])
            except ValueError as exc:
                raise ValueError(f"پورت نامعتبر: {token}") from exc
            if not 1 <= p <= 65535:
                raise ValueError(f"پورت نامعتبر: {p}")
            ports.add(p)
        elif len(parts) == 2:
            try:
                a, b = (int(part.strip()) for part in parts)
            except ValueError as exc:
                raise ValueError(f"بازه پورت نامعتبر است: {token}") from exc
            if not 1 <= a <= 65535 or not 1 <= b <= 65535 or a > b:
                raise ValueError(f"بازه پورت نامعتبر است: {token}")
            if b - a + 1 > limit:
                raise ValueError(f"حداکثر {limit} پورت در هر اجرا.")
            ports.update(range(a, b+1))
        else:
            raise ValueError(f"بازه پورت نامعتبر است: {token}")
        if len(ports) > limit:
            raise ValueError(f"حداکثر {limit} پورت.")
    return sorted(ports)

def port_scan(host: str, ports: list[int], timeout=1.0, rate=10) -> list[dict]:
    try:
        addr = resolve_host(host)
    except Exception as e:
        raise ValueError(f"خطا در حل‌کردن آدرس: {e}")
    if not _is_private(addr):
        raise PermissionError("اسکن پورت فقط برای آدرس‌های خصوصی/محلی مجاز است (127.x، 192.168.x، 10.x، 172.16.x).")
    results = []
    delay = 1.0 / rate
    for port in ports:
        results.append(tcp_check(addr, port, timeout))
        time.sleep(delay)
    return results

# ══════════════════════════════════════════════════════════════════════════════
#  ENGINE — PASSIVE SHODAN
# ══════════════════════════════════════════════════════════════════════════════
def passive_smap(ip: str) -> dict:
    try:
        obj = ipaddress.ip_address(ip)
    except ValueError:
        raise ValueError("IP معتبر وارد کنید.")
    if not obj.is_global or obj.version != 4:
        raise ValueError("Shodan InternetDB فقط برای IPv4 عمومی کار می‌کند.")
    d = _http_get_safe(f"https://internetdb.shodan.io/{ip}", 10)
    if not d:
        return {"ip": ip, "status": "no_data"}
    if "error" in d:
        return {"ip": ip, "status": "not_found"}
    return {"source": "Shodan InternetDB (passive)",
            "note": "داده ذخیره‌شده است، نه اسکن زنده.",
            "ip": ip,
            "ports": d.get("ports", []),
            "hostnames": d.get("hostnames", []),
            "cpes": d.get("cpes", []),
            "vulns": d.get("vulns", []),
            "tags": d.get("tags", [])}

# ══════════════════════════════════════════════════════════════════════════════
#  ENGINE — TCP LATENCY PING
# ══════════════════════════════════════════════════════════════════════════════
def tcp_ping(host: str, port=443, count=4) -> dict:
    if not 1 <= port <= 65535:
        raise ValueError("پورت باید بین 1 و 65535 باشد.")
    if not 1 <= count <= 10:
        raise ValueError("تعداد ping باید بین 1 و 10 باشد.")
    try:
        addr = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)[0][4][0]
    except Exception as e:
        return {"host": host, "error": str(e)}
    times = []
    for attempt in range(count):
        t0 = time.monotonic()
        try:
            with socket.create_connection((addr, port), timeout=3):
                times.append(round((time.monotonic()-t0)*1000, 2))
        except Exception:
            times.append(None)
        if attempt + 1 < count:
            time.sleep(0.3)
    good = [t for t in times if t is not None]
    return {"host": host, "port": port, "sent": count, "received": len(good),
            "loss_pct": round((count-len(good))/count*100),
            "min": min(good) if good else None,
            "avg": round(sum(good)/len(good), 2) if good else None,
            "max": max(good) if good else None,
            "times": times}

# ══════════════════════════════════════════════════════════════════════════════
#  ENGINE — SYSTEM INFO
# ══════════════════════════════════════════════════════════════════════════════
def sysinfo() -> dict:
    info = {"os": f"{platform.system()} {platform.release()}",
            "version": platform.version()[:60],
            "machine": platform.node(),
            "arch": platform.machine(),
            "python": platform.python_version()}
    if HAS_PSUTIL:
        vm = psutil.virtual_memory()
        info.update({
            "cpu_cores": psutil.cpu_count(logical=False),
            "cpu_threads": psutil.cpu_count(),
            "cpu_load": psutil.cpu_percent(interval=0.5),
            "ram_total": round(vm.total / 1024**3, 2),
            "ram_used":  round(vm.used  / 1024**3, 2),
            "ram_pct":   vm.percent,
            "uptime_h":  round((time.time()-psutil.boot_time())/3600, 1),
        })
    return info

def net_interfaces() -> list[dict]:
    if not HAS_PSUTIL:
        return []
    stats = psutil.net_if_stats()
    rows = []
    for name, addrs in psutil.net_if_addrs().items():
        v4  = next((a for a in addrs if a.family == socket.AF_INET), None)
        mac = next((a.address for a in addrs if hasattr(psutil,"AF_LINK") and a.family == psutil.AF_LINK), "—")
        s   = stats.get(name)
        rows.append({"name": name, "ip": v4.address if v4 else "—",
                     "mask": v4.netmask if v4 else "—",
                     "mac": mac, "up": bool(s and s.isup),
                     "speed": s.speed if s else 0})
    return rows

def net_connections(limit=50) -> list[dict]:
    if not HAS_PSUTIL:
        return []
    rows = []
    try:
        for c in psutil.net_connections(kind="inet"):
            if not c.raddr: continue
            try:   proc = psutil.Process(c.pid).name() if c.pid else "?"
            except: proc = "?"
            rows.append({"proc": proc,
                         "local":  f"{c.laddr.ip}:{c.laddr.port}" if c.laddr else "—",
                         "remote": f"{c.raddr.ip}:{c.raddr.port}",
                         "status": c.status})
            if len(rows) >= limit: break
    except Exception:
        pass
    return rows

def drives_info() -> list[dict]:
    rows = []
    if HAS_PSUTIL:
        for p in psutil.disk_partitions(all=False):
            try:
                u = shutil.disk_usage(p.mountpoint)
                rows.append({"name": p.mountpoint, "fs": p.fstype,
                             "total": u.total, "used": u.used, "free": u.free})
            except Exception: pass
    else:
        for letter in "CDEFGHIJKLMNOPQRSTUVWXYZ":
            root = f"{letter}:\\"
            if os.path.exists(root):
                try:
                    u = shutil.disk_usage(root)
                    rows.append({"name": root, "fs": "?",
                                 "total": u.total, "used": u.used, "free": u.free})
                except Exception: pass
    return rows

# ══════════════════════════════════════════════════════════════════════════════
#  ENGINE — UTILITIES
# ══════════════════════════════════════════════════════════════════════════════
def subnet_calc(cidr: str) -> dict:
    try:
        net = ipaddress.ip_network(cidr, strict=False)
        return {"network": str(net.network_address),
                "broadcast": str(net.broadcast_address),
                "netmask": str(net.netmask),
                "wildcard": str(net.hostmask),
                "prefix": net.prefixlen,
                "hosts": net.num_addresses - 2 if net.version == 4 and net.prefixlen < 31 else net.num_addresses,
                "first": str(net.network_address + 1) if net.version == 4 else str(net.network_address),
                "last":  str(net.broadcast_address - 1) if net.version == 4 and net.prefixlen < 31 else str(net.broadcast_address),
                "version": net.version}
    except ValueError as e:
        raise ValueError(f"CIDR نامعتبر: {e}")

def hash_text(text: str) -> dict:
    enc = text.encode()
    return {"md5":    hashlib.md5(enc).hexdigest(),
            "sha1":   hashlib.sha1(enc).hexdigest(),
            "sha256": hashlib.sha256(enc).hexdigest(),
            "sha512": hashlib.sha512(enc).hexdigest()}

import base64 as _b64
def b64_encode(text: str) -> str: return _b64.b64encode(text.encode()).decode()
def b64_decode(text: str) -> str:
    try:    return _b64.b64decode(text.encode()).decode()
    except: return _b64.b64decode(text.encode()).decode("latin-1")

# ══════════════════════════════════════════════════════════════════════════════
#  OUTPUT FORMATTERS
# ══════════════════════════════════════════════════════════════════════════════
def _hr(title="", ch="─", width=65):
    if title:
        t = f" {title} "
        fill = ch * ((width - len(re.sub(r'\033\[[0-9;]*m','',t))) // 2)
        return f"{GRAY}{fill}{R}{CYAN}{B}{title}{R}{GRAY}{fill}{R}"
    return f"{GRAY}{ch * width}{R}"

def _row(label_fa, label_en, value, color=WHITE):
    label = label_fa if _LANG == "fa" else label_en
    val_s = str(value) if value not in (None, "", "—", "null") else dim("—")
    if value not in (None, "", "—", "null") and color != WHITE:
        val_s = c(str(value), color)
    return f"  {c(label+':', CYAN):<30} {val_s}"

def print_section(title_fa, title_en, lines):
    title = title_fa if _LANG == "fa" else title_en
    print(f"\n{_hr(title)}")
    for ln in lines:
        if is_rtl(re.sub(r'\033\[[0-9;]*m','',ln)):
            print(rtl_line(ln, 68))
        else:
            print(ln)

def fmt_ip(d: dict):
    if d.get("error"):
        print(err(f"  ✗  {d['error']}"))
        return
    lines = [
        _row("آدرس","Address",    d["ip"], CYAN),
        _row("نسخه","Version",    f"IPv{d['version']}"),
        _row("نوع","Type",        d["classification"],
             GREEN if d.get("is_global") else YELLOW),
        _row("DNS معکوس","Reverse DNS", d.get("reverse_dns") or "—"),
    ]
    g = d.get("geo") or {}
    if g:
        lines += [
            _row("کشور","Country",   g.get("country","—")),
            _row("منطقه","Region",   g.get("region","—")),
            _row("شهر","City",       g.get("city","—")),
            _row("ISP","ISP",        g.get("isp","—"), MAGENTA),
            _row("ASN","ASN",        g.get("asn","—")),
            _row("منطقه زمانی","Timezone", g.get("timezone","—")),
        ]
    r = d.get("rdap") or {}
    if r and not r.get("error"):
        rname = None
        for ent in r.get("entities",[]):
            vcard = ent.get("vcardArray",[[]])[1] if ent.get("vcardArray") else []
            for v in vcard:
                if v[0] == "fn": rname = v[3]; break
        if rname:
            lines.append(_row("ثبت‌کننده","Registrant", rname))
        for ev in r.get("events",[]):
            if ev.get("eventAction") == "last changed":
                lines.append(_row("آخرین تغییر","Last Changed", ev.get("eventDate","—")[:10]))
    if not g and not r and d.get("is_global"):
        lines.append(warn("  ⚠  داده‌ای از ارائه‌دهندگان دریافت نشد (آفلاین یا rate-limited)"))
    print_section("اطلاعات IP","IP Intelligence", lines)

def fmt_site(d: dict):
    h  = d.get("https") or {}
    h2 = d.get("http")  or {}
    tls = d.get("tls")  or {}
    dns = d.get("dns")  or {}
    rd  = d.get("rdap") or {}

    # HTTP/S
    if h.get("reachable"):
        status_color = GREEN if h["status"] < 400 else RED
        http_lines = [
            _row("وضعیت HTTPS","HTTPS Status", h["status"], status_color),
            _row("زمان پاسخ","Response Time", f"{h['ms']} ms", CYAN),
            _row("آدرس نهایی","Final URL",     h.get("final_url","—")),
            _row("سرور","Server",         h.get("server","—")),
        ]
        miss = h.get("missing_headers",[])
        if miss:
            http_lines.append(_row("هدرهای غایب","Missing Headers", ", ".join(miss), YELLOW))
        else:
            http_lines.append(success("  ✓  همه هدرهای امنیتی موجودند." if _LANG=="fa"
                                      else "  ✓  All security headers present."))
    elif h2.get("reachable"):
        http_lines = [
            warn("  ⚠  HTTPS در دسترس نیست — HTTP فعال است" if _LANG=="fa"
                 else "  ⚠  HTTPS unavailable — HTTP active"),
            _row("وضعیت HTTP","HTTP Status", h2["status"]),
        ]
    else:
        http_lines = [err("  ✗  سایت در دسترس نیست." if _LANG=="fa" else "  ✗  Unreachable.")]
    print_section("وضعیت HTTP","HTTP Check", http_lines)

    # TLS
    if tls.get("available"):
        days = tls.get("days_left")
        days_color = GREEN if days and days > 30 else (YELLOW if days and days > 7 else RED)
        tls_lines = [
            _row("نسخه TLS","TLS Version", tls.get("tls_version","—"), GREEN),
            _row("رمزنگاری","Cipher",      tls.get("cipher","—")),
            _row("انقضا","Expires",        tls.get("not_after","—")),
            _row("روزهای باقی","Days Left", days, days_color),
        ]
        subj = tls.get("subject",{})
        cn = subj.get("commonName") or subj.get("CN")
        if cn: tls_lines.append(_row("CN","CN", cn))
    else:
        tls_lines = [err(f"  ✗  TLS error: {tls.get('error','—')}")]
    print_section("گواهی TLS","TLS Certificate", tls_lines)

    # DNS
    dns_lines = []
    for rec in ("A","AAAA","MX","NS"):
        recs = [r["value"] for r in dns.get(rec,[])]
        if recs:
            dns_lines.append(_row(rec, rec, ", ".join(recs[:4])))
    if dns_lines:
        print_section("رکوردهای DNS","DNS Records", dns_lines)

    # RDAP
    if rd and not rd.get("error"):
        rd_lines = [
            _row("ثبت‌دهنده","Registrar",  rd.get("registrar","—")),
            _row("تاریخ ثبت","Registered", (rd.get("registered") or "—")[:10]),
            _row("تاریخ انقضا","Expires",  (rd.get("expires")    or "—")[:10]),
            _row("وضعیت","Status",         ", ".join(rd.get("status",[]))),
            _row("NS","Nameservers",        ", ".join(rd.get("nameservers",[])[:3])),
        ]
        print_section("اطلاعات دامنه","Domain Registration", rd_lines)

def fmt_ports(results: list[dict]):
    open_c   = sum(1 for r in results if r["state"]=="open")
    closed_c = sum(1 for r in results if r["state"]=="closed")
    filt_c   = sum(1 for r in results if r["state"]=="filtered")
    title = "نتیجه اسکن پورت" if _LANG=="fa" else "Port Scan Results"
    print(f"\n{_hr(title)}")
    for r in results:
        state = r["state"]
        if state == "open":
            icon, sc = success("●"), GREEN
        elif state == "closed":
            icon, sc = dim("○"), GRAY
        else:
            icon, sc = warn("◌"), YELLOW
        ms_s = f" {dim(str(r['ms'])+'ms')}" if r.get("ms") else ""
        print(f"  {icon} {c(str(r['port']), sc, True):<12} {c(r['service'], CYAN):<20} {c(state, sc)}{ms_s}")
    summary = (f"\n  {success(str(open_c)+' باز')}  {dim(str(closed_c)+' بسته')}  {warn(str(filt_c)+' فیلتر')}"
               if _LANG=="fa" else
               f"\n  {success(str(open_c)+' open')}  {dim(str(closed_c)+' closed')}  {warn(str(filt_c)+' filtered')}")
    print(summary)

# ══════════════════════════════════════════════════════════════════════════════
#  HISTORY
# ══════════════════════════════════════════════════════════════════════════════
_HISTORY: list[dict] = []

def _hist_add(cmd, query, summary):
    _HISTORY.insert(0, {"time": datetime.now().strftime("%H:%M:%S"),
                        "cmd": cmd, "query": query, "summary": summary})
    if len(_HISTORY) > 200:
        _HISTORY.pop()

# ══════════════════════════════════════════════════════════════════════════════
#  COMMAND HANDLERS
# ══════════════════════════════════════════════════════════════════════════════
def _need(args, n, usage):
    if len(args) < n:
        raise ValueError(f"{'استفاده' if _LANG=='fa' else 'Usage'}: {usage}")

# ── help ──────────────────────────────────────────────────────────────────────
def cmd_help(args):
    if _LANG == "fa":
        rows = [
            ("myip",       "نمایش IP عمومی شما"),
            ("ip <آدرس>",  "اطلاعات کامل یک آدرس IP"),
            ("site <دامنه>","بررسی کامل سایت (HTTP/TLS/DNS/WHOIS)"),
            ("dns <هاست> [نوع]","رکوردهای DNS"),
            ("whois <دامنه>","اطلاعات ثبت دامنه"),
            ("sub <دامنه>","اسکن زیردامنه"),
            ("ping <هاست> [پورت] [تعداد]","تأخیر TCP"),
            ("ports <هاست> <پورت‌ها>","اسکن پورت (فقط شبکه محلی)"),
            ("smap <IP>",  "اطلاعات غیرفعال Shodan"),
            ("ifaces",     "کارت‌های شبکه"),
            ("conns",      "اتصال‌های فعال"),
            ("drives",     "دیسک‌ها"),
            ("sysinfo",    "اطلاعات سیستم"),
            ("subnet <CIDR>","حساب سابنت"),
            ("hash <متن>", "MD5/SHA256/SHA512"),
            ("b64 <متن>",  "Base64 رمزگذاری"),
            ("b64d <متن>", "Base64 رمزگشایی"),
            ("history [n]","تاریخچه دستورات"),
            ("clear",      "پاک‌کردن صفحه"),
            ("lang en/fa", "تغییر زبان"),
            ("exit",       "خروج"),
        ]
        print(f"\n{_hr('دستورات نکسورا')}")
        for cmd, desc in rows:
            print(f"  {c(cmd, CYAN, True):<35} {dim(desc)}")
    else:
        rows = [
            ("myip",              "Show your public IP"),
            ("ip <address>",      "Full IP intelligence (geo, ISP, RDAP)"),
            ("site <domain>",     "Full site check (HTTP/TLS/DNS/WHOIS)"),
            ("dns <host> [type]", "DNS records (A/AAAA/MX/NS/TXT/CNAME)"),
            ("whois <domain>",    "Domain registration info"),
            ("sub <domain>",      "Subdomain scan (12 common prefixes)"),
            ("ping <host> [port] [count]", "TCP connect latency"),
            ("ports <host> <list>","TCP port scan (private hosts only)"),
            ("smap <ip>",         "Passive Shodan InternetDB lookup"),
            ("ifaces",            "Network adapters"),
            ("conns",             "Active connections"),
            ("drives",            "Disk usage"),
            ("sysinfo",           "OS / CPU / RAM / uptime"),
            ("subnet <CIDR>",     "Subnet calculator"),
            ("hash <text>",       "MD5 / SHA1 / SHA256 / SHA512"),
            ("b64 <text>",        "Base64 encode"),
            ("b64d <text>",       "Base64 decode"),
            ("history [n]",       "Command history"),
            ("clear",             "Clear screen"),
            ("lang fa/en",        "Switch language"),
            ("exit",              "Exit NEXORA CMD"),
        ]
        print(f"\n{_hr('NEXORA CMD Commands')}")
        for cmd, desc in rows:
            print(f"  {c(cmd, CYAN, True):<38} {dim(desc)}")
    print()

# ── lang ──────────────────────────────────────────────────────────────────────
def cmd_lang(args):
    global _LANG
    _need(args, 1, "lang fa | lang en")
    l = args[0].lower()
    if l not in ("fa","en"):
        raise ValueError("lang fa  یا  lang en")
    _LANG = l
    msg = "زبان به فارسی تغییر یافت ✓" if _LANG=="fa" else "Language switched to English ✓"
    print(success(f"\n  {msg}\n"))

# ── myip ──────────────────────────────────────────────────────────────────────
def cmd_myip(args):
    msg = "در حال تشخیص IP عمومی…" if _LANG=="fa" else "Detecting public IP…"
    with Spinner(msg):
        ip = my_public_ip()
    if ip:
        label = "IP عمومی شما" if _LANG=="fa" else "Your Public IP"
        print(f"\n  {c(label+':', CYAN, True)} {c(ip, GREEN, True)}\n")
        _hist_add("myip","",ip)
    else:
        print(err("\n  ✗  آفلاین هستید یا سرویس در دسترس نیست.\n" if _LANG=="fa"
                  else "\n  ✗  Offline or service unavailable.\n"))

# ── ip ────────────────────────────────────────────────────────────────────────
def cmd_ip(args):
    _need(args, 1, "ip <address>")
    target = args[0]
    msg = f"در حال دریافت اطلاعات {target}…" if _LANG=="fa" else f"Fetching intel for {target}…"
    with Spinner(msg):
        d = ip_intel(target)
    fmt_ip(d)
    _hist_add("ip", target, d.get("classification",""))
    print()

# ── site ──────────────────────────────────────────────────────────────────────
def cmd_site(args):
    _need(args, 1, "site <domain>")
    domain = args[0]
    msg = f"در حال بررسی {domain}…" if _LANG=="fa" else f"Analyzing {domain}…"
    with Spinner(msg):
        d = full_site(domain)
    h = d.get("https") or {}
    print(f"\n  {c(domain, MAGENTA, True)}  {dim('·')}  {c(str(h.get('status','—')), GREEN if h.get('status',0)<400 else RED)}")
    fmt_site(d)
    _hist_add("site", domain, str(h.get("status","—")))
    print()

# ── dns ───────────────────────────────────────────────────────────────────────
def cmd_dns(args):
    _need(args, 1, "dns <host> [type]")
    host = args[0]
    types = [args[1].upper()] if len(args) > 1 else ["A","AAAA","MX","NS","TXT","CNAME","SOA"]
    msg = f"بررسی DNS {host}…" if _LANG=="fa" else f"Querying DNS for {host}…"
    with Spinner(msg):
        rows = []
        for t in types:
            for r in dns_query(host, t):
                rows.append((t, r["value"], r.get("ttl")))
    title = f"رکوردهای DNS — {host}" if _LANG=="fa" else f"DNS Records — {host}"
    print(f"\n{_hr(title)}")
    if not rows:
        print(warn("  رکوردی پیدا نشد." if _LANG=="fa" else "  No records found."))
    for rtype, val, ttl in rows:
        ttl_s = dim(f" (ttl {ttl})") if ttl else ""
        print(f"  {c(rtype, CYAN, True):<10} {val}{ttl_s}")
    _hist_add("dns", host, f"{len(rows)} records")
    print()

# ── whois ─────────────────────────────────────────────────────────────────────
def cmd_whois(args):
    _need(args, 1, "whois <domain>")
    domain = args[0]
    with Spinner(f"{'بررسی RDAP' if _LANG=='fa' else 'Fetching RDAP'} {domain}…"):
        d = rdap_domain(domain)
    if d.get("error"):
        print(err(f"\n  ✗  {d['error']}\n"))
        return
    lines = [
        _row("دامنه","Domain",     d.get("domain","—")),
        _row("ثبت‌دهنده","Registrar",   d.get("registrar","—")),
        _row("تاریخ ثبت","Registered",  (d.get("registered") or "—")[:10]),
        _row("تاریخ انقضا","Expires",   (d.get("expires")    or "—")[:10]),
        _row("وضعیت","Status",          ", ".join(d.get("status",[]))),
        _row("نیم‌سرورها","Nameservers", ", ".join(d.get("nameservers",[])[:4])),
    ]
    print_section("اطلاعات WHOIS","WHOIS / RDAP", lines)
    _hist_add("whois", domain, d.get("registrar",""))
    print()

# ── sub ───────────────────────────────────────────────────────────────────────
def cmd_sub(args):
    _need(args, 1, "sub <domain>")
    domain = args[0]
    with Spinner(f"{'اسکن زیردامنه' if _LANG=='fa' else 'Scanning subdomains for'} {domain}…"):
        found = subdomain_scan(domain)
    title = f"زیردامنه‌های {domain}" if _LANG=="fa" else f"Subdomains — {domain}"
    print(f"\n{_hr(title)}")
    if not found:
        print(dim("  هیچ زیردامنه‌ای پیدا نشد." if _LANG=="fa" else "  None found."))
    for name, addrs in found.items():
        print(f"  {success('●')} {c(name, CYAN):<40} {', '.join(addrs)}")
    _hist_add("sub", domain, f"{len(found)} found")
    print()

# ── ping ──────────────────────────────────────────────────────────────────────
def cmd_ping(args):
    _need(args, 1, "ping <host> [port] [count]")
    host  = args[0]
    port  = int(args[1]) if len(args) > 1 else 443
    count = int(args[2]) if len(args) > 2 else 4
    msg = f"{'پینگ TCP به' if _LANG=='fa' else 'TCP ping to'} {host}:{port}…"
    with Spinner(msg):
        r = tcp_ping(host, port, count)
    if r.get("error"):
        print(err(f"\n  ✗  {r['error']}\n")); return
    loss_color = GREEN if r["loss_pct"] == 0 else (YELLOW if r["loss_pct"] < 50 else RED)
    lines = [
        _row("هاست","Host",     r["host"]),
        _row("پورت","Port",     r["port"]),
        _row("ارسال/دریافت","Sent/Received", f"{r['received']}/{r['sent']}"),
        _row("افت بسته","Packet Loss", f"{r['loss_pct']}%", loss_color),
    ]
    if r["avg"] is not None:
        lines += [
            _row("کمترین","Min",   f"{r['min']} ms", GREEN),
            _row("میانگین","Avg",  f"{r['avg']} ms", CYAN),
            _row("بیشترین","Max",  f"{r['max']} ms", YELLOW),
        ]
    print_section("نتیجه TCP Ping","TCP Ping Result", lines)
    _hist_add("ping", f"{host}:{port}", f"{r['loss_pct']}% loss")
    print()

# ── ports ─────────────────────────────────────────────────────────────────────
def cmd_ports(args):
    _need(args, 2, "ports <host> <80,443,22-25>")
    host = args[0]
    ports = parse_ports(args[1])
    msg = f"{'اسکن پورت' if _LANG=='fa' else 'Scanning ports on'} {host} ({len(ports)} ports)…"
    with Spinner(msg):
        try:
            results = port_scan(host, ports)
        except PermissionError as e:
            print(err(f"\n  ✗  {e}\n")); return
        except ValueError as e:
            print(err(f"\n  ✗  {e}\n")); return
    fmt_ports(results)
    open_c = sum(1 for r in results if r["state"]=="open")
    _hist_add("ports", f"{host} {args[1]}", f"{open_c} open")
    print()

# ── smap ──────────────────────────────────────────────────────────────────────
def cmd_smap(args):
    _need(args, 1, "smap <ip>")
    ip = args[0]
    with Spinner(f"Shodan InternetDB ← {ip}…"):
        try:
            d = passive_smap(ip)
        except ValueError as e:
            print(err(f"\n  ✗  {e}\n")); return
    if d.get("status") in ("no_data","not_found"):
        print(warn(f"\n  ⚠  داده‌ای در Shodan یافت نشد برای {ip}\n" if _LANG=="fa"
                   else f"\n  ⚠  No Shodan data for {ip}\n")); return
    title = f"Shodan InternetDB — {ip}"
    print(f"\n{_hr(title)}")
    ports = d.get("ports",[])
    vulns = d.get("vulns",[])
    cpes  = d.get("cpes",[])
    tags  = d.get("tags",[])
    hosts = d.get("hostnames",[])
    if ports:
        p_str = ", ".join(str(p) for p in sorted(ports))
        print(_row("پورت‌های باز","Open Ports", p_str, GREEN))
    if hosts:
        print(_row("هاست‌نیم","Hostnames", ", ".join(hosts[:5])))
    if cpes:
        for cpe in cpes[:5]:
            print(f"  {dim('CPE')} {c(cpe, CYAN)}")
    if vulns:
        print(f"\n  {c('CVEهای گزارش‌شده:' if _LANG=='fa' else 'Reported CVEs:', YELLOW, True)}")
        for v in vulns[:10]:
            print(f"    {c('⚡', RED)} {c(v, RED, True)}")
    if tags:
        print(_row("برچسب‌ها","Tags", ", ".join(tags)))
    print(dim(f"\n  ⓘ  {d.get('note','')}"))
    _hist_add("smap", ip, f"{len(ports)} ports, {len(vulns)} CVEs")
    print()

# ── ifaces ────────────────────────────────────────────────────────────────────
def cmd_ifaces(args):
    rows = net_interfaces()
    if not rows:
        print(warn("  psutil نصب نیست. دستور: pip install psutil" if _LANG=="fa"
                   else "  psutil not installed. Run: pip install psutil")); return
    title = "کارت‌های شبکه" if _LANG=="fa" else "Network Interfaces"
    print(f"\n{_hr(title)}")
    for r in rows:
        state = success("▲ up") if r["up"] else err("▼ down")
        speed = dim(f" {r['speed']} Mbps") if r.get("speed") else ""
        print(f"  {state} {c(r['name'], CYAN, True):<26} {c(r['ip'], WHITE):<18} {dim(r['mac'])}{speed}")
    print()

# ── conns ─────────────────────────────────────────────────────────────────────
def cmd_conns(args):
    rows = net_connections(50)
    if not rows:
        if not HAS_PSUTIL:
            print(warn("  psutil نصب نیست." if _LANG=="fa" else "  psutil not installed.")); return
        print(dim("  اتصال فعالی یافت نشد." if _LANG=="fa" else "  No active connections.")); return
    title = "اتصال‌های فعال" if _LANG=="fa" else "Active Connections"
    print(f"\n{_hr(title)}")
    print(f"  {c('Process', GRAY):<20} {c('Local', GRAY):<24} {c('Remote', GRAY):<26} {c('Status', GRAY)}")
    print(f"  {GRAY}{'─'*20} {'─'*24} {'─'*26} {'─'*14}{R}")
    for r in rows:
        sc = GREEN if r["status"]=="ESTABLISHED" else (YELLOW if r["status"]=="TIME_WAIT" else GRAY)
        print(f"  {c(r['proc'], WHITE):<20} {dim(r['local']):<24} {c(r['remote'], CYAN):<26} {c(r['status'], sc)}")
    print()

# ── drives ────────────────────────────────────────────────────────────────────
def cmd_drives(args):
    rows = drives_info()
    gb = 1024**3
    title = "دیسک‌ها" if _LANG=="fa" else "Drives"
    print(f"\n{_hr(title)}")
    for r in rows:
        pct = round(r["used"]/r["total"]*100) if r["total"] else 0
        bar_len = 30
        filled  = int(bar_len * pct / 100)
        bar_color = GREEN if pct < 70 else (YELLOW if pct < 90 else RED)
        bar = c("█"*filled, bar_color) + dim("░"*(bar_len-filled))
        print(f"  {c(r['name'], CYAN, True):<16} {bar} {c(str(pct)+'%', bar_color)} "
              f"  {dim(str(r['free']//gb)+'GB free / '+str(r['total']//gb)+'GB total')}")
    print()

# ── sysinfo ───────────────────────────────────────────────────────────────────
def cmd_sysinfo(args):
    d = sysinfo()
    title = "اطلاعات سیستم" if _LANG=="fa" else "System Information"
    lines = [
        _row("سیستم‌عامل","OS",         d["os"]),
        _row("نسخه","Version",           d["version"]),
        _row("نام ماشین","Machine",      d["machine"]),
        _row("معماری","Architecture",    d["arch"]),
        _row("Python","Python",          d["python"]),
    ]
    if "cpu_load" in d:
        cpu_color = GREEN if d["cpu_load"]<60 else (YELLOW if d["cpu_load"]<85 else RED)
        ram_color = GREEN if d["ram_pct"]<60 else (YELLOW if d["ram_pct"]<85 else RED)
        lines += [
            _row("هسته/رشته CPU","CPU Cores/Threads", f"{d['cpu_cores']} / {d['cpu_threads']}"),
            _row("بار CPU","CPU Load",    f"{d['cpu_load']}%", cpu_color),
            _row("RAM","RAM", f"{d['ram_used']} / {d['ram_total']} GB  ({d['ram_pct']}%)", ram_color),
            _row("آپتایم","Uptime",       f"{d['uptime_h']} h"),
        ]
    print_section(title, title, lines)
    print()

# ── subnet ────────────────────────────────────────────────────────────────────
def cmd_subnet(args):
    _need(args, 1, "subnet <CIDR>  مثال: 192.168.1.0/24")
    try:
        d = subnet_calc(args[0])
    except ValueError as e:
        print(err(f"\n  ✗  {e}\n")); return
    lines = [
        _row("شبکه","Network",        d["network"]),
        _row("برودکست","Broadcast",   d["broadcast"]),
        _row("ماسک","Netmask",        d["netmask"]),
        _row("وایلدکارد","Wildcard",  d["wildcard"]),
        _row("پیشوند","Prefix",       f"/{d['prefix']}"),
        _row("تعداد هاست","Hosts",    f"{d['hosts']:,}"),
        _row("اول","First Host",      d["first"]),
        _row("آخر","Last Host",       d["last"]),
        _row("نسخه","IP Version",     f"IPv{d['version']}"),
    ]
    print_section("حساب سابنت","Subnet Calculator", lines)
    print()

# ── hash ──────────────────────────────────────────────────────────────────────
def cmd_hash(args):
    _need(args, 1, "hash <text>")
    text = " ".join(args)
    d = hash_text(text)
    title = f"هش — {text[:30]}" if _LANG=="fa" else f"Hash — {text[:30]}"
    lines = [
        _row("MD5","MD5",        d["md5"],    CYAN),
        _row("SHA-1","SHA-1",    d["sha1"],   CYAN),
        _row("SHA-256","SHA-256",d["sha256"], GREEN),
        _row("SHA-512","SHA-512",d["sha512"], MAGENTA),
    ]
    print_section(title, title, lines)
    print()

# ── b64 / b64d ────────────────────────────────────────────────────────────────
def cmd_b64(args):
    _need(args, 1, "b64 <text>")
    text = " ".join(args)
    result = b64_encode(text)
    print(f"\n  {c('Base64:', CYAN, True)} {c(result, GREEN)}\n")

def cmd_b64d(args):
    _need(args, 1, "b64d <encoded>")
    text = " ".join(args)
    try:
        result = b64_decode(text)
        print(f"\n  {c('Decoded:', CYAN, True)} {c(result, GREEN)}\n")
    except Exception as e:
        print(err(f"\n  ✗  خطا در رمزگشایی: {e}\n"))

# ── history ───────────────────────────────────────────────────────────────────
def cmd_history(args):
    n = int(args[0]) if args else 15
    rows = _HISTORY[:n]
    title = f"آخرین {n} دستور" if _LANG=="fa" else f"Last {n} Commands"
    print(f"\n{_hr(title)}")
    if not rows:
        print(dim("  تاریخچه خالی است." if _LANG=="fa" else "  History is empty."))
    for r in rows:
        print(f"  {dim(r['time'])}  {c(r['cmd'], CYAN, True):<12} {c(r['query'], WHITE):<30} {dim(r['summary'])}")
    print()

# ── clear ─────────────────────────────────────────────────────────────────────
def cmd_clear(args):
    os.system("cls" if os.name == "nt" else "clear")
    print_banner()

# ══════════════════════════════════════════════════════════════════════════════
#  COMMAND DISPATCH TABLE
# ══════════════════════════════════════════════════════════════════════════════
DISPATCH = {
    "help":    cmd_help,
    "?":       cmd_help,
    "راهنما":  cmd_help,
    "myip":    cmd_myip,
    "ip":      cmd_ip,
    "site":    cmd_site,
    "dns":     cmd_dns,
    "whois":   cmd_whois,
    "sub":     cmd_sub,
    "ping":    cmd_ping,
    "ports":   cmd_ports,
    "smap":    cmd_smap,
    "ifaces":  cmd_ifaces,
    "conns":   cmd_conns,
    "drives":  cmd_drives,
    "sysinfo": cmd_sysinfo,
    "subnet":  cmd_subnet,
    "hash":    cmd_hash,
    "b64":     cmd_b64,
    "b64d":    cmd_b64d,
    "history": cmd_history,
    "clear":   cmd_clear,
    "lang":    cmd_lang,
    # Farsi aliases
    "آی‌پی":        cmd_ip,
    "سایت":          cmd_site,
    "دی‌ان‌اس":     cmd_dns,
    "پینگ":          cmd_ping,
    "پورت":          cmd_ports,
    "سیستم":         cmd_sysinfo,
    "درایو":         cmd_drives,
    "تاریخچه":       cmd_history,
    "زیرشبکه":       cmd_subnet,
    "پاک":           cmd_clear,
}

# ══════════════════════════════════════════════════════════════════════════════
#  PROMPT
# ══════════════════════════════════════════════════════════════════════════════
def prompt() -> str:
    t = datetime.now().strftime("%H:%M")
    arrow = "❯"
    if _LANG == "fa":
        return f"\n{GRAY}[{t}]{R} {MAGENTA}{B}نکسورا{R} {CYAN}{arrow}{R} "
    return f"\n{GRAY}[{t}]{R} {MAGENTA}{B}NEXORA{R} {CYAN}{arrow}{R} "

# ══════════════════════════════════════════════════════════════════════════════
#  MAIN LOOP
# ══════════════════════════════════════════════════════════════════════════════
def main():
    global _LANG
    # Auto-detect language from system locale
    import locale
    try:
        loc = locale.getlocale()[0] or ""
    except Exception:
        loc = ""
    if loc.startswith("fa") or loc.startswith("ar"):
        _LANG = "fa"

    print_banner()

    # Startup dependency check
    missing = []
    if not HAS_DNS:      missing.append("dnspython")
    if not HAS_PSUTIL:   missing.append("psutil")
    if not HAS_REQUESTS: missing.append("requests")
    if missing:
        note = "برای قابلیت‌های بیشتر نصب کنید" if _LANG=="fa" else "Install for full features"
        print(warn(f"  ⚠  {note}: pip install {' '.join(missing)}\n"))

    while True:
        try:
            line = input(prompt()).strip()
        except EOFError:
            # stdin closed (pipe ended). If running in a real terminal, re-open console.
            if os.name == "nt":
                try:
                    sys.stdin = open("CON:", "r", encoding="utf-8", errors="replace")
                    line = input(prompt()).strip()
                except Exception:
                    print(f"\n{dim('  خروج…' if _LANG=='fa' else '  Exiting…')}")
                    break
            else:
                print(f"\n{dim('  خروج…' if _LANG=='fa' else '  Exiting…')}")
                break
        except KeyboardInterrupt:
            print(f"\n{dim('  خروج…' if _LANG=='fa' else '  Exiting…')}")
            break

        if not line:
            continue

        # Tokenize (handle quotes)
        try:
            import shlex
            parts = shlex.split(line)
        except ValueError:
            parts = line.split()

        if not parts:
            continue

        cmd = parts[0].lower().strip('\ufeff\r\n\t ')
        args = parts[1:]

        if cmd in ("exit", "quit", "q", "bye", "خروج"):
            print(success(f"\n  {'خداحافظ!' if _LANG=='fa' else 'Goodbye!'}  🌐\n"))
            break

        handler = DISPATCH.get(cmd)
        if handler is None:
            suggestions = [k for k in DISPATCH if k.startswith(cmd[:2]) and len(k) > 1][:3]
            msg = f"دستور '{cmd}' ناشناخته است." if _LANG=="fa" else f"Unknown command '{cmd}'."
            if suggestions:
                s = "منظورت بود:" if _LANG=="fa" else "Did you mean:"
                msg += f"  {dim(s)} {', '.join(c(x,CYAN) for x in suggestions)}"
            print(err(f"\n  ✗  {msg}"))
            print(dim(f"  {'دستور' if _LANG=='fa' else 'Type'} {bold('help')} "
                      f"{'را بزنید.' if _LANG=='fa' else 'for all commands.'}\n"))
            continue

        try:
            handler(args)
        except (ValueError, TypeError) as e:
            print(err(f"\n  ✗  {e}\n"))
        except KeyboardInterrupt:
            print(warn(f"\n  {'لغو شد.' if _LANG=='fa' else 'Cancelled.'}\n"))
        except Exception as e:
            print(err(f"\n  ✗  {'خطای غیرمنتظره' if _LANG=='fa' else 'Unexpected error'}: {e}\n"))


if __name__ == "__main__":
    main()
