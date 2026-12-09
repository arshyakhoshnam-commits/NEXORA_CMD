# NEXORA CMD

**A bilingual Windows-friendly command-line toolkit for network diagnostics and everyday system utilities.**

**ابزار خط فرمان دوزبانه برای بررسی شبکه و ابزارهای روزمرهٔ سیستم، با پشتیبانی از ویندوز.**

![NEXORA CMD running in a terminal](assets/nexora-terminal.svg)

English instructions are followed by فارسی below. The showcase image is rendered from the application's actual terminal output.

## Features

- Inspect public IP information, DNS records, domain registration (RDAP), HTTP headers, and TLS certificates.
- Check TCP reachability and latency; inspect local network interfaces, active connections, disks, and system resources.
- Calculate subnets, create text hashes, and encode/decode Base64.
- Switch between English and Persian with `lang en` / `lang fa`.
- Scan up to 128 ports per run on **local/private IP addresses only**. Public-address port scans are blocked.

## Requirements

- Python 3.10 or newer
- Windows: use `START.bat` (it installs the listed dependencies when needed)
- Other platforms: install dependencies with `python -m pip install -r requirements.txt`

The application has fallbacks for some optional packages, but installing the requirements enables the full feature set.

## Quick start (Windows)

1. Download and extract this repository.
2. Double-click `START.bat`, or open a terminal in the project folder and run:

   ```powershell
   python -m pip install -r requirements.txt
   python nexora_cmd.py
   ```

3. Type `help` to see the available commands. Use `lang fa` for Persian or `lang en` for English.

## Tutorial and examples

Commands are entered at the NEXORA prompt. Quote text that contains spaces.

```text
help
lang en
myip
ip 8.8.8.8
site example.com
dns example.com MX
ping example.com 443 4
subnet 192.168.1.0/24
hash "hello world"
ports 127.0.0.1 22,80,443
history
exit
```

`ports` accepts comma-separated ports and ranges, for example `ports 192.168.1.1 22,80,8000-8002`. It is limited to loopback, private, and link-local addresses. Only scan devices and networks you own or have permission to assess.

### Command reference

| Command | Purpose |
| --- | --- |
| `myip` | Show the current public IP |
| `ip <address>` | Public IP details and reverse DNS |
| `site <domain>` | HTTP, TLS, DNS, and registration checks |
| `dns <host> [type]` | Query DNS records |
| `whois <domain>` | Look up domain registration data via RDAP |
| `sub <domain>` | Check a small set of common subdomain names |
| `ping <host> [port] [count]` | Measure TCP connection latency (1–10 attempts) |
| `ports <host> <ports>` | Check ports on a local/private address only (up to 128) |
| `smap <public-ip>` | Read passive Shodan InternetDB data; this is not a live scan |
| `ifaces`, `conns`, `drives`, `sysinfo` | Show local system and network information |
| `subnet <CIDR>` | Calculate subnet details |
| `hash <text>`, `b64 <text>`, `b64d <text>` | Text utilities |
| `history [n]`, `clear`, `lang fa/en`, `exit` | Session and language controls |

## Network and privacy notes

- `ports` is intentionally restricted to local, private, and link-local addresses; NEXORA does not provide public-target port scanning.
- `ip`, `myip`, `site`, `dns`, `whois`, `sub`, and `smap` may contact public services or DNS resolvers. Do not enter sensitive values.
- `smap` returns previously collected InternetDB data; it does not probe the target.
- Hashing is not encryption. Base64 is an encoding and does not protect secrets.
- Use the software only on systems and networks you own or are explicitly authorized to assess.

## Development and tests

```powershell
python -m unittest -v
python -m py_compile nexora_cmd.py
```

## مشارکت و مجوز

این پروژه با مجوز MIT منتشر شده است. برای گزارش مشکل یا پیشنهاد تغییر، یک Issue باز کنید یا Pull Request بفرستید. لطفاً هنگام بررسی شبکه فقط از سامانه‌هایی استفاده کنید که مالک آن هستید یا اجازهٔ بررسی‌شان را دارید.

---

## معرفی فارسی

**NEXORA CMD** یک ابزار خط فرمان دوزبانه برای عیب‌یابی شبکه و مشاهدهٔ اطلاعات سیستم است. برنامه با Python 3.10 یا جدیدتر اجرا می‌شود و در ویندوز می‌توانید آن را با `START.bat` راه‌اندازی کنید.

### راه‌اندازی

در ویندوز، فایل `START.bat` را اجرا کنید. در سیستم‌عامل‌های دیگر یا برای نصب دستی:

```powershell
python -m pip install -r requirements.txt
python nexora_cmd.py
```

پس از اجرا، `help` فهرست دستورها را نشان می‌دهد. برای تغییر زبان از `lang fa` یا `lang en` استفاده کنید.

### نمونهٔ استفاده

```text
lang fa
آی‌پی 8.8.8.8
سایت example.com
دی‌ان‌اس example.com MX
پینگ example.com 443 4
زیرشبکه 192.168.1.0/24
پورت 127.0.0.1 22,80,443
تاریخچه
خروج
```

برای محاسبهٔ شبکه از دستور انگلیسی `subnet 192.168.1.0/24` استفاده کنید. دستور `ports` فقط آدرس‌های محلی و خصوصی را می‌پذیرد و در هر اجرا حداکثر ۱۲۸ پورت را بررسی می‌کند. فقط شبکه‌ها و دستگاه‌هایی را بررسی کنید که مالک آن هستید یا مجوز صریح دارید.

### حریم خصوصی و نکات

برخی دستورها برای دریافت اطلاعات عمومی به DNS یا سرویس‌هایی مانند ipify، ipwho.is، RDAP و Shodan InternetDB متصل می‌شوند؛ بنابراین از وارد کردن داده‌های حساس خودداری کنید. دستور `smap` فقط داده‌های ذخیره‌شده را می‌خواند و اسکن زنده انجام نمی‌دهد. هش‌کردن رمزنگاری نیست و Base64 نیز از اطلاعات محافظت نمی‌کند.

پروژه با مجوز آزاد MIT منتشر شده است. تصویر بالا از خروجی واقعی برنامه در ترمینال ساخته شده و رابط کاربری جداگانه‌ای را شبیه‌سازی نمی‌کند.

## License

MIT — see [LICENSE](LICENSE).
