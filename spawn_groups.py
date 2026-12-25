"""Presentation clusters of real source points; no synthetic coordinates."""
from collections import defaultdict, Counter
from route_model import dist,project
from i18n import english,tr
RU={
'Radio Tower':'Радиовышка','Crane':'Кран','Village':'Деревня','Bunker':'Бункер','Gas Station':'Заправка','Swamp':'Болото','Scav Island':'Остров Диких','Cabins':'Домики','Weather Station':'Метеостанция','Scav Farm':'Ферма Диких','Resort':'Санаторий','Tunnel':'Тоннель','Lighthouse':'Маяк','Road to Customs':'Дорога на Таможню','Pier':'Причал','Shack':'Хижина','Bus Stop':'Автобусная остановка','Scav Town':'Деревня Диких',"Jaeger's Camp":'Лагерь Егеря','USEC Camp':'Лагерь USEC','Crash Site':'Место крушения','Checkpoint':'КПП','Cultist Village':'Деревня сектантов','Convoy':'Колонна','Old Sawmill':'Старая лесопилка','Sawmill':'Лесопилка','Military Camp':'Военный лагерь','Big Red':'Красный склад','Storage':'Гаражи','Depot':'Депо','Junk Bridge':'Мост','Repair Shop':'Ремонтная мастерская','Streamer House':'Дом стримеров','Powerline Tower':'Опора ЛЭП','Military Checkpoint':'Военный КПП','Construction':'Стройка','Dorms':'Общежития','Old Construction':'Старая стройка','Train Yard':'Железнодорожный двор','Power Station':'Электростанция','Scav Camp':'Лагерь Диких','Idea Tower':'Башня IDEA','Oli Tower':'Башня OLI','Highway Construction':'Стройка у шоссе','Wall Break':'Пролом в стене','Ramps':'Рампы','Cargo Containers':'Контейнеры','Goshan':'Гошан','Underground Stash':'Подземный склад','North Stairs':'Северная лестница','East Halls':'Восточные коридоры','Scav Bunker':'Бункер Диких','Med Tent':'Медпалатка','Pit':'Яма','Heli Crash':'Вертолёт','Wood Room':'Деревянная комната','Servers':'Серверная','Connector':'Переход','Pumping Station':'Насосная','Shipping Yard':'Грузовой двор','Cinema':'Кинотеатр','Razvedchikov St.':'ул. Разведчиков','Primorsky Ave.':'Приморский проспект','Vet Clinic':'Ветклиника','Kamchatskaya St.':'Камчатская ул.','Tennis Court':'Теннисный корт','Cottages':'Коттеджи','Dead Tree':'Сухое дерево','Grand Chalet':'Большое шале','Drug Lab':'Лаборатория','Kilmov Shopping Mall':'ТЦ Климова'}
# Common map labels; preserve shop and brand names as shown on the map.
RU.update({
 'Abandon Factory':'Заброшенный завод','Admin':'Административный корпус',
 'Black Bishop':'Чёрный слон','Black Pawn':'Чёрная пешка','Blue Containers':'Синие контейнеры',
 'Boathouses':'Лодочные сараи','Boilers':'Котельная','Book Store':'Книжный магазин',
 'Breach Room':'Комната с проломом','Cardinal Apartments':'ЖК Кардинал','Cardinal Bank':'Банк Кардинал',
 'Chekannaya St.':'Чеканная улица','Control Room':'Диспетчерская','Crackhouse':'Крэкхаус',
 'East Wing':'Восточное крыло','Forklifts':'Погрузчики','Fortress':'Крепость','Four Camp':'Лагерь 4',
 'Garage':'Гараж','Garage A':'Гараж А','Garage D':'Гараж D','Glass Hall':'Стеклянный зал',
 'Go Kart':'Картинг','Gunner Nest':'Пулемётное гнездо','Hive':'Улей','Hole':'Дыра',
 'Kilmov St.':'Улица Климова','Lecture Hall':'Лекционный зал','Lightkeeper Island':'Остров Смотрителя',
 'Locked Office':'Запертый офис','Locker Rooms':'Раздевалки','Lumber':'Пиломатериалы',
 'Main Working Area':'Главная рабочая зона','Marked Hotel':'Отель с меченой комнатой',
 'Mechanic':'Механик','New Gas':'Новая заправка','Nizhnyaya St.':'Нижняя улица','Office':'Офис',
 'Offices #1':'Офисы №1','Old Gas':'Старая заправка','Pharmacy 1':'Аптека 1','Pharmacy 2':'Аптека 2',
 'Pharmacy 3':'Аптека 3','Pikes Peak Resort':'Курорт Pikes Peak','Pinewood Hotel':'Отель Pinewood',
 'Plant 1':'Корпус 1','Plant 2':'Корпус 2','Plant 3':'Корпус 3','Ponds':'Пруды',
 'Post Office':'Почтовое отделение','Prestigio Cafe':'Кафе Prestigio','Primorskij 49':'Приморский, 49',
 'Rafters':'Балки','School':'Школа','Science Office':'Научный офис','Server Room':'Серверная',
 'Shestyorochka':'Шестёрочка','Sinks':'Раковины','Skeleton':'Скелет','Sniper Hill':'Снайперская горка',
 'Sparja Grocery':'Магазин Sparja','Tank Bridge':'Мост с танком','Tarmac':'Асфальтированная площадка',
 'Test Room':'Испытательная комната','Trailer Park':'Трейлерный парк','Train Station':'Железнодорожная станция',
 'Verhnyaya St.':'Верхняя улица','Water Treatment':'Водоочистная станция','West Wing':'Западное крыло',
 'White Bishop':'Белый слон','White King':'Белый король','White Knight':'Белый конь',
 'White Pawn':'Белая пешка','White Queen':'Белый ферзь','White Rook':'Белая ладья',
 'Zmejskij Alley':'Змейский переулок',
})
def landmark_name(name):
    if english():return tr(name) or 'No landmark'
    if name.startswith('Warehouse '):return 'Склад '+name[len('Warehouse '):]
    return RU.get(name,name) or 'Без ориентира'
