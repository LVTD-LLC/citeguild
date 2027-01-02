import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const moduleUrl = new URL("../../frontend/src/js/modules/citation-markers.js", import.meta.url);
const { findCitationMarkers, repairDraft, reviewDraft } = await import(moduleUrl);

const statuses = (text) =>
  findCitationMarkers(text)
    .map(({ status }) => status)
    .filter((status) => status !== "format");

// Shapes quoted on Wikipedia's AI markup page, in OpenAI's and Codex's own sources,
// and in public bug reports. Wording is ours.
const LOST = {
  oaicite: "Sales rose :contentReference[oaicite:16]{index=16}.",
  "content reference": 'Sales rose. :chatgpt-content-reference{index="0"}',
  "content reference in JSON": 'Sales rose. :chatgpt-content-reference{index=\\"12\\"}',
  "citation address": "Sales rose (chatgpt://url-citation?citation-number=0).",
  "oaicite two colons": "Sales rose ::contentReference[oaicite:0]{index=0}.",
  "oaicite after a zero-width space": "Sales rose\u200B:contentReference[oaicite:0]{index=0}.",
  "wrapped search": "Sales rose. \uE200cite\uE202turn0search1\uE201",
  "wrapped several": "Sales rose. \uE200cite\uE202turn0search1\uE202turn1news2\uE201",
  "wrapped lines": "Sales rose. \uE200filecite\uE202turn0file1\uE202L8-L13\uE201",
  "wrapped number": "Sales rose.\uEA012\uEA02",
  "bare search": "Sales rose. citeturn0search0",
  "bare several": "Sales rose. fileciteturn0file2turn0file6",
  "bare spaced": "Sales rose. cite turn0news4 turn0news0",
  "bare lines": "Sales rose. fileciteturn0file0 L13-L20",
  "bare id": "Sales rose (turn1view0).",
  attribution: '^[Sales rose.]({"attribution":{"attributableIndex":"1009-1"}})',
  "browser lines": "Sales rose【85†L261-269】.",
  "file search": "Sales rose【4:0†source】.",
  "gemini cite": "Sales rose[cite: 19, 20, 21].",
  "gemini span": "Sales rose[span_2](end_span).",
  "grok card": 'Sales rose.<grok-card data-id="e8ff4f" data-type="citation_card">',
  "grok json": 'Sales rose. [](grok_render_citation_card_json={"cardIds":["3bb883"]})',
  perplexity: "Sales rose.[attached_file:1]",
  "perplexity web": "Sales rose.[web:1]",
  claude: 'We checked. <cite index="1-1">Sales rose.</cite>',
};

for (const [name, text] of Object.entries(LOST)) {
  test(`flags a marker that lost its source: ${name}`, () => {
    assert.deepEqual(statuses(text), ["lost"]);
    const flagged = repairDraft(text);
    assert.match(flagged, /Sales rose/);
    assert.equal(flagged.split("[NEEDS SOURCE]").length, 2);
    const removed = repairDraft(text, { flag: false });
    assert.match(removed, /Sales rose/);
    assert.doesNotMatch(removed, /cite|turn\d|†|span|grok|web:|attribut|[\uE000-\uF8FF]/i);
    assert.doesNotMatch(removed, / [.,]| $/);
    assert.match(reviewDraft(text)[0].sentence, /Sales rose/);
  });
}

test("a temporary Gemini link is reported and left in place", () => {
  const link = "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQa_b-c==";
  for (const text of [`Sales rose [energy.gov](${link}).`, `Sales rose (${link}).`]) {
    assert.deepEqual(statuses(text), ["check"]);
    assert.equal(repairDraft(text), text);
    const [entry] = reviewDraft(text);
    assert.match(entry.sentence, /^Sales rose/);
    assert.equal(entry.markers[0].raw, link);
  }
  assert.deepEqual(statuses(link.replace("https://", "")), ["check"]);
  assert.deepEqual(statuses(link.replaceAll("/", "\\/")), ["check"]);
});

