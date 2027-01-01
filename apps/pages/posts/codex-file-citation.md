---
title: "codex-file-citation: What It Means and How to Turn It Into a Link"
description: "What :codex-file-citation{path=...} means in ChatGPT and Codex output, how to find the file it names, and a script that turns the code into a link."
published_at: "2027-01-01"
author: "CiteGuild"
keywords: ["codex-file-citation", ":codex-file-citation", "chatgpt codex-file-citation", "source codex file citation", "codex file citation meaning"]
topics: ["AI writing agents", "Codex", "citation verification"]
related: [ai-citation-markers, codex-writing-sources, stop-ai-inventing-citations]
howto_steps:
  - name: "Look at the path"
    text: "The text after path= is the file. A path such as /Users/sam/report.pdf is on the computer where Codex ran. A path that starts with https:// is a web page."
  - name: "Get the file"
    text: "Open the path on that computer, or open the original chat and get the file from there. Copy it into your project if readers need it."
  - name: "Preview the replacements"
    text: "From the top folder of your project, run python3 codex_links.py on the Markdown file. It shows what each code would become."
  - name: "Write the replacements"
    text: "Run the script again with --write. Files it finds in the project become links, and the rest become plain file names."
  - name: "Give readers a source they can open"
    text: "For each code with purpose source, link the public version of the document, or say in the text where the figure comes from."
faqs:
  - question: "What does codex-file-citation mean?"
    answer: "It is a code that Codex writes when its answer refers to a file. The path names the file. The Codex app or terminal is supposed to show a file link in its place, so you only see the code when that step did not happen or when you copied the raw text."
  - question: "How do I open the file?"
    answer: "Copy the text between the quotes after path= and open it on the computer where Codex ran. It will not open on another computer, on your phone or from a website. If the path starts with https://, open it in a browser."
  - question: "What is the difference between purpose source and purpose output?"
    answer: "Output is a file Codex made or changed for you. Source is a file it used to answer you. Only a source code stands for a citation."
  - question: "Can I just delete the code?"
    answer: "Read the sentence first. The code often stands in place of the file name, so deleting it can leave a hole, as in 'The review of is due Friday.' Put the file name or a link there instead."
  - question: "Is it safe to publish the code?"
    answer: "It does no harm to the page, but the path can show your user name and your folder names. More than half of the public files we read had a user's folder in a path. Replace the codes before you share the file."
---

*Codex's source code, its bug reports and a copy of its PDF instructions were read on January 1, 2027. On the same day we counted these codes in 404 public files. We did not reproduce each problem in the apps.*

You asked ChatGPT or Codex for a report, and the answer has this in it:

```text
:codex-file-citation{path="/Users/sam/museum/output/visitors.pdf" purpose="output"}
```

It is a link to a file, written in a form that only Codex can draw. The file is the one in `path`, and it is on the computer where Codex ran. To open it, copy the text between the quotes and open it there. If it starts with `https://`, open it in your browser.

If the code is in a document you plan to share, replace it. Nobody else can open that path, and it often shows your user name.

