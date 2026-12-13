"""Record the SchemeSetu demo video: a Bihar student finds the Student Credit Card (BSCC)
and checks whether a target college is covered.

    py -3.12 demo/record_demo.py [base_url] [output.webm]

The backend must be running and serving the built frontend (npm run build in Frontend/),
with a Groq key in Backend/.env so the answers come from the AI. Uses Playwright's Chromium.
"""
import shutil
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUTPUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).with_name("schemesetu-bscc-demo.webm")
SIZE = {"width": 1280, "height": 800}

STUDENT = {
    "name": "Rohit Kumar",
    "state": "Bihar",
    "district": "Muzaffarpur",
    "dob": "2007-08-14",
    "gender": "Male",
    "work": "Student",
    "income_preset": 2,  # index into INCOME_PRESETS: Rs 2.5 lakh
    "category": "OBC",
    "area": "Village (rural)",
}
SCHEME = "Student Credit Card (BSCC)"
COLLEGE = "NIT Patna"

# A visible cursor (headless video has none), captions, and a smooth scroller.
OVERLAY_JS = r"""
(() => {
  const css = `
    #demo-cursor { position: fixed; left: -50px; top: -50px; width: 26px; height: 26px; margin: -13px 0 0 -13px;
      border-radius: 50%; background: rgba(91,60,196,.18); border: 2px solid rgba(91,60,196,.9);
      box-shadow: 0 2px 10px rgba(27,37,89,.25); pointer-events: none; z-index: 2147483647;
      transition: width .12s, height .12s, margin .12s, background .12s; }
    #demo-cursor.down { width: 18px; height: 18px; margin: -9px 0 0 -9px; background: rgba(91,60,196,.6); }
    #demo-caption { position: fixed; top: 18px; left: 50%; transform: translate(-50%, -8px); width: max-content; max-width: 720px;
      padding: 10px 20px; border-radius: 999px; background: rgba(27,37,89,.94); color: #eef0f8;
      font: 600 16px/1.35 "Anek Latin", "Segoe UI", system-ui, sans-serif; text-align: center;
      box-shadow: 0 12px 32px -14px rgba(27,37,89,.7); opacity: 0; pointer-events: none; z-index: 2147483646;
      transition: opacity .35s, transform .35s; }
    #demo-caption.show { opacity: 1; transform: translate(-50%, 0); }`;

  function mount() {
    const style = document.createElement("style");
    style.textContent = css;
    document.head.appendChild(style);
    const cursor = Object.assign(document.createElement("div"), { id: "demo-cursor" });
    const caption = Object.assign(document.createElement("div"), { id: "demo-caption" });
    document.body.append(cursor, caption);
    document.addEventListener("mousemove", (e) => { cursor.style.left = e.clientX + "px"; cursor.style.top = e.clientY + "px"; }, true);
    document.addEventListener("mousedown", () => cursor.classList.add("down"), true);
    document.addEventListener("mouseup", () => cursor.classList.remove("down"), true);

    window.demoCaption = (text) => {
      if (!text) { caption.classList.remove("show"); return; }
      const chat = document.querySelector("main.chat")?.getBoundingClientRect();
      caption.style.left = chat ? `${chat.left + chat.width / 2}px` : "50%";
      caption.textContent = text;
      caption.classList.add("show");
    };

    // ease the chat thread to a scroll position; resolves when done
    window.demoScroll = (target, ms) => new Promise((resolve) => {
      const el = document.querySelector(".thread");
      const start = el.scrollTop;
      const end = Math.max(0, Math.min(target, el.scrollHeight - el.clientHeight));
      const t0 = performance.now();
      const step = (now) => {
        const p = Math.min(1, (now - t0) / ms);
        const eased = p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2;
        el.scrollTop = start + (end - start) * eased;
        p < 1 ? requestAnimationFrame(step) : resolve();
      };
      requestAnimationFrame(step);
    });
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", mount) : mount();
})();
"""


def pause(seconds: float) -> None:
    time.sleep(seconds)


class Demo:
    def __init__(self, page):
        self.page = page
        self.dock = page.locator(".dock")

    def caption(self, text: str | None) -> None:
        self.page.evaluate("text => window.demoCaption(text)", text)

    def move_to(self, locator) -> None:
        locator.scroll_into_view_if_needed()
        box = locator.bounding_box()
        self.page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=22)

    def click(self, locator, before: float = 0.35, after: float = 0.7) -> None:
        self.move_to(locator)
        pause(before)
        self.page.mouse.down()
        pause(0.09)
        self.page.mouse.up()
        pause(after)

    def type(self, locator, text: str, delay: int = 85) -> None:
        self.click(locator, after=0.2)
        locator.press_sequentially(text, delay=delay)
        pause(0.4)

    def choose(self, label: str) -> None:
        self.click(self.dock.get_by_role("button", name=label, exact=True), after=1.1)

    def next(self) -> None:
        self.click(self.dock.locator(".wizard-next"), after=1.1)

    def wait_for_answer(self, answers_before: int) -> None:
        self.page.wait_for_function(f"document.querySelectorAll('.answer').length > {answers_before}")
        self.page.wait_for_function(
            "() => { const a = [...document.querySelectorAll('.answer')].pop();"
            " return a && a.getAttribute('aria-busy') === 'false' && a.textContent.trim().length > 0; }",
            timeout=120_000,
        )

    def read_last_answer(self, px_per_second: int = 170) -> None:
        """Scroll up to the question above the last answer, then down through the answer at reading pace."""
        top = self.page.evaluate(
            """() => {
                const thread = document.querySelector('.thread');
                const row = [...thread.querySelectorAll('.answer')].pop().closest('.msg-row');
                const from = row.previousElementSibling ?? row;
                return thread.scrollTop + from.getBoundingClientRect().top - thread.getBoundingClientRect().top - 16;
            }"""
        )
        self.page.evaluate("t => window.demoScroll(t, 900)", top)
        pause(1.6)
        bottom, current = self.page.evaluate(
            "() => { const t = document.querySelector('.thread'); return [t.scrollHeight - t.clientHeight, t.scrollTop]; }"
        )
        distance = max(0, bottom - current)
        if distance:
            self.page.evaluate("([t, ms]) => window.demoScroll(t, ms)", [bottom, int(distance / px_per_second * 1000)])
        pause(1.2)


