"""Collect: a public page becomes a capture, with its address, its date and its fingerprint.

A capture is a small JSON file. Any other crawler can write the same one and skip this module.
"""
from datetime import datetime, timezone
from html.parser import HTMLParser
import re
import time
from urllib import error, request, robotparser
from urllib.parse import urlsplit

from .evidence import digest

AGENT = "CivicOntology/0.4"
REUSE = ("text", "facts", "none")  # what the publisher lets us show: the text, our facts only, or nothing


class Refused(Exception):
    """The site said no, or did not answer. The previous capture stays."""


def capture(id, url, text, scope, captured_at, title="", updated_at=""):
    if not re.fullmatch(r"[\w.-]+", id) or not text.strip():
        raise ValueError(f"A capture needs a simple name and a text: {id}")
    return {"id": id, "scope": scope, "url": url, "title": title, "captured_at": captured_at, **({"updated_at": updated_at} if updated_at else {}), "sha256": digest(text), "text": text}


def save(folder, new):
    """Write a capture. Returns "new", "same" or "changed". Git keeps the previous text.

    A text goes in the repository only when sources.json says that its publisher lets us show it. Otherwise it stays in local/, out of Git.
    """
    open_text = folder.sources.get(new["id"], {}).get("reuse") == "text"
    path = f"{'' if open_text else 'local/'}captures/{new['id']}.json"
    before = folder.read(path)
    folder.write(path, new)
    return "new" if not before else "same" if before["sha256"] == new["sha256"] else "changed"


class _Text(HTMLParser):
    """The readable text of a page: headings, paragraphs, lists and table rows, without menus."""
    SKIP = {"script", "style", "nav", "header", "footer", "aside", "form", "noscript", "svg", "template", "button"}
    BLOCK = {"p", "div", "section", "article", "main", "ul", "ol", "table", "tr", "br", "dt", "dd", "blockquote", "figcaption"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip, self.title, self.in_title = [], [], "", False

    def handle_starttag(self, tag, attrs):
        if self.skip or tag in self.SKIP:
            if tag in self.SKIP:
                self.skip.append(tag)
        elif tag == "title":
            self.in_title = True
        elif re.fullmatch(r"h[1-6]", tag):
            self.out.append(f"\n\n{'#' * int(tag[1])} ")
        elif tag == "li":
            self.out.append("\n- ")
        elif tag in ("td", "th"):
            self.out.append(" | ")
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.pop()
        elif tag == "title":
            self.in_title = False
        elif tag in self.BLOCK or re.fullmatch(r"h[1-6]", tag):
            self.out.append("\n")

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        elif not self.skip:
            self.out.append(re.sub(r"\s+", " ", data))


def page(html):
    """HTML to (title, text). The main element is preferred when the page has one."""
    main = re.search(r"<(main|article)\b.*?</\1\s*>", html, re.S | re.I)
    whole, body = _Text(), _Text()
    whole.feed(html)
    body.feed(main[0] if main else html)
    lines = [re.sub(r" +", " ", line).strip() for line in "".join(body.out).split("\n")]
    return whole.title.strip(), re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


class _SameHost(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).netloc != urlsplit(req.full_url).netloc:
            raise Refused(f"moved to another site: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Reader:
    """Reads pages one at a time. It obeys robots.txt, waits between requests and stops when a site refuses."""

    def __init__(self, delay=5, agent=AGENT, limit=5_000_000):
        self.delay, self.agent, self.limit, self.robots, self.last, self.closed = delay, agent, limit, {}, {}, {}
        self.opener = request.build_opener(_SameHost)

    def _get(self, url):
        host = urlsplit(url).netloc
        wait = self.last.get(host, 0) + self.delay_for(host) - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        try:
            with self.opener.open(request.Request(url, headers={"User-Agent": self.agent}), timeout=30) as answer:
                raw = answer.read(self.limit + 1)
                if len(raw) > self.limit:
                    raise Refused("too large")
                return answer.headers.get_content_type(), raw.decode(answer.headers.get_content_charset() or "utf-8", "replace")
        finally:
            self.last[host] = time.monotonic()

    def delay_for(self, host):
        rules = self.robots.get(host)
        return max(self.delay, float((rules and rules.crawl_delay(self.agent)) or 0))

    def allowed(self, url):
        parts = urlsplit(url)
        if parts.netloc not in self.robots:
            rules = robotparser.RobotFileParser()
            try:
                rules.parse(self._get(f"{parts.scheme}://{parts.netloc}/robots.txt")[1].splitlines())
            except error.HTTPError as e:
                if e.code not in (404, 410):
                    raise Refused(f"robots.txt answered {e.code}") from None
                rules.parse([])
            self.robots[parts.netloc] = rules
        return self.robots[parts.netloc].can_fetch(self.agent, url)

    def read(self, url):
        host = urlsplit(url).netloc
        if urlsplit(url).scheme not in ("http", "https"):
            raise Refused("only http and https")
        if host in self.closed:
            raise Refused(f"not tried again, the site refused: {self.closed[host]}")
        try:
            if not self.allowed(url):
                raise Refused("robots.txt does not allow this page")
            kind, text = self._get(url)
        except error.HTTPError as e:
            if e.code in (401, 403, 429) or e.code >= 500:
                self.closed[host] = e.code
            raise Refused(f"answered {e.code}") from None
        except (error.URLError, TimeoutError, ConnectionError) as e:
            raise Refused(f"no answer: {getattr(e, 'reason', e)}") from None
        if kind not in ("text/html", "application/xhtml+xml", "text/plain"):
            raise Refused(f"{kind} needs its own reader")
        return ("", text.strip()) if kind == "text/plain" else page(text)


def collect(folder, ids=(), reader=None):
    """Read the declared sources again. One result per source: new, same, changed, or the reason of a refusal."""
    reader, scope, out = reader or Reader(), folder.model()["scope"], {}
    unknown = set(ids) - set(folder.sources)
    if unknown:
        raise ValueError(f"Not declared in sources.json: {', '.join(sorted(unknown))}")
    for id, source in folder.sources.items():
        if ids and id not in ids or source.get("reader", "page") != "page":
            continue
        try:
            title, text = reader.read(source["url"])
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            out[id] = save(folder, capture(id, source["url"], text, scope, now, title))
        except (Refused, ValueError) as e:
            out[id] = f"refused: {e}"
    return out
