import { copyText } from "./modules/clipboard.js";
import { repairDraft, reviewDraft } from "./modules/citation-markers.js";

const LABELS = {
  link: "Link kept",
  file: "File name only",
  lost: "Source lost",
  app: "Link removed, words kept",
  check: "Look at this one",
};

const plural = (count, word) => `${count} ${word}${count === 1 ? "" : "s"}`;

function summary(entries) {
  if (entries.length === 0) {
    return "No known citation codes found. That says nothing about whether the claims are right.";
  }
  const count = (status) => entries.filter((entry) => entry.status === status).length;
  const parts = [
    [count("lost") + count("file"), "needs a source", "need a source"],
    [count("link"), "still has a link", "still have a link"],
    [count("app"), "has a link that only ChatGPT can open", "have links that only ChatGPT can open"],
    [count("check"), "needs a look", "need a look"],
  ]
    .filter(([total]) => total > 0)
    .map(([total, one, many]) => `${total} ${total === 1 ? one : many}`);
  return `${plural(entries.length, "place")} to fix: ${parts.join(", ")}.`;
}

function entryItem({ sentence, status, markers }) {
  const item = document.createElement("li");
  item.className = "py-4";

  const label = document.createElement("p");
  label.className = "app-meta";
  const tools = [...new Set(markers.map(({ tool }) => tool))].join(", ");
  label.textContent = `${LABELS[status]} · ${tools}`;

  const claim = document.createElement("p");
  claim.className = "mt-1 text-base/7 break-words text-ink";
  claim.textContent = sentence || "No sentence next to this code";

  const code = document.createElement("p");
  code.className = "mt-1 font-mono text-xs/5 break-all text-mute";
  const details = markers.map(({ detail, shown, raw }) => detail || (shown || raw).replace(/[\uE000-\uF8FF]/g, ""));
  code.textContent = [...new Set(details)].join("  ");

  item.append(label, claim, code);
  return item;
}

function initCitationChecker(root) {
  const find = (name) => root.querySelector(`[data-checker-${name}]`);
  const input = find("input");
  const flag = find("flag");
  const result = find("result");
  const output = find("output");
  const copy = find("copy");

  const render = () => {
    const entries = reviewDraft(input.value);
    find("summary").textContent = summary(entries);
    find("list").replaceChildren(...entries.map(entryItem));
    output.value = repairDraft(input.value, { flag: flag.checked });
    find("output-group").hidden = entries.length === 0;
    result.hidden = false;
  };

  find("run").addEventListener("click", render);
  flag.addEventListener("change", () => {
    if (!result.hidden) {
      render();
    }
  });
  find("example").addEventListener("click", () => {
    // Template indentation is not part of the sample.
    input.value = find("sample").content.textContent.trim().replace(/\n\s+/g, "\n");
    render();
  });
  copy.addEventListener("click", async () => {
    const label = copy.textContent;
    copy.textContent = (await copyText(output.value)) ? "Copied" : "Copy failed";
    window.setTimeout(() => {
      copy.textContent = label;
    }, 1600);
  });
  root.hidden = false;
}

document.querySelectorAll("[data-citation-checker]").forEach(initCitationChecker);
