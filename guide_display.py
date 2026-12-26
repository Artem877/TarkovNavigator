"""Presentation of existing objective strings. Keep gameplay conditions, not backend identifiers."""
import re
from spawn_groups import landmark_name

# Names recognizable from the bundled maps. Unresolved specific exits stay explicitly unspecified.
EXITS={
 'Gate_o':'Ворота 0','EXFIL_Train':'Бронепоезд',
 'customs_sniper_exit':'Блокпост снайперов','South V-Ex':'А-Выход на мосту',
 'ex_customs_pmc_auto':'А-Выход у общаги','ex_interchange_pmc_auto':'А-Выход у ТЭЦ',
 'E7_car':'А-выход Такси на Приморском','Sandbox_VExit':'А-Выход полицейский кордон',
 'Shorl_V-Ex':'А-Выход дорога на север','V-Ex_light':'Автомобильный выход (точку уточни)',
}
TARGETS={
 'AnyPmc':'ЧВК','Pmc':'ЧВК','Bear':'BEAR','Usec':'USEC','Any':'любой противник','любая':'любой противник',
 'Savage':'Дикие','Scav':'Дикие','assaultGroup':'Дикие','Marksman':'Дикие-снайперы','PmcBot':'Рейдеры',
 'ExUsec':'Отступники','exUsecFree':'Отступники',
 'bossBoar':'Кабан','bossBully':'Решала','bossGluhar':'Глухарь','bossKilla':'Килла','bossKillaAgro':'Килла',
 'bossKnight':'Рыцарь','bossKojaniy':'Штурман','bossKolontay':'Коллонтай','bossPartisan':'Партизан',
 'bossSanitar':'Санитар','bossTagilla':'Тагилла','bossTagillaAgro':'Тагилла','bossZryachiy':'Зрячий',
 'bossBoarSniper':'Снайпер Кабана','followerBoar':'Охрана Кабана','followerBoarClose1':'Охрана Кабана',
 'followerBoarClose2':'Охрана Кабана','followerBully':'Охрана Решалы','followerGluharAssault':'Охрана Глухаря',
 'followerGluharScout':'Охрана Глухаря','followerGluharSecurity':'Охрана Глухаря','followerGluharSnipe':'Снайперы Глухаря',
 'followerKojaniy':'Охрана Штурмана','followerKolontayAssault':'Охрана Коллонтая',
 'followerKolontaySecurity':'Охрана Коллонтая','followerSanitar':'Охрана Санитара','followerBigPipe':'Биг Пайп',
 'followerBirdEye':'Бирд Ай','sectantPriest':'Сектанты (жрец)','sectantWarrior':'Сектанты (воины)',
 'infectedTagilla':'Заражённый Тагилла','blackDivision':'Чёрный дивизион',
 'bossBullyBlackDiv':'Чёрный дивизион','followerBullyBlackDiv':'Свита Чёрного дивизиона',
 'pmcBotBlackDiv':'Чёрный дивизион','bossWedge':'The Wedge','bossWedgeLab':'The Wedge (Лаборатория)','followerWedgeLab':'Свита The Wedge','bossStormtrooper':'особый босс (название уточнить)','tagillaHelperAgro':'помощник Минотавра',
 'sectantPredvestnik':'Сектант-предвестник',
 

}
BODY={'Head':'голова','Chest':'грудь','Stomach':'живот','LeftArm':'левая рука','RightArm':'правая рука','LeftLeg':'левая нога','RightLeg':'правая нога'}
STATUS={'Выжил':'Выжил','Пробежка':'Пробежка','ExpBonusSurvived':'Выжил','ExpBonusRunner':'Пробежка'}

def names_list(values,mapping,unknown):
    result=[];unresolved=False
    for value in values:
        name=mapping.get(value.strip())
        if name is None:unresolved=True
        elif name not in result:result.append(name)
    if unresolved:result.append(unknown)
    return ', '.join(result)

def translate_places(text):
    """Only translate the landmark side of each map/landmark pair; retain the map name."""
    result=[]
    for part in text.split(', '):
        if ' / ' not in part:result.append(part);continue
        map_name,place=part.split(' / ',1)
        # Builder may append a truncation suffix after the final landmark.
        match=re.fullmatch(r'(.+?)( и ещё \d+ вариантов)?',place)
        if match:
            name=landmark_name(match[1]);suffix=match[2] or ''
            result.append(map_name+' — '+name+suffix)
        else:result.append(map_name+' — '+landmark_name(place))
    return ', '.join(dict.fromkeys(result))

def clean_step(text,kind=''):
    """Translate only known codes; unknown requirements remain visibly unresolved."""
    out=[]
    for part in text.split('; '):
        part=part.strip()
        if not part:continue
        if part.startswith('Выполнить игровую цель по противникам'):
            part=part.replace('Выполнить игровую цель по противникам','Устранить противников',1)
        elif part.startswith('ориентир по карте: '):
            part='ориентир: '+translate_places(part.split(': ',1)[1])
        elif part.startswith('статус: ') and kind=='extract':
            values=[s.strip() for s in part.split(': ',1)[1].split(',')]
            known=list(dict.fromkeys(STATUS[x] for x in values if x in STATUS))
            # marathon Name is not a readable status. Do not equate it with a named exit or transit.
            unknown=any(x not in STATUS for x in values)
            if known:
                part='статус: '+', '.join(known)+(' (другие условия выхода — вики)' if unknown and any(x.casefold()!='marathon name' for x in values if x not in STATUS) else '')
            else:part='условие выхода — уточни в описании задания'
        elif part.startswith('указанный выход: '):
            value=part.split(': ',1)[1].strip()
            if value in EXITS:part='выход: '+EXITS[value]
            elif re.fullmatch(r'[A-Z]+_TRANSIT_\d+',value):part='переход между локациями — уточни точку'
            else:part='требуется определённый выход — уточни название'
        elif part.startswith('тип цели: '):
            part='цели: '+names_list(part.split(': ',1)[1].split(','),TARGETS,'особые противники — уточни в описании')
        elif part.startswith('зона попадания: '):
            values=[x.strip().rsplit('/',1)[-1] for x in part.split(': ',1)[1].split(',')]
            part='зона попадания: '+names_list(values,{**BODY,**{v:v for v in BODY.values()},'другая зона попадания':'другая зона попадания'},'другая зона — уточни в описании')
        elif part.startswith('дистанция '):
            part=part.replace('>= ','не менее ').replace('<= ','не более ')
        elif re.fullmatch(r'часы \d+[–-]\d+',part):
            part=part.replace('часы ','время в игре: ')
        elif part=='есть ограничения снаряжения или состояния — сверь подробные условия.':
            part='проверь условия экипировки и состояния'
        out.append(part)
    return '; '.join(out)
