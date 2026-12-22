"""Content processing helpers (automatic Table of Contents + safe heading IDs)."""
from html import escape, unescape
from html.parser import HTMLParser
import re

from django.utils.safestring import mark_safe
from django.utils.text import slugify

# Allowed HTML tags/attributes when rendering post content safely.
ALLOWED_TAGS = {
    'p', 'br', 'hr', 'h2', 'h3', 'h4', 'strong', 'b', 'em', 'i', 'u', 's',
    'ul', 'ol', 'li', 'blockquote', 'pre', 'code', 'a', 'img', 'span', 'sub', 'sup',
}
VOID_TAGS = {'br', 'hr', 'img'}
ALLOWED_ATTRS = {
    'a': {'href', 'title', 'target', 'rel'},
    'img': {'src', 'alt', 'title'},
    'h2': {'id'},
    'h3': {'id'},
    'h4': {'id'},
}
SAFE_URL_RE = re.compile(r'^(?:https?://|mailto:|/|#)', re.IGNORECASE)


class _TOCHtmlSanitizer(HTMLParser):
    """Sanitize rich HTML slightly and inject unique anchor IDs into h2/h3 headings."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.out: list[str] = []
        self.toc: list[dict] = []
        self._used_ids: set[str] = set()
        self._active_heading: dict | None = None
        self._skip_depth = 0

    def _unique_id(self, text: str) -> str:
        base = slugify(text) or 'section'
        candidate = base
        idx = 2
        while candidate in self._used_ids:
            candidate = f'{base}-{idx}'
            idx += 1
        self._used_ids.add(candidate)
        return candidate

    def _filter_attrs(self, tag: str, attrs: list[tuple[str, str | None]]) -> list[tuple[str, str]]:
        allowed = ALLOWED_ATTRS.get(tag, set())
        cleaned = []
        for name, val in attrs:
            lname = name.lower()
            if lname not in allowed or val is None:
                continue
            if lname in {'href', 'src'} and not SAFE_URL_RE.match(val.strip()):
                continue
            cleaned.append((lname, val))
        if tag == 'a':
            href = next((v for k, v in cleaned if k == 'href'), '')
            if href.startswith(('http://', 'https://')):
                cleaned = [(k, v) for k, v in cleaned if k not in {'rel', 'target'}]
                cleaned.extend([('target', '_blank'), ('rel', 'noopener noreferrer')])
        return cleaned

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]):
        t = tag.lower()
        if t in {'script', 'style'}:
            self._skip_depth += 1
            return
        if self._skip_depth or t not in ALLOWED_TAGS:
            return
        if t in {'h2', 'h3'}:
            self._active_heading = {
                'level': int(t[1]),
                'parts': [],
                'attrs': self._filter_attrs(t, attrs),
                'tag': t,
                'inner': [],
            }
            return
        attr_str = ''.join(f' {k}="{escape(v, quote=True)}"' for k, v in self._filter_attrs(t, attrs))
        token = f'<{t}{attr_str}>'
        if self._active_heading is not None:
            self._active_heading['inner'].append(token)
        else:
            self.out.append(token)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]):
        t = tag.lower()
        if self._skip_depth or t not in ALLOWED_TAGS:
            return
        attr_str = ''.join(f' {k}="{escape(v, quote=True)}"' for k, v in self._filter_attrs(t, attrs))
        token = f'<{t}{attr_str} />'
        if self._active_heading is not None:
            self._active_heading['inner'].append(token)
        else:
            self.out.append(token)

    def handle_endtag(self, tag: str):
        t = tag.lower()
        if t in {'script', 'style'} and self._skip_depth:
            self._skip_depth -= 1
            return
        if self._skip_depth or t not in ALLOWED_TAGS or t in VOID_TAGS:
            return
        if self._active_heading is not None and t == self._active_heading['tag']:
            heading = self._active_heading
            self._active_heading = None
            text = ''.join(heading['parts']).strip()
            existing_id = next((v for k, v in heading['attrs'] if k == 'id'), None)
            anchor_id = existing_id if (existing_id and existing_id not in self._used_ids) else self._unique_id(text)
            if existing_id:
                self._used_ids.add(anchor_id)
            if text:
                self.toc.append({'id': anchor_id, 'text': text, 'level': heading['level']})
            other_attrs = ''.join(
                f' {k}="{escape(v, quote=True)}"' for k, v in heading['attrs'] if k != 'id'
            )
            inner_html = ''.join(heading['inner'])
            self.out.append(f'<{t} id="{escape(anchor_id, quote=True)}"{other_attrs}>{inner_html}</{t}>')
            return
        token = f'</{t}>'
        if self._active_heading is not None:
            self._active_heading['inner'].append(token)
        else:
            self.out.append(token)

    def handle_data(self, data: str):
        if self._skip_depth:
            return
        escaped = escape(data)
        if self._active_heading is not None:
            self._active_heading['parts'].append(data)
            self._active_heading['inner'].append(escaped)
        else:
            self.out.append(escaped)

    def handle_entityref(self, name: str):
        if self._skip_depth:
            return
        token = f'&{name};'
        if self._active_heading is not None:
            self._active_heading['parts'].append(unescape(token))
            self._active_heading['inner'].append(token)
        else:
            self.out.append(token)

    def handle_charref(self, name: str):
        if self._skip_depth:
            return
        token = f'&#{name};'
        if self._active_heading is not None:
            self._active_heading['parts'].append(unescape(token))
            self._active_heading['inner'].append(token)
        else:
            self.out.append(token)


def render_post_with_toc(html_content: str) -> tuple[str, list[dict]]:
    """Return `(safe_html, toc_items)` where h2/h3 tags receive unique IDs."""
    parser = _TOCHtmlSanitizer()
    parser.feed(html_content or '')
    parser.close()
    return mark_safe(''.join(parser.out)), parser.toc
