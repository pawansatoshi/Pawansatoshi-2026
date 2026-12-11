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
        assert page.locator("#momentList li").count()>=5
        dates=page.locator("#momentList time").evaluate_all("(nodes) => nodes.map(n=>n.dateTime)")
        assert dates==sorted(set(dates)),dates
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
    # Public, owner-repository projects only; capture current pages, not historical photos.
    import base64
    targets={"arctis":"https://arctis-zeta.vercel.app/","gullyarc":"https://gullyarc.vercel.app/","comfort-table":"https://the-comfort-table.vercel.app/"}
    for slug, target in targets.items():
        page=browser.new_page(viewport={"width":960,"height":640},device_scale_factor=0.75,reduced_motion="reduce")
        try:
            response=page.goto(target,wait_until="domcontentloaded",timeout=20000)
            if not response or response.status!=200 or page.url.split("/")[2]!=target.split("/")[2]:
                print(f"CAPTURE_SKIPPED {slug} response or redirect",flush=True)
                continue
            page.wait_for_timeout(1300)
            body=page.locator("body").inner_text(timeout=5000)
            if len(body.strip())<40 or any(x in body.lower()[:250] for x in ["authentication required","deployment not found","vercel authentication","sign in to vercel","access denied"]):
                print(f"CAPTURE_SKIPPED {slug} insufficient public content",flush=True)
                continue
            data=page.screenshot(path=str(out/f"project-{slug}.jpg"),type="jpeg",quality=45,animations="disabled")
            print(f"CAPTURE_META {slug} {len(data)} {page.title()[:120]}",flush=True)
            encoded=base64.b64encode(data).decode()
            for i in range(0,len(encoded),3000):
                print(f"CAPTURE_DATA {slug} {i//3000} {encoded[i:i+3000]}",flush=True)
        except Exception as exc:
            print(f"CAPTURE_SKIPPED {slug} {str(exc)[:160]}",flush=True)
        finally:
            page.close()
    browser.close()
server.shutdown()
