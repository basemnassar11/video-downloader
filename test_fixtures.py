"""Shared local HTTP fixture server and media helpers for Core tests."""
import atexit
import contextlib
import functools
import http.server
import os
import shutil
import subprocess
import tempfile
import threading
import time

TMP = tempfile.mkdtemp(prefix="vdl-test-")
DATA = os.path.join(TMP, "data")
WWW = os.path.join(TMP, "www")
os.environ["VDL_DATA_DIR"] = DATA

HAS_CHROMIUM = any(shutil.which(b) for b in ("google-chrome", "chromium", "chromium-browser", "brave-browser"))

PAGES = {
    "many_links.html": '<title>Many links</title>' + "".join(f'<a href="gone{n}.mp4">x</a>' for n in range(7)),
    "many_iframes.html": '<title>Many iframes</title>' + "".join(
        f'<iframe src="gone-embed/{n}.html" allowfullscreen></iframe>' for n in range(5)),
    "empty_player.html": '<title>Empty player</title><video controls src=""></video><video src="bare.mp4"></video>',
    "video.html": '<title>Plain video</title><video width="320" height="240" controls>'
                  '<source src="clip.mp4" type="video/mp4"></video>',
    "link.html": '<title>Link page</title><p>Get it <a href="clip.mp4">here</a></p>',
    "hls.html": '<title>Stream page</title><script>var src = "hls/i.m3u8";</script>',
    "two.html": '<title>Two videos</title><video src="https://doubleclick.net/ad.mp4"></video>'
                '<video src="clip.mp4"></video>',
    "player.html": '<title>Player page</title><video src="other.mp4"></video>'
                   '<video id="player_el" controls poster="//img.example.test/poster.webp" src="clip.mp4"></video>',
    "player_vid.html": '<title>Player vid</title><video src="other.mp4"></video>'
                       '<video controls poster="thumbs/p.webp" src="clip.vid"></video>',
    "bare_vid.html": '<title>Bare vid</title><p><a href="clip.vid">file</a></p>',
    "opaque_direct.html": '<title>Opaque direct</title>'
                          '<video id="player_el" controls src="/opaque/octet_mp4.vid"></video>',
    "opaque_mp4_ct.html": '<title>Opaque mp4 ct</title>'
                          '<video id="player_el" controls src="/opaque/mp4_ct.vid"></video>',
    "none.html": "<title>Nothing</title><p>No media here</p>",
    "decoy_thumb.html": '<title>Decoy thumb</title><a href="vidthumb.mp4">thumb</a>'
                        '<a href="preview/clip.mp4">preview</a><div data-trailer_url="tr_240p.mp4"></div>',
    "hover_thumb.html": '<title>Hover thumb</title><video src="https://doubleclick.net/ad.mp4"></video>'
                        '<video loop muted preload="none" src="vidthumb.mp4" style="display:none"></video>',
    "player_thumb.html": '<title>Player thumb</title><video src="https://doubleclick.net/ad.mp4"></video>'
                         '<video controls src="vidthumb.mp4"></video>',
    "js_player.html": '<title>JS Player</title><a href="vidthumb.mp4">thumb</a>'
                      '<video id="player_el" controls src="" poster="//img.example.test/js-poster.webp"></video>'
                      '<script>document.title = "(1) New Message!";'
                      'document.getElementById("player_el").src = "/opaque/octet_mp4.vid";</script>',
    "js_redirect.html": '<title>JS Redirect</title>'
                        '<video id="player_el" controls src=""></video>'
                        '<script>document.getElementById("player_el").src = "/redirect-vid";</script>',
    "listing.html": '<title>Listing</title><a href="video.html?v=1">one</a> <a href="link.html?v=2">two</a> '
                    '<a href="none.html?v=3">no video</a> <a href="slow.html">not a video page</a>',
    "misses.html": '<title>Misses</title>' + "".join(f'<a href="video.html?v={n}">video {n}</a>' for n in range(1, 9)),
    "resume.html": '<title>Resume</title><video src="resume/clip.mp4"></video>',
    "slow.html": '<title>Slow video</title><video src="slow/big.mp4"></video>',
    "multi_res.html": '<title>Multi res</title><script>var a="360.mp4", b="720.mp4", c="1080.mp4";</script>',
    "m3u8_vs_mp4.html": '<title>HLS vs MP4</title><script>var a="1080.mp4", b="hls/i.m3u8";</script>',
    "tie_order.html": '<title>Tie order</title><script>var a="other.mp4", b="clip.mp4";</script>',
    "iframe_ads_only.html": '<title>Ads only</title>'
                            '<iframe src="https://doubleclick.net/ad.html" width="640" height="360"'
                            ' allowfullscreen></iframe>'
                            '<iframe src="/embed-ad/banner.html" width="728" height="90"></iframe>'
                            '<iframe src="http://127.0.0.1:1/unreachable" allowfullscreen></iframe>',
    "js_iframe.html": '<title>JS Iframe</title><div id="slot"></div>'
                      '<script>var f=document.createElement("iframe");'
                      'f.width=640;f.height=360;f.setAttribute("allowfullscreen","");'
                      'f.src="/embed-player/js";document.getElementById("slot").appendChild(f);</script>',
}