def groups(points,map_key,rotation=0):
    # Complete-link radius prevents a long chain of points merging distant regions.
    radius=10 if map_key in ('factory','night-factory','the-lab','the-lab-dark','the-labyrinth') else 24 if map_key in ('ground-zero','ground-zero-21','streets-of-tarkov','interchange','reserve') else 65
    buckets=defaultdict(list)
    for p in points:buckets[p.get('landmark','')].append(p)
    out=[]
    for label,rows in sorted(buckets.items()):
        clusters=[]
        for p in sorted(rows,key=lambda s:(s['pos'][0],s['pos'][2],s['pos'][1],s['id'])):
            target=next((c for c in clusters if all(dist(p['pos'],q['pos'])<=radius and abs(p['pos'][1]-q['pos'][1])<=5 for q in c)),None)
            if target is None:clusters.append([p])
            else:target.append(p)
        coords=[project(p['pos'],rotation) for p in rows];cx=sum(x for x,y in coords)/len(coords);cy=sum(y for x,y in coords)/len(coords)
        titles=Counter()
        for i,c in enumerate(clusters,1):
            rep=min(c,key=lambda p:(sum(dist(p['pos'],q['pos']) for q in c),p['id']))
            title=landmark_name(label)
            if len(clusters)>1:
                x,y=project(rep['pos'],rotation);dx,dy=x-cx,y-cy
                direction='центр' if max(abs(dx),abs(dy))<radius/5 else ('восток' if dx>0 else 'запад') if abs(dx)>abs(dy) else ('юг' if dy>0 else 'север')
                title+=f' · {tr(direction)}'
            if not label and len(c)==1:title+=' · '+rep['name'].split(' · ')[0]
            titles[title]+=1
            if titles[title]>1:title+=f' {titles[title]}'
            out.append({'id':rep['id'],'pos':rep['pos'],'sides':rep['sides'],'landmark':label,'name':title,'members':c})
    return sorted(out,key=lambda a:a['name'].casefold())
