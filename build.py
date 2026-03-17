#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build index.html from MD files with font fixes."""

import re
import os

BASE = os.path.dirname(os.path.abspath(__file__))

MD_FILES = [
    ('00_프롤로그 (1).md', 'ch00', False),
    ('01_건곤.md', 'ch01', False),
    ('02_둔몽.md', 'ch02', False),
    ('03_수송.md', 'ch03', False),
    ('04_사비.md', 'ch04', False),
    ('05_소축리.md', 'ch05', False),
    ('06_태비.md', 'ch06', False),
    ('07_동인대유.md', 'ch07', False),
    ('interlude_01.md', 'interlude1', True),
    ('08_겸예.md', 'ch08', False),
    ('09_수고.md', 'ch09', False),
    ('10_림관.md', 'ch10', False),
    ('11_서합비.md', 'ch11', False),
    ('interlude_02.md', 'interlude2', True),
    ('12_박복.md', 'ch12', False),
    ('13_무망대축.md', 'ch13', False),
    ('14_이대과.md', 'ch14', False),
    ('15_감리.md', 'ch15', False),
    ('16_에필로그.md', 'ch16', False),
]


def process_inline(text):
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'\*(.+?)\*', r'<em>\1</em>', text)
    return text


def md_to_html(text):
    lines = text.split('\n')
    html_parts = []
    in_table = False
    in_blockquote = False
    blockquote_lines = []

    def flush_blockquote():
        nonlocal in_blockquote, blockquote_lines
        if in_blockquote and blockquote_lines:
            content = ''
            for bl in blockquote_lines:
                bl = bl.lstrip('> ').rstrip()
                bl = process_inline(bl)
                if bl:
                    content += '<p>' + bl + '</p>'
            html_parts.append('<blockquote>' + content + '</blockquote>')
            blockquote_lines = []
            in_blockquote = False

    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()

        if stripped == '':
            flush_blockquote()
            i += 1
            continue

        if in_table and not stripped.startswith('|'):
            html_parts.append('</tbody></table>')
            in_table = False

        # Headings
        if stripped.startswith('### '):
            flush_blockquote()
            html_parts.append('<h3>' + process_inline(stripped[4:]) + '</h3>')
            i += 1
            continue
        if stripped.startswith('## '):
            flush_blockquote()
            html_parts.append('<h2>' + process_inline(stripped[3:]) + '</h2>')
            i += 1
            continue
        if stripped.startswith('# '):
            flush_blockquote()
            html_parts.append('<h1>' + process_inline(stripped[2:]) + '</h1>')
            i += 1
            continue

        if stripped == '---':
            flush_blockquote()
            html_parts.append('<hr>')
            i += 1
            continue

        # Table
        if stripped.startswith('|') and '|' in stripped[1:]:
            flush_blockquote()
            if not in_table:
                if i + 1 < len(lines) and re.match(r'^[\|\s\-:]+$', lines[i+1].strip()):
                    in_table = True
                    cells = [c.strip() for c in stripped.strip('|').split('|')]
                    hdr = '<table><thead><tr>' + ''.join('<th>' + process_inline(c) + '</th>' for c in cells) + '</tr></thead><tbody>'
                    html_parts.append(hdr)
                    i += 2
                    continue
            else:
                if re.match(r'^[\|\s\-:]+$', stripped):
                    i += 1
                    continue
                cells = [c.strip() for c in stripped.strip('|').split('|')]
                row = '<tr>' + ''.join('<td>' + process_inline(c) + '</td>' for c in cells) + '</tr>'
                html_parts.append(row)
                if i + 1 >= len(lines) or not lines[i+1].strip().startswith('|'):
                    html_parts.append('</tbody></table>')
                    in_table = False
                i += 1
                continue

        # Blockquote
        if stripped.startswith('>'):
            in_blockquote = True
            blockquote_lines.append(stripped)
            i += 1
            continue

        flush_blockquote()

        # List items
        if stripped.startswith('- '):
            content = process_inline(stripped[2:])
            html_parts.append('<p>' + content + '</p>')
            i += 1
            continue

        processed = process_inline(stripped)

        # Callout question
        if '핵심 질문:' in stripped or '핵심 질문:' in stripped:
            html_parts.append('<div class="callout-question"><p>' + processed + '</p></div>')
            i += 1
            continue

        # Closing quote detection
        if (stripped.startswith('*"') or stripped.startswith('*\u201c') or
            (stripped.startswith('*') and not stripped.startswith('**') and
             ('\u2014' in stripped or '\u2014' in stripped or '\u300a' in stripped))):
            html_parts.append('<div class="closing-quote">' + processed + '</div>')
            j = i + 1
            while j < len(lines) and lines[j].strip() == '':
                j += 1
            if j < len(lines) and (lines[j].strip().startswith('\u2014') or lines[j].strip().startswith('\u2014')):
                src = process_inline(lines[j].strip())
                html_parts.append('<div class="closing-quote"><span class="source">' + src + '</span></div>')
                i = j + 1
                continue
            i += 1
            continue

        # Source line
        if stripped.startswith('\u2014') and html_parts and 'closing-quote' in html_parts[-1]:
            src = process_inline(stripped)
            html_parts.append('<div class="closing-quote"><span class="source">' + src + '</span></div>')
            i += 1
            continue

        html_parts.append('<p>' + processed + '</p>')
        i += 1

    flush_blockquote()
    if in_table:
        html_parts.append('</tbody></table>')

    return '\n'.join(html_parts)


