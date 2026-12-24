import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const moduleUrl = new URL("../../frontend/src/js/modules/citation-markers.js", import.meta.url);
const { findCitationMarkers, repairDraft, reviewDraft } = await import(moduleUrl);

const statuses = (text) => findCitationMarkers(text).map(({ status }) => status);

// Shapes quoted on Wikipedia's AI markup page, in OpenAI's and Codex's own sources,
// and in public bug reports. Wording is ours.
const LOST = {
  oaicite: "Sales rose :contentReference[oaicite:16]{index=16}.",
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
  assert.deepEqual(read(':codex-file-citation{path="/tmp/report.xlsx" purpose="output"}'), [
    ["file", "/tmp/report.xlsx"],
  ]);
  assert.deepEqual(read(":codex-file-citation{path=/tmp/a.txt purpose=output}"), [
    ["file", "/tmp/a.txt"],
  ]);
  assert.deepEqual(read(':codex-file-citation{path="/tmp/a}b.md"}'), [["file", "/tmp/a}b.md"]]);
  assert.equal(
    read(':codex-file-citation{path="https://example.org/sheet?tab=Q1" purpose="source"}')[0][0],
    "link",
  );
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
  assert.equal(entry.sentence, "Another fact");
});

test("a sentence is not cut at a decimal point or a web address", () => {
  const [entry] = reviewDraft("Intro. Version 3.12 is on python.org since May citeturn0search0.");
  assert.equal(entry.sentence, "Version 3.12 is on python.org since May");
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
  assert.ok(performance.now() - started < 2000);
});

test("the checker never sends or stores the draft", async () => {
  for (const file of ["modules/citation-markers.js", "citation-checker.js"]) {
    const source = await readFile(new URL(`../../frontend/src/js/${file}`, import.meta.url), "utf8");
    assert.doesNotMatch(source, /fetch\(|XMLHttpRequest|sendBeacon|localStorage|posthog|innerHTML/);
  }
});