class Handler(http.server.SimpleHTTPRequestHandler):
    flaky_hits = 0
    cancel_on_fallback = None
    cancel_hits = 0
    cancel_on_render = None
    render_hits = 0
    cancel_on_iframe = None
    cancel_iframe_hits = 0
    resume_drop = 0  # when set, resume/clip.mp4 sends this many bytes and drops; ranged requests then fail
    resume_ranges = []  # the Range header of each ranged request for resume/clip.mp4

    def log_message(self, *a):
        pass

    def _send(self, body, content_type, extra_headers=()):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        for k, v in extra_headers:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        with contextlib.suppress(OSError):
            self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/via/"):  # a listing whose one link is the page after /via/: Surprise me's way to it
            body = f'<title>Listing</title><a href="/{self.path[5:]}?v=1">video</a>'.encode()
            return self._send(body, "text/html; charset=utf-8")
        if self.path.startswith("/forbidden"):
            return self.send_error(403)
        if self.path.startswith("/latest/"):  # GitHub's latest-release link: redirects to the release's tag page
            self.send_response(302)
            self.send_header("Location", "/tag/" + self.path[8:])
            self.end_headers()
            return
        if self.path.startswith("/tag/"):
            return self._send(b"<title>Release</title>", "text/html; charset=utf-8")
        if self.path == "/flaky-403/page.html":
            Handler.flaky_hits += 1
            if Handler.flaky_hits == 1:
                return self.send_error(403)
            body = b'<html><body><title>Recovered</title><video controls src="/clip.mp4"></video></body></html>'
            return self._send(body, "text/html; charset=utf-8")
        if self.path == "/cancel-fallback.html":
            Handler.cancel_hits += 1
            if Handler.cancel_hits >= 2 and Handler.cancel_on_fallback is not None:
                Handler.cancel_on_fallback.set()
            body = b'<html><body><title>Cancel fallback</title><a href="/clip.mp4">clip</a></body></html>'
            return self._send(body, "text/html; charset=utf-8")
        if self.path == "/cancel-render.html":
            Handler.render_hits += 1
            if Handler.render_hits >= 3 and Handler.cancel_on_render is not None:
                Handler.cancel_on_render.set()
                time.sleep(2.0)
            body = b'<html><body><title>Cancel render</title><video controls src=""></video></body></html>'
            return self._send(body, "text/html; charset=utf-8")
        if self.path == "/guarded/page.html":
            body = (b'<html><body><title>Guarded video</title>'
                    b'<video src="https://doubleclick.net/ad.mp4"></video>'
                    b'<video controls src="/guarded/stream.vid"></video></body></html>')
            return self._send(body, "text/html; charset=utf-8", [("Set-Cookie", "vdl_tok=secret123; Path=/")])
        if self.path == "/guarded/stream.vid":
            cookie = self.headers.get("Cookie") or ""
            referer = self.headers.get("Referer") or ""
            ua = self.headers.get("User-Agent") or ""
            if ("vdl_tok=secret123" not in cookie or not referer.endswith("/guarded/page.html")
                    or "Mozilla/5.0" not in ua):
                return self.send_error(403)
            with open(os.path.join(WWW, "clip.mp4"), "rb") as f:
                return self._send(f.read(), "video/mp4")
        if self.path == "/embed-outer/page.html":
            host = self.headers.get("Host") or ""
            body = (f'<html><head><title>Outer Video Title</title></head><body>'
                    f'<iframe src="https://doubleclick.net/ad.html" width="600" height="400" allowfullscreen></iframe>'
                    f'<iframe src="/embed-ad/banner.html" width="728" height="90"></iframe>'
                    f'<iframe src="/embed-ad/strip.html" style="aspect-ratio: 728/90"></iframe>'
                    f'<iframe width="560" height="350" src="//{host}/embed-player/v1" allowfullscreen></iframe>'
                    f'</body></html>').encode()
            return self._send(body, "text/html; charset=utf-8")
        if self.path in ("/embed-ad/banner.html", "/embed-ad/strip.html"):
            body = b'<html><body><title>Ad</title><a href="/other.mp4">ad</a></body></html>'
            return self._send(body, "text/html; charset=utf-8")
        if self.path == "/embed-player/v1":
            referer = self.headers.get("Referer") or ""
            ua = self.headers.get("User-Agent") or ""
            if not referer.endswith("/embed-outer/page.html") or "Mozilla/5.0" not in ua:
                return self._send(b"<html><body>empty</body></html>", "text/html; charset=utf-8")
            body = (b'<html><head><title>Embed Title</title></head><body><script>'
                    b'var q=["/embed-media/360.mp4","/embed-media/720.mp4","/embed-media/1080.mp4"];'
                    b'</script></body></html>')
            return self._send(body, "text/html; charset=utf-8", [("Set-Cookie", "embed_tok=abc; Path=/")])
        if self.path.startswith("/embed-media/") and self.path.endswith(".mp4"):
            cookie = self.headers.get("Cookie") or ""
            referer = self.headers.get("Referer") or ""
            if "embed_tok=abc" not in cookie or not referer.endswith("/embed-player/v1"):
                return self.send_error(403)
            with open(os.path.join(WWW, "clip.mp4"), "rb") as f:
                return self._send(f.read(), "video/mp4")
        if self.path == "/embed-player/js":
            body = b'<html><body><title>JS Embed</title><video controls src="/opaque/mp4_ct.vid"></video></body></html>'
            return self._send(body, "text/html; charset=utf-8")
        if self.path == "/cancel-iframe/page.html":
            body = (b'<html><body><title>Cancel iframe</title>'
                    b'<iframe src="/cancel-iframe/embed.html" allowfullscreen></iframe></body></html>')
            return self._send(body, "text/html; charset=utf-8")
        if self.path == "/cancel-iframe/embed.html":
            referer = self.headers.get("Referer") or ""
            ua = self.headers.get("User-Agent") or ""
            if referer.endswith("/cancel-iframe/page.html") and "Mozilla/5.0" in ua:
                Handler.cancel_iframe_hits += 1
                if Handler.cancel_on_iframe is not None:
                    Handler.cancel_on_iframe.set()
            body = b'<html><body><a href="/clip.mp4">clip</a></body></html>'
            return self._send(body, "text/html; charset=utf-8")
        if self.path == "/opaque/mp4_ct.vid":
            with open(os.path.join(WWW, "clip.mp4"), "rb") as f:
                return self._send(f.read(), "video/mp4")
        if self.path == "/redirect-vid":
            if "Range" not in self.headers:
                return self.send_error(403)
            self.send_response(302)
            self.send_header("Location", "/opaque/mp4_ct.vid")
            self.end_headers()
            return
        if self.path in ("/opaque/octet_mp4.vid", "/opaque/unknown.vid"):
            if self.path == "/opaque/octet_mp4.vid":
                with open(os.path.join(WWW, "clip.mp4"), "rb") as f:
                    data = f.read()
            else:
                data = b"\x00\x01\x02\x03" * 1024
            return self._send(data, "application/octet-stream")
        if self.path == "/resume/clip.mp4":  # supports Range; see resume_drop
            with open(os.path.join(WWW, "clip.mp4"), "rb") as f:
                data = f.read()
            rng = self.headers.get("Range")
            if rng:
                Handler.resume_ranges.append(rng)
            if Handler.resume_drop and rng:
                return self.send_error(503)
            start = int(rng[len("bytes="):].split("-")[0]) if rng else 0
            self.send_response(206 if rng else 200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Accept-Ranges", "bytes")
            if rng:
                self.send_header("Content-Range", f"bytes {start}-{len(data) - 1}/{len(data)}")
            self.send_header("Content-Length", str(len(data) - start))
            self.end_headers()
            with contextlib.suppress(OSError):
                self.wfile.write(data[start:Handler.resume_drop or None])
            return
        if self.path.startswith("/slow/"):  # throttled so a download is in flight
            target = os.path.join(WWW, self.path[len("/slow/"):])
            if not os.path.exists(target) and self.path == "/slow/big.mp4":
                mine = f"big-{threading.get_ident()}.mp4"  # a racing request never reads a half-written file
                ff("-f", "lavfi", "-i", "testsrc=duration=20:size=640x480:rate=25",
                   "-c:v", "libx264", "-b:v", "2M", mine)
                os.replace(os.path.join(WWW, mine), target)
            with open(target, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            try:
                for i in range(0, len(data), 16384):
                    self.wfile.write(data[i:i + 16384])
                    time.sleep(0.6)  # ~40 s in all (a ~1 MB file): outlasts the GUI smoke's analysis done meanwhile
            except OSError:
                pass
            return
        super().do_GET()


def ff(*args):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True, cwd=WWW)


def streams(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.split()
    return sorted(set(out))


@contextlib.contextmanager
def fake_engine(stdout="", stderr="", code=1):
    """Swap the Engine for a script that prints a recorded output; yields a function listing each call's arguments."""
    d = tempfile.mkdtemp(dir=TMP)
    for name, text in (("out", stdout), ("err", stderr)):
        with open(os.path.join(d, name), "w") as f:
            f.write(text)
    script = os.path.join(d, "yt-dlp")
    with open(script, "w") as f:
        f.write(f"#!/bin/sh\necho \"$*\" >> '{d}/calls'\ncat '{d}/out'\ncat '{d}/err' >&2\nexit {code}\n")
    os.chmod(script, 0o755)
    os.environ["VDL_DATA_DIR"] = d

    def calls():
        with contextlib.suppress(FileNotFoundError), open(os.path.join(d, "calls")) as f:
            return f.read().splitlines()
        return []
    try:
        yield calls
    finally:
        os.environ["VDL_DATA_DIR"] = DATA


_base = None
_server = None


def ensure_server():
    global _base, _server
    if _base is not None:
        return _base
    os.makedirs(os.path.join(WWW, "dash"))
    os.makedirs(os.path.join(WWW, "hls"))
    os.makedirs(DATA)
    os.symlink(shutil.which("yt-dlp"), os.path.join(DATA, "yt-dlp"))  # stands in for the private Engine
    shutil.copy(shutil.which("yt-dlp"), os.path.join(WWW, "engine-release"))
    ff("-f", "lavfi", "-i", "testsrc=duration=2:size=320x240:rate=25", "-f", "lavfi", "-i", "sine=duration=2",
       "-c:v", "libx264", "-c:a", "aac", "-shortest", "clip.mp4")
    ff("-i", "clip.mp4", "-map", "0:v", "-map", "0:a", "-c", "copy", "-f", "dash", "dash/m.mpd")
    ff("-i", "clip.mp4", "-c", "copy", "-f", "hls", "-hls_time", "1", "hls/i.m3u8")
    ff("-i", "clip.mp4", "-map", "0:v", "-map", "0:v", "-map", "0:v", "-map", "0:a", "-c:v", "libx264",
       "-preset", "ultrafast", "-c:a", "copy", "-s:v:0", "1920x1080", "-s:v:1", "1280x720", "-s:v:2", "854x480",
       "-f", "dash", "-init_seg_name", "multi-init-$RepresentationID$.m4s",
       "-media_seg_name", "multi-chunk-$RepresentationID$-$Number%05d$.m4s",
       "-adaptation_sets", "id=0,streams=v id=1,streams=a", "dash/multi.mpd")  # 1080/720/480: the 720p default
    ff("-f", "lavfi", "-i", "testsrc=duration=2:size=320x240:rate=25", "-c:v", "libx264", "-an",
       "-f", "dash", "dash/silent.mpd")  # a video-only clip: no sound
    shutil.copy(os.path.join(WWW, "clip.mp4"), os.path.join(WWW, "other.mp4"))
    for res in ("360.mp4", "720.mp4", "1080.mp4"):
        shutil.copy(os.path.join(WWW, "clip.mp4"), os.path.join(WWW, res))
    shutil.copy(os.path.join(WWW, "clip.mp4"), os.path.join(WWW, "clip.vid"))
    shutil.copy(os.path.join(WWW, "clip.mp4"), os.path.join(WWW, "vidthumb.mp4"))
    shutil.copy(os.path.join(WWW, "clip.mp4"), os.path.join(WWW, "tr_240p.mp4"))
    os.makedirs(os.path.join(WWW, "preview"))
    shutil.copy(os.path.join(WWW, "clip.mp4"), os.path.join(WWW, "preview", "clip.mp4"))
    for name, body in PAGES.items():
        with open(os.path.join(WWW, name), "w") as f:
            f.write(f"<html><body>{body}</body></html>")
    _server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=WWW))
    threading.Thread(target=_server.serve_forever, daemon=True).start()
    _base = f"http://127.0.0.1:{_server.server_port}/"
    atexit.register(_cleanup)
    return _base


def _cleanup():
    if _server is not None:
        _server.shutdown()
        _server.server_close()
    shutil.rmtree(TMP, ignore_errors=True)
