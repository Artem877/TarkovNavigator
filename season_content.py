"""Maintainer-curated factual supplements for patch 1.4.0.0, checked 2026-12-27.
No game files, images, coordinates inferred from screenshots, or network polling.
"""
from datetime import date
import re

START = date(2026, 12, 26)
END = date(2027, 6, 30)  # reported in-game date; time of day not published
PATCH = 'https://store.steampowered.com/news/app/3932890/view/759583093144161401'
DATE_SOURCE = 'https://outputlag.com/guides/tarkov-wipe-date/'
UNTAR = 'https://outputlag.com/guides/tarkov-untar-control-tasks/'
GUIDING = 'https://timesaver.gg/blog/tarkov-end-of-the-line'
TRIALS = 'https://outputlag.com/guides/tarkov-end-of-the-line/'
DOCS = 'https://tarkovkit.com/en/seasons/untar-control'
DOC_MAP = 'https://tarkovdocsmap.com/'
AQUARIUS = 'https://tarkov.help/en/quest/operation-aquarius-part-1'
CHECKED = '2026-12-27'
SEASON = 'pvp-season'
NEW_MAP_ID = 'navigator:end-of-the-line'
NEW_MAP = 'End of the Line'
# Date-only end: keep the tab on the reported final day. No fictitious exact server time.
def active(today=None):
    return START <= (today or date.today()) <= END

def remaining_days(today=None):
    return max(0, (END - (today or date.today())).days)

DOC_TYPES = (
    ('Чертежи и техническая документация', 'Blueprints and technical documentation', ('interchange','factory','labyrinth')),
    ('Финансовая документация', 'Financial documents', ('customs','streets','interchange')),
    ('Медицинская документация', 'Medical documents', ('laboratory','ground-zero','labyrinth')),
    ('Личные дела ЧВК', 'PMC personnel files', ('reserve','lighthouse','icebreaker')),
    ('Пользовательская документация', 'User documentation', ('ground-zero','streets','laboratory')),
    ('Документация испытаний', 'Test documentation', ('shoreline','woods','icebreaker')),
    ('Техническая документация', 'Technical documentation', ('shoreline','woods','lighthouse')),
    ('Проектная документация', 'Project documentation', ('factory','reserve','customs')),
)
RULES = (
    ('ЧВК нейтральны для UNTAR, пока соблюдают правила; Дикие и сектанты всегда считаются противниками.', 'PMCs start neutral; Scavs and cultists are always hostile to UNTAR.'),
    ('У блокпостов не беги, не целься, не задерживайся и не подходи вплотную к солдатам. Прекрати нарушение после предупреждения.', 'At checkpoints do not run, aim, linger or approach soldiers too closely. Obey warnings.'),
    ('Не стреляй рядом с постом, не рани бойцов UNTAR, не входи в опечатанные зоны и не вскрывай их контейнеры.', 'Do not fire near posts, hit UNTAR troops, enter sealed areas or open their containers.'),
    ('Возьми рацию UNTAR в специальный слот. Без неё любое устранение делает тебя врагом. С рацией дождись результата проверки; статус снимается при признанной самообороне или устранении Дикого.', 'Equip the UNTAR radio in a special slot. Without it any kill makes you hostile. With it, wait for the investigation; justified self-defense or a Scav kill can clear your status.'),
    ('Враждебность лишает доступа к выходам UNTAR. Остальные выходы могут зависеть от времени рейда, экипировки, навыков или одиночного входа. Проверяй в игре.', 'Hostility blocks UNTAR extracts. Other extracts may depend on raid time, gear, skills or solo entry. Verify in-game.'),
)
PENDING = ('Decapitate the Hydra', 'Radio Silence', 'Crisis of Confidence', 'Field Tribunal', 'Damage Control')
def _entry(key,en,ru,trader,modes,maps,steps,req=(),sources=(),note='',prep=(),quality='community'):
    return dict(key=key,en=en,ru=ru,trader=trader,modes=modes,maps=maps,steps=steps,req=req,sources=sources,note=note,prep=prep,quality=quality)

