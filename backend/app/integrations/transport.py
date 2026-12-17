import ipaddress
import json
import socket
from urllib.parse import urlencode, urlsplit

import urllib3

from app.engine.context.values import MAX_BYTES, Failure, Transient


def public_address(host, port):
    try:
        addresses = [
            ipaddress.ip_address(row[4][0])
            for row in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        ]
    except (OSError, UnicodeError):
        raise Failure("Cannot resolve destination.") from None
    # Restrict initial connector to public IPv4 to exclude IPv6 transition mechanisms.
    if not addresses or any(
        not ip.is_global
        or str(ip) == "168.63.129.16"
        or ip.is_multicast
        or ip.is_reserved
        or ip.version == 6
        and (ip.ipv4_mapped or ip.sixtofour or ip.teredo)
        for ip in addresses
    ):
        raise Failure("Destination is not public.")
    for ip in addresses:
        if ip.version == 4:
            return str(ip)
    raise Failure("A public IPv4 address is required.")


def request(url, method, timeout, headers=None, query=None, body=None):
    try:
        parsed = urlsplit(url)
        secure = parsed.scheme == "https"
        port = 443 if secure else 80
        if (
            parsed.scheme not in ("http", "https")
            or parsed.username is not None
            or parsed.port not in (None, port)
            or not parsed.hostname
            or "\\" in url
            or parsed.fragment
        ):
            raise Failure("Use a public HTTP(S) URL on its standard port.")
        host = parsed.hostname.encode("idna").decode("ascii")
        if any(c not in "abcdefghijklmnopqrstuvwxyz0123456789.-" for c in host):
            raise Failure("Invalid host.")
        ip = public_address(host, port)
        path = parsed.path or "/"
        if path.startswith("//"):
            raise Failure("Invalid URL path.")
        params = "&".join(filter(None, [parsed.query, urlencode(query or {})]))
        if params:
            path += "?" + params
        # Connect directly to the checked address. Verify TLS and send Host using the original name.
        pool = (
            urllib3.HTTPSConnectionPool(
                ip,
                port,
                server_hostname=host,
                assert_hostname=host,
                cert_reqs="CERT_REQUIRED",
            )
            if secure
            else urllib3.HTTPConnectionPool(ip, port)
        )
        with pool:
            response = pool.urlopen(
                method,
                path,
                headers={
                    **(headers or {}),
                    "Host": host,
                    "Accept-Encoding": "identity",
                },
                body=json.dumps(body).encode() if body is not None else None,
                redirect=False,
                retries=False,
                preload_content=False,
                timeout=urllib3.Timeout(total=timeout),
            )
            try:
                if response.headers.get("Content-Encoding", "identity") != "identity":
                    raise Failure("Compressed responses are unsupported.")
                raw = response.read(MAX_BYTES + 1, decode_content=False)
                if len(raw) > MAX_BYTES:
                    raise Failure("Response too large.")
                if method == "GET" and response.status in (429, 502, 503, 504):
                    raise Transient("Temporary HTTP error.")
                try:
                    content = json.loads(raw) if raw else None
                except (ValueError, UnicodeError):
                    content = raw.decode(errors="replace")
                return dict(status=response.status, body=content)
            finally:
                response.close()
    except (urllib3.exceptions.TimeoutError, urllib3.exceptions.ProtocolError):
        raise (Transient if method == "GET" else Failure)(
            "Connection interrupted."
        ) from None
    except (ValueError, OSError, urllib3.exceptions.HTTPError):
        raise Failure("HTTP connection failed.") from None