def wrap_sections(html_text):
    result = []
    in_insight = False
    in_checklist = False

    for line in html_text.split('\n'):
        if '<h2>' in line and '대조 통찰' in line:
            if in_checklist:
                result.append('</div>')
                in_checklist = False
            if in_insight:
                result.append('</div>')
            result.append('<div class="callout-insight">')
            in_insight = True
            result.append(line)
            continue

        if '<h2>' in line and '체크리스트' in line:
            if in_insight:
                result.append('</div>')
                in_insight = False
            result.append('<div class="callout-checklist">')
            in_checklist = True
            result.append(line)
            continue

        if '<h3>' in line and '삶에 적용하기' in line:
            if in_insight:
                result.append('</div>')
                in_insight = False
            result.append('<div class="callout-checklist">')
            in_checklist = True
            result.append(line)
            continue

        if line.strip() == '<hr>' and (in_insight or in_checklist):
            result.append('</div>')
            in_insight = False
            in_checklist = False
            result.append(line)
            continue

        result.append(line)

    if in_insight:
        result.append('</div>')
    if in_checklist:
        result.append('</div>')

    return '\n'.join(result)


def build_html():
    chapters = []
    for fname, sid, is_interlude in MD_FILES:
        fpath = os.path.join(BASE, fname)
        with open(fpath, 'r', encoding='utf-8') as f:
            md = f.read()

        chapter_html = md_to_html(md)
        chapter_html = wrap_sections(chapter_html)

        cls = 'chapter-section interlude' if is_interlude else 'chapter-section'
        section = '<section id="{}" class="{}">\n{}\n</section>'.format(sid, cls, chapter_html)
        chapters.append(section)

    content = '\n\n'.join(chapters)

    html = r'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>투자자를 위한 주역 — 3,000년 된 투자 원칙서</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" rel="stylesheet">
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@400;600;700;900&display=swap" rel="stylesheet">
<style>
@font-face{font-family:'Noto Serif KR';font-display:swap}

