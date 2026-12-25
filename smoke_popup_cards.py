"""Real mouse click smoke test, modeless windows, shared state and disposal."""
import os,tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import *
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt,QCoreApplication,QEvent,QPoint
from pathlib import Path
import map_ui
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
with tempfile.TemporaryDirectory() as d:
    map_ui.PROFILE=Path(d)/'raid.json';w=Window(QuestStore(Path(d)/'quests.json'));w.show();app.processEvents()
    key='5a68663e86f774501078f78a';w.open_tree(key);app.processEvents()
    tree=w.tree_window;tree.view.fit_graph();app.processEvents()
    keys=list(tree.node_items);other=next(k for k in keys if k!=key)
    def click(k):
        rect=tree.node_items[k]
        pos=tree.view.mapFromScene(rect.rect().center())
        QTest.mouseClick(tree.view.viewport(),Qt.LeftButton,Qt.NoModifier,pos)
        app.processEvents()
    assert tree.isVisible() and not tree.cards
    # Actual mouse clicks (not merely calling the handler).
    click(key);a=tree.cards[key]
    assert a.isVisible() and not a.isModal() and tree.isVisible()
    assert a.guides is w.quest_page.guides and a.maps is w.quest_page.mini.maps and a.mini is None
    click(other);b=tree.cards[other]
    assert len(tree.cards)==2 and a.isVisible() and b.isVisible() and b.key!=a.key
    click(key);assert tree.cards[key] is a and len(tree.cards)==2
    a.hide();assert not a.isVisible() and b.isVisible() and len(tree.cards)==2
    tree.rebuild_card_menu()
    action=next(x for x in tree.card_menu.actions() if x.text().startswith(w.quest_store.by_id[key]['ru']+' (скрыто)'))
    action.trigger();app.processEvents();assert a.isVisible()
    a.showMinimized();app.processEvents();tree.open_popup(key);assert not a.isMinimized() and a.isVisible()
    a.status_buttons['active'].click();assert w.quest_store.status(key)=='active' and 'Активно' in a.info.text()
    assert 'Активно' in tree.node_items[key].toolTip() or tree.store.status(key)=='active'
    assert b.store is a.store and w.quest_page.store is a.store
    a.tabs.setCurrentIndex(1);app.processEvents()
    assert a.mini is not None and a.mini.maps is w.quest_page.mini.maps and a.mini.cache is w.quest_page.mini.cache
    assert a.map_btn.isEnabled()
    a.map_btn.click();app.processEvents();assert w.raid_window.isVisible()
    tree.hide_cards();assert not a.isVisible() and not b.isVisible()
    tree.open_popup(other);assert b.isVisible() and not a.isVisible()
    a.close();app.processEvents();QCoreApplication.sendPostedEvents(None,QEvent.DeferredDelete)
    assert key not in tree.cards and other in tree.cards
    from shiboken6 import isValid;assert not isValid(a)
    new=tree.open_popup(key);assert new is not a and len(tree.cards)==2
    tree.close_cards();app.processEvents();assert not tree.cards
    # Closing the tree or application cleans up the child windows, even if hidden.
    tree.open_popup(key).hide();tree.open_popup(other);tree.close();app.processEvents()
    assert not tree.cards and not tree.isVisible()
    w.open_tree(key);tree.open_popup(key);w.close();app.processEvents();assert not tree.cards
print('Multiple quest popups UI OK')
