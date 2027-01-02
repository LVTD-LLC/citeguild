// Finds the citation codes that AI tools leave behind in copied or unparsed text.
// Runs only in the browser: this module makes no requests and stores nothing.
//
// status: "link"   the marker still carries a public URL
//         "file"   it names a file, but not one a reader can open
//         "lost"   it points at a source without saying which one
//         "app"    a link that opens nothing outside the app, on words worth keeping
//         "format" display code around cited text, never a source by itself
//         "check"  left in place for a person to look at
export const NEEDS_SOURCE = "[NEEDS SOURCE]";

const hasFileExtension = (value) => /\.[a-z0-9]{2,5}$/i.test(value);

// Result types seen in leaked IDs. Without a `cite` prefix, an unknown word
// between the numbers is more likely to be a name in somebody's text or code.
const TURN_TYPES =
  "(?:search|news|image|file|view|product|sports|forecast|finance|calculator|academia|fetch|click|url|block)";
// One level of parentheses is part of an address, as in /wiki/Name_(place).
// A bracket is too, unless it opens one of the codes below.
const URL_PART =
  "(?:[^\\s()<>\"`\\[【\\uE000-\\uF8FF]|\\[(?!cite|oai|web:|attached_file|span_)|\\([^\\s()]{0,500}\\))";
const APP_LINK =
  "chatgpt://(?:url-citation|generic-entity|product-details?)\\?[a-z-]*number=\\d+(?:&[a-z-]+=[A-Za-z0-9_-]*)*";
// Quotes may be curly after a paste, or escaped when the answer was saved as JSON.
const CLAUDE_TAG = "<(?:[a-z]+:)?cite\\s(?:[^<>\\n]{0,200}\\s)?index=[^<>\\n]{1,400}>";
const TRACKING = "utm_source=(?:chatgpt\\.com|openai(?:\\.com)?)";

// Removes only the tracking label. The rest of the address stays byte for byte,
// because rewriting a query can break signed links.
function cleanUrl(value) {
  if (!/^https?:\/\/[^/]/i.test(value)) {
    return "";
  }
  const tracking = new RegExp(`([?&]|&amp;)${TRACKING}(?=[&#]|$)(&amp;|&)?`, "g");
  return value.replace(tracking, (_, before, after) => (after ? before : ""));
}

function linkOrLost(url, label) {
  const target = cleanUrl(url ?? "");
  if (!target) {
    return { status: "lost" };
  }
  return { status: "link", detail: target, text: `[${label || target.split("/")[2]}](${target})` };
}

function codexCitation(attributes) {
  const values = {};
  for (const [, key, double, single, bare] of attributes.matchAll(
    /([\w\\-]{1,60})\s*=\s*(?:"([^"\n]*)"|'([^'\n]*)'|([^\s}]+))/g,
  )) {
    // Some exports put a backslash in front of each underscore, as in git\_url.
    values[key.replaceAll("\\", "")] = double ?? single ?? bare;
  }
  const { path = "", git_url: address = "", purpose } = values;
  // An older form also holds the address of the cited lines on GitHub.
  for (const url of [address, path]) {
    if (/^https?:/i.test(url)) {
      return linkOrLost(url.trim().replaceAll("\\", "").replace(/\s/g, "%20"), url === path ? "" : path);
    }
  }
  if (!path) {
    return { status: "lost" };
  }
  // A file Codex made is a result, so the sentence did not lose a source.
  return { status: purpose === "output" ? "check" : "file", detail: path };
}

const lost = () => ({ status: "lost" });
const check = () => ({ status: "check" });

