const fs = require("fs");
const { JSDOM } = require("jsdom");

const html = fs.readFileSync("C:/Users/Naro/WorkBuddy/2026-10-18-12-25-19/english-site/index.html", "utf-8");
const errors = [];
const results = [];
function check(name, cond, detail) {
  results.push([name, !!cond, detail || ""]);
}

const dom = new JSDOM(html, {
  url: "http://localhost/",
  runScripts: "dangerously",
  pretendToBeVisual: true,
  beforeParse(window) {
    window.scrollTo = () => {};
    window.HTMLElement.prototype.scrollIntoView = () => {};
    window.addEventListener("error", e => errors.push(e.message));
  }
});

const doc = dom.window.document;
const $ = s => doc.querySelector(s);
const $$ = s => doc.querySelectorAll(s);

setTimeout(() => {
  // 1. nav & sections
  check("nav buttons = 5", $$("#nav button").length === 5);
  check("sections = 5", $$("section").length === 5);
  check("method section visible", $("#sec-method").classList.contains("on"));

  // 2. stats chips
  check("stat chips = 7", $$("#statChips .chip").length === 7, $$("#statChips .chip").length + "");

  // 3. particles
  check("particle buttons = 11", $$("#partGrid .part-btn").length === 11);
  const vrows = $$("#partDetail table.verbs tbody tr").length;
  check("particle verb rows > 150", vrows > 150, vrows + " rows");

  // 4. roots
  check("root cards = 276", $$("#rootGrid .root-card").length === 276, $$("#rootGrid .root-card").length + "");
  const firstRoot = $("#rootGrid .root-card");
  check("root card has examples", firstRoot && firstRoot.querySelectorAll("li").length >= 3);

  // 5. story
  check("chapter items = 20", $$("#chList .ch-item").length === 20);
  const paras = $$("#reader p.story").length;
  check("reader paragraphs > 10", paras > 10, paras + " paragraphs");
  const wspans = $$("#reader .w").length;
  check("highlighted words in ch1 > 50", wspans > 50, wspans + " spans");
  check("chapter intro shown", $("#reader .intro") && $("#reader .intro").textContent.length > 10);
  check("vocab chips > 20", $$("#reader .vchip").length > 20, $$("#reader .vchip").length + "");

  // 6. popover on word click
  const w0 = $("#reader .w");
  check("first highlighted word has data-w", w0 && !!w0.dataset.w, w0 ? w0.dataset.w : "none");
  if (w0) {
    const ev = new dom.window.MouseEvent("click", { clientX: 100, clientY: 100, bubbles: true });
    w0.dispatchEvent(ev);
    const pop = $("#pop");
    check("popover visible after click", pop.style.display === "block");
    check("popover has word", pop.textContent.includes(w0.dataset.w), pop.textContent.slice(0, 60));
  }

  // 7. nav switching
  const rootsBtn = $$("#nav button")[2];
  rootsBtn.click();
  check("roots section shown", $("#sec-roots").classList.contains("on"));
  const storyBtn = $$("#nav button")[3];
  storyBtn.click();
  check("story section shown", $("#sec-story").classList.contains("on"));

  // 8. chapter navigation
  const ch5 = $$("#chList .ch-item")[4];
  ch5.click();
  check("chapter 5 opened", $("#reader h2").textContent.includes("5."), $("#reader h2").textContent);
  const markBtn = $("#markCh");
  markBtn.click();
  const prog = JSON.parse(dom.window.localStorage.getItem("el_logic_progress_v1") || "[]");
  check("progress saved after mark", prog.length === 1, JSON.stringify(prog));
  check("progress bar shows 1 read", $("#progCard").textContent.includes("已读"));

  // 9. root search
  const rs = $("#rootSearch");
  rs.value = "port";
  rs.dispatchEvent(new dom.window.Event("input", { bubbles: true }));
  const n1 = $$("#rootGrid .root-card").length;
  check("root search filters", n1 > 0 && n1 < 276, n1 + " results for 'port'");
  rs.value = "";
  rs.dispatchEvent(new dom.window.Event("input", { bubbles: true }));

  // 10. word table
  const rows = $$("#wordBody tr").length;
  check("word table rendered", rows > 100, rows + " rows");
  const ws = $("#wordSearch");
  ws.value = "predict";
  ws.dispatchEvent(new dom.window.Event("input", { bubbles: true }));
  const n2 = $$("#wordBody tr").length;
  check("word search 'predict' finds 1", n2 === 1, n2 + "");
  ws.value = "";
  ws.dispatchEvent(new dom.window.Event("input", { bubbles: true }));

  // 11. tier filter
  const t1chip = $$('#sec-words .fchip[data-t="1"]')[0];
  t1chip.click();
  const n3 = $$("#wordBody tr").length;
  check("tier1 filter = 500 rows", n3 === 500 || n3 === 501, n3 + "");

  // 12. no JS errors
  check("no runtime JS errors", errors.length === 0, errors.join("; ").slice(0, 200));

  // report
  let pass = 0, fail = 0;
  for (const [name, ok, detail] of results) {
    console.log((ok ? "PASS" : "FAIL") + " | " + name + (ok ? "" : "  << " + detail));
    ok ? pass++ : fail++;
  }
  console.log("\n=== " + pass + " passed, " + fail + " failed ===");
  process.exit(fail ? 1 : 0);
}, 300);