:root{
  --bg:#faf9f6;--bg-sidebar:#fff;--text:#111827;--text-secondary:#6b7280;
  --accent:#b8860b;--accent2:#96700a;--accent-light:rgba(184,134,11,.05);
  --border:#e5e2da;--card:#fff;
  --blockquote-bg:rgba(184,134,11,.03);--blockquote-border:#d4a017;
  --callout-insight:rgba(184,134,11,.04);--callout-insight-border:#b8860b;
  --callout-question:rgba(184,134,11,.06);--callout-question-border:#d4a017;
  --callout-checklist:rgba(22,101,52,.04);--callout-checklist-border:#166534;
  --table-alt:rgba(184,134,11,.02);--table-hover:rgba(184,134,11,.05);
  --shadow:0 1px 3px rgba(0,0,0,.04),0 4px 20px rgba(184,134,11,.06);
  --sidebar-width:272px;
  --progress-gradient:linear-gradient(90deg,#b8860b,#d4a017,#e8c252,#d4a017,#b8860b)
}
[data-theme="dark"]{
  --bg:#0c0c0c;--bg-sidebar:#141414;--text:#e8e0d0;--text-secondary:#9ca3af;
  --accent:#e8b830;--accent2:#f0c040;--accent-light:rgba(232,184,48,.08);
  --border:#2a2a2a;--card:#161616;
  --blockquote-bg:rgba(232,184,48,.04);--blockquote-border:#e8b830;
  --callout-insight:rgba(232,184,48,.06);--callout-insight-border:#e8b830;
  --callout-question:rgba(232,184,48,.08);--callout-question-border:#f0c040;
  --callout-checklist:rgba(74,222,128,.06);--callout-checklist-border:#4ade80;
  --table-alt:rgba(232,184,48,.03);--table-hover:rgba(232,184,48,.06);
  --shadow:0 1px 3px rgba(0,0,0,.2),0 4px 20px rgba(0,0,0,.3);
  --progress-gradient:linear-gradient(90deg,#b8860b,#e8b830,#f0c040,#e8b830,#b8860b)
}

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
html { scroll-behavior: smooth; -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; text-rendering: optimizeLegibility; }

body {
  font-family: 'Noto Serif KR', serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.85;
  font-size: 1.05rem;
  transition: background 0.4s cubic-bezier(.4,0,.2,1), color 0.4s cubic-bezier(.4,0,.2,1);
}
body:not(.fonts-loaded) { letter-spacing: -0.02em; }
body.fonts-loaded { letter-spacing: normal; }

/* Scrollbar */
::-webkit-scrollbar { width: 3px; }
::-webkit-scrollbar-thumb { background: rgba(184,134,11,.15); border-radius: 3px; }
::-webkit-scrollbar-track { background: transparent; }
[data-theme="dark"] ::-webkit-scrollbar-thumb { background: rgba(96,165,250,0.2); }

/* Progress Bar */
#progress-bar {
  position: fixed; top: 0; left: 0; width: 0%; height: 3px;
  z-index: 10000; background: var(--progress-gradient);
  transition: width 0.15s linear;
}
#progress-pct {
  position: fixed; top: 8px; right: 16px; z-index: 10001;
  font-family: 'Pretendard', 'Noto Sans KR', sans-serif;
  font-size: 0.65rem; color: var(--text-secondary);
  opacity: 0; transition: opacity 0.3s;
}
#progress-pct.visible { opacity: 1; }

/* Sidebar */
#sidebar {
  position: fixed; top: 0; left: 0;
  width: var(--sidebar-width); height: 100vh;
  background: var(--bg-sidebar);
  box-shadow: 4px 0 24px rgba(184,134,11,.04);
  overflow-y: auto; z-index: 1000;
  transition: transform 0.35s cubic-bezier(.4,0,.2,1), background 0.4s;
  scrollbar-width: thin;
  display: flex; flex-direction: column;
}
#sidebar::-webkit-scrollbar { width: 3px; }
#sidebar::-webkit-scrollbar-thumb { background: rgba(232,184,48,.12); border-radius: 3px; }
[data-theme="dark"] #sidebar { box-shadow: 4px 0 24px rgba(0,0,0,0.2); }

.sidebar-brand {
  padding: 24px 20px;
  border-bottom: 1px solid var(--border);
}
.sidebar-title {
  font-family: 'Pretendard', 'Noto Sans KR', sans-serif;
  font-size: 0.82rem; font-weight: 800;
  color: var(--accent); letter-spacing: 0.04em;
}

.toc-wrapper { flex: 1; overflow-y: auto; padding: 8px 0; }
.toc-list { list-style: none; }

.toc-part {
  display: block; padding: 8px 20px 4px;
  font-family: 'Pretendard', 'Noto Sans KR', sans-serif;
  font-size: 0.68rem; font-weight: 700;
  color: var(--accent2); letter-spacing: 0.08em;
  text-transform: uppercase; margin-top: 16px;
  pointer-events: none;
}

.toc-item {
  display: block; padding: 8px 20px;
  font-family: 'Pretendard', 'Noto Sans KR', sans-serif;
  font-size: 0.78rem; color: var(--text-secondary);
  text-decoration: none; cursor: pointer;
  transition: all 0.2s; border-left: 3px solid transparent;
  line-height: 1.5;
}
.toc-item:hover { color: var(--accent); background: var(--accent-light); }
.toc-item.active {
  color: var(--accent); font-weight: 600;
  background: var(--accent-light);
  border-left-color: var(--accent2);
}

