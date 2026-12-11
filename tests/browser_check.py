import pathlib, struct, tempfile
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread

def png(path):
    with open(path, "rb") as f:
        b=f.read(24)
    assert b[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", b[16:24]) == (1800,1200)

server=ThreadingHTTPServer(("127.0.0.1",0),SimpleHTTPRequestHandler)
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/"
out=pathlib.Path("browser-evidence");out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    for width,height in [(320,720),(360,800),(390,844),(412,915),(768,1024),(1440,900)]:
        page=browser.new_page(viewport={"width":width,"height":height},reduced_motion="reduce",accept_downloads=True)
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        assert page.goto(url).status==200
        assert page.locator("#apps button").count()==7
        assert page.locator("#momentList li").count()==5
        assert page.locator("#projectGrid article").count()==5
        assert page.locator("#socials a").count()==11
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
        page.screenshot(path=str(out/f"layout-{width}.png"),full_page=True)
        for i in range(7):
            page.locator("#apps button").nth(i).click()
        assert "7 / 7" in page.locator("#count").inner_text()
        page.locator("#language").click()
        assert page.locator("html").get_attribute("lang")=="hi"
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),("Hindi",width)
        page.locator("#language").click()
        for i in range(4):
            page.locator("#paths button").nth(i).click()
            assert page.locator("#chapters button").count()==7
        page.locator("#asp").fill("Keep learning")
        with page.expect_download() as d: page.locator("#make").click()
        png(d.value.path())
        page.locator("#clear").click();assert page.locator("#asp").input_value()==""
        with page.expect_download() as d: page.locator("#recap").click()
        png(d.value.path())
        with page.expect_download() as d: page.locator("#cover").click()
        png(d.value.path())
        assert not errors,errors
        page.close()
        print(f"PASS {width}x{height}: navigation, language, paths, PNGs, no overflow or page errors",flush=True)
    browser.close()
server.shutdown()