On this page: [read the code](#read-the-code), [why you see it](#why-you-see-it), [what we found in public files](#what-we-found), [replace the codes](#replace), [when the file was a source](#sources), [ask for normal links](#agents-md), [older forms](#older-forms), and [questions](#questions).

<h2 id="read-the-code">Read the code</h2>

| Part | What it tells you |
| --- | --- |
| `path="/Users/…"`, `path="/home/…"` | A file in someone's home folder on a Mac or Linux computer. |
| `path="C:\Users\…"` | A file on a Windows computer. |
| `path="output/report.pdf"` | A file inside the folder where Codex was working. |
| `path="https://…"` | A web page, such as a Google Doc. You can open it if you have access. |
| `purpose="output"` | Codex made or changed this file for you. |
| `purpose="source"` | Codex used this file to answer you. |
| `page_number`, `sheet`, `range`, `slide_number` | The place in the file, such as page 4 or cells A1 to D8. |

The two purposes come from instructions that OpenAI gives Codex for working with documents. A [published copy of its PDF instructions](https://github.com/asgeirtj/system_prompts_leaks/blob/b805324127e6ba43fda2d1d39b4c8633d6ffe3dd/OpenAI/Codex/plugins/pdf/skills/pdf/SKILL.md) says to put a source code "in place of the filename, wherever the filename would appear". That is why deleting one can break a sentence. OpenAI's own [public plugin repository](https://github.com/openai/plugins/blob/e9ae26d8afef9899c8e7cf6b3d50b1755d337cf3/plugins/daybreak-red-team/skills/csr-prepare-campaign/SKILL.md) uses the `output` form.

<h2 id="why-you-see-it">Why you see the code and not a link</h2>

**An older Codex in the terminal.** Version 0.145.0 [printed the raw code](https://github.com/openai/codex/issues/35397). OpenAI [added the file link](https://github.com/openai/codex/pull/42650) in version 0.154.0, released on September 9, 2026. Web addresses were [still opened as local files](https://github.com/openai/codex/issues/64959) until 0.174.0, released on December 4, 2026. Check with `codex --version` and update.

**Output from `codex exec`.** This command is made for scripts, and [its source](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/exec/src/event_processor_with_human_output.rs) prints the answer as the model wrote it. An update does not change that, so a scheduled job needs the [script below](#replace).

**A copied or exported chat.** The saved text holds the code. Your editor, GitHub and your website do not know what it means, so they show it as it is.

**A code inside a code sample.** Codex [leaves those alone](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/tui/src/markdown_render/file_citations_tests.rs) on purpose.

Two other problems look related but have another cause. Both were open on January 1, 2027:

- **The file link is missing from a finished answer** in the desktop app, on [Windows](https://github.com/openai/codex/issues/38211) and [macOS](https://github.com/openai/codex/issues/56961). Some people saw it appear first and then vanish. In those reports the file was still on disk. Look in the folder, or ask Codex to write the full path as plain text.
- **The link does nothing on your phone.** The file is on the computer that runs the task, and [the mobile app had no working download](https://github.com/openai/codex/issues/36263) for it. The person who reported this copied the file to a synced cloud folder.

<h2 id="what-we-found">What we found in public files</h2>

On January 1, 2027, GitHub's search returned about 1,040 public Markdown and text files that contain the code. We read 910 of them, taking no more than ten from any one repository. Many are instructions or documentation, which we left out by file name, and some only show the code in a sample. That left 404 files from 236 repositories where the code was left in the text: saved chats, reports, plans and study notes. They hold 1,392 codes, counting a repeated code once per file.

| What we counted | Result |
| --- | --- |
| Files with a named user's home folder in at least one path | 230 of 404 |
| Codes for a file that is in the repository, at the end of the same path | 312 of 1,392 |
| Codes with a web address, all in 12 files | 294 of 1,392 |
| Codes for a file we did not find at that path | 784 of 1,392 |
| Files where no code led to anything a reader could open | 239 of 404 |

**More than half of the files show a user's folder name,** such as `/Users/sam/` or `C:\Users\sam\`. That is often a real name, next to names of folders nobody meant to publish.

**More than a fifth of the codes can become links right away,** because the file is in the same repository. The script below finds those.

**For most of the rest, the reader gets only a file name.** For 106 of the 784, the repository has a file with that name in another folder, which may or may not be the same file.

These are files that people chose to put on GitHub, and five repositories hold about a third of the codes. Don't read the numbers as a rate for all Codex answers.

<h2 id="replace">Replace the codes</h2>

1. **Move the files first.** If readers should be able to open a file, copy it into your project.
2. **Save the script** below as `codex_links.py` in the top folder of the project. It needs Python 3 and nothing else. It makes no requests.
3. **Preview.** Run it on your Markdown file and read the list.
4. **Write.** Run it again with `--write`. Commit or copy the file first, so that you can go back.

```python
#!/usr/bin/env python3
"""Turn the file codes that Codex leaves in Markdown into links or file names.

Run it from the top folder of your project. It makes no requests.
Usage: python3 codex_links.py [--write] FILE [FILE ...]
Without --write it only shows each replacement.
Exit status: 0 = no codes found, 1 = codes found, 2 = could not run or read a file.
"""

import os
import re
import sys
from urllib.parse import quote

START = re.compile(r":{1,3}codex-file-citation(?=[\[{])")
QUOTED = r""""[^"\n]{0,2000}"|'[^'\n]{0,2000}'|[^\s}"'][^\s}]{0,2000}"""
CODE = re.compile(r":{1,3}codex-file-citation(?:\[[^\]\n]{0,300}\])?"
                  rf"\{{((?:[ \t]*[\w\\-]{{1,60}}[ \t]*=[ \t]*(?:{QUOTED})(?=[\s}}])){{1,30}})[ \t]*\}}")
# Some exports put a backslash in front of each underscore, as in git\_url.
VALUE = re.compile(rf"([\w\\-]+)[ \t]*=[ \t]*({QUOTED})")
# Codex leaves the code alone inside code samples, and so does this script.
SAMPLE = re.compile(r"^[ \t>]*(?:(?:[-*+]|\d+[.)])[ \t]+)*(`{3,}(?=[^`\n]*$)|~{3,}).*?"
                    r"(?:^[ \t>]*\1[`~]*[ \t]*\r?$|\Z)|(?<!`)(`+)(?!`)[^\n]*?(?<!`)\2(?!`)", re.M | re.S)
HOME = re.compile(r"(?:[a-z]:)?[\\/]+(?:users|home)[\\/]+[^\\/]+[\\/]*", re.I)
LINES = re.compile(r"(?::\d+(?:[:-]\d+)*|#L\d+(?:-L?\d+)?)$")

def link(label, address):
    return "[" + re.sub(r"([\[\]\\])", r"\\\1", label) + f"]({address})"


def find_here(parts):
    """The longest end of the path that is a file in this project, if any."""
    for start in range(len(parts)):
        if os.path.isfile(os.path.join(*parts[start:])):
            return os.path.join(*parts[start:])
    return ""


def replacement(attributes, folder):
    """Return the new text and a note for the person, or no text to leave it."""
    values = {m[1].replace("\\", ""): m[2].strip("\"'") for m in VALUE.finditer(attributes)}
    path = values.get("path", "")
    for web in (values.get("git_url", ""), path):
        if re.match(r"https?://[^/\s]", web, re.I):
            address = re.sub(r"[\s<>()]", lambda m: quote(m[0]), web.replace("\\", ""))
            return link(web.split("/")[2] if web == path or not path else path, address), "web address"
    path = LINES.sub("", path)
    parts = [part for part in re.split(r"[\\/]+", path) if part not in ("", ".", "..")]
    if not parts or HOME.fullmatch(path) or re.match(r"[A-Za-z]:[^\\/]", path):
        return "", "no usable path, fix it by hand"
    purpose = values.get("purpose", "file")
    found = find_here([part for part in parts if not part.endswith(":")])
    if not found:
        return f"`{parts[-1]}`", f"{purpose}, NOT in this project"
    address = quote(os.path.relpath(found, folder or ".").replace(os.sep, "/"))
    by_name = len(parts) > 1 and found == parts[-1]
    return link(parts[-1], address), f"{purpose}, in this project" + ", same name only" * by_name


def main(arguments):
    write = "--write" in arguments
    paths = [argument for argument in arguments if argument != "--write"]
    if not paths or paths[0].startswith("-"):
        print(__doc__, file=sys.stderr)
        return 2
    total = unread = 0
    for path in paths:
        try:
            with open(path, encoding="utf-8", newline="") as handle:
                text = handle.read()
        except (OSError, UnicodeError) as error:
            print(f"NOT READ  {path}: {error}")
            unread += 1
            continue
        # Blank out the samples, so that every position still fits the original text.
        visible = SAMPLE.sub(lambda match: " " * len(match[0]), text)
        pieces, end = [], 0
        for start in START.finditer(visible):
            if start.start() < end:
                continue
            match = CODE.match(visible, start.start())
            new, note = replacement(match[1], os.path.dirname(path)) if match else ("", "fix it by hand")
            total += 1
            line = text.count("\n", 0, start.start()) + 1
            print(f"{path}:{line}  {new or 'LEFT AS IT IS'}  ({note})")
            if new:
                pieces += [text[end:start.start()], new]
                end = match.end()
        if write and pieces:
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write("".join(pieces) + text[end:])
    print(f"{total} code{'' if total == 1 else 's'} {'replaced or listed' if write else 'found'}")
    return 2 if unread else int(total > 0)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
```

```bash
python3 codex_links.py docs/notes.md
```

For each code it shows the line, the replacement and a note:

```text
docs/notes.md:3  [visitors.pdf](../output/visitors.pdf)  (output, in this project)
docs/notes.md:5  `survey.xlsx`  (source, NOT in this project)
2 codes found
```

The script drops folder names from the front of the path until the rest matches a file in the project. So `/Users/sam/museum/output/visitors.pdf` becomes a link to `output/visitors.pdf`, written relative to your document. If nothing matches, it leaves only the file name, so the folder names are gone.

Look at each match before you write. A common name such as `README.md` can match a different file, and the note says "same name only" when the folders did not match. Page, line and cell numbers are dropped, so add them to the sentence if a reader needs them. Codes inside code samples stay. A code the script cannot read is listed as `LEFT AS IT IS`, for you to fix.

The exit status is `0` when it finds no codes outside code samples, `1` when there are some, and `2` when it could not run or read a file. In a publishing step, continue only on `0`.

<h2 id="sources">When the file was a source</h2>

A link to a file in your project is enough for a colleague. It is not a citation for the public. For each code marked `source`:

- **If the document is public,** link the page where its publisher offers it, not your copy.
- **If it is your own data,** say so in the sentence: who collected it, when, and how many records.
- **If you cannot share it,** describe it, or cut the claim.

Then open the file and find the passage. The code shows that Codex used the file, not that the file supports the sentence. Our source guide explains [how to check support](/blog/find-sources-ai-writing#check-support), and you can [save the passage next to the claim](/blog/stop-ai-inventing-citations#record-sources) while you have the file open.

<h2 id="agents-md">Ask Codex for normal links</h2>

Add a rule to `AGENTS.md` in the project:

```markdown
## Files and links in documents

- In any file you write or save, link project files with a relative
  Markdown link: [visitors.pdf](output/visitors.pdf).
- Do not write :codex-file-citation in files. Use it only in chat.
- Never put an absolute path or a home folder in a document.
- For a source outside the project, write its title and publisher, and
  add [NEEDS SOURCE] if you have no public address for it.
```

We have not tested how reliably Codex follows this. Its document instructions tell it to use the code, so keep the script as the last check.

If Codex writes for you often, give it a way to find sources that have a public address. Our [Codex guide](/blog/codex-writing-sources) shows how to add a search of member articles. Each result comes with the article's own link. CiteGuild is free, and membership is in early access through [the waitlist](/waitlist).

<h2 id="older-forms">Older forms of the same code</h2>

**With a repeated name and a GitHub link.** This one is easy to fix, because the full address is in it:

```text
:codex-file-citation[codex-file-citation]{line_range_start=2 line_range_end=9 path=src/app.py git_url="https://github.com/…/src/app.py#L2-L9"}
```

It made up nearly all the web addresses in our count. The script turns it into a link. The address often points to a branch, so the lines may have moved since. Check them.

**With square brackets,** as in `【F:src/app.py†L2-L9】`. OpenAI printed this format in the [first Codex announcement](https://openai.com/index/introducing-codex/) in May 2025. `F:` is followed by a file in the repository and its line numbers. The script does not change this one.

Codes without a file name, such as `turn0search0` or `:chatgpt-content-reference`, come from other parts of ChatGPT. Our guide to [AI citation codes](/blog/ai-citation-markers) explains those and has a checker you can paste a draft into.

<h2 id="questions">Questions</h2>

### What does codex-file-citation mean?

It is a code that Codex writes when its answer refers to a file. The path names the file. The Codex app or terminal is supposed to show a file link in its place, so you only see the code when that step did not happen or when you copied the raw text.

### How do I open the file?

Copy the text between the quotes after path= and open it on the computer where Codex ran. It will not open on another computer, on your phone or from a website. If the path starts with https://, open it in a browser.

### What is the difference between purpose source and purpose output?

Output is a file Codex made or changed for you. Source is a file it used to answer you. Only a source code stands for a citation.

### Can I just delete the code?

Read the sentence first. The code often stands in place of the file name, so deleting it can leave a hole, as in 'The review of is due Friday.' Put the file name or a link there instead.

### Is it safe to publish the code?

It does no harm to the page, but the path can show your user name and your folder names. More than half of the public files we read had a user's folder in a path. Replace the codes before you share the file.