.sidebar-footer {
  padding: 16px 20px;
  font-family: 'Pretendard', 'Noto Sans KR', sans-serif;
  font-size: 0.68rem; color: var(--text-secondary);
  border-top: 1px solid var(--border);
}

/* Main */
#main {
  margin-left: var(--sidebar-width); min-height: 100vh;
  transition: margin-left 0.35s cubic-bezier(.4,0,.2,1);
}
.content-wrapper {
  max-width: 780px; margin: 0 auto;
  padding: 48px 36px 120px;
}

/* Cover */
#cover {
  min-height: 100vh; display: flex;
  align-items: center; justify-content: center;
  text-align: center; padding: 60px 32px;
  background: linear-gradient(135deg, #0a0a0a 0%, #1a1209 40%, #2a1f0a 60%, #0a0a0a 100%);
  position: relative; overflow: hidden;
}
#cover::before {
  content: '';
  position: absolute; top: 0; left: 0; width: 100%; height: 100%;
  background: radial-gradient(ellipse at 30% 20%, rgba(212,160,23,.2) 0%, transparent 50%),
              radial-gradient(ellipse at 70% 80%, rgba(232,194,82,.08) 0%, transparent 50%),
              radial-gradient(circle at 50% 50%, rgba(184,134,11,.06) 0%, transparent 70%);
  pointer-events: none;
}
.cover-inner { position: relative; z-index: 1; }
.cover-badge {
  display: inline-block;
  background: rgba(255,255,255,0.15);
  padding: 6px 20px; border-radius: 20px;
  color: rgba(255,255,255,0.9);
  font-family: 'Pretendard', 'Noto Sans KR', sans-serif;
  font-size: 0.78rem; margin-bottom: 28px;
  backdrop-filter: blur(4px);
  -webkit-backdrop-filter: blur(4px);
}
.cover-trigrams {
  font-size: 1.8rem; letter-spacing: 0.6em;
  color: rgba(212,160,23,.4); margin-bottom: 32px;
}
.cover-title {
  font-family: 'Pretendard', sans-serif;
  font-size: clamp(2rem, 5vw, 3.2rem);
  font-weight: 900; color: #ffffff;
  margin-bottom: 16px; letter-spacing: -0.02em;
  border: none !important; padding: 0 !important;
  line-height: 1.2;
}
.cover-subtitle {
  font-family: 'Noto Serif KR', serif;
  font-size: 1rem; color: rgba(255,255,255,0.55);
  font-weight: 400; margin-bottom: 36px;
  letter-spacing: 0.15em;
}
.cover-line {
  width: 60px; height: 2px;
  background: linear-gradient(90deg, transparent, #d4a017, #e8c252, #d4a017, transparent);
  margin: 0 auto 24px;
}
.cover-author {
  font-family: 'Pretendard', 'Noto Sans KR', sans-serif;
  font-size: 0.82rem; color: rgba(255,255,255,0.6);
}

/* Chapter Sections — Card Style */
.chapter-section {
  background: var(--card);
  border-radius: 14px;
  box-shadow: var(--shadow);
  border: 1px solid var(--border);
  padding: 40px 36px;
  margin-bottom: 32px;
  opacity: 0;
  transform: translateY(20px);
  transition: opacity 0.5s cubic-bezier(.4,0,.2,1), transform 0.5s cubic-bezier(.4,0,.2,1), box-shadow 0.3s;
}
.chapter-section:hover {
  box-shadow: 0 8px 32px rgba(184,134,11,.08), 0 2px 6px rgba(0,0,0,0.06);
}
[data-theme="dark"] .chapter-section:hover {
  box-shadow: 0 8px 32px rgba(0,0,0,0.3);
}
.chapter-section.visible {
  opacity: 1; transform: translateY(0);
}

/* Typography */
h1 {
  font-family: 'Pretendard', sans-serif;
  font-size: clamp(1.5rem, 2.8vw, 1.75rem);
  font-weight: 800; color: var(--text);
  margin: 0 0 32px; line-height: 1.35;
  letter-spacing: -0.02em;
  padding-bottom: 20px; position: relative;
  border-bottom: none;
}
h1::after {
  content: ''; position: absolute; bottom: 0; left: 0;
  width: 48px; height: 2px;
  background: linear-gradient(90deg, var(--accent), var(--accent2));
}
h2 {
  font-family: 'Pretendard', sans-serif;
  font-size: 1.2rem; font-weight: 700;
  color: var(--text); margin: 52px 0 18px;
  line-height: 1.35; letter-spacing: -0.01em;
  padding-left: 18px; position: relative;
}
h2::before {
  content: ''; position: absolute; left: 0; top: 2px;
  width: 3px; height: calc(100% - 4px);
  background: linear-gradient(180deg, var(--accent), var(--accent2));
  border-radius: 2px;
}
h3 {
  font-family: 'Pretendard', sans-serif;
  font-size: 1.05rem; font-weight: 600;
  color: var(--accent);
  margin: 40px 0 14px; line-height: 1.4;
  letter-spacing: -0.01em;
}
p {
  margin-bottom: 18px; text-align: justify; word-break: keep-all;
  letter-spacing: -0.01em; font-kerning: auto;
}
h3 + p::first-letter {
  font-size: 3.4em; float: left;
  line-height: 0.8; padding-right: 10px; padding-top: 6px;
  font-weight: 700; color: var(--accent);
  font-family: 'Noto Serif KR', Georgia, serif;
}
strong { font-weight: 700; color: var(--text); }
em { font-style: italic; color: var(--text-secondary); }
hr {
  border: none; height: 0; margin: 48px auto;
  width: 40px; position: relative;
}
hr::after {
  content: ''; display: block; position: absolute;
  left: 50%; top: 50%; transform: translate(-50%, -50%);
  width: 40px; height: 1px;
  background: linear-gradient(90deg, transparent, var(--border), transparent);
}

/* Blockquotes */
blockquote {
  border-left: 3px solid var(--blockquote-border);
  background: var(--blockquote-bg);
  padding: 24px 28px 24px 32px; margin: 28px 0;
  position: relative;
  border-radius: 0 8px 8px 0;
}
blockquote::before {
  content: ''; position: absolute;
  top: 16px; left: -3px;
  width: 3px; height: 20px;
  background: var(--accent);
  border-radius: 2px;
}
blockquote p {
  margin-bottom: 6px; font-size: 0.92rem;
  line-height: 1.75; color: var(--text-secondary);
  font-style: italic;
}
blockquote p:last-child { margin-bottom: 0; }

/* Tables */
.table-container {
  overflow-x: auto; border-radius: 10px;
  border: 1px solid var(--border);
  box-shadow: var(--shadow); margin: 20px 0;
}
table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
thead th {
  background: var(--accent-light);
  color: var(--text); padding: 10px 16px;
  text-align: left;
  font-family: 'Pretendard', 'Noto Sans KR', sans-serif;
  font-weight: 600; font-size: 0.82rem;
}
tbody td { padding: 10px 16px; border-bottom: 1px solid var(--border); }
tbody tr:nth-child(even) { background: var(--table-alt); }
tbody tr:hover { background: var(--table-hover); }

/* Callouts */
.callout-question {
  background: var(--callout-question);
  border-left: 4px solid var(--callout-question-border);
  padding: 20px 24px; margin: 16px 0;
  border-radius: 0 10px 10px 0;
  box-shadow: var(--shadow);
}
.callout-question p { margin: 0; font-weight: 600; font-size: 0.95rem; }
.callout-question p::first-letter { font-size: inherit !important; float: none !important; margin: 0 !important; color: inherit !important; }

.callout-insight {
  background: var(--callout-insight);
  border-left: 4px solid var(--callout-insight-border);
  padding: 20px 24px; margin: 20px 0;
  border-radius: 0 10px 10px 0;
  box-shadow: var(--shadow);
}
.callout-insight h2 { margin-top: 0; padding-left: 0; }
.callout-insight h2::before { display: none; }
.callout-insight h3 + p::first-letter { font-size: inherit !important; float: none !important; margin: 0 !important; color: inherit !important; }

.callout-checklist {
  background: var(--callout-checklist);
  border-left: 4px solid var(--callout-checklist-border);
  padding: 20px 24px; margin: 20px 0;
  border-radius: 0 10px 10px 0;
  box-shadow: var(--shadow);
}
.callout-checklist h2 { margin-top: 0; padding-left: 0; }
.callout-checklist h2::before { display: none; }
.callout-checklist h3 { margin-top: 0; }
.callout-checklist p::first-letter { font-size: inherit !important; float: none !important; margin: 0 !important; color: inherit !important; }

/* Closing Quote */
.closing-quote {
  text-align: center; font-style: italic;
  color: var(--text-secondary); margin: 48px 0 24px;
  font-size: 0.9rem; line-height: 1.7;
  letter-spacing: 0.01em;
}
.closing-quote .source {
  display: block; margin-top: 8px;
  font-size: 0.78rem; font-style: normal;
  font-family: 'Pretendard', sans-serif;
  color: var(--accent); letter-spacing: 0.02em;
}

/* Interlude */
.interlude { border: 1px dashed var(--accent); border-left: 3px solid var(--accent); }
.interlude h1 {
  font-style: italic; font-size: 1.25rem; color: var(--accent);
  letter-spacing: 0; margin-bottom: 24px;
}
.interlude h1::after { display: none; }

/* Hamburger */
#hamburger {
  display: none; position: fixed; top: 12px; left: 12px;
  z-index: 2000; width: 40px; height: 40px;
  border: 1px solid var(--border); background: rgba(255,255,255,0.8);
  border-radius: 10px; cursor: pointer;
  backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px);
  flex-direction: column; align-items: center; justify-content: center; gap: 5px;
  box-shadow: 0 4px 16px rgba(0,0,0,0.08);
}
[data-theme="dark"] #hamburger { background: rgba(20,20,20,.85); }
#hamburger span { display: block; width: 20px; height: 2px; background: var(--text); transition: all 0.3s; }

