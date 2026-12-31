"""Read only the credited picture guide from a matched public quest page.

The registry contains links and counts, never third-party image files or HTML.
No external HTML is rendered, no scripts are executed, and no new URL is guessed.
"""
import re
from html.parser import HTMLParser
from urllib.parse import urlsplit

HOST='https://asistarkov.com'
MAX_PAGE=1024*1024
MAX_IMAGES=12
PAGE_RE=re.compile(r'/en/quest/[a-z0-9-]+/')
PHOTO_RE=re.compile(r'/gorsel/b/[0-9a-f]/[0-9a-f]{2}/[A-Za-z0-9_().-]+\.webp')
ID_RE=re.compile(r'[0-9a-f]{24}')

def page_url(slug):
    return HOST+'/en/quest/'+slug+'/' if isinstance(slug,str) and re.fullmatch(r'[a-z0-9-]+',slug) else ''

def valid_page(url):
    return isinstance(url,str) and url.startswith(HOST) and bool(PAGE_RE.fullmatch(url[len(HOST):]))

def valid_photo(item):
    if not isinstance(item,dict) or not valid_page(item.get('page')):return False
    url=item.get('url','');preview=item.get('preview',url)
    return (isinstance(url,str) and url.startswith(HOST) and bool(PHOTO_RE.fullmatch(url[len(HOST):]))
            and preview in (url,url.replace('/gorsel/b/','/gorsel/k/',1))
            and isinstance(item.get('title'),str))

class PictureGuideParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.main=False;self.heading=None;self.section=False;self.gallery=False;self.figure=None;self.p=None;self.ids=set();self.pictures=[];self.credit=False;self.saw_gallery=False;self.skip=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ('script','style'):
            self.skip+=1;return
        if self.skip:return
        if tag=='main':self.main=True;return
        if not self.main:return
        if tag=='h2':self.heading=[];self.section=False
        elif tag=='div' and self.section and 'pg' in a.get('class','').split():self.gallery=True;self.saw_gallery=True
        elif tag=='figure' and self.gallery:self.figure={}
        elif tag=='a':
            href=a.get('href','')
            if href.startswith('/#q=') and ID_RE.fullmatch(href[4:]):self.ids.add(href[4:])
            if self.figure is not None:self.figure['href']=href
            if self.p is not None:
                u=urlsplit(href)
                if u.scheme=='https' and u.netloc=='escapefromtarkov.fandom.com' and u.path.startswith('/wiki/'):self.p['wiki']=True
        elif tag=='img' and self.figure is not None:
            self.figure['src']=a.get('src','');self.figure['alt']=a.get('alt','')
        elif tag=='p' and self.section:self.p={'text':[],'wiki':False}
    def handle_endtag(self,tag):
        if tag in ('script','style') and self.skip:self.skip-=1;return
        if self.skip:return
        if tag=='main':self.main=False;return
        if not self.main:return
        if tag=='h2' and self.heading is not None:self.section=' '.join(''.join(self.heading).split()).casefold()=='picture guide';self.heading=None
        elif tag=='figure' and self.figure is not None:
            f=self.figure;self.figure=None
            href=f.get('href','');src=f.get('src','')
            if PHOTO_RE.fullmatch(href) and src==href.replace('/gorsel/b/','/gorsel/k/',1):
                self.pictures.append((href,src,' '.join(f.get('alt','').split())[:160]))
        elif tag=='div' and self.gallery:self.gallery=False
        elif tag=='p' and self.p is not None:
            text=' '.join(''.join(self.p['text']).split())
            if self.p['wiki'] and 'Pictures:' in text and 'CC BY-NC-SA' in text:self.credit=True
            self.p=None
    def handle_data(self,data):
        if self.skip:return
        if self.heading is not None:self.heading.append(data)
        if self.p is not None:self.p['text'].append(data)

def parse_gallery(data,quest_id,page):
    """Return a safe list, [] if genuinely empty, or None if identity/credit failed."""
    if not valid_page(page) or not ID_RE.fullmatch(quest_id) or not isinstance(data,bytes) or not data or len(data)>MAX_PAGE:return None
    parser=PictureGuideParser()
    try:parser.feed(data.decode('utf-8'));parser.close()
    except (ValueError,UnicodeError,TypeError):return None
    if parser.ids!={quest_id}:return None
    if not parser.saw_gallery:return []
    if not parser.credit or not parser.pictures:return None
    result=[];seen=set()
    for href,src,caption in parser.pictures:
        if href in seen:continue
        seen.add(href);i=len(result)+1
        result.append({'title':f'Ориентир {i}'+(' · '+caption if caption else ''),'title_en':caption or f'Landmark {i}','url':HOST+href,'preview':HOST+src,'page':page})
        if len(result)==MAX_IMAGES:break
    return result
