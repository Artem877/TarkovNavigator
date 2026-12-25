#!/usr/bin/env bash
# ImageMagick composition of the actual app screenshots; no fabricated UI.
set -euo pipefail
cd "$(dirname "$0")"
REG=${REG:-/usr/share/fonts/truetype/artifacts/ibm-plex-sans/IBMPlexSans_400Regular.ttf}
BOLD=${BOLD:-/usr/share/fonts/truetype/artifacts/ibm-plex-sans/IBMPlexSans_700Bold.ttf}
for lang in ru en; do
  if [[ $lang == ru ]]; then
    headline='Планируй рейд,'; sub='а не вкладки.'; desc1='Карты, задания и подготовка'; desc2='к рейду в одном приложении.'; stat='506 заданий  •  Без аккаунта  •  RU/EN'; call='СКАЧАТЬ БЕСПЛАТНО'; bar='КАРТА / ПЛАН РЕЙДА'; barv='КАТАЛОГ ЗАДАНИЙ'; foot='Неофициальный некоммерческий проект.'; foot2='Карты Shebuka / Tarkov.dev · CC BY-NC-SA 4.0';
  else
    headline='Plan the raid,'; sub='not the tabs.'; desc1='Maps, quests and raid preparation'; desc2='in one free desktop companion.'; stat='506 quest records  •  No account  •  RU/EN'; call='FREE DOWNLOAD'; bar='MAP / RAID PLAN'; barv='QUEST CATALOG'; foot='Independent noncommercial fan project.'; foot2='Maps Shebuka / Tarkov.dev · CC BY-NC-SA 4.0';
  fi
  magick -size 1600x900 gradient:'#24362a-#101916' -fill '#14231b' -draw 'polygon 0,0 565,0 1020,900 0,900' \
    -stroke '#2f4536' -strokewidth 1 -draw 'line 720,0 720,900 line 890,0 890,900 line 1060,0 1060,900 line 1230,0 1230,900 line 1400,0 1400,900 line 720,140 1600,140 line 785,275 1600,275 line 850,410 1600,410 line 915,545 1600,545 line 980,680 1600,680' -stroke none \
    \( ../site-logo.png -resize 78x78 \) -gravity northwest -geometry +68+51 -composite \
    -font "$BOLD" -pointsize 27 -fill '#f0f3e9' -draw "text 160,105 'TARKOV NAVIGATOR'" \
    -fill '#26372b' -stroke '#758d72' -strokewidth 1 -draw 'roundrectangle 1194,58 1518,116 29,29' -stroke none -fill '#c6d3bf' -font "$BOLD" -pointsize 19 -draw "text 1225,75 'WINDOWS x64  /  BETA'" \
    -fill '#f0f3e9' -font "$BOLD" -pointsize 63 -draw "text 72,305 '$headline'" -fill '#e5b775' -draw "text 72,381 '$sub'" \
    -font "$REG" -pointsize 31 -fill '#c8d3c7' -draw "text 75,447 '$desc1' text 75,487 '$desc2'" \
    -fill '#302f21' -stroke '#726447' -strokewidth 1 -draw 'roundrectangle 72,526 700,584 8,8' -stroke none -font "$REG" -pointsize 23 -fill '#e9d8b6' -draw "text 88,540 '$stat'" \
    -fill '#111d17' -stroke '#82937d' -strokewidth 2 -draw 'roundrectangle 750,171 1520,694 12,12' -stroke none -fill '#bbcbb7' -font "$BOLD" -pointsize 17 -draw "text 770,179 '$bar'" \
    \( ../screenshots/maps.png -resize 750x469 \) -gravity northwest -geometry +760+214 -composite \
    -stroke '#71846b' -strokewidth 1 -draw 'line 72,750 1520,750' -stroke none -fill '#e5b775' -draw 'roundrectangle 72,781 418,841 8,8' -font "$BOLD" -pointsize 24 -fill '#18251b' -draw "text 89,793 '$call'" \
    -fill '#f0f3e9' -font "$BOLD" -pointsize 26 -draw "text 446,793 'github.com/Artem877/TarkovNavigator'" \
    -font "$REG" -pointsize 17 -fill '#bac9b6' -draw "text 1050,790 '$foot' text 1050,817 '$foot2'" \
    -depth 8 -colors 256 -strip -define png:compression-level=9 PNG8:"promo-$lang.png"
  magick -size 1080x1920 gradient:'#293f30-#101916' -fill '#14241b' -draw 'polygon 0,0 480,0 1080,1920 0,1920' \
    -stroke '#324939' -strokewidth 1 -draw 'line 660,0 660,1920 line 880,0 880,1920 line 70,240 1080,240 line 70,520 1080,520 line 70,800 1080,800 line 70,1080 1080,1080 line 70,1360 1080,1360 line 70,1640 1080,1640' -stroke none \
    \( ../site-logo.png -resize 105x105 \) -gravity northwest -geometry +72+63 -composite \
    -font "$BOLD" -pointsize 38 -fill '#f0f3e9' -draw "text 193,128 'TARKOV NAVIGATOR'" \
    -fill '#26372b' -stroke '#758d72' -strokewidth 1 -draw 'roundrectangle 74,209 410,265 28,28' -stroke none -fill '#c6d3bf' -font "$BOLD" -pointsize 25 -draw "text 96,219 'WINDOWS x64  /  BETA'" \
    -fill '#f0f3e9' -font "$BOLD" -pointsize 84 -draw "text 72,427 '$headline'" -fill '#e5b775' -draw "text 72,521 '$sub'" \
    -font "$REG" -pointsize 40 -fill '#c8d3c7' -draw "text 75,608 '$desc1' text 75,659 '$desc2'" \
    -fill '#302f21' -stroke '#726447' -strokewidth 1 -draw 'roundrectangle 72,702 1008,775 8,8' -stroke none -font "$REG" -pointsize 31 -fill '#e9d8b6' -draw "text 95,719 '$stat'" \
    -fill '#111d17' -stroke '#82937d' -strokewidth 2 -draw 'roundrectangle 72,833 1008,1469 12,12' -stroke none -fill '#bbcbb7' -font "$BOLD" -pointsize 24 -draw "text 92,846 '$barv'" \
    \( ../screenshots/quests.png -resize 916x573 \) -gravity northwest -geometry +82+887 -composite \
    -fill '#e5b775' -draw 'roundrectangle 72,1535 1008,1632 12,12' -font "$BOLD" -pointsize 39 -fill '#18251b' -gravity northwest -draw "text 102,1558 '$call'" \
    -fill '#f0f3e9' -font "$BOLD" -pointsize 39 -draw "text 72,1681 'github.com/Artem877/TarkovNavigator'" \
    -stroke '#71846b' -strokewidth 1 -draw 'line 72,1760 1008,1760' -stroke none -font "$REG" -pointsize 28 -fill '#bac9b6' -draw "text 72,1812 '$foot' text 72,1853 '$foot2'" \
    -depth 8 -colors 256 -strip -define png:compression-level=9 PNG8:"promo-vertical-$lang.png"
done