def run() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(
            viewport=SIZE,
            device_scale_factor=1,
            record_video_dir=str(OUTPUT.parent / ".video-tmp"),
            record_video_size=SIZE,
            locale="en-IN",
            timezone_id="Asia/Kolkata",
        )
        context.add_init_script(OVERLAY_JS)
        page = context.new_page()
        demo = Demo(page)

        page.goto(BASE_URL)
        page.wait_for_selector("#step-name")
        page.mouse.move(SIZE["width"] / 2, SIZE["height"] / 2)
        pause(0.8)
        demo.caption("SchemeSetu: find government schemes by chatting")
        pause(2.6)

        # --- onboarding: ten short questions ---
        demo.caption("A student from Bihar answers 10 quick questions")
        demo.type(page.locator("#step-name"), STUDENT["name"])
        demo.next()
        demo.type(page.locator("#step-state"), "Bih", delay=140)
        demo.choose(STUDENT["state"])
        demo.type(page.locator("#step-district"), STUDENT["district"])
        demo.next()
        demo.click(page.locator("#step-dob"), after=0.3)
        page.locator("#step-dob").fill(STUDENT["dob"])
        pause(0.9)
        demo.next()
        demo.choose(STUDENT["gender"])
        demo.choose(STUDENT["work"])
        demo.click(demo.dock.locator(".chips .chip").nth(STUDENT["income_preset"]), after=0.6)
        demo.next()
        demo.choose(STUDENT["category"])
        demo.choose(STUDENT["area"])
        demo.click(demo.dock.get_by_role("button", name="Skip this question"), after=1.0)

        # --- review, then search ---
        demo.caption("Check the details, then find matching schemes")
        pause(1.6)
        demo.click(page.get_by_role("button", name="Find my schemes"), after=0.5)
        demo.caption(None)
        page.wait_for_selector(".carousel", timeout=120_000)
        pause(0.8)
        demo.caption("Every scheme scored on how likely Rohit is to qualify")
        pause(3.2)

        # --- scroll the cards to the Bihar Student Credit Card ---
        card = page.locator("article.scheme-card", has=page.locator("h3", has_text=SCHEME))
        track = page.locator(".carousel-track")
        next_button = page.get_by_role("button", name="Next schemes")
        for _ in range(12):
            box, area = card.bounding_box(), track.bounding_box()
            if box["x"] >= area["x"] - 2 and box["x"] + box["width"] <= area["x"] + area["width"] + 2:
                break
            demo.click(next_button, before=0.25, after=1.0)
        demo.caption("Bihar Student Credit Card: an education loan of up to ₹4 lakh")
        demo.move_to(card.locator(".scheme-benefit"))
        pause(3.0)

        # --- how to apply ---
        answers = page.locator(".answer").count()
        demo.click(card.get_by_role("button", name="How to apply"), after=0.3)
        demo.caption("How to apply: the 7 Nishchay portal, a DRCC visit, documents")
        demo.wait_for_answer(answers)
        pause(0.8)
        demo.read_last_answer()

        # --- follow-up: is my target college covered? ---
        demo.caption("Follow-up: is my target college covered under BSCC?")
        pause(1.2)
        demo.click(page.locator(".suggestion-lead"), after=2.2)
        answers = page.locator(".answer").count()
        demo.type(page.locator("#composer-input"), COLLEGE, delay=110)
        pause(0.5)
        page.keyboard.press("Enter")
        demo.caption("Checked against BSCC's college rules for the DRCC")
        demo.wait_for_answer(answers)
        pause(0.8)
        demo.read_last_answer()
        demo.caption("Confirm the college and course on the 7 Nishchay portal or at your DRCC")
        pause(3.5)
        demo.caption(None)
        pause(1.2)

        # the AI's answers differ on every take: keep them next to the video to check before sharing
        transcript = page.evaluate("() => [...document.querySelectorAll('.answer')].map(a => a.innerText)")
        OUTPUT.with_suffix(".answers.txt").write_text("\n\n---\n\n".join(transcript), encoding="utf-8")

        video = page.video
        context.close()
        video.save_as(str(OUTPUT))
        video.delete()
        browser.close()
    shutil.rmtree(OUTPUT.parent / ".video-tmp", ignore_errors=True)
    print(f"Saved {OUTPUT}")


if __name__ == "__main__":
    run()
