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
    for width,height in [(320,720),(360,800),(390,844),(412,915),(768,1024),(980,1740),(1280,720),(1440,900)]:
        page=browser.new_page(viewport={"width":width,"height":height},reduced_motion="reduce",accept_downloads=True)
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        assert page.goto(url).status==200
        assert page.locator("#hero").is_visible()
        assert page.locator("#evidenceView").is_hidden()
        assert page.locator("#storyJourney").is_hidden()
        assert page.locator("#finaleView").is_hidden()
        assert page.locator("#reelDots button").count()==5
        assert page.locator("#reelCounter").inner_text()=="01 / 05"
        assert page.locator("#reelPlay").get_attribute("aria-label")=="Play slideshow"
        page.locator("#reelNext").click()
        assert page.locator("#reelCounter").inner_text()=="02 / 05"
        assert page.locator("#reelVisual img").get_attribute("src")=="/assets/project-arctis.svg"
        page.locator("#reelDots button").nth(4).click()
        assert page.locator("#reelCounter").inner_text()=="05 / 05"
        page.locator("#reelPlay").click()
        page.locator("#reelPlay").click()
        assert page.locator("#introListen").count()==1
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),("hero",width)
        if width==980:
            assert page.locator(".hero").evaluate("(n) => getComputedStyle(n).gridTemplateColumns.split(' ').length===1")
        page.screenshot(path=str(out/f"opening-{width}.png"),full_page=True)
        page.locator("#start").click()
        page.locator("#story-1").wait_for(state="visible")
        dates=page.locator("#storyPages time").evaluate_all("(nodes) => nodes.map(n=>n.dateTime)")
        assert dates==["2026-04-11","2026-07-23","2026-08-16","2026-09-06","2026-10-20","2026-11-26","2026-12-05"],dates
        assert page.locator("#journeyJump option").count()==7
        for i in range(1,8):
            scene=page.locator(f"#story-{i}")
            scene.wait_for(state="visible")
            assert page.locator(".storyPage:visible").count()==1
            assert page.locator("#hero").is_hidden() and page.locator("#evidenceView").is_hidden()
            assert page.locator("#journeyProgress").inner_text()==f"{i:02d} / 07"
            assert scene.evaluate("(n)=>n.getBoundingClientRect().height >= innerHeight-205")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),("scene",width,i)
            if width==980:
                assert scene.evaluate("(n)=>getComputedStyle(n).gridTemplateColumns.split(' ').length===1")
                assert scene.locator("h3").evaluate("(n)=>parseFloat(getComputedStyle(n).fontSize)>=48")
            if i in (1,3,7):
                page.screenshot(path=str(out/f"scene-{i}-{width}.png"),full_page=True)
            scene.locator(".storyNext").click()
        page.locator("#finaleView").wait_for(state="visible")
        assert page.locator("#storyJourney").is_hidden()
        assert "Thank you" in page.locator("#closingTitle").inner_text()
        assert page.locator("#asp").is_visible()
        page.locator("#asp").fill("Keep learning")
        with page.expect_download() as d: page.locator("#make").click()
        png(d.value.path())
        page.locator("#clear").click()
        assert page.locator("#asp").input_value()==""
        with page.expect_download() as d: page.locator("#recap").click()
        png(d.value.path())
        with page.expect_download() as d: page.locator("#cover").click()
        png(d.value.path())
        page.screenshot(path=str(out/f"finale-{width}.png"),full_page=True)
        page.locator("#evidenceNav").click()
        page.locator("#evidenceView").wait_for(state="visible")
        assert page.locator("#finaleView").is_hidden()
        assert page.locator("#flowChart button").count()==9
        assert sum(int(v) for v in page.locator("#flowChart button strong").all_inner_texts())==10
        page.locator("#flowChart button").nth(8).click()
        assert page.locator("#flowSelected a").count()==2
        page.locator("#flowSelected a").first.click()
        assert page.locator("#moment-2026-12-05").is_visible()
        assert page.locator("#momentList li").count()==10
        assert page.locator("#projectGrid article").count()==5
        assert page.locator("#socials a").count()==11
        assert len(set(page.locator("#socials a").evaluate_all("(nodes)=>nodes.map(n=>n.href)")))==11
        for pic in page.locator(".visualFrame img").all():
            pic.scroll_into_view_if_needed()
            assert pic.evaluate("(img)=>img.complete ? img.naturalWidth===720 : new Promise(resolve=>{img.onload=()=>resolve(img.naturalWidth===720);img.onerror=()=>resolve(false)})")
        for i in range(7):
            page.locator("#apps button").nth(i).click()
        assert "7 / 7" in page.locator("#count").inner_text()
        for i in range(4):
            page.locator("#paths button").nth(i).click()
            assert page.locator("#chapters button").count()==7
        page.locator("#returnStory").click()
        page.locator("#story-7").wait_for(state="visible")
        page.locator("#journeyJump").select_option("2")
        page.locator("#story-3").wait_for(state="visible")
        assert page.locator(".storyPage:visible").count()==1
        page.locator("#language").click()
        assert page.locator("html").get_attribute("lang")=="hi"
        assert page.locator("#story-3").is_visible()
        assert "अगस्त" in page.locator("#story-3 time").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),("Hindi",width)
        page.locator("#language").click()
        page.go_back()
        page.locator("#story-7").wait_for(state="visible")
        page.goto(url+"#story-5")
        page.locator("#story-5").wait_for(state="visible")
        assert page.locator(".storyPage:visible").count()==1
        page.locator("#homeNav").click()
        page.locator("#hero").wait_for(state="visible")
        assert page.locator("#storyJourney").is_hidden()
        assert not errors,errors
        page.close()
        print(f"PASS {width}x{height}: seven single-scene routes, evidence, bilingual navigation, PNGs, no overflow or page errors",flush=True)
    page=browser.new_page(viewport={"width":390,"height":844},reduced_motion="no-preference")
    page.goto(url)
    page.locator("#heroReel").scroll_into_view_if_needed()
    page.wait_for_function("document.querySelector('#reelCounter').textContent==='02 / 05'",timeout=11000)
    page.locator("#reelPlay").click()
    current=page.locator("#reelCounter").inner_text()
    page.wait_for_timeout(6500)
    assert page.locator("#reelCounter").inner_text()==current
    page.close()
    print("PASS animated hero autoplay and pause",flush=True)
    # Actual MP3 playback and scene advancement, without a mocked speech engine.
    page=browser.new_page(viewport={"width":390,"height":844},reduced_motion="reduce")
    page.goto(url)
    assert page.locator("#introTrack").is_hidden()
    assert page.evaluate("document.querySelector('#introTrack').paused")
    page.locator("#introListen").click()
    page.wait_for_function("document.querySelector('#introTrack').currentTime > 0.2")
    assert page.evaluate("document.querySelector('#introTrack').duration > 2")
    assert page.evaluate("document.querySelector('#introTrack').volume===1 && !document.querySelector('#introTrack').muted")
    assert page.evaluate("document.querySelector('#introTrack').currentSrc.endsWith('/en-1.mp3')")
    page.evaluate("let a=document.querySelector('#introTrack'); a.currentTime=a.duration-0.15")
    page.wait_for_function("document.querySelector('#reelCounter').textContent==='02 / 05'")
    page.locator("#introListen").click()
    assert page.evaluate("document.querySelector('#introTrack').paused")
    page.locator("#language").click()
    page.locator("#introListen").click()
    page.wait_for_function("document.querySelector('#introTrack').currentTime > 0.2 && document.querySelector('#introTrack').currentSrc.endsWith('/hi-1.mp3')")
    page.locator("#introListen").click()
    assert page.evaluate("document.querySelector('#introTrack').paused")
    page.close()
    print("PASS actual English and Hindi MP3 playback, unmuted media clock, synchronized advancement and stop",flush=True)
    browser.close()
server.shutdown()