const RULES = [
  {
    name: "oaicite",
    tool: "ChatGPT",
    pattern: /\u200B?:{1,2}contentReference\[oaicite:\d+\](?:\{index=\d+\})?/g,
    read: lost,
  },
  {
    // On a line of its own with two colons, it stands for a whole reply or block.
    name: "chatgpt-content-reference block",
    tool: "ChatGPT",
    pattern:
      /(?<=^[ \t>*#+-]{0,20}(?:\d{1,9}[.)][ \t]{1,4})?):{2,3}chatgpt-content-reference(?:\{[^}\n]{0,300}\})?/gm,
    read: check,
  },
  {
    // In front of a file ChatGPT made, it marks the file and not a source.
    name: "chatgpt-content-reference",
    tool: "ChatGPT",
    pattern:
      /(?:(?<=\s):)?:chatgpt-content-reference(?:\{[^}\n]{0,300}\})?( ?\[[^\]\n]{0,300}\]\((?:sandbox|computer):[^)\n]{0,1000}\))?/g,
    read: ([, file]) => ({ status: file ? "check" : "lost" }),
  },
  {
    // Links that open nothing outside ChatGPT. The words stay, along with any code
    // inside them. Only a url-citation stood for a source: the others sit on a name.
    name: "chatgpt:// link",
    tool: "ChatGPT",
    pattern: new RegExp(
      `(?<!!)\\[((?:[^[\\]\\n]|\\[[^[\\]\\n]*\\]){0,300})\\]\\(<?(${APP_LINK})>?(?:[ \\t]+"[^"\\n]{0,300}")?\\)`,
      "dg",
    ),
    read: ([, , detail]) =>
      detail.startsWith("chatgpt://url-citation")
        ? { status: "lost", detail }
        : { status: "app", detail, text: "", inline: true },
  },
  {
    // The same address outside a Markdown link. Inside HTML or a link that could
    // not be read, cutting it out would break the markup.
    name: "chatgpt:// address",
    tool: "ChatGPT",
    pattern: new RegExp(`(["'=<]|\\]\\(<?)?${APP_LINK}`, "g"),
    read: ([raw, before]) => ({
      status: !before && raw.startsWith("chatgpt://url-citation") ? "lost" : "check",
    }),
  },
  {
    name: "oai_citation",
    tool: "ChatGPT",
    pattern: /\[oai_citation:\d+[‡†]([^\]\n]*)\](?:\((?:<([^>\n]+)>|((?:[^()\s]|\([^()\s]*\))+))(?:\s+"[^"\n]*")?\))?/g,
    read: ([, label, bracketed, url]) => linkOrLost(bracketed ?? url, label),
  },
  {
    // Citations with their invisible private-use characters, closed or not.
    name: "turn0search0",
    tool: "ChatGPT",
    pattern:
      /\uE200(?:file)?cite(?:\uE202[^\uE200-\uE202\n]*)+\uE201|\uE200(?:file)?cite(?:\uE202(?:turn\d+[a-z]+\d+|L\d+(?:-L\d+)?))+|\uEA01\d+\uEA02/g,
    read: lost,
  },
  {
    // Image strips, product cards and similar: they can hold words, so leave them.
    name: "display block",
    tool: "ChatGPT",
    pattern: /\uE200[^\uE200\uE201\n]*\uE201|(?<![A-Za-z0-9])i\s?turn\d+image\d+(?:[\s,]?turn\d+image\d+)*/g,
    read: check,
  },
  {
    // The same marker after the invisible characters were dropped.
    name: "turn0search0",
    tool: "ChatGPT",
    pattern: new RegExp(
      `(?:(?:file)?cite\\s?turn\\d+[a-z]{3,12}\\d+|(?<![A-Za-z0-9])turn\\d+${TURN_TYPES}\\d+)` +
        `(?:[\\s,]{0,2}turn\\d+${TURN_TYPES}\\d+)*(?: ?L\\d+(?:-L\\d+)?)?`,
      "g",
    ),
    read: lost,
  },
  {
    name: "attributableIndex",
    tool: "ChatGPT",
    // Group 1 is the text the code wraps. It stays, along with any code inside it.
    pattern:
      /(?:\^\[((?:[^[\]\n]|\[[^[\]\n]*\](?:\([^)\s]*\))?)*)\])?\(\{["“”]attribution["“”]:\{["“”]attributableIndex["“”]:["“”][^"“”\n]*["“”]\}\}\)/dg,
    read: lost,
  },
  {
    name: "+1 source label",
    tool: "ChatGPT",
    pattern: /\+\d{1,2}[A-Z][^+\n.]{0,40}\+\d{1,2}(?!\d)|(?<![\w+])[A-Z][A-Za-z]{3,30}\+\d{1,2}(?![\w+])/g,
    read: check,
  },
  {
    name: "【†】",
    tool: "OpenAI models, DeepSeek",
    pattern: /【\d+(?::\d+)?†([^】\n]*)】/g,
    read: ([, label]) => (hasFileExtension(label) ? { status: "file", detail: label } : lost()),
  },
  {
    // The format Codex used in 2025: a file in the project and its lines.
    name: "【F:†】",
    tool: "Codex",
    pattern: /【F:([^†】\n]{1,500})†[^】\n]{0,60}】/g,
    read: ([, path]) => ({ status: "file", detail: path }),
  },
  {
    name: "codex-file-citation",
    tool: "Codex",
    pattern:
      /:{1,3}codex-file-citation(?:\[[^\]\n]{0,300}\])?\{((?:[^}"'\n]|"[^"\n]{0,1000}"|'[^'\n]{0,1000}'){0,1000})\}/g,
    read: ([, attributes]) => codexCitation(attributes),
  },
  {
    name: "[cite: 1]",
    tool: "Gemini",
    pattern: /\[cite:\s?[^\]\n]{1,80}\](?!\((?!\{))/g,
    read: lost,
  },
  {
    name: "[cite_start]",
    tool: "Gemini",
    pattern: /\[cite_(?:start|end)\]|\[span_\d+\]\(start_span\)/g,
    read: () => ({ status: "format" }),
  },
  {
    name: "[span_1](end_span)",
    tool: "Gemini",
    pattern: /\[span_\d+\]\(end_span\)/g,
    read: lost,
  },
  {
    // Google's temporary link to a source. It may still open, so it stays in place
    // until a person has copied the address of the page it leads to.
    name: "grounding-api-redirect",
    tool: "Gemini (temporary link)",
    pattern:
      /(?:https?:(?:\\?\/){2})?vertexaisearch\.cloud\.google\.com\\?\/grounding-api-redirect\\?\/[\w=%+/-]+/gi,
    read: check,
  },
  {
    // Only a citation tag stood for a source. The others held an image or a file.
    name: "<grok:render>",
    tool: "Grok",
    pattern:
      /<grok:render\b([^<>\n]{0,300})>(?:\s{0,20}<argument\b[^<>\n]{0,100}>[^<]{0,2000}<\/argument>){0,10}\s{0,20}\d{0,6}\s{0,20}<\/grok:render>/g,
    read: ([, attributes]) => ({ status: /render_inline_citation/.test(attributes) ? "lost" : "check" }),
  },
  {
    // Cut off or escaped: where the tag ends is unclear, so a person removes it.
    name: "<grok:render>",
    tool: "Grok",
    pattern: /(?:\\?<|&lt;)grok:render\b/g,
    read: check,
  },
  {
    name: "grok_card",
    tool: "Grok",
    pattern:
      /<grok-card\b[^>\n]{0,300}>(?:<\/grok-card>)?|\[\]\(grok_render_citation_card_json=\{[^}\n]*\}\)/g,
    read: lost,
  },
  {
    name: "[web:1]",
    tool: "Perplexity",
    pattern: /\[(?:web|attached_file):\d+\](?!\((?!\{))/g,
    read: lost,
  },
  {
    name: "ppl-ai-file-upload",
    tool: "Perplexity",
    pattern: /https?:\/\/ppl-ai-file-upload[^\s)\]>"']+/g,
    read: check,
  },
  {
    name: "<cite index>",
    tool: "Claude",
    pattern: new RegExp(`${CLAUDE_TAG}((?:(?!</?(?:[a-z]+:)?cite\\b)[\\s\\S])*)</(?:[a-z]+:)?cite>`, "dgi"),
    read: lost,
  },
  {
    // A tag that is never closed, or that holds another one.
    name: "<cite index>",
    tool: "Claude",
    pattern: new RegExp(CLAUDE_TAG, "gi"),
    read: lost,
  },
  {
    name: "utm_source=chatgpt.com",
    tool: "ChatGPT",
    // Stops before the punctuation that follows a bare link in a sentence.
    pattern: new RegExp(
      `https?://${URL_PART}{1,2000}?(?:[?&]|&amp;)${TRACKING}(?![\\w.-]*\\w)` +
        `(?:[&#]${URL_PART}{0,2000}(?<![.,;:!?*'|\\]]))?`,
      "g",
    ),
    read: ([url]) => ({ status: "link", detail: cleanUrl(url), text: cleanUrl(url), inline: true }),
  },
];

// Fences may sit in a list item or a quote. Inline code may use several backticks.
const CODE =
  /^[ \t>]*(?:(?:[-*+]|\d+[.)])[ \t]+)?(`{3,}|~{3,})[^\n]*\n[\s\S]*?^[ \t>]*\1|(?<!`)(`{1,2})(?!`)[^\n]{0,1000}?[^`\n]\2(?!`)/gm;
const ADDRESS = new RegExp(`https?://${URL_PART}{1,2000}`, "g");

const ranges = (text, pattern) =>
  Array.from(text.matchAll(pattern), (match) => [match.index, match.index + match[0].length]);

// Both lists are in text order, so one pass is enough.
function markWithin(markers, spans, applies) {
  let index = 0;
  for (const marker of markers) {
    while (index < spans.length && spans[index][1] <= marker.start) {
      index += 1;
    }
    if (index < spans.length && spans[index][0] < marker.start && applies(marker)) {
      marker.status = "check";
      marker.detail = undefined;
    }
  }
}

export function findCitationMarkers(text) {
  const found = [];
  RULES.forEach((rule, priority) => {
    const add = (start, end, reading) =>
      found.push({
        name: rule.name,
        tool: rule.tool,
        raw: text.slice(start, end),
        start,
        end,
        priority,
        ...reading,
      });
    for (const match of text.matchAll(rule.pattern)) {
      const end = match.index + match[0].length;
      const wrapped = match.indices?.[1];
      if (wrapped) {
        add(match.index, wrapped[0], { status: "format" });
        add(wrapped[1], end, { ...rule.read(match), shown: text.slice(match.index, wrapped[0]) });
      } else {
        add(match.index, end, rule.read(match));
      }
    }
  });
  found.sort((a, b) => a.start - b.start || a.priority - b.priority);

  let reached = 0;
  const markers = found.filter((marker) => {
    if (marker.start < reached) {
      return false;
    }
    reached = marker.end;
    return true;
  });
  // Never edit code samples, or an ID that is part of a longer address.
  markWithin(markers, ranges(text, CODE), () => true);
  markWithin(markers, ranges(text, ADDRESS), ({ name }) => name === "turn0search0");
  return markers;
}

function trimSpaces(value) {
  let end = value.length;
  while (end > 0 && (value[end - 1] === " " || value[end - 1] === "\t")) {
    end -= 1;
  }
  return value.slice(0, end);
}

// Joins the text around the markers. `replace` returns what stands in for each one:
// { text } goes in as it is, { flag } is set apart by spaces, {} closes the gap.
// `offsets` holds where each marker ended up.
function rebuild(text, markers, replace) {
  const pieces = [];
  const offsets = [];
  let length = 0;
  let position = 0;
  let previous = "";
  let flagged = false;
  // Where the text goes on after each marker. Opening tags vanish, so skip those.
  const visible = markers.map(({ end }) => end);
  for (let index = markers.length - 2; index >= 0; index -= 1) {
    const { start, status } = markers[index + 1];
    if (status === "format" && start === visible[index]) {
      visible[index] = visible[index + 1];
    }
  }

  const push = (piece) => {
    if (piece) {
      pieces.push(piece);
      length += piece.length;
      previous = piece;
    }
  };

  markers.forEach((marker, index) => {
    const { text: literal, flag } = replace(marker);
    let between = text.slice(position, marker.start);
    position = marker.end;
    const next = text.slice(visible[index], visible[index] + 40);
    const nextIsWord = /^[\p{L}\p{N}]/u.test(next);

    if (literal !== undefined) {
      push(between);
      offsets.push(length);
      push(literal);
      flagged = flagged && between.trim() === "" && literal === "";
      return;
    }
    const trimmed = trimSpaces(between);
    const lineStart = trimmed === "" ? previous === "" || previous.endsWith("\n") : trimmed.endsWith("\n");
    if (flag) {
      const repeat = flagged && trimmed === "";
      if (!repeat) {
        push(lineStart ? between : trimmed);
        offsets.push(length);
        push(lineStart || /[([{"'“‘*_]$/.test(trimmed) ? flag : ` ${flag}`);
      } else {
        offsets.push(length);
      }
      flagged = true;
      if (nextIsWord) {
        push(" ");
      }
      return;
    }
    if (!lineStart && /^(?:[ \t]*(?:\r?\n|$)|[\s.,;:!?)])/.test(next)) {
      between = trimmed;
    }
    push(between);
    offsets.push(length);
    if (nextIsWord && /[^\s([{"'“‘*_]$/.test(previous)) {
      push(" ");
    }
  });
  push(text.slice(position));
  return { text: pieces.join(""), offsets };
}

// Rebuilds the draft. A marker that lost its source becomes [NEEDS SOURCE], or
// nothing when `flag` is false. Links that survived are kept without tracking.
export function repairDraft(text, { flag = true } = {}) {
  return rebuild(text, findCitationMarkers(text), ({ status, raw, text: link }) => {
    if (status === "check") {
      return { text: raw };
    }
    if (status === "link" || status === "app") {
      return { text: link };
    }
    // Opening tags sit against the words they wrap, so only the tag goes.
    return status === "format" ? { text: "" } : { flag: flag ? NEEDS_SOURCE : "" };
  }).text;
}

const BLOCK_START = /^\s*(?:[-*+]\s|[>|]|#{1,6}\s|\d+[.)]\s|$)/;
const HEADING = /^\s*#{1,6}\s/;
const LONGEST_SENTENCE = 400;
const ABBREVIATION = /(?:^|[\s(])(?:Dr|Mr|Mrs|Ms|Prof|St|No|Inc|vs|e\.g|i\.e|[A-Z])\.\s*$/;

function splitParagraphs(text) {
  const paragraphs = [];
  let start = 0;
  for (const line of text.split(/(?<=\n)/)) {
    const last = paragraphs.at(-1);
    if (last && !last.closed && !BLOCK_START.test(line)) {
      last.end = start + line.length;
    } else {
      const closed = line.trim() === "" || HEADING.test(line);
      paragraphs.push({ start, end: start + line.length, closed });
    }
    start += line.length;
  }
  return paragraphs;
}

function splitSentences(paragraph) {
  // Same length as the original, so positions still line up.
  const masked = paragraph
    .replace(/https?:\/\/[^\s)]+/g, (url) => "x".repeat(url.length))
    .replace(/[\r\n]/g, " ");
  if (typeof Intl === "undefined" || !Intl.Segmenter) {
    return [{ start: 0, end: paragraph.length }];
  }
  const sentences = [];
  let joinNext = false;
  for (const { index, segment } of new Intl.Segmenter("en", { granularity: "sentence" }).segment(masked)) {
    const end = index + segment.length;
    if (joinNext || (sentences.length > 0 && !/[\p{L}\p{N}]/u.test(segment))) {
      sentences.at(-1).end = end;
    } else {
      sentences.push({ start: index, end });
    }
    joinNext = ABBREVIATION.test(segment);
  }
  return sentences;
}

const tidy = (value) =>
  value
    .replace(/\[([^\]\n]*)\]\([^)\n]*\)+/g, "$1")
    .replace(/^[\s>#*+|-]+/, "")
    .replace(/[\uE000-\uF8FF]/g, "")
    .replace(/\s+/g, " ")
    .trim();

function sentenceFinder(text) {
  const paragraphs = splitParagraphs(text);
  let index = 0;

  const sentencesIn = (paragraph) => {
    paragraph.sentences ??= splitSentences(text.slice(paragraph.start, paragraph.end)).map(
      ({ start, end }) => ({ start: paragraph.start + start, end: paragraph.start + end }),
    );
    return paragraph.sentences;
  };
  const read = (sentence) => (sentence.text ??= tidy(text.slice(sentence.start, sentence.end)));
  const hasWords = (value) => /[\p{L}\p{N}]/u.test(value);

  // Rows without full stops can form one huge "sentence", so show the nearby part.
  const readNear = (sentence, offset) => {
    if (sentence.end - sentence.start <= LONGEST_SENTENCE) {
      return read(sentence);
    }
    const line = text.lastIndexOf("\n", Math.max(offset - 1, 0)) + 1;
    const from = Math.max(sentence.start, line, offset - LONGEST_SENTENCE);
    const near = tidy(text.slice(from, Math.max(offset, from)));
    return near || tidy(text.slice(offset, Math.min(sentence.end, offset + LONGEST_SENTENCE)));
  };

  // For a code alone on its line. Each answer is kept, so runs of them stay fast.
  const textAbove = (start) => {
    let answer = "";
    for (let back = start - 1; back >= 0; back -= 1) {
      const paragraph = paragraphs[back];
      const sentence = sentencesIn(paragraph).findLast(({ start: from, end }) =>
        hasWords(text.slice(from, end)),
      );
      if (sentence) {
        answer = readNear(sentence, sentence.end);
        break;
      }
      if (paragraph.above !== undefined) {
        answer = paragraph.above;
        break;
      }
    }
    paragraphs[start].above = answer;
    return answer;
  };

  // Positions must be asked for in text order.
  return (offset) => {
    while (index < paragraphs.length - 1 && paragraphs[index].end <= offset) {
      index += 1;
    }
    const paragraph = paragraphs[index];
    if (!paragraph) {
      return "";
    }
    const sentences = sentencesIn(paragraph);
    paragraph.cursor ??= 0;
    while (paragraph.cursor < sentences.length - 1 && sentences[paragraph.cursor + 1].start < offset) {
      const upcoming = sentences[paragraph.cursor + 1];
      if (!hasWords(text.slice(upcoming.start, offset))) {
        break;
      }
      paragraph.cursor += 1;
    }
    const here = sentences[paragraph.cursor];
    const sentence = here ? readNear(here, offset) : "";
    if (hasWords(sentence)) {
      return sentence;
    }
    return paragraph.above ?? textAbove(index);
  };
}

// One entry per sentence, so stacked markers become one job for the editor.
export function reviewDraft(text) {
  const markers = findCitationMarkers(text);
  const plain = rebuild(text, markers, ({ status, raw, text: link, inline }) => {
    if (status === "check" || inline) {
      return { text: status === "check" ? raw : link };
    }
    return status === "format" ? { text: "" } : { flag: "" };
  });
  const sentenceAt = sentenceFinder(plain.text);
  const entries = [];
  markers.forEach((marker, position) => {
    const sentence = sentenceAt(plain.offsets[position]);
    if (marker.status === "format") {
      return;
    }
    const previous = entries.at(-1);
    if (previous && previous.sentence === sentence && previous.status === marker.status) {
      previous.markers.push(marker);
    } else {
      entries.push({ sentence, status: marker.status, markers: [marker] });
    }
  });
  return entries;
}