/* Overlay */
#overlay {
  display: none; position: fixed; top: 0; left: 0;
  width: 100%; height: 100%;
  background: rgba(0,0,0,0.4); z-index: 999;
}

/* Floating Buttons */
#scroll-top {
  position: fixed; bottom: 24px; right: 76px; z-index: 1000;
  width: 44px; height: 44px; border-radius: 50%;
  background: rgba(255,255,255,0.8); color: var(--accent);
  border: 1px solid var(--border); cursor: pointer;
  font-size: 1.1rem; display: none;
  align-items: center; justify-content: center;
  box-shadow: 0 4px 16px rgba(0,0,0,0.08);
  backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px);
  transition: opacity 0.3s, transform 0.3s, box-shadow 0.3s;
}
[data-theme="dark"] #scroll-top { background: rgba(20,20,20,.85); color: var(--accent); }
#scroll-top:hover { transform: scale(1.1); box-shadow: 0 6px 24px rgba(0,0,0,0.15); }

#dark-toggle {
  position: fixed; bottom: 24px; right: 24px; z-index: 1000;
  width: 44px; height: 44px; border-radius: 50%;
  background: rgba(255,255,255,0.8);
  border: 1px solid var(--border); cursor: pointer;
  font-size: 1.1rem; display: flex;
  align-items: center; justify-content: center;
  box-shadow: 0 4px 16px rgba(0,0,0,0.08);
  backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px);
  transition: background 0.3s, transform 0.3s, box-shadow 0.3s;
}
[data-theme="dark"] #dark-toggle { background: rgba(20,20,20,.85); }
#dark-toggle:hover { transform: scale(1.1); box-shadow: 0 6px 24px rgba(0,0,0,0.15); }