test("a ChatGPT citation link keeps its words and loses its address", () => {
  const text = "Sales rose [example.org](chatgpt://url-citation?citation-number=0).";
  assert.equal(repairDraft(text), "Sales rose example.org [NEEDS SOURCE].");
  assert.equal(repairDraft(text, { flag: false }), "Sales rose example.org.");
  assert.deepEqual(statuses(text), ["lost"]);
  assert.equal(reviewDraft(text)[0].markers[0].detail, "chatgpt://url-citation?citation-number=0");
});

test("a ChatGPT link on a name is removed without asking for a source", () => {
  const text =
    "**[Acme [UK]](chatgpt://generic-entity?number=0)** sells [Pot 2](<chatgpt://product-detail?product-number=1>).";
  assert.equal(repairDraft(text), "**Acme [UK]** sells Pot 2.");
  assert.deepEqual(statuses(text), ["app", "app"]);
  const [entry, ...rest] = reviewDraft(text);
  assert.deepEqual([entry.sentence, rest], ["Acme [UK]** sells Pot 2.", []]);
  assert.equal(
    reviewDraft("Sales fell in May. [Acme](chatgpt://generic-entity?number=0) rose.")[0].sentence,
    "Acme rose.",
  );
  assert.deepEqual(statuses("Open chatgpt://codex or [tabs](chatgpt://settings?tab-number=5)."), []);
});

test("a citation code inside the words of a ChatGPT link is still found", () => {
  const text = '[Acme :chatgpt-content-reference{index="0"}](chatgpt://generic-entity?number=0) rose.';
  assert.deepEqual(statuses(text), ["lost", "app"]);
  assert.equal(repairDraft(text), "Acme [NEEDS SOURCE] rose.");
});

test("ChatGPT links side by side do not run together", () => {
  const cite = (label, number) => `[${label}](chatgpt://url-citation?citation-number=${number})`;
  const text = `Rose ${cite("x.org", 0)}${cite("y.org", 1)} fast.`;
  assert.equal(repairDraft(text), "Rose x.org [NEEDS SOURCE] y.org [NEEDS SOURCE] fast.");
  assert.equal(repairDraft(text, { flag: false }), "Rose x.org y.org fast.");
  assert.equal(repairDraft("Rose[cite: 1][cite_start]Fell[cite: 2]."), "Rose [NEEDS SOURCE] Fell [NEEDS SOURCE].");
});

test("a ChatGPT address inside HTML or an image is left alone", () => {
  for (const text of [
    '<a href="chatgpt://url-citation?citation-number=0">x</a>',
    "<chatgpt://url-citation?citation-number=0>",
    "![logo](chatgpt://generic-entity?number=0)",
    "See chatgpt://generic-entity?number=0 here.",
  ]) {
    assert.deepEqual(statuses(text), ["check"], text);
    assert.equal(repairDraft(text), text);
  }
});

test("a content reference that stands for a reply or a file is left for a person", () => {
  for (const text of [
    '::chatgpt-content-reference{index="1" source_message_id="0a-1b"}',
    'Before.\n\n> ::chatgpt-content-reference{index="0"}',
    '1. ::chatgpt-content-reference{index="0"}',
    ':chatgpt-content-reference{index="3"}[report.html](sandbox:/mnt/data/report.html)',
  ]) {
    assert.deepEqual(statuses(text), ["check"], text);
    assert.equal(repairDraft(text), text);
  }
  assert.equal(
    repairDraft('As follows::chatgpt-content-reference{index="0"} next'),
    "As follows: [NEEDS SOURCE] next",
  );
  assert.equal(repairDraft('Rose ::chatgpt-content-reference{index="0"} mid'), "Rose [NEEDS SOURCE] mid");
});

