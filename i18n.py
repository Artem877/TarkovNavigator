"""In-process UI localisation. Source data and identifiers remain untouched."""
import json,re
from pathlib import Path
LANG='ru'
BASE=Path(__file__).parent
MAPS={'Завод':'Factory','Ночной Завод':'Night Factory','Таможня':'Customs','Лес':'Woods','Маяк':'Lighthouse','Берег':'Shoreline','Резерв':'Reserve','Развязка':'Interchange','Улицы Таркова':'Streets of Tarkov','Лаборатория':'The Lab','Лаборатория (Dark)':'The Lab (Dark)','Эпицентр':'Ground Zero','Эпицентр 21+':'Ground Zero 21+','Терминал':'Terminal','Лабиринт':'Labyrinth','Ground Zero Обучение':'Ground Zero Tutorial','Ледокол':'Icebreaker'}
TRADERS={'Прапор':'Prapor','Терапевт':'Therapist','Скупщик':'Fence','Лыжник':'Skier','Миротворец':'Peacekeeper','Механик':'Mechanic','Барахольщик':'Ragman','Егерь':'Jaeger','Смотритель':'Lightkeeper','Реф':'Ref'}
DICT={}
PATTERN=None
def set_language(lang):
    global LANG
    LANG='en' if lang=='en' else 'ru'
def english():return LANG=='en'
def _init():
    global DICT,PATTERN
    if PATTERN is not None:return
    DICT={**json.loads((BASE/'translations_en.json').read_text(encoding='utf-8')),**MAPS,**TRADERS}
    # Longest first, translate whole matched phrases; no recursive replacement.
    def pattern(s):
        # Don't replace a fragment in the middle of an untranslated Russian word.
        return (r'(?<![А-Яа-яЁё])' if re.match('[А-Яа-яЁё]',s) else '')+re.escape(s)+(r'(?![А-Яа-яЁё])' if re.search('[А-Яа-яЁё]$',s) else '')
    PATTERN=re.compile('|'.join(pattern(s) for s in sorted(DICT,key=len,reverse=True)))
def tr(text):
    if not english() or not isinstance(text,str) or not re.search('[А-Яа-яЁё]',text):return text
    _init()
    return DICT.get(text) or PATTERN.sub(lambda m:DICT[m.group()],text)
def quest_name(q):
    return q.get('en') or q.get('ru','') if english() else q.get('ru') or q.get('en','')
def secondary_name(q):return q.get('ru','') if english() else q.get('en','')
def map_name(name):return MAPS.get(name,name) if english() else name
def trader_name(name):return TRADERS.get(name,name) if english() else name
