#!/usr/bin/env python3
"""
Post VCP scan report to Discord using Embeds, Threads, and MarkdownV2
"""
import json
import os
import sys
import re
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

MAX_EMBED_DESC = 4096
MAX_EMBED_FIELD_VALUE = 1024
MAX_FIELDS_PER_EMBED = 25
MAX_EMBEDS_PER_MESSAGE = 10


def escape_markdown_v2(text: str) -> str:
    """Escape special characters for Discord MarkdownV2.
    Order matters: backslash MUST be escaped first.
    """
    if not text:
        return ""
    # Escape backslash FIRST
    text = text.replace('\\', '\\\\')
    # Then escape other special chars
    special_chars = r'_*[]()~`>#+-=|{}.!'
    escaped = []
    for ch in text:
        if ch in special_chars:
            escaped.append('\\' + ch)
        else:
            escaped.append(ch)
    return ''.join(escaped)


def split_table_rows(table_text: str, max_chars: int = 1024) -> list[str]:
    """Split a markdown table into chunks that fit in embed field values"""
    lines = table_text.strip().split('\n')
    if len(lines) <= 2:
        return [table_text]
    
    header = lines[0]
    separator = lines[1]
    data_lines = lines[2:]
    
    chunks = []
    current_chunk = [header, separator]
    current_len = len(header) + len(separator) + 2
    
    for line in data_lines:
        line_len = len(line) + 1
        if current_len + line_len > max_chars and len(current_chunk) > 2:
            chunks.append('\n'.join(current_chunk))
            current_chunk = [header, separator, line]
            current_len = len(header) + len(separator) + len(line) + 2
        else:
            current_chunk.append(line)
            current_len += line_len
    
    if current_chunk:
        chunks.append('\n'.join(current_chunk))
    
    return chunks


def parse_report_sections(markdown: str) -> dict:
    """Parse the markdown report into sections with tables and texts"""
    # Initialize sections with proper structure
    sections = {
        'header': '',
        'summary': '',
        'early_setup': {'tables': [], 'texts': []},
        'both': {'tables': [], 'texts': []},
        'vcp': {'tables': [], 'texts': []},
        'cup': {'tables': [], 'texts': []},
        'footer': ''
    }
    
    lines = markdown.split('\n')
    current_section = 'header'
    current_subsection = None
    in_code_block = False
    code_buffer = []
    
    for line in lines:
        # Detect code blocks (tables)
        if line.startswith('```'):
            if not in_code_block:
                in_code_block = True
                code_buffer = []
            else:
                in_code_block = False
                if code_buffer:
                    table_text = '\n'.join(code_buffer)
                    # Add table to current section
                    if current_section in sections and isinstance(sections[current_section], dict):
                        sections[current_section]['tables'].append({
                            'text': table_text,
                            'subsection': current_subsection
                        })
                    code_buffer = []
            continue
        
        if in_code_block:
            code_buffer.append(line)
            continue
        
        # Detect section headers
        if line.startswith('## 整理末端'):
            current_section = 'early_setup'
            current_subsection = None
        elif line.startswith('## 雙重共振'):
            current_section = 'both'
            current_subsection = None
        elif line.startswith('## VCP'):
            current_section = 'vcp'
            current_subsection = None
        elif line.startswith('## CUP'):
            current_section = 'cup'
            current_subsection = None
        elif line.startswith('## '):
            current_section = 'footer'
            current_subsection = None
        # Subsection headers (note: they start with "### ")
        elif line.startswith('### 🎯 近突破點前10名') and current_section in ('both', 'vcp', 'cup'):
            current_subsection = 'near_pivot'
        elif line.startswith('### 🚀 剛突破前10名') and current_section in ('both', 'vcp', 'cup'):
            current_subsection = 'breakout'
        elif line.startswith('### 🔍 前10名') and current_section == 'early_setup':
            current_subsection = 'early'
        elif line.startswith('📌 摘要') or line.startswith('🧩 缺口') or line.startswith('👁️ 視覺分析覆蓋率'):
                    current_section = 'summary'
                    current_subsection = None
        elif line.startswith('⚠️ 風險提示'):
            current_section = 'footer'
            current_subsection = None
        elif line.startswith('PAT:'):
            # PAT legend is part of footer but don't lose current pattern section
            # Only add to footer, don't change current_section
            pass
        elif line.startswith('# 📈'):
            current_section = 'header'
            current_subsection = None
        
        # Capture text content
        if current_section in ('summary', 'header', 'footer'):
            sections[current_section] += line + '\n'
        elif current_section in ('early_setup', 'both', 'vcp', 'cup') and isinstance(sections[current_section], dict):
            if line.strip() and not line.startswith('###'):
                # Capture ALL text lines (including "no data" messages)
                sections[current_section]['texts'].append({
                    'text': line,
                    'subsection': current_subsection
                })
    
    return sections


