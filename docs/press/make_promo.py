"""Marketing layout sources: create SVG compositions and render with Inkscape.
All application screenshots are embedded unmodified (aspect ratio preserved).
Requires Inkscape and installed IBM Plex Sans. No image-generation substitute UI.
"""
from pathlib import Path
import base64, html, subprocess, sys
HERE=Path(__file__).resolve().parent
OUT=Path(sys.argv[1]) if len(sys.argv)>1 else HERE
OUT.mkdir(parents=True,exist_ok=True)
WORK=OUT/'_svg'; WORK.mkdir(exist_ok=True)
C={'bg':'#101b17','panel':'#1b2b23','line':'#4a6353','muted':'#aabfb1','white':'#f1f3eb','gold':'#ecc17f'}
def t(x,y,s,size=30,weight=400,color='white',anchor='start'):
    return f'<text x="{x}" y="{y}" font-family="IBM Plex Sans, DejaVu Sans" font-size="{size}" font-weight="{weight}" fill="{C.get(color,color)}" text-anchor="{anchor}">{html.escape(s)}</text>'
def rect(x,y,w,h,fill='panel',stroke=None,r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{C.get(fill,fill)}" '+(f'stroke="{C.get(stroke,stroke)}" stroke-width="2"' if stroke else '')+'/>'
def photo(path,x,y,w,h):
    data=base64.b64encode(path.read_bytes()).decode()
    return f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid meet" xlink:href="data:image/png;base64,{data}"/>'
def screen(name,x,y,w,h):
    return rect(x-12,y-12,w+24,h+24,'#0e1814','line',14)+photo(HERE.parent/'screenshots'/f'{name}.png',x,y,w,h)
def logo(x,y,s=64):
    return photo(HERE.parent/'site-logo.png',x,y,s,s)+t(x+s+18,y+s*.68,'TARKOV NAVIGATOR',30,700)
def footer(w,y,lang):
    a='Независимый некоммерческий проект' if lang=='ru' else 'Independent noncommercial fan project'
    return t(w/2,y,a,22,400,'muted','middle')+t(w/2,y+31,'Maps: Shebuka / Tarkov.dev · CC BY-NC-SA 4.0',20,400,'muted','middle')
def background(w,h):
    s=f'<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#21372a"/><stop offset="1" stop-color="#101b17"/></linearGradient><pattern id="grid" width="104" height="104" patternUnits="userSpaceOnUse"><path d="M104 0H0V104" fill="none" stroke="#718a73" stroke-opacity=".065"/></pattern></defs>'
    return s+rect(0,0,w,h,'url(#bg)')+rect(0,0,w,h,'url(#grid)')+f'<path d="M0 {h*.78}L{w*.72} 0H0Z" fill="#101b17" opacity=".34"/>'
def write(name,w,h,body,output=None):
    s=f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'+background(w,h)+body+'</svg>'
    p=WORK/(name+'.svg');p.write_text(s)
    target=output or OUT/(name+'.png')
    subprocess.run(['inkscape',str(p),'--export-filename='+str(target),'--export-width='+str(w),'--export-height='+str(h)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def banner(lang,vertical):
    ru=lang=='ru'; head1='Планируй рейд,' if ru else 'Plan the raid,'
    head2='а не вкладки.' if ru else 'not the tabs.'
    a='Карты, задания и подготовка' if ru else 'Maps, quests and raid prep'
    b='в одном приложении.' if ru else 'in one desktop companion.'
    stat='506 заданий · Без аккаунта · RU/EN' if ru else '506 quest records · No account · RU/EN'
    cta='СКАЧАТЬ БЕСПЛАТНО' if ru else 'FREE DOWNLOAD'
    url='artem877.github.io/TarkovNavigator'
    if vertical:
        w,h=1080,1920
        s=logo(84,84,76)+t(84,225,'WINDOWS 11  /  BETA',27,700,'muted')
        s+=t(84,345,head1,74,700)+t(84,435,head2,74,700,'gold')
        s+=t(84,523,a,41,400,'muted')+t(84,578,b,41,400,'muted')
        s+=screen('maps',96,675,888,555)
        s+=t(84,1330,stat,35,500,'white')
        s+=rect(84,1400,912,109,'gold',None,18)+t(540,1470,cta,36,700,'#14231b','middle')
        s+=t(540,1577,url,35,700,'white','middle')
        s+=footer(w,1726,lang)
        write('promo-vertical-'+lang,w,h,s)
    else:
        w,h=1600,900
        s=logo(66,48,70)+t(1534,90,'WINDOWS 11  /  BETA',23,700,'muted','end')
        s+=t(66,282,head1,61,700)+t(66,358,head2,61,700,'gold')
        s+=t(66,435,a,31,400,'muted')+t(66,478,b,31,400,'muted')
        s+=t(66,569,stat,24,500,'white')
        s+=screen('maps',720,194,802,501.25)
        s+=rect(66,633,390,68,'gold',None,12)+t(261,676,cta,27,700,'#14231b','middle')
        s+=t(66,757,url,29,700,'white')
        s+=footer(w,825,lang)
        write('promo-'+lang,w,h,s)
def frame(i,head,accent,lines,ss,small):
    w,h=1080,1920
    s=logo(84,126,76)+t(84,270,small,25,700,'muted')
    s+=t(84,391,head,66,700)+t(84,476,accent,66,700,'gold')
    for j,line in enumerate(lines):s+=t(84,576+55*j,line,40,400,'muted')
    s+=screen(ss,96,742,888,570)+t(540,1390,'Настоящий интерфейс приложения',29,400,'muted','middle')
    s+=rect(84,1472,912,4,'line',None,2)+rect(84,1472,912*(i+1)/6,4,'gold',None,2)
    s+=footer(w,1660,'ru')
    write(f'scene-{i}',w,h,s)
def video():
    frame(0,'Планируй рейд,','а не вкладки.',['Карты, квесты и подготовка','в одном приложении.'],'maps','БЕСПЛАТНЫЙ ПОМОЩНИК ДЛЯ WINDOWS')
    frame(1,'Все задания','под рукой.',['Поиск по 506 записям.','Импорт активных заданий со скринов.'],'quests','КАТАЛОГ')
    frame(2,'Выбери цели.','Запланируй рейд.',['Известные спавны, квестовые точки','и выходы на карте.'],'maps','КАРТЫ И МАРШРУТЫ')
    frame(3,'Что взять','с собой?',['Ключи и предметы для выбранных','целей — в одном списке.'],'preparation','ПОДГОТОВКА')
    frame(4,'Квестовые цепочки','без путаницы.',['Следи за зависимостями и статусами.','Открывай карточки заданий.'],'tree','ДЕРЕВО КВЕСТОВ')
    s=photo(HERE.parent/'site-logo.png',393,178,294,294)
    s+=t(540,566,'TARKOV',79,700,'white','middle')+t(540,657,'NAVIGATOR',79,700,'gold','middle')
    s+=t(540,772,'Бесплатная beta для Windows 11',42,400,'white','middle')
    s+=t(540,845,'Без аккаунта. Без доступа к процессу игры.',31,400,'muted','middle')
    s+=rect(100,1030,880,126,'gold',None,20)+t(540,1111,'СКАЧАТЬ БЕСПЛАТНО',48,700,'#14231b','middle')
    s+=t(540,1243,'artem877.github.io/',45,700,'white','middle')+t(540,1301,'TarkovNavigator',45,700,'white','middle')
    s+=t(540,1405,'Скачай и поделись обратной связью.',36,400,'muted','middle')+footer(1080,1598,'ru')
    write('scene-5',1080,1920,s)
if __name__=='__main__':
    for lang in ['ru','en']:
        for vertical in [False,True]:banner(lang,vertical)
    if '--video' in sys.argv:video()