ALL = ('regular','pve',SEASON)
TASKS = (
    _entry('peace','Peace Begins with Me','Peace Begins with Me · Мир начинается с меня','Миротворец',(SEASON,),
        ('ground-zero','interchange','streets','customs','woods','shoreline','lighthouse'),
        ('Прими задание у Миротворца в сезонном режиме. Купи рацию UNTAR и экипируй её в специальный слот.',
         'Устрани 5 Диких суммарно на подходящих локациях. Не атакуй UNTAR.',
         'Дождись завершения проверки по рации, затем сдай задание.'),sources=(UNTAR,PATCH),prep=(('Маркер / устройство',('Рация UNTAR',),1,'Специальный слот.'),)),
    _entry('cable','Lay the Cable','Lay the Cable · Проложить кабель','Миротворец',(SEASON,),('customs','interchange'),
        ('Возьми четыре предмета из категорий электроники или элементов питания (по одному на место).',
         'Таможня: на наблюдательном посту возле Новой заправки найди металлическую будку; место размещения рядом со шкафом.',
         'Таможня: в районе прежнего Перекрёстка найди будку КПП UNTAR и шкафы для документов.',
         'Развязка: за палаткой лагеря UNTAR южнее торгового центра ищи столы с ящиками.',
         'Развязка: у перехода на Таможню ищи открытый грузовик рядом с машиной UNTAR и столы возле него. Выполни размещение во всех четырёх местах, не нарушая правила UNTAR.'),
        req=('peace',),sources=(UNTAR,),prep=(('Предмет для закладки',('Провода / конденсаторы / батарейки (альтернативы)',),4,'По одному в каждой из четырёх зон.'),)),
    _entry('reroute','Rerouting…','Rerouting… · Перенаправление','Миротворец',(SEASON,),('woods',),
        ('Предварительные сведения: требуется найти отчёты мобильного подразделения UNTAR на Лесу и передать их.',
         'По ранним данным также нужно устранить 10 целей на Лесу, не атакуя UNTAR. Сверь условие в игре перед рейдом.'),
        req=('cable',),sources=(UNTAR,),note='Прохождение ещё не подтверждено полностью. Точные места отчётов неизвестны.',quality='preliminary'),
    _entry('market','Reshaping the Market','Reshaping the Market · Перестройка рынка','Миротворец',(SEASON,),(),
        ('Это глобальное задание сообщества, не обязательная часть основной цепочки.',
         'Вноси требуемое топливо через интерфейс Миротворца. Следи за общим прогрессом в игре: после выполнения откроется сезонная барахолка.'),
        sources=(PATCH,UNTAR),note='Личный статус в Navigator не отражает прогресс сервера.'),
    _entry('retreat','The Guiding Hand - Failed Retreat','The Guiding Hand — Failed Retreat','Егерь',ALL,('reserve',),
        ('В сюжетной главе Tour свяжись с гарнизоном порта через переговорное устройство; достигни второго уровня лояльности Егеря.',
         'На Резерве проверь район перехода в Лес за железнодорожной зоной и обе соседние караульные постройки.'),
        sources=(PATCH,GUIDING)),
    _entry('trails','The Guiding Hand - Trails','The Guiding Hand — Trails','Егерь',ALL,('lighthouse','woods','customs'),
        ('На Маяке у перехода на Берег проверь скалы возле деревни.',
         'На Лесу ищи записку у перехода на Маяк возле стоянки неподалёку от Избы Диких.',
         'На Таможне проверь тело рядом с воротами перехода на Резерв.',
         'Забери и прочитай все три записки; сверь журнал задания.'),req=('retreat',),
        sources=(GUIDING,'https://www.eftarkov.com/task/6afff81825e7cd0e1237ebbb')),
    _entry('mark','The Guiding Hand - The Mark','The Guiding Hand — The Mark','Егерь',ALL,('lighthouse','reserve','shoreline'),
        ('Подготовь три ножа Killer’s knife; проверь актуальный обмен у Егеря.',
         'Маяк: район горного выхода Mountain Pass, возле мешков с песком.',
         'Резерв: ступени у выхода Cliff Descent, рядом с красным ящиком.',
         'Берег: район Climber’s Trail, дерево возле ручья за санаторием.',
         'Размести по одному ножу в каждом месте; следи за подсказкой размещения.'),
        req=('trails',),sources=(GUIDING,),prep=(('Предмет для закладки',('Killer’s knife',),3,'По одному на каждой карте.'),),
        note='Ранние данные сообщества: проверь условия в рейде.',quality='preliminary'),
    _entry('blind','The Guiding Hand - Blind Ones','The Guiding Hand — Blind Ones','Егерь',ALL,('woods','lighthouse','reserve'),
        ('После Trails устрани двух ЧВК без смерти на любой из трёх указанных карт; проверь счётчик задания.',),req=('trails',),sources=(TRIALS,)),
    _entry('dark','The Guiding Hand - Master of The Dark','The Guiding Hand — Master of The Dark','Егерь',ALL,('woods','interchange','lighthouse','customs'),
        ('Устрани по 3 цели на каждой из четырёх локаций с 22:00 до 06:00 по игровому времени. Сверяй счётчики отдельно для каждой карты.',),req=('trails',),sources=(TRIALS,)),
    _entry('beast',"The Guiding Hand - In Beast's Skin","The Guiding Hand — In Beast's Skin",'Егерь',ALL,(),
        ('После Trails прими параллельные испытания The Mark, Blind Ones и Master of The Dark. Заверши их и проверь состояние задания у Егеря.',),
        req=('trails',),sources=(TRIALS,),note='Последующие этапы и полноценная карта бункера пока не подтверждены.',quality='preliminary'),
)
def normalize(name):
    return re.sub(r'[^a-z0-9]+','',str(name).casefold().replace('untar control',''))
