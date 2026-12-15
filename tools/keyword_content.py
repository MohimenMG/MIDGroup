"""Extract evidence from an explicitly identified saved HTML main region."""
import re
from html.parser import HTMLParser


class PageParser(HTMLParser):
    def __init__(self, main_id, main_attribute=None):
        super().__init__()
        self.main_id = main_id
        self.main_attribute = main_attribute
        self.stack = []
        self.main = None
        self.main_seen = False
        self.title = []
        self.description = None
        self.text = []
        self.headings = []
        self.heading = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "meta" and attrs.get("name", "").lower() == "description":
            self.description = attrs.get("content")
        if tag in {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
                   "meta", "param", "source", "track", "wbr"}:
            if self.main is not None:
                self.text.append(" ")
            return
        self.stack.append(tag)
        starts_main = attrs.get("id") == self.main_id if self.main_id else tag == "main"
        if self.main_attribute:
            name, value = self.main_attribute
            starts_main = attrs.get(name) == value
        if starts_main:
            if self.main_seen:
                raise ValueError("Saved HTML has multiple matching main regions.")
            self.main = len(self.stack)
            self.main_seen = True
        if self.main is not None and (tag in {"p", "div", "section", "li"} or re.fullmatch("h[1-6]", tag)):
            self.text.append(" ")
        if self.main is not None and re.fullmatch("h[1-6]", tag):
            self.heading = (len(self.stack), int(tag[1]), [])

    def handle_endtag(self, tag):
        if tag not in self.stack:
            return
        depth = len(self.stack) - self.stack[::-1].index(tag)
        if self.heading and depth <= self.heading[0]:
            _, level, text = self.heading
            self.headings.append({"level": level, "text": " ".join("".join(text).split())})
            self.heading = None
        if self.main is not None and depth <= self.main:
            self.main = None
        elif self.main is not None and tag in {"p", "div", "section", "li", "td", "tr"}:
            self.text.append(" ")
        del self.stack[depth - 1:]

    def handle_data(self, data):
        if "title" in self.stack:
            self.title.append(data)
        if self.main is not None and not set(self.stack) & {
            "script", "style", "template", "noscript", "nav", "footer", "aside",
        }:
            self.text.append(data)
            if self.heading:
                self.heading[2].append(data)


def snapshot_content(source, revision, url_id, review, pin):
    raw = (source / review["path"]).resolve()
    folder = revision / "raw/page_content"
    target = folder / f"{url_id:04}.html"
    record = pin(raw, target, revision)
    status = review["fetch_status"]
    content = {"fetch_status": status, "evidence_path": record["path"]}
    if status != "success":
        if status != "failed":
            raise ValueError("Page fetch status must be success or failed.")
        return content, record
    main_id = review.get("main_id")
    attribute = review.get("main_attribute")
    if attribute is not None and (main_id or not isinstance(attribute, dict)
                                  or set(attribute) != {"name", "value"}
                                  or not all(isinstance(v, str) and v.strip() for v in attribute.values())):
        raise ValueError("Supply either main_id or one nonempty main_attribute name and value.")
    page = PageParser(main_id, (attribute["name"], attribute["value"]) if attribute else None)
    page.feed(target.read_text(encoding="utf-8-sig"))
    page.close()
    main = " ".join("".join(page.text).split())
    if not main or not page.main_seen:
        raise ValueError(f"No usable HTML main region for URL ID {url_id}.")
    text_path = target.with_suffix(".txt")
    text_path.write_text(main + "\n", encoding="utf-8")
    content.update(title=" ".join("".join(page.title).split()), meta_description=page.description,
                   headings=page.headings, word_count=len(main.split()),
                   main_text_path=text_path.relative_to(revision).as_posix())
    content.update({field: review.get(field) for field in
                    ("content_summary", "services", "target_locations", "target_audiences",
                     "search_intent")})
    return content, record