def build_embeds(sections: dict) -> list[dict]:
    embeds = []
    
    # Embed 1: Header + Summary
    header_text = escape_markdown_v2(sections.get('header', '').strip())
    summary_text = escape_markdown_v2(sections.get('summary', '').strip())
    
    embed = {
        'title': '📈 美股 VCP + 杯柄形態掃描',
        'color': 0x0099FF,
        'description': (header_text + '\n\n' + summary_text)[:4096],
        'fields': []
    }
    embeds.append(embed)
    
    categories = [
        ('early_setup', '🔍 整理末端（觀察區）', 0xFFA500),
        ('both', '🎯 雙重共振', 0x00FF00),
        ('vcp', '📊 VCP', 0x3498DB),
        ('cup', '🍵 杯柄 CUP', 0xE91E63),
    ]
    
    for cat_key, cat_title, cat_color in categories:
        cat_data = sections.get(cat_key, {})
        tables = cat_data.get('tables', [])
        texts = cat_data.get('texts', [])
        
        # Skip if no data at all
        if not tables and not texts:
            continue
        
        # Group by subsection in order
        subsections_order = ['early', 'near_pivot', 'breakout']
        for subsection in subsections_order:
            # Find tables for this subsection
            sub_tables = [t for t in tables if t.get('subsection') == subsection]
            # Find texts for this subsection
            sub_texts = [t for t in texts if t.get('subsection') == subsection]
            
            if not sub_tables and not sub_texts:
                continue
            
            # Subsection display info
            sub_titles = {
                'early': '前10名',
                'near_pivot': '近突破點前10名',
                'breakout': '剛突破前10名'
            }
            sub_title = sub_titles.get(subsection, subsection)
            sub_emoji = {'early': '🔍', 'near_pivot': '🎯', 'breakout': '🚀'}.get(subsection, '')
            
            # Build content: texts first, then tables
            content_parts = []
            for t in sub_texts:
                content_parts.append(t['text'])
            for t in sub_tables:
                content_parts.append(t['text'])
            
            if not content_parts:
                continue
            
            full_content = '\n'.join(content_parts)
            # Split if contains tables
            if '```' in full_content:
                chunks = split_table_rows(full_content)
            else:
                chunks = [full_content]
            
            for j, chunk in enumerate(chunks):
                chunk_text = escape_markdown_v2(chunk)
                
                embed = {
                    'title': f'{cat_title} - {sub_emoji} {sub_title}{" (續)" if j > 0 else ""}',
                    'color': cat_color,
                    'description': chunk_text[:4096],
                    'fields': []
                }
                embeds.append(embed)
    
    # Footer embed
    footer_text = escape_markdown_v2(sections.get('footer', '').strip())
    if footer_text:
        embed = {
            'title': '⚠️ 風險提示',
            'color': 0xFF0000,
            'description': footer_text[:4096],
            'fields': []
        }
        embeds.append(embed)
    
    # Add PAT legend to last embed
    if embeds:
        pat_legend = escape_markdown_v2('PAT: BOTH=雙重共振｜VCP=波幅收縮｜CUP=杯柄')
        embeds[-1]['footer'] = {'text': pat_legend[:2048]}
    
    return embeds


def send_to_discord(webhook_url: str, embeds: list[dict], thread_name: str = None) -> bool:
    messages = []
    for i in range(0, len(embeds), 10):
        chunk = embeds[i:i + 10]
        payload = {
            'embeds': chunk,
            'username': 'VCP Scanner',
            'avatar_url': 'https://i.imgur.com/4M34hi2.png'
        }
        if thread_name and i == 0:
            payload['thread_name'] = thread_name
        messages.append(payload)
    
    success = True
    for msg in messages:
        payload = json.dumps(msg, ensure_ascii=False).encode('utf-8')
        req = Request(
            webhook_url,
            data=payload,
            headers={"Content-Type": "application/json", "User-Agent": "VCP-Scanner/1.0"},
            method='POST'
        )
        try:
            with urlopen(req, timeout=30) as resp:
                if resp.status not in (200, 204):
                    print(f'Discord webhook error: {resp.status}')
                    try:
                        error_body = resp.read().decode('utf-8')
                        print(f'Discord response body: {error_body}')
                    except:
                        pass
                    success = False
        except HTTPError as e:
            error_body = e.read().decode('utf-8')
            print(f'Discord webhook HTTP error: {e.code} - {error_body}')
            success = False
        except Exception as e:
            if hasattr(e, 'read'):
                error_body = e.read().decode('utf-8')
                print(f'Discord response body: {error_body}')
            print(f'Discord webhook exception: {e}')
            success = False
    
    return success


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit('Usage: post_to_discord.py path/to/report.md')
    
    webhook = os.environ.get('DISCORD_WEBHOOK_URL', '').strip()
    if not webhook:
        raise SystemExit('DISCORD_WEBHOOK_URL is not set')
    
    report_path = Path(sys.argv[1])
    markdown = report_path.read_text(encoding='utf-8').strip()
    if not markdown:
        raise SystemExit('report markdown is empty')
    
    # Parse and build embeds
    sections = parse_report_sections(markdown)
    embeds = build_embeds(sections)
    
    # Send to Discord
    # NOTE: thread_name disabled to avoid permission issues
    # thread_name = f"VCP Scan {__import__('datetime').datetime.now().strftime('%Y-%m-%d')}"
    thread_name = None
    success = send_to_discord(webhook, embeds, thread_name)
    
    if success:
        print(f'Sent {len(embeds)} embeds to Discord successfully')
    else:
        print('Failed to send some embeds')
        raise SystemExit(1)


if __name__ == '__main__':
    main()
