import json,re,html,hashlib
from i18n import tr,english
from pathlib import Path
from quest_model import norm
from prep_display import card_rows,compact_items,item_condition,KEY,CONSUMABLE
from guide_display import clean_step
from catalog_data import catalogue
from landmark_source import page_url
BASE=Path(__file__).resolve().parent
def guide_signature(guide):
    return hashlib.sha256(json.dumps(guide,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
class GuideStore:
    def __init__(self,mode="regular"):
        self.guides=catalogue(mode)["guides"]
        verified=json.loads((BASE/"verified_guides.json").read_text(encoding="utf-8"))
        # Do not reuse stale instructions after a catalogue refresh or across different mode conditions.
        self.verified={key:value for key,value in verified.items()
                       if key in self.guides and value.get("guide_signature")==guide_signature(self.guides[key])}
        # Match source records to the exact audited game-mode conditions. Metadata is
        # separate from verified walkthroughs; no fabricated steps are introduced.
        try:manifest=json.loads((BASE/'landmark_catalog.json').read_text(encoding='utf-8'))
        except (OSError,ValueError):manifest={}
        self.photo_pages={key:{'id':key,'page':page_url(value['slug']),'audited_count':value.get('audited_count')}
                          for key,value in manifest.items() if key in self.guides and page_url(value.get('slug')) and value.get('guide_signature')==guide_signature(self.guides[key])}
    def get(self,key):return self.guides.get(key,{'prep':[],'handover':[],'gather':[],'steps':[]})
def item_locations(project,names):
    """Match literal normalized names, never infer count from stack size or FIR."""
    if project is None:return []
    keys={norm(x) for x in names};out=[]
    for i in project.items.values():
        if norm(i.name) in keys:
            parent=i.parent; path=[]
            while parent!='root':
                path.append(project.name(parent));parent=project.items[parent].parent
            out.append((i.name,' → '.join(['Основной схрон',*reversed(path)])))
    return out
def render_guide(guide,verified,project=None,map_names=(),orientations=None,expanded=False,photo_section=""):
    e=lambda x:html.escape(tr(x))
    def title(s):return f'<h3 style="color:#e5b775;margin-top:12px;margin-bottom:4px;">{e(s)}</h3>'
    def paragraph(s):return f'<p style="margin:5px 0">{e(s)}</p>'
    out=[title('Что взять в рейд')]
    rows=card_rows(guide['prep'],map_names)
    if not rows:out.append(paragraph('Особые предметы в базе не указаны.'))
    else:
        out.append('<ul>')
        for row in rows:
            items=row['items'];count=row['count']
            # No implied quantity for a group of alternatives or a reusable key.
            amount=(f' ×{count}' if count else '') if len(items)==1 and row['kind']!=KEY else ''
            names=', '.join(items) if expanded else compact_items(items)
            cond=item_condition(row['kind'],items,row['optional'],row['fir'])
            group_amount=f'количество по условию: {count}' if len(items)>1 and count else ('количество не указано' if row['kind'] in CONSUMABLE and not count else '')
            context=' · '.join(filter(None,[', '.join(row['maps']),group_amount,cond]))
            entry=f'<li><b>{e(names+amount)}</b>'
            if context:entry+=f'<br><span style="color:#a5b5ad">{e(context)}</span>'
            if row['kind']!='Проверить квестовый инвентарь' and project is not None:
                found=item_locations(project,items)
                if found:entry+='<br>'+e('В схроне: '+', '.join(f'{name} — {loc}' for name,loc in found[:8])+('…' if len(found)>8 else ''))
            out.append(entry+'</li>')
        out.append('</ul>')
        if any(len(r['items'])>2 for r in rows):
            out.append('<p><a style="color:#dfbd88" href="navigator:prep-variants">'+tr('Свернуть варианты' if expanded else 'Показать все варианты')+'</a></p>')
    if orientations:
        out.append(title('Ориентиры задания'))
        out.append('<ul>'+''.join(f'<li>{e(name)} — {e(places)}</li>' for name,places in orientations.items() if places)+'</ul>')
    if guide['handover'] or guide['gather']:
        out.append(title('Что найти или сдать (не брать без необходимости)'))
        for row in guide['handover']+guide['gather']:
            text=f"{row['kind']}"+(f" ×{row['count']}" if row['count'] else '')+(' · необяз.' if row['optional'] else '')
            items=row['items']
            out.append(f"<p><b>{e(text)}</b><br>{e(', '.join(items))}<br><span style='color:#a5b5ad'>{e(row['note'])}</span></p>")
            found=item_locations(project,items)
            if found:out.append(paragraph('В виртуальном схроне: '+', '.join(f'{name} — {loc}' for name,loc in found[:8])+'; проверь отметку и количество.'))
    out.append(title('Как выполнить'))
    if verified:
        if english() and not verified.get('steps_en'):out.append(paragraph('Detailed walkthrough (original Russian text):'))
        steps=verified.get('steps_en',verified['steps']) if english() else verified['steps']
        out.append('<ol>'+''.join(f'<li>{html.escape(s)}</li>' for s in steps)+'</ol>')
        if verified.get('note'):
            note=(verified.get('note_en') if english() and verified.get('note_en') else verified['note']).replace('Проверь требуемый статус эвакуации в текущей версии; в снимке API указаны «Выжил» или «Пробежка».','Допустимые статусы: «Выжил» или «Пробежка»; проверь условия задания в игре.').replace('Список допустимых вариантов берётся из снимка API, ниже.','Допустимые варианты — ниже.')
            out.append(paragraph(note))
        for i,url in enumerate(verified['sources'],1):out.append(f'<p><a style="color:#dfbd88" href="{html.escape(url,quote=True)}">{tr("Источник прохождения ")}{i}</a></p>')
        if photo_section:out.append(photo_section)
        out.append(title('Дополнительные условия'))
    if guide['steps']:
        # Quest objectives are not guaranteed chronological: use bullet conditions, not fake ordered instructions.
        out.append('<ul>')
        variants=False
        for step in guide['steps']:
            text=clean_step(step['text'],step.get('kind',''))
            optional=' ('+tr('необязательно')+')' if step['optional'] else ''
            if step.get('kind')=='shoot':
                parts=text.split('; ');details=[]
                for part in parts[1:]:
                    label,sep,value=part.partition(': ')
                    if sep and label in ('оружие','не использовать') and not expanded:
                        names=value.split(', ')
                        if len(names)>6:
                            value=', '.join(names[:6])+f' (+{len(names)-6} '+tr('вариантов')+')';variants=True
                    details.append((f'<b>{e(label.capitalize())}:</b> {e(value)}' if sep else e(part)))
                out.append('<li><b>'+e(parts[0])+optional+'</b><br>'+'<br>'.join(details)+'</li>')
            else:out.append('<li>'+e(text)+optional+'</li>')
        out.append('</ul>')
        if variants or (expanded and any(s.get('kind')=='shoot' for s in guide['steps'])):
            out.append('<p><a style="color:#dfbd88" href="navigator:prep-variants">'+tr('Свернуть варианты' if expanded else 'Показать все варианты')+'</a></p>')
    else:out.append(paragraph('Условия не указаны. Открой описание задания на вики.'))
    if photo_section and not verified:out.append(photo_section)
    out.append('<p><a style="color:#dfbd88" href="https://tarkov.dev/api/">'+tr('Условия задания: Tarkov.dev')+'</a></p>')
    return '<html><body style="color:#e3e8e3;font-size:13px">'+''.join(out)+'</body></html>'
