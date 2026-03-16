#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build index.html from MD files with font fixes."""

import re
import os

BASE = os.path.dirname(os.path.abspath(__file__))

MD_FILES = [
    ('00_\ud504\ub864\ub85c\uadf8 (1).md', 'ch00', False),
    ('01_\uac74\uace4.md', 'ch01', False),
    ('02_\ub458\ubabd.md', 'ch02', False),
    ('03_\uc218\uc1a1.md', 'ch03', False),
    ('04_\uc0ac\ube44.md', 'ch04', False),
    ('05_\uc18c\ucd95\ub9ac.md', 'ch05', False),
    ('interlude_01.md', 'interlude1', True),
    ('06_\ud0dc\ube44.md', 'ch06', False),
    ('07_\ub3d9\uc778\ub300\uc720.md', 'ch07', False),
    ('08_\uacb8\uc608.md', 'ch08', False),
    ('09_\uc218\uace0.md', 'ch09', False),
    ('10_\ub9bc\uad00.md', 'ch10', False),
    ('interlude_02.md', 'interlude2', True),
    ('11_\uc11c\ud569\ube44.md', 'ch11', False),
    ('12_\ubc15\ubcf5.md', 'ch12', False),
    ('13_\ubb34\ub9dd\ub300\ucd95.md', 'ch13', False),
    ('14_\uc774\ub300\uacfc.md', 'ch14', False),
    ('15_\uac10\ub9ac.md', 'ch15', False),
    ('16_\uc5d0\ud544\ub85c\uadf8.md', 'ch16', False),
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
        if '\ud575\uc2ec \uc9c8\ubb38:' in stripped or '\ud575\uc2ec \uc9c8\ubb38:' in stripped:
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
        if '<h2>' in line and '\ub300\uc870 \ud1b5\ucc30' in line:
            if in_checklist:
                result.append('</div>')
                in_checklist = False
            if in_insight:
                result.append('</div>')
            result.append('<div class="callout-insight">')
            in_insight = True
            result.append(line)
            continue

        if '<h3>' in line and '\uc0b6\uc5d0 \uc801\uc6a9\ud558\uae30' in line:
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
<title>변화의 암호 — 주역 상경 30궘 대조 독법</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preload" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@400;600;700;900&family=Noto+Sans+KR:wght@300;400;500;600;700&display=swap" as="style">
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@400;600;700;900&family=Noto+Sans+KR:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<style>
@font-face { font-family: 'Noto Serif KR'; font-display: swap; }
@font-face { font-family: 'Noto Sans KR'; font-display: swap; }
:root{--bg:#faf6f0;--bg-sidebar:#f3ede4;--text:#2d2320;--text-secondary:#5a4e44;--accent:#8b6914;--accent2:#2c4a7c;--accent-light:rgba(139,105,20,0.08);--border:#e0d5c8;--blockquote-bg:rgba(139,105,20,0.04);--callout-insight:rgba(44,74,124,0.06);--callout-question:rgba(139,105,20,0.06);--callout-checklist:rgba(46,125,50,0.06);--callout-insight-border:#2c4a7c;--callout-question-border:#8b6914;--callout-checklist-border:#2e7d32;--table-alt:rgba(139,105,20,0.04);--table-hover:rgba(139,105,20,0.08);--shadow:0 1px 3px rgba(0,0,0,0.06);--sidebar-width:264px;--progress-gradient:linear-gradient(90deg,#8b6914,#c9a84c,#2c4a7c)}
[data-theme="dark"]{--bg:#1a1520;--bg-sidebar:#1e1828;--text:#e0d5c8;--text-secondary:#a89b8c;--accent:#d4a84b;--accent2:#5b7fb5;--accent-light:rgba(212,168,75,0.1);--border:#2e2838;--blockquote-bg:rgba(212,168,75,0.05);--callout-insight:rgba(91,127,181,0.1);--callout-question:rgba(212,168,75,0.08);--callout-checklist:rgba(76,175,80,0.08);--callout-insight-border:#5b7fb5;--callout-question-border:#d4a84b;--callout-checklist-border:#4caf50;--table-alt:rgba(212,168,75,0.04);--table-hover:rgba(212,168,75,0.08);--shadow:0 1px 3px rgba(0,0,0,0.3);--progress-gradient:linear-gradient(90deg,#d4a84b,#e8c874,#5b7fb5)}
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth;-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale;text-rendering:optimizeLegibility}
body{font-family:'Noto Serif KR','Batang','바탕',Georgia,'Times New Roman',serif;background:var(--bg);color:var(--text);line-height:2.0;font-size:0.97rem;transition:background 0.4s cubic-bezier(.4,0,.2,1),color 0.4s cubic-bezier(.4,0,.2,1)}
body:not(.fonts-loaded){letter-spacing:-0.02em}
body.fonts-loaded{letter-spacing:normal}
#progress-bar{position:fixed;top:0;left:0;width:0%;height:2.5px;z-index:10000;background:var(--progress-gradient);transition:width 0.1s linear}
#progress-pct{position:fixed;top:6px;right:16px;z-index:10001;font-family:'Noto Sans KR',sans-serif;font-size:0.65rem;color:var(--text-secondary);opacity:0;transition:opacity 0.3s}
#progress-pct.visible{opacity:1}
#sidebar{position:fixed;top:0;left:0;width:var(--sidebar-width);height:100vh;background:var(--bg-sidebar);border-right:1px solid var(--border);overflow-y:auto;z-index:1000;padding:24px 0;transition:transform 0.35s cubic-bezier(.4,0,.2,1),background 0.4s;scrollbar-width:thin}
#sidebar::-webkit-scrollbar{width:3px}
#sidebar::-webkit-scrollbar-thumb{background:var(--border);border-radius:3px}
.sidebar-title{font-family:'Noto Sans KR',sans-serif;font-size:0.72rem;font-weight:700;color:var(--accent);padding:0 20px;margin-bottom:16px;letter-spacing:0.06em}
.toc-list{list-style:none}
.toc-item{display:block;padding:7px 20px;font-family:'Noto Sans KR',sans-serif;font-size:0.76rem;color:var(--text-secondary);text-decoration:none;cursor:pointer;transition:all 0.2s;border-left:3px solid transparent;line-height:1.5}
.toc-item:hover{color:var(--accent);background:var(--accent-light)}
.toc-item.active{color:var(--accent);font-weight:600;background:var(--accent-light);border-left-color:var(--accent)}
#main{margin-left:var(--sidebar-width);min-height:100vh;transition:margin-left 0.35s cubic-bezier(.4,0,.2,1)}
.content-wrapper{max-width:720px;margin:0 auto;padding:40px 32px 120px}
#cover{min-height:100vh;display:flex;align-items:center;justify-content:center;text-align:center;padding:60px 32px;background:linear-gradient(135deg,rgba(139,105,20,0.08) 0%,rgba(44,74,124,0.06) 100%)}
[data-theme="dark"] #cover{background:linear-gradient(135deg,rgba(212,168,75,0.06) 0%,rgba(91,127,181,0.04) 100%)}
.cover-trigrams{font-size:2.2rem;letter-spacing:0.3em;color:var(--accent);margin-bottom:24px;opacity:0.7}
.cover-title{font-size:2.6rem;font-weight:900;color:var(--text);margin-bottom:12px;letter-spacing:0.05em;border:none!important;padding:0!important}
.cover-subtitle{font-size:1.05rem;color:var(--text-secondary);font-weight:400;margin-bottom:32px}
.cover-line{width:60px;height:2px;background:var(--accent);margin:0 auto 24px}
.cover-author{font-family:'Noto Sans KR',sans-serif;font-size:0.8rem;color:var(--text-secondary)}
.chapter-section{padding-top:20px}
h1{font-size:1.7rem;font-weight:900;color:var(--text);margin:60px 0 24px;line-height:1.4;letter-spacing:-0.01em;border-bottom:2px solid var(--accent);padding-bottom:12px}
h2{font-size:1.25rem;font-weight:700;color:var(--text);margin:48px 0 16px;line-height:1.4}
h3{font-size:1.08rem;font-weight:700;color:var(--accent2);margin:36px 0 12px;line-height:1.4}
[data-theme="dark"] h3{color:var(--accent2)}
p{margin-bottom:16px;text-align:justify;word-break:keep-all}
h3+p::first-letter{font-size:2.2em;float:left;line-height:1;margin-right:6px;margin-top:4px;font-weight:700;color:var(--accent)}
strong{font-weight:700}
em{font-style:italic}
hr{border:none;height:1px;background:var(--border);margin:40px 0}
blockquote{border-left:3px solid var(--accent);background:var(--blockquote-bg);padding:16px 20px;margin:20px 0;position:relative;border-radius:0 6px 6px 0;box-shadow:var(--shadow)}
blockquote::before{content:'\201C';position:absolute;top:-8px;left:8px;font-size:2.5rem;color:var(--accent);opacity:0.3;font-family:Georgia,serif}
blockquote p{margin-bottom:4px;font-size:0.93rem}
blockquote p:last-child{margin-bottom:0}
table{width:100%;border-collapse:collapse;margin:20px 0;font-size:0.9rem}
thead th{background:var(--accent);color:#fff;padding:10px 14px;text-align:left;font-family:'Noto Sans KR',sans-serif;font-weight:600;font-size:0.82rem}
tbody td{padding:10px 14px;border-bottom:1px solid var(--border)}
tbody tr:nth-child(even){background:var(--table-alt)}
tbody tr:hover{background:var(--table-hover)}
.callout-question{background:var(--callout-question);border-left:3px solid var(--callout-question-border);padding:14px 18px;margin:16px 0;border-radius:0 6px 6px 0}
.callout-question p{margin:0;font-weight:600;font-size:0.93rem}
.callout-question p::first-letter{font-size:inherit!important;float:none!important;margin:0!important;color:inherit!important}
.callout-insight{background:var(--callout-insight);border-left:3px solid var(--callout-insight-border);padding:16px 18px;margin:20px 0;border-radius:0 6px 6px 0}
.callout-insight h2{margin-top:0}
.callout-insight h3+p::first-letter{font-size:inherit!important;float:none!important;margin:0!important;color:inherit!important}
.callout-checklist{background:var(--callout-checklist);border-left:3px solid var(--callout-checklist-border);padding:16px 18px;margin:20px 0;border-radius:0 6px 6px 0}
.callout-checklist h3{margin-top:0}
.callout-checklist p::first-letter{font-size:inherit!important;float:none!important;margin:0!important;color:inherit!important}
.closing-quote{text-align:center;font-style:italic;color:var(--text-secondary);margin:40px 0;font-size:0.93rem}
.closing-quote .source{display:block;margin-top:4px;font-size:0.82rem;font-style:normal}
.interlude h1{border-bottom:none;font-style:italic;font-size:1.4rem;color:var(--accent)}
#hamburger{display:none;position:fixed;top:12px;left:12px;z-index:2000;width:40px;height:40px;border:none;background:var(--bg-sidebar);border-radius:8px;cursor:pointer;box-shadow:var(--shadow);flex-direction:column;align-items:center;justify-content:center;gap:5px}
#hamburger span{display:block;width:20px;height:2px;background:var(--text);transition:all 0.3s}
#overlay{display:none;position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.4);z-index:999}
#scroll-top{position:fixed;bottom:24px;right:70px;z-index:1000;width:42px;height:42px;border-radius:50%;background:var(--accent);color:#fff;border:none;cursor:pointer;font-size:1.1rem;display:none;align-items:center;justify-content:center;box-shadow:0 2px 8px rgba(0,0,0,0.15);transition:opacity 0.3s,transform 0.3s}
#scroll-top:hover{transform:scale(1.1)}
#dark-toggle{position:fixed;bottom:24px;right:20px;z-index:1000;width:42px;height:42px;border-radius:50%;background:var(--bg-sidebar);border:1px solid var(--border);cursor:pointer;font-size:1.1rem;display:flex;align-items:center;justify-content:center;box-shadow:0 2px 8px rgba(0,0,0,0.1);transition:background 0.3s}
@media(max-width:900px){
  #sidebar{transform:translateX(-100%)}
  #sidebar.open{transform:translateX(0)}
  #main{margin-left:0}
  #hamburger{display:flex}
  #overlay.show{display:block}
  #progress-pct{right:56px}
}
@media(max-width:500px){
  body{font-size:0.9rem}
  .content-wrapper{padding:24px 16px 80px}
  h1{font-size:1.35rem;margin:40px 0 16px}
  h2{font-size:1.1rem}
  .cover-title{font-size:1.8rem!important}
  .cover-trigrams{font-size:1.6rem}
  #scroll-top,#dark-toggle{width:36px;height:36px;font-size:0.95rem}
  #scroll-top{bottom:18px;right:60px}
  #dark-toggle{bottom:18px;right:16px}
}
.chapter-section{animation:fadeIn 0.5s ease}
@keyframes fadeIn{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:translateY(0)}}
</style>
</head>
<body>
<div id="progress-bar"></div>
<div id="progress-pct"></div>
<button id="hamburger" aria-label="메뉴 열기"><span></span><span></span><span></span></button>
<div id="overlay"></div>
<nav id="sidebar">
<div class="sidebar-title">목차 — 변화의 암호</div>
<ul class="toc-list">
<li><a class="toc-item" data-target="cover">표지</a></li>
<li><a class="toc-item" data-target="ch00">프롤로그: 변화의 문을 열며</a></li>
<li><a class="toc-item" data-target="ch01">제1장. 건(乾) 대 곤(坤)</a></li>
<li><a class="toc-item" data-target="ch02">제2장. 둘(屯) 대 몽(蒙)</a></li>
<li><a class="toc-item" data-target="ch03">제3장. 수(需) 대 송(訟)</a></li>
<li><a class="toc-item" data-target="ch04">제4장. 사(師) 대 비(比)</a></li>
<li><a class="toc-item" data-target="ch05">제5장. 소축(小畜) 대 리(履)</a></li>
<li><a class="toc-item" data-target="interlude1" style="font-style:italic;color:var(--accent)">쉬어가기 ① 주역을 읽는 다른 눈들</a></li>
<li><a class="toc-item" data-target="ch06">제6장. 태(泰) 대 비(否)</a></li>
<li><a class="toc-item" data-target="ch07">제7장. 동인(同人) 대 대유(大有)</a></li>
<li><a class="toc-item" data-target="ch08">제8장. 겸(謙) 대 예(豫)</a></li>
<li><a class="toc-item" data-target="ch09">제9장. 수(隨) 대 고(蠱)</a></li>
<li><a class="toc-item" data-target="ch10">제10장. 림(臨) 대 관(觀)</a></li>
<li><a class="toc-item" data-target="interlude2" style="font-style:italic;color:var(--accent)">쉬어가기 ② AI 시대와 주역</a></li>
<li><a class="toc-item" data-target="ch11">제11장. 서합(噬嗑) 대 비(賁)</a></li>
<li><a class="toc-item" data-target="ch12">제12장. 박(剝) 대 복(復)</a></li>
<li><a class="toc-item" data-target="ch13">제13장. 무망(允妄) 대 대축(大畜)</a></li>
<li><a class="toc-item" data-target="ch14">제14장. 이(頤) 대 대과(大過)</a></li>
<li><a class="toc-item" data-target="ch15">제15장. 감(坎) 대 리(離)</a></li>
<li><a class="toc-item" data-target="ch16">에필로그: 상경을 마치며</a></li>
</ul>
</nav>
<div id="main">
<section id="cover">
<div>
<div class="cover-trigrams">☰ ☷ ☵ ☲ ☳ ☴ ☶ ☱</div>
<h1 class="cover-title">변화의 암호</h1>
<p class="cover-subtitle">주역 상경 30궘 대조 독법</p>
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

  var tocItems = document.querySelectorAll('.toc-item');
  var sections = [];
  tocItems.forEach(function(item){
    var id = item.getAttribute('data-target');
    var el = document.getElementById(id);
    if(el) sections.push({el:el, item:item});
    item.addEventListener('click', function(e){
      e.preventDefault();
      if(el) el.scrollIntoView({behavior:'smooth'});
      closeSidebar();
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

  var hamburger = document.getElementById('hamburger');
  var sidebar = document.getElementById('sidebar');
  var overlay = document.getElementById('overlay');
  function openSidebar(){ sidebar.classList.add('open'); overlay.classList.add('show'); }
  function closeSidebar(){ sidebar.classList.remove('open'); overlay.classList.remove('show'); }
  hamburger.addEventListener('click', function(){ sidebar.classList.contains('open') ? closeSidebar() : openSidebar(); });
  overlay.addEventListener('click', closeSidebar);

  var scrollBtn = document.getElementById('scroll-top');
  window.addEventListener('scroll', function(){
    scrollBtn.style.display = window.scrollY > 500 ? 'flex' : 'none';
  });
  scrollBtn.addEventListener('click', function(){ window.scrollTo({top:0,behavior:'smooth'}); });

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
