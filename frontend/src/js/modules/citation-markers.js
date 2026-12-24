// Finds the citation codes that AI tools leave behind in copied or unparsed text.
// Runs only in the browser: this module makes no requests and stores nothing.
//
// status: "link"   the marker still carries a public URL
//         "file"   it names a file, but not one a reader can open
//         "lost"   it points at a source without saying which one
//         "format" display code around cited text, never a source by itself
//         "check"  left in place for a person to look at
export const NEEDS_SOURCE = "[NEEDS SOURCE]";

const hasFileExtension = (value) => /\.[a-z0-9]{2,5}$/i.test(value);

function cleanUrl(value) {
  try {
    const url = new URL(value);
    if (url.protocol !== "https:" && url.protocol !== "http:") {
      return "";
    }
    if (url.searchParams.get("utm_source") === "chatgpt.com") {
      url.searchParams.delete("utm_source");
    }
    return url.href;
  } catch {
    return "";
  }
}

function linkOrLost(url, label) {
  const target = cleanUrl(url);
  return target
    ? { status: "link", detail: target, text: `[${label || new URL(target).hostname}](${target})` }
    : { status: "lost" };
}

function codexCitation(attributes) {
  const match = /(?:^|\s)path\s*=\s*(?:"([^"\n]*)"|'([^'\n]*)'|([^\s}]+))/.exec(attributes);
  const path = match ? (match[1] ?? match[2] ?? match[3]) : "";
  if (/^https?:/i.test(path)) {
    return linkOrLost(path);
  }
  return path ? { status: "file", detail: path } : { status: "lost" };
}