def entry_for(q):
    n=normalize(q.get('en',''))
    return next((t for t in TASKS if normalize(t['en'])==n),None)

def _document_key(key):
    # Existing Tarkov.dev metadata uses these keys (aliases account for variant maps).
    return {'night-factory':'factory','ground-zero-21':'ground-zero','ground-zero-high':'ground-zero','the-lab':'laboratory',
            'labs':'laboratory','laboratory-dark':'laboratory','streets-of-tarkov':'streets','the-labyrinth':'labyrinth'}.get(key,key)
def documents_for(key):
    return [(ru,en) for ru,en,keys in DOC_TYPES if _document_key(key) in keys]

def supplement(snapshot,mode,map_data):
    catalog=snapshot['catalog']; quests=catalog['quests']; names=catalog['maps']
    # Preserve upstream IDs if the next API snapshot has the same quest. Preserve all original records.
    by_name={normalize(q['en']):q for q in quests}
    keys={_document_key(m['key']):m['id'] for m in reversed(map_data['maps'])}
    records=[t for t in TASKS if mode in t['modes']]
    ids={t['key']:by_name.get(normalize(t['en']),{}).get('id','navigator:1.4:'+t['key']) for t in records}
    if 'end-of-the-line' not in keys:
        names[NEW_MAP_ID]=NEW_MAP
    catalog['curated_aliases']={('navigator:1.4:'+t['key']):ids[t['key']] for t in records if ids[t['key']]!='navigator:1.4:'+t['key']}
    for t in records:
        q=by_name.get(normalize(t['en']))
        if q is not None:continue
        maps=list(dict.fromkeys(m['id'] for m in map_data['maps'] if _document_key(m['key']) in t['maps']))
        q=dict(id=ids[t['key']],ru=t['ru'],en=t['en'],trader=t['trader'],level=0,maps=maps,geo={},
               objectives=[],requirements=[ids[k] for k in t['req']],url=t['sources'][0],
               any_location=False,arena=False,any_raid_objective=False,curated=True)
        quests.append(q)
        snapshot['guides'][q['id']]=dict(prep=[dict(kind=k,items=list(items),count=count,note=note,optional=False) for k,items,count,note in t['prep']],
            handover=[],gather=[],steps=[],coverage='curated')
    quests.sort(key=lambda q:(q['ru'].casefold(),q['en'].casefold()))
    return snapshot

def map_placeholder():
    return dict(id=NEW_MAP_ID,key='end-of-the-line',name=NEW_MAP,rotation=0,bounds=None,svgBounds=None,svg=None,layer=None,author='',layers=[],
                wiki=GUIDING,url=GUIDING,spawns=[],exits=[],quests=[],labels=[],hazards=[],unmapped=True)

def curated_walkthrough(q):
    t=entry_for(q)
    if t:
        return dict(steps=list(t['steps']),sources=list(t['sources']),note=t['note'] or 'Сведения сообщества от 27.12.2026; сверяй цели в игре.',quality=t['quality'])
    if q.get('id')=='59689fbd86f7740d137ebfc4':
        return dict(steps=['Возьми ключ от комнаты 206. На Таможне найди двухэтажное общежитие, поднимись на второй этаж и открой комнату 206.',
                           'Подтверди посещение комнаты с запасом воды. В журнале проверь дополнительные условия сдачи воды и эвакуации для своего режима.'],
                    sources=[AQUARIUS],note='Фото здания, двери и тайника доступны в руководстве по ссылке.',quality='community')
    return None

def photo_sources(q):
    if q.get('id')=='59689fbd86f7740d137ebfc4':
        return [('Двухэтажное общежитие / 2-story dorms',AQUARIUS),('Комната 206 и запас воды / Room 206 and water',AQUARIUS)]
    t=entry_for(q)
    return [('Иллюстрации прохождения / Illustrated walkthrough',t['sources'][0])] if t and t['key'] in ('cable','retreat','trails','mark') else []