test("keeps the link that an oai_citation marker still carries, without tracking", () => {
  const text =
    "Rates froze [oai_citation:0‡example.org](https://example.org/a?p=17&utm_source=chatgpt.com).";
  assert.equal(repairDraft(text), "Rates froze [example.org](https://example.org/a?p=17).");
  assert.equal(repairDraft(text, { flag: false }), repairDraft(text));
  assert.equal(findCitationMarkers(text)[0].detail, "https://example.org/a?p=17");
});

test("does not treat a chat attachment as a public link", () => {
  assert.deepEqual(statuses("Rates froze [oai_citation:0‡notes.pdf](sediment://file_1)"), ["lost"]);
});

test("cleans the tracking parameter from an ordinary link and keeps the rest", () => {
  assert.equal(
    repairDraft("See [the plan](https://example.org/x?utm_source=chatgpt.com#costs)."),
    "See [the plan](https://example.org/x#costs).",
  );
});

test("reads the path from Codex file citations", () => {
  const read = (text) => findCitationMarkers(text).map(({ status, detail }) => [status, detail]);
  assert.deepEqual(read(':codex-file-citation{path="/tmp/report.xlsx" purpose="source"}'), [
    ["file", "/tmp/report.xlsx"],
  ]);
  // A file Codex made did not stand for a source, so the draft keeps it to look at.
  for (const code of [
    ':codex-file-citation{path="/tmp/a.txt" purpose="output"}',
    ":codex-file-citation{path=/tmp/a.txt purpose=output}",
  ]) {
    assert.deepEqual(read(code), [["check", "/tmp/a.txt"]]);
    assert.equal(repairDraft(`Done. ${code}`), `Done. ${code}`);
  }
  assert.deepEqual(read("Rose【F:src/app.py†L2-L9】."), [["file", "src/app.py"]]);
  const older =
    ":codex-file-citation[codex-file-citation]{line_range_start=2 line_range_end=9 " +
    'path=src/a.py git_url="https://github.com/o/r/blob/main/src/a.py#L2-L9"}';
  assert.equal(
    repairDraft(`Rose ${older}.`),
    "Rose [src/a.py](https://github.com/o/r/blob/main/src/a.py#L2-L9).",
  );
  assert.equal(repairDraft(older.replaceAll("_", "\\_")), repairDraft(older));
  // Words inside a quoted path are part of the path.
  for (const path of ["a purpose=output b.pdf", "/a git_url=https://example.org/x.pdf"]) {
    assert.deepEqual(read(`:codex-file-citation{path="${path}" purpose="source"}`), [["file", path]]);
  }
  assert.deepEqual(read(':codex-file-citation{path="/tmp/a}b.md"}'), [["file", "/tmp/a}b.md"]]);
  assert.equal(
    read(':codex-file-citation{path="https://example.org/sheet?tab=Q1" purpose="source"}')[0][0],
    "link",
  );
});

test("a Grok render tag is a lost source only when it is a citation", () => {
  const tag = (type, argument, value) =>
    `<grok:render card_id="07c2c1" card_type="card" type="${type}">\n` +
    `<argument name="${argument}">${value}</argument>\n</grok:render>`;
  const citation = tag("render_inline_citation", "citation_id", 15);
  assert.equal(repairDraft(`Sales rose.${citation}${citation}\nNext.`), "Sales rose. [NEEDS SOURCE]\nNext.");
  assert.equal(repairDraft(`Sales rose.${citation}`, { flag: false }), "Sales rose.");
  const image = tag("render_searched_image", "image_id", 2);
  assert.equal(repairDraft(`A map. ${image}`), `A map. ${image}`);
  assert.deepEqual(findCitationMarkers(image).map(({ status }) => status), ["check"]);
  assert.equal(repairDraft('Rose.<grok:render type="render_inline_citation">10</grok:render>'), "Rose. [NEEDS SOURCE]");
  // Incomplete or escaped tags stay, but are still listed.
  for (const broken of ['Rose.<grok:render card_id="07c2c1"', "Rose.\\<grok:render card\\_id=1\\>", "Rose.&lt;grok:render&gt;"]) {
    assert.deepEqual(findCitationMarkers(broken).map(({ status }) => status), ["check"]);
    assert.equal(repairDraft(broken), broken);
  }
});