/* Responsive */
@media (max-width: 900px) {
  #sidebar { transform: translateX(-100%); }
  #sidebar.open { transform: translateX(0); }
  #main { margin-left: 0; }
  #hamburger { display: flex; }
  #overlay.show { display: block; }
  #progress-pct { right: 56px; }
  .chapter-section { padding: 28px 20px; }
}
@media (max-width: 500px) {
  body { font-size: 0.95rem; }
  .content-wrapper { padding: 24px 16px 80px; }
  h1 { font-size: 1.35rem; margin: 0 0 16px; }
  h2 { font-size: 1.15rem; }
  .cover-title { font-size: 1.8rem !important; }
  .cover-trigrams { font-size: 1.6rem; }
  .chapter-section { padding: 24px 16px; }
  #scroll-top, #dark-toggle { width: 38px; height: 38px; font-size: 0.95rem; }
  #scroll-top { bottom: 18px; right: 64px; }
  #dark-toggle { bottom: 18px; right: 18px; }
}

/* Print */
@media print {
  #sidebar, #hamburger, #overlay, #progress-bar, #progress-pct, #scroll-top, #dark-toggle { display: none !important; }
  #main { margin-left: 0; }
  body { background: #fff; color: #000; }
  .chapter-section { box-shadow: none; border: none; break-inside: avoid; }
  #cover { background: #fff !important; }
  #cover::before { display: none; }
  .cover-title, .cover-trigrams, .cover-subtitle, .cover-author { color: #000 !important; }
  .cover-badge { display: none; }
}
</style>
</head>
<body>
<div id="progress-bar"></div>
<div id="progress-pct"></div>
<button id="hamburger" aria-label="메뉴 열기"><span></span><span></span><span></span></button>
<div id="overlay"></div>
<nav id="sidebar">
<div class="sidebar-brand">
<div class="sidebar-title">투자자를 위한 주역</div>
</div>
<div class="toc-wrapper">
<ul class="toc-list">
<li><a class="toc-item" data-target="cover">표지</a></li>
<li><a class="toc-item" data-target="ch00">프롤로그: 3,000년 된 투자 원칙서</a></li>
<li><span class="toc-part">제1부. 시장의 구조</span></li>
<li><a class="toc-item" data-target="ch01">1. 상승장의 본질, 하락장의 본질</a></li>
<li><a class="toc-item" data-target="ch02">2. 왜 첫 매수는 항상 고통스러운가</a></li>
<li><a class="toc-item" data-target="ch03">3. 기다리는 투자자 vs. 싸우는 투자자</a></li>
<li><span class="toc-part">제2부. 포지션의 기술</span></li>
<li><a class="toc-item" data-target="ch04">4. 원칙 매매와 무리 매매</a></li>
<li><a class="toc-item" data-target="ch05">5. 소액으로 시작하라, 호랑이를 밟아라</a></li>
<li><a class="toc-item" data-target="ch06">6. 강세장과 약세장은 왜 교대하는가</a></li>
<li><a class="toc-item" data-target="ch07">7. 합심의 투자와 독점의 함정</a></li>
<li><a class="toc-item" data-target="interlude1" style="font-style:italic;color:var(--accent)">쉬어가기 ① 버블의 역사</a></li>
<li><span class="toc-part">제3부. 심리와 생존</span></li>
<li><a class="toc-item" data-target="ch08">8. 수익을 낼수록 낮아져라</a></li>
<li><a class="toc-item" data-target="ch09">9. 추세추종과 역발상</a></li>
<li><a class="toc-item" data-target="ch10">10. 현장 감각과 거시 전망</a></li>
<li><a class="toc-item" data-target="ch11">11. 손절의 칼과 차트의 미학</a></li>
<li><a class="toc-item" data-target="interlude2" style="font-style:italic;color:var(--accent)">쉬어가기 ② AI와 투자의 미래</a></li>
<li><span class="toc-part">제4부. 위기와 재기</span></li>
<li><a class="toc-item" data-target="ch12">12. 폭락의 해부학, 반등의 해부학</a></li>
<li><a class="toc-item" data-target="ch13">13. 가치투자의 진짜 의미</a></li>
<li><a class="toc-item" data-target="ch14">14. 절제하는 포트폴리오, 비상하는 포트폴리오</a></li>
<li><a class="toc-item" data-target="ch15">15. 공포를 건너는 법, 밝음에 이르는 법</a></li>
<li><a class="toc-item" data-target="ch16">에필로그</a></li>
</ul>
</div>
<div class="sidebar-footer">易有太極 是生兩儀</div>
</nav>
<div id="main">
<section id="cover">
<div class="cover-inner">
<div class="cover-badge">주역 투자 시리즈</div>
<div class="cover-trigrams">☰ ☷ ☵ ☲ ☳ ☴ ☶ ☱</div>
<h1 class="cover-title">투자자를 위한 주역</h1>
<p class="cover-subtitle">3,000년 된 투자 원칙서</p>
<div class="cover-line"></div>
<p class="cover-author">易有太極 是生兩儀 兩儀生四象 四象生八卦</p>
</div>
</section>
<div class="content-wrapper">

''' + content + r'''

</div>
</div>
<button id="scroll-top" aria-label="위로">↑</button>
<button id="dark-toggle" aria-label="다크 모드">☾</button>
<script>
(function(){
  var bar = document.getElementById('progress-bar');
  var pct = document.getElementById('progress-pct');
  function updateProgress(){
    var h = document.documentElement.scrollHeight - window.innerHeight;
    var s = window.scrollY;
    var p = h > 0 ? (s/h)*100 : 0;
    bar.style.width = p + '%';
    pct.textContent = Math.round(p) + '%';
    pct.classList.toggle('visible', s > 100);
  }
  window.addEventListener('scroll', updateProgress);
  updateProgress();

  // TOC
  var tocItems = document.querySelectorAll('.toc-item');
  var sections = [];
  tocItems.forEach(function(item){
    var id = item.getAttribute('data-target');
    var el = document.getElementById(id);
    if(el) sections.push({el:el, item:item});
    item.addEventListener('click', function(e){
      e.preventDefault();
      closeSidebar();
      if(el){
        setTimeout(function(){
          var top = el.getBoundingClientRect().top + window.pageYOffset - 20;
          window.scrollTo({top: top, behavior: 'smooth'});
        }, 100);
      }
    });
  });

  function updateActive(){
    var current = sections[0];
    var offset = window.scrollY + 120;
    for(var i=0;i<sections.length;i++){
      if(sections[i].el.offsetTop <= offset) current = sections[i];
    }
    tocItems.forEach(function(t){ t.classList.remove('active'); });
    if(current) {
      current.item.classList.add('active');
      current.item.scrollIntoView({block:'nearest',behavior:'smooth'});
    }
  }
  window.addEventListener('scroll', updateActive);
  updateActive();

  // Sidebar
  var hamburger = document.getElementById('hamburger');
  var sidebar = document.getElementById('sidebar');
  var overlay = document.getElementById('overlay');
  function openSidebar(){ sidebar.classList.add('open'); overlay.classList.add('show'); }
  function closeSidebar(){ sidebar.classList.remove('open'); overlay.classList.remove('show'); }
  hamburger.addEventListener('click', function(){ sidebar.classList.contains('open') ? closeSidebar() : openSidebar(); });
  overlay.addEventListener('click', closeSidebar);

  // Scroll top
  var scrollBtn = document.getElementById('scroll-top');
  window.addEventListener('scroll', function(){
    scrollBtn.style.display = window.scrollY > 500 ? 'flex' : 'none';
  });
  scrollBtn.addEventListener('click', function(){ window.scrollTo({top:0,behavior:'smooth'}); });

  // Dark mode
  var darkBtn = document.getElementById('dark-toggle');
  var dark = localStorage.getItem('dark') === 'true';
  function applyTheme(){
    document.documentElement.setAttribute('data-theme', dark ? 'dark' : 'light');
    darkBtn.textContent = dark ? '\u2600' : '\u263E';
  }
  applyTheme();
  darkBtn.addEventListener('click', function(){
    dark = !dark;
    localStorage.setItem('dark', dark);
    applyTheme();
  });

  // IntersectionObserver for chapter-section reveal
  var chapterSections = document.querySelectorAll('.chapter-section');
  if('IntersectionObserver' in window){
    var observer = new IntersectionObserver(function(entries){
      entries.forEach(function(entry){
        if(entry.isIntersecting){
          entry.target.classList.add('visible');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.05, rootMargin: '0px 0px -40px 0px' });
    chapterSections.forEach(function(s){ observer.observe(s); });
  } else {
    chapterSections.forEach(function(s){ s.classList.add('visible'); });
  }

  // Font load guarantee
  document.fonts.ready.then(function() {
    document.body.classList.add('fonts-loaded');
  });
})();
</script>
</body>
</html>'''

    out_path = os.path.join(BASE, 'index.html')
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)

    print('Written {} bytes to {}'.format(len(html), out_path))
    print('Content sections: {}'.format(len(chapters)))


if __name__ == '__main__':
    build_html()