const RULES = [
  {
    name: "oaicite",
    tool: "ChatGPT",
    pattern: /\u200B?:{1,2}contentReference\[oaicite:\d+\](?:\{index=\d+\})?/g,
    read: () => ({ status: "lost" }),
  },
  {
    name: "oai_citation",
    tool: "ChatGPT",
    pattern: /\[oai_citation:\d+[‡†]([^\]\n]*)\](?:\(([^)\s]+)\))?/g,
    read: ([, label, url]) => linkOrLost(url, label),
  },
  {
    // Citations still wrapped in their invisible private-use characters.
    name: "turn0search0",
    tool: "ChatGPT",
    pattern: /\uE200(?:file)?cite\uE202[^\uE200\uE201\n]*\uE201|\uEA01\d+\uEA02/g,
    read: () => ({ status: "lost" }),
  },
  {
    // Image strips, product cards and similar: they can hold words, so leave them.
    name: "display block",
    tool: "ChatGPT",
    pattern: /\uE200[^\uE200\uE201\n]*\uE201|(?<![A-Za-z0-9])i\s?(?:turn\d+image\d+[\s,]*)+(?<![\s,])/g,
    read: () => ({ status: "check" }),
  },
  {
    // The same marker after the invisible characters were dropped.
    name: "turn0search0",
    tool: "ChatGPT",
    pattern:
      /(?:(?:file)?cite\s?|(?<![A-Za-z0-9]))turn\d+[a-z]{3,12}\d+(?:[\s,\uE202]{0,2}turn\d+[a-z]{3,12}\d+)*(?:[ \uE202]?L\d+(?:-L\d+)?)?/g,
    read: () => ({ status: "lost" }),
  },
  {
    name: "attributableIndex",
    tool: "ChatGPT",
    pattern:
      /\^\[([^\]\n]*)\]\(\{["“”]attribution["“”]:\{["“”]attributableIndex["“”]:["“”][^"“”\n]*["“”]\}\}\)/g,
    read: ([, words]) => ({ status: "lost", keep: words }),
  },
  {
    name: "+1 source label",
    tool: "ChatGPT",
    pattern: /\+\d{1,2}[A-Z][^+\n.]{0,40}\+\d{1,2}(?!\d)/g,
    read: () => ({ status: "check" }),
  },
  {
    name: "【†】",
    tool: "OpenAI models, DeepSeek",
    pattern: /【\d+(?::\d+)?†([^】\n]*)】/g,
    read: ([, label]) =>
      hasFileExtension(label) ? { status: "file", detail: label } : { status: "lost" },
  },
  {
    name: "codex-file-citation",
    tool: "Codex",
    pattern: /:{1,3}codex-file-citation\{((?:[^}"'\n]|"[^"\n]*"|'[^'\n]*')*)\}/g,
    read: ([, attributes]) => codexCitation(attributes),
  },
  {
    name: "[cite: 1]",
    tool: "Gemini",
    pattern: /\[cite:\s?[^\]\n]{1,80}\]/g,
    read: () => ({ status: "lost" }),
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
    read: () => ({ status: "lost" }),
  },
  {
    name: "grok_card",
    tool: "Grok",
    pattern:
      /<grok-card\b[^>\n]*>(?:<\/grok-card>)?|\[\]\(grok_render_citation_card_json=\{[^}\n]*\}\)/g,
    read: () => ({ status: "lost" }),
  },
  {
    name: "[web:1]",
    tool: "Perplexity",
    pattern: /\[(?:web|attached_file):\d+\]/g,
    read: () => ({ status: "lost" }),
  },
  {
    name: "ppl-ai-file-upload",
    tool: "Perplexity",
    pattern: /https?:\/\/ppl-ai-file-upload[^\s)\]>"']+/g,
    read: () => ({ status: "check" }),
  },
  {
    name: "<cite index>",
    tool: "Claude",
    pattern: /<cite index=["'][^"'\n]*["']>([^<]*)<\/cite>/g,
    read: ([, words]) => ({ status: "lost", keep: words }),
  },
  {
    name: "utm_source=chatgpt.com",
    tool: "ChatGPT",
    pattern: /https?:\/\/[^\s)\]>"']*[?&]utm_source=chatgpt\.com[^\s)\]>"']*/g,
    read: ([url]) => {
      const target = cleanUrl(url);
      return target ? { status: "link", detail: target, text: target } : { status: "check" };
    },
  },
];

export function findCitationMarkers(text) {
  const found = [];
  RULES.forEach((rule, priority) => {
    for (const match of text.matchAll(rule.pattern)) {
      found.push({
        name: rule.name,
        tool: rule.tool,
        raw: match[0],
        start: match.index,
        end: match.index + match[0].length,
        priority,
        ...rule.read(match),
      });
    }
  });
  found.sort((a, b) => a.start - b.start || a.priority - b.priority);

  let reached = 0;
  return found.filter((marker) => {
    if (marker.start < reached) {
      return false;
    }
    reached = marker.end;
    return true;
  });
}

// Rebuilds the draft. A marker that lost its source becomes [NEEDS SOURCE], or
// nothing when `flag` is false. Links that survived are kept without tracking.
export function repairDraft(text, { flag = true } = {}) {
  let output = "";
  let position = 0;

  const removeMarker = (insert, next) => {
    const glued = /[^\s([]$/.test(output) && /^[\p{L}\p{N}]/u.test(next);
    if (insert) {
      const before = output.replace(/[ \t]+$/, "");
      if (before.endsWith(insert)) {
        output = before;
      } else {
        output = before === "" || before.endsWith("\n") ? output + insert : `${before} ${insert}`;
      }
      if (/^[\p{L}\p{N}]/u.test(next)) {
        output += " ";
      }
    } else if (glued) {
      output += " ";
    } else if (/^(?:[ \t]*$|[ \t]*\n|[\s.,;:!?)])/.test(next)) {
      output = output.replace(/[ \t]+$/, "");
    }
  };

  for (const marker of findCitationMarkers(text)) {
    output += text.slice(position, marker.start);
    position = marker.end;
    const next = text.slice(position, position + 40);
    if (marker.status === "check") {
      output += marker.raw;
    } else if (marker.status === "link") {
      output += marker.text;
    } else if (marker.status !== "format") {
      // Opening tags ("format") sit against the words they wrap, so only the tag goes.
      output += marker.keep ?? "";
      removeMarker(flag ? NEEDS_SOURCE : "", next);
    }
  }
  return output + text.slice(position);
}

function sentenceAround(text, marker) {
  const lineStart = text.lastIndexOf("\n", marker.start - 1) + 1;
  const lineEnd = text.indexOf("\n", marker.end);
  const tidy = (value) =>
    repairDraft(value, { flag: false })
      .replace(/^[\s>#*-]+/, "")
      .replace(/\s+/g, " ")
      .trim();
  const before = tidy(text.slice(lineStart, marker.start) + (marker.keep ?? ""));
  const sentences = before.match(/[^.!?]+(?:[.!?](?!\s|$)[^.!?]*)*[.!?]*/g);
  const sentence = (sentences ?? [])
    .map((part) => part.trim())
    .findLast((part) => /[\p{L}\p{N}]/u.test(part));
  return sentence || tidy(text.slice(marker.end, lineEnd === -1 ? undefined : lineEnd));
}

// One entry per sentence, so stacked markers become one job for the editor.
export function reviewDraft(text) {
  const entries = [];
  for (const marker of findCitationMarkers(text)) {
    if (marker.status === "format") {
      continue;
    }
    const sentence = sentenceAround(text, marker);
    const previous = entries.at(-1);
    if (previous && previous.sentence === sentence && previous.status === marker.status) {
      previous.markers.push(marker);
    } else {
      entries.push({ sentence, status: marker.status, markers: [marker] });
    }
  }
  return entries;
}