test("names the uploaded file when a file search marker does", () => {
  const [marker] = findCitationMarkers("Sales rose【4:0†report.pdf】.");
  assert.deepEqual([marker.status, marker.detail], ["file", "report.pdf"]);
});

test("Gemini opening tags go without being counted as a missing source", () => {
  const text = "[cite_start]The album came out in 1986[cite: 3]. [span_3](start_span)It sold well[span_3](end_span).";
  assert.equal(
    repairDraft(text),
    "The album came out in 1986 [NEEDS SOURCE]. It sold well [NEEDS SOURCE].",
  );
  assert.equal(reviewDraft(text).length, 2);
});

test("stacked markers become one job and one flag", () => {
  const text =
    "One fact. Another fact :contentReference[oaicite:18]{index=18} :contentReference[oaicite:19]{index=19}.";
  assert.equal(repairDraft(text), "One fact. Another fact [NEEDS SOURCE].");
  const [entry, ...rest] = reviewDraft(text);
  assert.deepEqual(rest, []);
  assert.equal(entry.markers.length, 2);
  assert.equal(entry.sentence, "Another fact.");
});

test("a sentence is not cut at a decimal point or a web address", () => {
  const [entry] = reviewDraft("Intro. Version 3.12 is on python.org since May citeturn0search0.");
  assert.equal(entry.sentence, "Version 3.12 is on python.org since May.");
});

test("removing a marker never joins two words or two paragraphs", () => {
  assert.equal(repairDraft("firstciteturn0search0Second", { flag: false }), "first Second");
  assert.equal(repairDraft("One. citeturn0search0 Two.", { flag: false }), "One. Two.");
  assert.equal(repairDraft("One. citeturn0search0\n\nTwo.", { flag: false }), "One.\n\nTwo.");
  assert.equal(repairDraft("- citeturn0search0\n- b"), "- [NEEDS SOURCE]\n- b");
});

test("leaves display blocks and source labels in place for a person", () => {
  for (const text of [
    "\uE200image_group\uE202{\"query\":[\"a\"]}\uE201",
    "iturn0image0turn0image1turn0image4",
    "Governance+3ISO+3",
    "https://ppl-ai-file-upload.s3.amazonaws.com/web/direct-files/1/a.pdf",
  ]) {
    assert.deepEqual(statuses(text), ["check"], text);
    assert.equal(repairDraft(text), text);
  }
});

test("ordinary writing passes through unchanged", () => {
  for (const text of [
    "We cite [1] and [2, 3], and link [a page](https://example.org/turn-around?x=1).",
    "The meeting is at GMT+3. Turn 0 is the first turn. Disney+ has 1 plan.",
    "See <cite>The Book</cite> and the 【note】 in the original.",
    "She will turn 20 in May; the return0 function returns 0.",
    "https://example.org/?utm_source=newsletter",
    "",
  ]) {
    assert.deepEqual(findCitationMarkers(text), [], text);
    assert.equal(repairDraft(text), text);
    assert.deepEqual(reviewDraft(text), []);
  }
});

test("a long draft is checked quickly", () => {
  const text = "Sales rose citeturn0search0. ".repeat(4000) + ":codex-file-citation{".repeat(4000);
  const started = performance.now();
  assert.equal(findCitationMarkers(text).length, 4000);
  // One long line, as pasted from an app that drops line breaks.
  const line = "Sales rose citeturn0search0. ".repeat(4000);
  assert.equal(reviewDraft(line).length, 1);
  assert.equal(repairDraft(line).split("[NEEDS SOURCE]").length, 4001);
  assert.ok(performance.now() - started < 2000);
});

test("the checker never sends or stores the draft", async () => {
  for (const file of ["modules/citation-markers.js", "citation-checker.js"]) {
    const source = await readFile(new URL(`../../frontend/src/js/${file}`, import.meta.url), "utf8");
    assert.doesNotMatch(source, /fetch\(|XMLHttpRequest|sendBeacon|localStorage|posthog|innerHTML/);
  }
});

test("tracking goes when punctuation follows the link, and the rest of the address is untouched", () => {
  for (const [before, after] of [
    ["https://e.org/x?utm_source=chatgpt.com.", "https://e.org/x."],
    ["https://e.org/x?utm_source=chatgpt.com, and", "https://e.org/x, and"],
    ["**https://e.org/x?utm_source=chatgpt.com**", "**https://e.org/x**"],
    ["https://e.org/x?a=b,c&k&utm_source=openai&z=a%20b.", "https://e.org/x?a=b,c&k&z=a%20b."],
    ["https://e.org/x?utm_source=chatgpt.com&q=1", "https://e.org/x?q=1"],
    ["[M](https://e.org/Moore's_law?utm_source=chatgpt.com)", "[M](https://e.org/Moore's_law)"],
    ["[p](https://e.org/x?f[0]=t&utm_source=openai)", "[p](https://e.org/x?f[0]=t)"],
    ['<a href="https://e.org/p?x=1&amp;utm_source=chatgpt.com">a</a>', '<a href="https://e.org/p?x=1">a</a>'],
    ["[oai_citation:0‡W](<https://e.org/p>) x", "[W](https://e.org/p) x"],
    ['[oai_citation:0‡W](https://e.org/p "T") x', "[W](https://e.org/p) x"],
    ["[x](https://e.org/Foo_(bar)?utm_source=chatgpt.com)", "[x](https://e.org/Foo_(bar))"],
    ["[oai_citation:0‡W](https://e.org/Foo_(bar)?utm_source=chatgpt.com)", "[W](https://e.org/Foo_(bar))"],
  ]) {
    assert.equal(repairDraft(before), after);
    assert.deepEqual(statuses(before), ["link"]);
  }
});

test("attribution codes are found with or without their opening bracket", () => {
  const code = '({"attribution":{"attributableIndex":"1009-1"}})';
  assert.equal(repairDraft(`Text ${code} more.`), "Text [NEEDS SOURCE] more.");
  assert.equal(repairDraft(`^[She won [sic] twice.]${code}`), "She won [sic] twice. [NEEDS SOURCE]");
  assert.deepEqual(statuses("(2018).]({“attribution”:{“attributableIndex”:“3795-0”}})"), ["lost"]);
});

test("code samples and addresses are reported but never edited", () => {
  for (const text of [
    "[link](https://e.org/turn0search0)",
    "`turn0search0` is an ID",
    "```\n  x = 'citeturn0search0'\n```",
    "1. Install it:\n   ```bash\n   echo '[web:1]'\n   ```\n",
    "> ```\n> echo '[web:1]'\n> ```\n",
    "Use ``a ` turn0search0`` here.",
  ]) {
    assert.deepEqual(statuses(text), ["check"], text);
    assert.equal(repairDraft(text), text);
    assert.equal(repairDraft(text, { flag: false }), text);
  }
  assert.deepEqual(statuses("My turn1move2 var"), []);
});

test("a code the model never closed is removed whole", () => {
  assert.equal(repairDraft("Rose. \uE200cite\uE202turn0search0 Next."), "Rose. [NEEDS SOURCE] Next.");
});

test("a marker that is already a link keeps its link", () => {
  assert.deepEqual(statuses("See [web:1](https://a.com/x)."), []);
});

test("finds every form of Claude's tag and leaves a real cite element alone", () => {
  for (const tag of [
    '<cite index="10-1,12-3:4">',
    '<cite index=\\"10-1\\">',
    "<cite index=”10-1”>",
    '<cite name="40" index="40-1">',
    '<CITE INDEX="10-1">',
  ]) {
    assert.equal(repairDraft(`${tag}Rose.</cite> End.`), "Rose. [NEEDS SOURCE] End.", tag);
  }
  assert.equal(repairDraft('Rose <cite index="106-1"/> fast.'), "Rose [NEEDS SOURCE] fast.");
  assert.equal(repairDraft('<cite index="1-1">Rose <cite index="2-1">fast</cite>', { flag: false }), "Rose fast");
  assert.deepEqual(findCitationMarkers("He wrote <cite>A Book</cite> and <cite data-index='x'>B</cite>."), []);
});

test("a cited passage may contain other tags", () => {
  assert.equal(
    repairDraft('<cite index="1-1">Rose <b>fast</b> now.</cite>'),
    "Rose <b>fast</b> now. [NEEDS SOURCE]",
  );
});

test("shows the whole sentence a code belongs to", () => {
  const first = (text) => reviewDraft(text).map(({ sentence }) => sentence);
  const oai = (label) => `[oai_citation:0‡${label}](https://${label}/1)`;
  assert.deepEqual(first("See [the plan](https://e.org/x?utm_source=chatgpt.com) for details. More."), [
    "See the plan for details.",
  ]);
  assert.deepEqual(first(`She was born in 1939. ${oai("a.com")} ${oai("b.com")}`), [
    "She was born in 1939.",
  ]);
  assert.deepEqual(first("First. Dr. Smith said so[cite: 1]."), ["Dr. Smith said so."]);
  assert.deepEqual(first("Sales in the U.S. rose[cite: 1]."), ["Sales in the U.S. rose."]);
  assert.deepEqual(first("Sales in the\nnorth rose[cite: 1]."), ["Sales in the north rose."]);
  assert.deepEqual(first("事实。第二句[cite: 2]。"), ["第二句。"]);
  assert.deepEqual(first("Sales rose.\n\nciteturn0search0"), ["Sales rose."]);
  assert.deepEqual(first("- One[cite: 1]\n- Two[cite: 2]"), ["One", "Two"]);
  assert.deepEqual(first("| A | Rose[cite: 1] |\r\n| B | Fell[cite: 2] |"), ["A | Rose |", "B | Fell |"]);
});

test("codes inside a cited passage are repaired too", () => {
  assert.equal(
    repairDraft('<cite index="1-1">Rose[cite: 2], see https://e.org/x?utm_source=openai now.</cite> End.'),
    "Rose [NEEDS SOURCE], see https://e.org/x now. [NEEDS SOURCE] End.",
  );
});

test("a heading or a bold line start does not change the sentence", () => {
  const first = (text) => reviewDraft(text)[0].sentence;
  assert.equal(first("## Sales in 2025\nSales rose 4%[cite: 1]."), "Sales rose 4%.");
  assert.match(first("Sales in the\n**north** rose[cite: 1]."), /^Sales in the .*north.* rose\.$/);
});

test("review time stays short on awkward input", () => {
  for (const [name, text] of Object.entries({
    rows: "Acme Ltd, 42 units[cite: 1]\n".repeat(7000),
    "codes in a list": "- [web:1]\n".repeat(20000),
    "codes alone": "citeturn0search0\n\n".repeat(10000),
    addresses: "https://example.com/page,".repeat(8000),
    "open tags": "<grok-card ".repeat(18000),
    "open render tags": '<grok:render a="citation"><argument name="a">1</argument>'.repeat(4000),
    spaces: `${" ".repeat(200000)}citeturn0search0`,
    brackets: "[".repeat(200000),
    "open links": "[a [b] ".repeat(30000),
    "opening tags": "[cite_start]".repeat(15000),
    "content references": ':chatgpt-content-reference{index="1"}[a '.repeat(5000),
    backticks: "` `` ".repeat(40000),
  })) {
    const started = performance.now();
    reviewDraft(text);
    repairDraft(text);
    assert.ok(performance.now() - started < 3000, `${name}: ${performance.now() - started} ms`);
  }
});
