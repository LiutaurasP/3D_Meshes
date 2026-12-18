"""The first tutorial's texts in twelve languages.

The app itself stays in English, so names of things in it (Scan A, the tabs Settings, Areas, Guide and
History, Help → Tutorial, keys like Shift and Esc) stay English in every language. A text missing in a
language falls back to English. {placeholders} are filled in by the tutorial.
"""

LANGUAGES = [
    ("en", "English"),
    ("de", "Deutsch"),
    ("ru", "Русский"),
    ("nl", "Nederlands"),
    ("fr", "Français"),
    ("es", "Español"),
    ("pl", "Polski"),
    ("ro", "Română"),
    ("lt", "Lietuvių"),
    ("ka", "ქართული"),
    ("tr", "Türkçe"),
    ("ar", "العربية"),
]
RIGHT_TO_LEFT = {"ar"}

TEXTS = {
    "en": {
        "step": "Step {n} of {total}",
        "leave_button": "Leave tutorial    Esc",
        "press": "PRESS",
        "continue": "Continue",
        "next_tab": "Next tab",
        "drag": "Drag",
        "leave_eyebrow": "Leave the tutorial?",
        "leave_heading": "Surfacing already?",
        "leave_body": "You can start the tutorial again any time from {menu}.",
        "leave_key": "leave",
        "stay_key": "stay",
        "welcome_eyebrow": "Tutorial  ·  about 5 minutes",
        "welcome_heading": "Welcome aboard.",
        "welcome_1": "In the next few minutes you'll dive 50 metres down, look around a sonar scan of the seafloor, "
                     "and find something that wasn't there before.",
        "welcome_2": "Everything is switched off for now. We'll turn it on piece by piece.",
        "welcome_key": "bring up the first scan",
        "scan_a_eyebrow": "Scan A  ·  the seafloor",
        "scan_a_heading": "50 metres down.",
        "scan_a_1": "This is a sonar scan of the seafloor, about 50 m below the surface, recorded by a Subdron "
                    "hovering above it.",
        "scan_a_2": "Every one of these 40,000 dots is an echo that bounced back off the sand.",
        "look_eyebrow": "Look around",
        "rotate_heading": "Take a look around.",
        "rotate_body": "Drag with the mouse to swing the camera around the scan. Go on, all the way round if you like.",
        "with_mouse": "with the mouse",
        "pan_heading": "Slide over.",
        "pan_body": "Hold Shift while you drag, and the view slides sideways instead of turning.",
        "move_eyebrow": "Move",
        "fly_heading": "Swim through it.",
        "fly_body": "<b>W A S D</b> take you forward, left, back and right. <b>Q</b> and <b>E</b> go down and up. "
                    "Hold <b>Shift</b> to go faster. Try a few of them.",
        "reset_heading": "Lost at sea?",
        "reset_body": "Press R any time and the camera glides back to where you started.",
        "reset_key": "back to the start",
        "scan_b_eyebrow": "Scan B  ·  a few months later",
        "scan_b_heading": "Meanwhile, up on the quay…",
        "scan_b_body": "A crane had a bad day. A few months later the Subdron went back down to scan the same spot "
                       "again. Press 2 to bring up the second scan.",
        "scan_b_key": "bring up the second scan",
        "difference_heading": "Spot the difference?",
        "difference_1": "Scan B is drawn in orange. Something new is lying in the middle of the seafloor.",
        "difference_2": "And look closely: the two scans don't sit exactly on top of each other. No two dives ever "
                        "start from exactly the same spot.",
        "compare_eyebrow": "Compare",
        "toggle_heading": "Before and after.",
        "toggle_body": "Press 1 and 2 to switch each scan off and on again. It's the quickest way to compare them "
                       "by eye.",
        "toggle_hint": "Now bring both scans back to carry on.",
        "align_eyebrow": "Align",
        "align_heading": "Line them up.",
        "align_body": "The software can slide scan B onto scan A by itself, by matching the shape of the seafloor. "
                      "Press {command} L and watch it find the fit.",
        "aligned_heading": "A perfect fit.",
        "aligned_1": "Scan B slid {moved} m and turned into place in {steps} small steps. The two scans now agree "
                     "to within about {rmse} cm.",
        "aligned_2": "That's tighter than the sonar's own noise, so whatever still differs is real.",
        "find_eyebrow": "Find the changes",
        "detect_heading": "Now, what changed?",
        "detect_body": "Press {command} D. Every dot is compared with the other scan, and whatever is new or missing "
                       "lights up.",
        "found_heading": "Found it.",
        "found_1": "A 20 ft shipping container, {size}, lying on the seafloor 50 m down. That's the aftermath of "
                   "the accident, found automatically.",
        "found_size": "about {volume} m³ including the sand it pushed aside",
        "found_size_unknown": "big enough to see",
        "found_2": "Yellow marks the changed points, and the box shows the area with its size.",
        "found_nothing": "Nothing changed this time. Odd, but possible!",
        "panel_eyebrow": "The side panel",
        "panel_heading": "Everything else lives here.",
        "panel_body": "All settings, results and help are in the side panel. Press Space to open it, and press it "
                      "again whenever you want the room back.",
        "tab_eyebrow": "The side panel  ·  {i} of 4",
        "tab_settings": "Everything about what you see: which scene, the scans and their colours, alignment, change "
                        "detection, the camera and the display.",
        "tab_areas": "Every change that was found, with its size, volume and how sure the software is. Click one to "
                     "fly there, and give it a tag or a comment for the report.",
        "tab_guide": "The manual, right inside the app: every tool and every shortcut explained. If you get stuck "
                     "later, look here.",
        "tab_history": "Every step you take is listed here. Click an earlier one to go back in time, or just press "
                       "{command} Z.",
        "end_eyebrow": "Tutorial complete",
        "end_heading": "You're ready to dive in.",
        "end_1": "Explore on your own: a full-size harbour quay, 60 metres long, with seven changes hidden in it. "
                 "Everything is unlocked now.",
        "end_2": "Or go straight on with the advanced tutorial, <b>The Storm Season</b>: one wind turbine "
                 "foundation scanned four times, six chapters, about 15 minutes.",
        "end_3": "Both tutorials are in the Help menu any time. Good hunting!",
        "end_button": "Explore on my own",
        "end_second": "Advanced tutorial   A",
    },
    "de": {
        "step": "Schritt {n} von {total}",
        "leave_button": "Tutorial verlassen    Esc",
        "press": "DRÜCKE",
        "continue": "Weiter",
        "next_tab": "Nächster Tab",
        "drag": "Ziehen",
        "leave_eyebrow": "Tutorial verlassen?",
        "leave_heading": "Schon auftauchen?",
        "leave_body": "Du kannst das Tutorial jederzeit wieder über {menu} starten.",
        "leave_key": "verlassen",
        "stay_key": "bleiben",
        "welcome_eyebrow": "Tutorial  ·  etwa 5 Minuten",
        "welcome_heading": "Willkommen an Bord.",
        "welcome_1": "In den nächsten Minuten tauchst du 50 Meter tief, siehst dich in einem Sonarscan des "
                     "Meeresbodens um und findest etwas, das vorher nicht da war.",
        "welcome_2": "Noch ist alles ausgeschaltet. Wir schalten es Stück für Stück ein.",
        "welcome_key": "ersten Scan einblenden",
        "scan_a_eyebrow": "Scan A  ·  der Meeresboden",
        "scan_a_heading": "50 Meter tief.",
        "scan_a_1": "Das ist ein Sonarscan des Meeresbodens, etwa 50 m unter der Oberfläche, aufgenommen von einer "
                    "Subdron, die darüber schwebt.",
        "scan_a_2": "Jeder dieser 40.000 Punkte ist ein Echo, das vom Sand zurückgeworfen wurde.",
        "look_eyebrow": "Umsehen",
        "rotate_heading": "Sieh dich um.",
        "rotate_body": "Ziehe mit der Maus, um die Kamera um den Scan zu schwenken. Ruhig einmal ganz herum.",
        "with_mouse": "mit der Maus",
        "pan_heading": "Zur Seite.",
        "pan_body": "Halte Shift gedrückt, während du ziehst, dann gleitet die Ansicht seitwärts, statt sich zu drehen.",
        "move_eyebrow": "Bewegen",
        "fly_heading": "Schwimm hindurch.",
        "fly_body": "<b>W A S D</b> bringen dich nach vorne, links, hinten und rechts. <b>Q</b> und <b>E</b> nach "
                    "unten und oben. Halte <b>Shift</b> für mehr Tempo. Probier ein paar davon aus.",
        "reset_heading": "Auf hoher See verloren?",
        "reset_body": "Drücke jederzeit R, und die Kamera gleitet zurück zum Anfang.",
        "reset_key": "zurück zum Anfang",
        "scan_b_eyebrow": "Scan B  ·  ein paar Monate später",
        "scan_b_heading": "Inzwischen, oben am Kai…",
        "scan_b_body": "Ein Kran hatte einen schlechten Tag. Ein paar Monate später tauchte die Subdron wieder hinab "
                       "und scannte dieselbe Stelle noch einmal. Drücke 2, um den zweiten Scan einzublenden.",
        "scan_b_key": "zweiten Scan einblenden",
        "difference_heading": "Siehst du den Unterschied?",
        "difference_1": "Scan B ist orange dargestellt. Mitten auf dem Meeresboden liegt etwas Neues.",
        "difference_2": "Und schau genau hin: Die beiden Scans liegen nicht exakt übereinander. Kein Tauchgang "
                        "beginnt an genau derselben Stelle.",
        "compare_eyebrow": "Vergleichen",
        "toggle_heading": "Vorher und nachher.",
        "toggle_body": "Drücke 1 und 2, um die Scans aus- und wieder einzuschalten. So vergleichst du sie am "
                       "schnellsten mit bloßem Auge.",
        "toggle_hint": "Blende jetzt beide Scans wieder ein, um weiterzumachen.",
        "align_eyebrow": "Ausrichten",
        "align_heading": "Bring sie zur Deckung.",
        "align_body": "Die Software kann Scan B von selbst auf Scan A schieben, indem sie die Form des "
                      "Meeresbodens abgleicht. Drücke {command} L und sieh zu, wie sie die Passung findet.",
        "aligned_heading": "Passt perfekt.",
        "aligned_1": "Scan B ist {moved} m gerutscht und hat sich in {steps} kleinen Schritten an seinen Platz "
                     "gedreht. Die beiden Scans stimmen jetzt auf etwa {rmse} cm überein.",
        "aligned_2": "Das ist genauer als das Rauschen des Sonars selbst. Was jetzt noch abweicht, ist echt.",
        "find_eyebrow": "Änderungen finden",
        "detect_heading": "Was hat sich verändert?",
        "detect_body": "Drücke {command} D. Jeder Punkt wird mit dem anderen Scan verglichen, und alles, was neu "
                       "ist oder fehlt, leuchtet auf.",
        "found_heading": "Gefunden.",
        "found_1": "Ein 20-Fuß-Container, {size}, liegt 50 m tief auf dem Meeresboden. Die Folge des Unfalls, "
                   "automatisch gefunden.",
        "found_size": "etwa {volume} m³ samt dem Sand, den er zur Seite geschoben hat",
        "found_size_unknown": "groß genug, um ihn zu sehen",
        "found_2": "Gelb markiert die veränderten Punkte, und der Kasten zeigt den Bereich mit seiner Größe.",
        "found_nothing": "Diesmal hat sich nichts verändert. Seltsam, aber möglich!",
        "panel_eyebrow": "Die Seitenleiste",
        "panel_heading": "Alles andere ist hier.",
        "panel_body": "Alle Einstellungen, Ergebnisse und die Hilfe stecken in der Seitenleiste. Drücke Leertaste "
                      "(Space), um sie zu öffnen, und nochmal, wenn du wieder Platz willst.",
        "tab_eyebrow": "Die Seitenleiste  ·  {i} von 4",
        "tab_settings": "Alles darüber, was du siehst: welche Szene, die Scans und ihre Farben, Ausrichtung, "
                        "Änderungserkennung, Kamera und Anzeige.",
        "tab_areas": "Jede gefundene Änderung, mit Größe, Volumen und wie sicher sich die Software ist. Klicke eine "
                     "an, um hinzufliegen, und gib ihr ein Tag oder einen Kommentar für den Bericht.",
        "tab_guide": "Das Handbuch, direkt in der App: jedes Werkzeug und jedes Tastenkürzel erklärt. Wenn du "
                     "später nicht weiterkommst, schau hier.",
        "tab_history": "Jeder Schritt, den du machst, steht hier. Klicke einen früheren an, um in der Zeit "
                       "zurückzugehen, oder drücke einfach {command} Z.",
        "end_eyebrow": "Tutorial abgeschlossen",
        "end_heading": "Bereit zum Abtauchen.",
        "end_1": "Erkunde selbst: ein Hafenkai in voller Größe, 60 Meter lang, mit sieben versteckten Änderungen. "
                 "Jetzt ist alles freigeschaltet.",
        "end_2": "Oder mach direkt weiter mit dem fortgeschrittenen Tutorial <b>The Storm Season</b> (auf "
                 "Englisch): ein Windrad-Fundament, viermal gescannt, sechs Kapitel, etwa 15 Minuten.",
        "end_3": "Beide Tutorials findest du jederzeit im Menü Help. Viel Erfolg bei der Suche!",
        "end_button": "Selbst erkunden",
        "end_second": "Fortgeschritten   A",
    },
    "ru": {
        "step": "Шаг {n} из {total}",
        "leave_button": "Выйти из обучения    Esc",
        "press": "НАЖМИТЕ",
        "continue": "Дальше",
        "next_tab": "Следующая вкладка",
        "drag": "Тяните",
        "leave_eyebrow": "Выйти из обучения?",
        "leave_heading": "Уже всплываем?",
        "leave_body": "Обучение можно в любой момент начать заново через {menu}.",
        "leave_key": "выйти",
        "stay_key": "остаться",
        "welcome_eyebrow": "Обучение  ·  около 5 минут",
        "welcome_heading": "Добро пожаловать на борт.",
        "welcome_1": "За несколько минут вы опуститесь на 50 метров вниз, осмотрите сонарный скан морского дна "
                     "и найдёте то, чего там раньше не было.",
        "welcome_2": "Пока всё выключено. Мы будем включать всё по частям.",
        "welcome_key": "показать первый скан",
        "scan_a_eyebrow": "Скан A  ·  морское дно",
        "scan_a_heading": "50 метров вниз.",
        "scan_a_1": "Это сонарный скан морского дна, примерно в 50 м под поверхностью. Его записал Subdron, "
                    "зависший над дном.",
        "scan_a_2": "Каждая из этих 40 000 точек — эхо, отразившееся от песка.",
        "look_eyebrow": "Осмотритесь",
        "rotate_heading": "Осмотритесь вокруг.",
        "rotate_body": "Тяните мышью, чтобы повернуть камеру вокруг скана. Можно обойти его целиком.",
        "with_mouse": "мышью",
        "pan_heading": "Сдвиньтесь в сторону.",
        "pan_body": "Держите Shift, пока тянете, и вид сдвигается в сторону, а не поворачивается.",
        "move_eyebrow": "Движение",
        "fly_heading": "Проплывите сквозь него.",
        "fly_body": "<b>W A S D</b> — вперёд, влево, назад и вправо. <b>Q</b> и <b>E</b> — вниз и вверх. Держите "
                    "<b>Shift</b>, чтобы двигаться быстрее. Попробуйте несколько клавиш.",
        "reset_heading": "Потерялись в море?",
        "reset_body": "Нажмите R в любой момент, и камера плавно вернётся к началу.",
        "reset_key": "назад к началу",
        "scan_b_eyebrow": "Скан B  ·  несколько месяцев спустя",
        "scan_b_heading": "Тем временем на причале…",
        "scan_b_body": "У крана выдался неудачный день. Через несколько месяцев Subdron снова спустился и "
                       "отсканировал то же место. Нажмите 2, чтобы показать второй скан.",
        "scan_b_key": "показать второй скан",
        "difference_heading": "Видите разницу?",
        "difference_1": "Скан B показан оранжевым. Посреди дна лежит что-то новое.",
        "difference_2": "И присмотритесь: два скана не совпадают точно. Ни одно погружение не начинается ровно "
                        "с того же места.",
        "compare_eyebrow": "Сравнение",
        "toggle_heading": "До и после.",
        "toggle_body": "Нажимайте 1 и 2, чтобы выключать и снова включать каждый скан. Так их проще всего "
                       "сравнить на глаз.",
        "toggle_hint": "Теперь включите оба скана снова, чтобы продолжить.",
        "align_eyebrow": "Совмещение",
        "align_heading": "Совместите их.",
        "align_body": "Программа сама может подвинуть скан B на скан A, сравнивая форму дна. Нажмите {command} L "
                      "и посмотрите, как она находит совпадение.",
        "aligned_heading": "Идеально совпало.",
        "aligned_1": "Скан B сдвинулся на {moved} м и повернулся на место за {steps} маленьких шагов. Теперь сканы "
                     "совпадают примерно до {rmse} см.",
        "aligned_2": "Это точнее, чем собственный шум сонара, так что всё, что ещё отличается, — настоящее.",
        "find_eyebrow": "Поиск изменений",
        "detect_heading": "Так что же изменилось?",
        "detect_body": "Нажмите {command} D. Каждая точка сравнивается с другим сканом, и всё новое или пропавшее "
                       "подсвечивается.",
        "found_heading": "Нашли.",
        "found_1": "20-футовый морской контейнер, {size}, лежит на дне на глубине 50 м. Это последствия аварии, "
                   "найденные автоматически.",
        "found_size": "около {volume} м³ вместе с песком, который он сдвинул",
        "found_size_unknown": "достаточно большой, чтобы его увидеть",
        "found_2": "Жёлтым отмечены изменившиеся точки, а рамка показывает область и её размер.",
        "found_nothing": "На этот раз ничего не изменилось. Странно, но бывает!",
        "panel_eyebrow": "Боковая панель",
        "panel_heading": "Всё остальное — здесь.",
        "panel_body": "Все настройки, результаты и справка находятся в боковой панели. Нажмите пробел (Space), "
                      "чтобы открыть её, и ещё раз, когда захотите освободить место.",
        "tab_eyebrow": "Боковая панель  ·  {i} из 4",
        "tab_settings": "Всё о том, что вы видите: какая сцена, сканы и их цвета, совмещение, поиск изменений, "
                        "камера и отображение.",
        "tab_areas": "Каждое найденное изменение с размером, объёмом и тем, насколько программа уверена. Нажмите "
                     "на одно, чтобы перелететь туда, и добавьте метку или комментарий для отчёта.",
        "tab_guide": "Руководство прямо в программе: объяснены все инструменты и сочетания клавиш. Если позже "
                     "что-то будет непонятно, загляните сюда.",
        "tab_history": "Здесь записан каждый ваш шаг. Нажмите на более ранний, чтобы вернуться назад во времени, "
                       "или просто нажмите {command} Z.",
        "end_eyebrow": "Обучение завершено",
        "end_heading": "Можно погружаться.",
        "end_1": "Исследуйте сами: настоящий причал в гавани длиной 60 метров, в котором спрятаны семь изменений. "
                 "Теперь всё открыто.",
        "end_2": "Или сразу переходите к продвинутому обучению <b>The Storm Season</b> (на английском): фундамент "
                 "ветряка, отсканированный четыре раза, шесть глав, около 15 минут.",
        "end_3": "Оба обучения всегда доступны в меню Help. Удачной охоты!",
        "end_button": "Исследовать самому",
        "end_second": "Продвинутое   A",
    },
    "nl": {
        "step": "Stap {n} van {total}",
        "leave_button": "Tutorial verlaten    Esc",
        "press": "DRUK OP",
        "continue": "Verder",
        "next_tab": "Volgend tabblad",
        "drag": "Sleep",
        "leave_eyebrow": "Tutorial verlaten?",
        "leave_heading": "Nu al boven water?",
        "leave_body": "Je kunt de tutorial altijd opnieuw starten via {menu}.",
        "leave_key": "verlaten",
        "stay_key": "blijven",
        "welcome_eyebrow": "Tutorial  ·  ongeveer 5 minuten",
        "welcome_heading": "Welkom aan boord.",
        "welcome_1": "In de komende minuten duik je 50 meter diep, kijk je rond in een sonarscan van de zeebodem "
                     "en vind je iets dat er eerst niet was.",
        "welcome_2": "Alles staat nog uit. We zetten het stukje bij beetje aan.",
        "welcome_key": "eerste scan tonen",
        "scan_a_eyebrow": "Scan A  ·  de zeebodem",
        "scan_a_heading": "50 meter diep.",
        "scan_a_1": "Dit is een sonarscan van de zeebodem, zo'n 50 m onder het wateroppervlak, gemaakt door een "
                    "Subdron die erboven zweeft.",
        "scan_a_2": "Elk van deze 40.000 puntjes is een echo die terugkaatste op het zand.",
        "look_eyebrow": "Rondkijken",
        "rotate_heading": "Kijk eens rond.",
        "rotate_body": "Sleep met de muis om de camera rond de scan te draaien. Ga gerust helemaal rond.",
        "with_mouse": "met de muis",
        "pan_heading": "Opzij schuiven.",
        "pan_body": "Houd Shift ingedrukt terwijl je sleept, dan schuift het beeld opzij in plaats van te draaien.",
        "move_eyebrow": "Bewegen",
        "fly_heading": "Zwem erdoorheen.",
        "fly_body": "<b>W A S D</b> brengen je naar voren, links, achteruit en rechts. <b>Q</b> en <b>E</b> gaan "
                    "omlaag en omhoog. Houd <b>Shift</b> ingedrukt om sneller te gaan. Probeer er een paar.",
        "reset_heading": "Verdwaald op zee?",
        "reset_body": "Druk op elk moment op R en de camera glijdt terug naar het begin.",
        "reset_key": "terug naar het begin",
        "scan_b_eyebrow": "Scan B  ·  een paar maanden later",
        "scan_b_heading": "Ondertussen, boven op de kade…",
        "scan_b_body": "Een kraan had een slechte dag. Een paar maanden later dook de Subdron weer naar beneden om "
                       "dezelfde plek opnieuw te scannen. Druk op 2 om de tweede scan te tonen.",
        "scan_b_key": "tweede scan tonen",
        "difference_heading": "Zie je het verschil?",
        "difference_1": "Scan B is oranje getekend. Midden op de zeebodem ligt iets nieuws.",
        "difference_2": "En kijk goed: de twee scans liggen niet precies op elkaar. Geen enkele duik begint op "
                        "precies dezelfde plek.",
        "compare_eyebrow": "Vergelijken",
        "toggle_heading": "Voor en na.",
        "toggle_body": "Druk op 1 en 2 om elke scan uit en weer aan te zetten. Zo vergelijk je ze het snelst met "
                       "het blote oog.",
        "toggle_hint": "Zet nu beide scans weer aan om verder te gaan.",
        "align_eyebrow": "Uitlijnen",
        "align_heading": "Leg ze op elkaar.",
        "align_body": "De software kan scan B zelf op scan A schuiven door de vorm van de zeebodem te vergelijken. "
                      "Druk op {command} L en kijk hoe hij de juiste plek vindt.",
        "aligned_heading": "Past precies.",
        "aligned_1": "Scan B schoof {moved} m op en draaide in {steps} kleine stappen op zijn plek. De twee scans "
                     "komen nu tot op ongeveer {rmse} cm overeen.",
        "aligned_2": "Dat is nauwkeuriger dan de ruis van de sonar zelf, dus wat nog verschilt, is echt.",
        "find_eyebrow": "Veranderingen vinden",
        "detect_heading": "Wat is er veranderd?",
        "detect_body": "Druk op {command} D. Elk puntje wordt vergeleken met de andere scan, en alles wat nieuw is "
                       "of ontbreekt, licht op.",
        "found_heading": "Gevonden.",
        "found_1": "Een 20-voets zeecontainer, {size}, op de zeebodem op 50 m diepte. De gevolgen van het "
                   "ongeluk, automatisch gevonden.",
        "found_size": "zo'n {volume} m³ inclusief het zand dat hij opzij duwde",
        "found_size_unknown": "groot genoeg om te zien",
        "found_2": "Geel markeert de veranderde punten, en het kader toont het gebied met zijn grootte.",
        "found_nothing": "Deze keer is er niets veranderd. Vreemd, maar het kan!",
        "panel_eyebrow": "Het zijpaneel",
        "panel_heading": "Al de rest zit hier.",
        "panel_body": "Alle instellingen, resultaten en hulp staan in het zijpaneel. Druk op de spatiebalk (Space) "
                      "om het te openen, en nog eens als je de ruimte terug wilt.",
        "tab_eyebrow": "Het zijpaneel  ·  {i} van 4",
        "tab_settings": "Alles over wat je ziet: welke scène, de scans en hun kleuren, uitlijnen, "
                        "veranderingsdetectie, de camera en de weergave.",
        "tab_areas": "Elke gevonden verandering, met grootte, volume en hoe zeker de software is. Klik erop om "
                     "erheen te vliegen, en geef er een tag of opmerking aan voor het rapport.",
        "tab_guide": "De handleiding, gewoon in de app: elk hulpmiddel en elke sneltoets uitgelegd. Kom je later "
                     "vast te zitten, kijk dan hier.",
        "tab_history": "Elke stap die je zet, staat hier. Klik op een eerdere om terug in de tijd te gaan, of druk "
                       "gewoon op {command} Z.",
        "end_eyebrow": "Tutorial voltooid",
        "end_heading": "Klaar om te duiken.",
        "end_1": "Ontdek het zelf: een echte havenkade van 60 meter lang, met zeven verborgen veranderingen. Alles "
                 "is nu ontgrendeld.",
        "end_2": "Of ga meteen verder met de gevorderde tutorial <b>The Storm Season</b> (in het Engels): de "
                 "fundering van een windturbine, vier keer gescand, zes hoofdstukken, ongeveer 15 minuten.",
        "end_3": "Beide tutorials staan altijd in het menu Help. Veel zoekplezier!",
        "end_button": "Zelf ontdekken",
        "end_second": "Gevorderd   A",
    },
    "fr": {
        "step": "Étape {n} sur {total}",
        "leave_button": "Quitter le tutoriel    Esc",
        "press": "APPUYEZ",
        "continue": "Continuer",
        "next_tab": "Onglet suivant",
        "drag": "Glissez",
        "leave_eyebrow": "Quitter le tutoriel ?",
        "leave_heading": "Déjà remonter ?",
        "leave_body": "Vous pouvez relancer le tutoriel à tout moment depuis {menu}.",
        "leave_key": "quitter",
        "stay_key": "rester",
        "welcome_eyebrow": "Tutoriel  ·  environ 5 minutes",
        "welcome_heading": "Bienvenue à bord.",
        "welcome_1": "Dans les prochaines minutes, vous allez plonger à 50 mètres, explorer un scan sonar du fond "
                     "marin et trouver quelque chose qui n'y était pas avant.",
        "welcome_2": "Tout est éteint pour l'instant. Nous allons tout allumer petit à petit.",
        "welcome_key": "afficher le premier scan",
        "scan_a_eyebrow": "Scan A  ·  le fond marin",
        "scan_a_heading": "50 mètres sous l'eau.",
        "scan_a_1": "Voici un scan sonar du fond marin, à environ 50 m sous la surface, enregistré par un Subdron "
                    "qui le survolait.",
        "scan_a_2": "Chacun de ces 40 000 points est un écho renvoyé par le sable.",
        "look_eyebrow": "Regarder autour",
        "rotate_heading": "Jetez un œil autour.",
        "rotate_body": "Glissez avec la souris pour faire tourner la caméra autour du scan. Faites-en le tour "
                       "complet si vous voulez.",
        "with_mouse": "avec la souris",
        "pan_heading": "Glissez de côté.",
        "pan_body": "Maintenez Shift pendant que vous glissez : la vue se décale sur le côté au lieu de tourner.",
        "move_eyebrow": "Se déplacer",
        "fly_heading": "Nagez à travers.",
        "fly_body": "<b>W A S D</b> vous font avancer, aller à gauche, reculer et aller à droite. <b>Q</b> et "
                    "<b>E</b> descendent et montent. Maintenez <b>Shift</b> pour aller plus vite. Essayez-en "
                    "quelques-unes.",
        "reset_heading": "Perdu en mer ?",
        "reset_body": "Appuyez sur R à tout moment et la caméra revient en douceur au point de départ.",
        "reset_key": "retour au départ",
        "scan_b_eyebrow": "Scan B  ·  quelques mois plus tard",
        "scan_b_heading": "Pendant ce temps, sur le quai…",
        "scan_b_body": "Une grue a eu une mauvaise journée. Quelques mois plus tard, le Subdron est redescendu "
                       "scanner le même endroit. Appuyez sur 2 pour afficher le second scan.",
        "scan_b_key": "afficher le second scan",
        "difference_heading": "Vous voyez la différence ?",
        "difference_1": "Le scan B est dessiné en orange. Quelque chose de nouveau est posé au milieu du fond marin.",
        "difference_2": "Et regardez bien : les deux scans ne se superposent pas exactement. Aucune plongée ne "
                        "commence exactement au même endroit.",
        "compare_eyebrow": "Comparer",
        "toggle_heading": "Avant et après.",
        "toggle_body": "Appuyez sur 1 et 2 pour éteindre puis rallumer chaque scan. C'est le moyen le plus rapide "
                       "de les comparer à l'œil.",
        "toggle_hint": "Rallumez maintenant les deux scans pour continuer.",
        "align_eyebrow": "Aligner",
        "align_heading": "Superposez-les.",
        "align_body": "Le logiciel peut faire glisser le scan B sur le scan A tout seul, en comparant la forme du "
                      "fond marin. Appuyez sur {command} L et regardez-le trouver la bonne position.",
        "aligned_heading": "Parfaitement ajustés.",
        "aligned_1": "Le scan B a glissé de {moved} m et a tourné pour se mettre en place en {steps} petites "
                     "étapes. Les deux scans concordent maintenant à environ {rmse} cm près.",
        "aligned_2": "C'est plus précis que le bruit du sonar lui-même : ce qui diffère encore est réel.",
        "find_eyebrow": "Trouver les changements",
        "detect_heading": "Alors, qu'est-ce qui a changé ?",
        "detect_body": "Appuyez sur {command} D. Chaque point est comparé à l'autre scan, et tout ce qui est "
                       "nouveau ou manquant s'allume.",
        "found_heading": "Trouvé.",
        "found_1": "Un conteneur maritime de 20 pieds, {size}, posé sur le fond à 50 m de profondeur. Les suites "
                   "de l'accident, trouvées automatiquement.",
        "found_size": "environ {volume} m³ avec le sable qu'il a repoussé",
        "found_size_unknown": "assez gros pour être vu",
        "found_2": "Le jaune marque les points qui ont changé, et le cadre montre la zone avec sa taille.",
        "found_nothing": "Rien n'a changé cette fois. Étrange, mais possible !",
        "panel_eyebrow": "Le panneau latéral",
        "panel_heading": "Tout le reste est ici.",
        "panel_body": "Tous les réglages, résultats et l'aide sont dans le panneau latéral. Appuyez sur la barre "
                      "d'espace (Space) pour l'ouvrir, et à nouveau pour retrouver de la place.",
        "tab_eyebrow": "Le panneau latéral  ·  {i} sur 4",
        "tab_settings": "Tout ce qui concerne l'affichage : la scène, les scans et leurs couleurs, l'alignement, "
                        "la détection des changements, la caméra et l'écran.",
        "tab_areas": "Chaque changement trouvé, avec sa taille, son volume et le degré de certitude du logiciel. "
                     "Cliquez dessus pour y voler, et ajoutez une étiquette ou un commentaire pour le rapport.",
        "tab_guide": "Le manuel, directement dans l'application : chaque outil et chaque raccourci expliqués. Si "
                     "vous êtes bloqué plus tard, regardez ici.",
        "tab_history": "Chaque étape que vous faites est listée ici. Cliquez sur une étape plus ancienne pour "
                       "revenir en arrière, ou appuyez simplement sur {command} Z.",
        "end_eyebrow": "Tutoriel terminé",
        "end_heading": "Prêt à plonger.",
        "end_1": "Explorez par vous-même : un vrai quai de port de 60 mètres de long, avec sept changements "
                 "cachés. Tout est débloqué maintenant.",
        "end_2": "Ou continuez directement avec le tutoriel avancé <b>The Storm Season</b> (en anglais) : la "
                 "fondation d'une éolienne scannée quatre fois, six chapitres, environ 15 minutes.",
        "end_3": "Les deux tutoriels sont toujours dans le menu Help. Bonne chasse !",
        "end_button": "Explorer seul",
        "end_second": "Tutoriel avancé   A",
    },
    "es": {
        "step": "Paso {n} de {total}",
        "leave_button": "Salir del tutorial    Esc",
        "press": "PULSA",
        "continue": "Continuar",
        "next_tab": "Siguiente pestaña",
        "drag": "Arrastra",
        "leave_eyebrow": "¿Salir del tutorial?",
        "leave_heading": "¿Ya subes a la superficie?",
        "leave_body": "Puedes volver a empezar el tutorial cuando quieras desde {menu}.",
        "leave_key": "salir",
        "stay_key": "quedarse",
        "welcome_eyebrow": "Tutorial  ·  unos 5 minutos",
        "welcome_heading": "Bienvenido a bordo.",
        "welcome_1": "En los próximos minutos bajarás 50 metros, recorrerás un escaneo sonar del fondo marino y "
                     "encontrarás algo que antes no estaba.",
        "welcome_2": "Por ahora todo está apagado. Lo iremos encendiendo poco a poco.",
        "welcome_key": "mostrar el primer escaneo",
        "scan_a_eyebrow": "Scan A  ·  el fondo marino",
        "scan_a_heading": "50 metros abajo.",
        "scan_a_1": "Este es un escaneo sonar del fondo marino, a unos 50 m bajo la superficie, grabado por un "
                    "Subdron que flotaba sobre él.",
        "scan_a_2": "Cada uno de estos 40 000 puntos es un eco que rebotó en la arena.",
        "look_eyebrow": "Mirar alrededor",
        "rotate_heading": "Echa un vistazo.",
        "rotate_body": "Arrastra con el ratón para girar la cámara alrededor del escaneo. Da la vuelta completa si "
                       "quieres.",
        "with_mouse": "con el ratón",
        "pan_heading": "Desplázate.",
        "pan_body": "Mantén Shift mientras arrastras y la vista se desliza de lado en lugar de girar.",
        "move_eyebrow": "Moverse",
        "fly_heading": "Nada a través.",
        "fly_body": "<b>W A S D</b> te llevan adelante, a la izquierda, atrás y a la derecha. <b>Q</b> y <b>E</b> "
                    "bajan y suben. Mantén <b>Shift</b> para ir más rápido. Prueba algunas.",
        "reset_heading": "¿Perdido en el mar?",
        "reset_body": "Pulsa R en cualquier momento y la cámara vuelve suavemente al inicio.",
        "reset_key": "volver al inicio",
        "scan_b_eyebrow": "Scan B  ·  unos meses después",
        "scan_b_heading": "Mientras tanto, en el muelle…",
        "scan_b_body": "Una grúa tuvo un mal día. Unos meses después, el Subdron volvió a bajar para escanear el "
                       "mismo lugar. Pulsa 2 para mostrar el segundo escaneo.",
        "scan_b_key": "mostrar el segundo escaneo",
        "difference_heading": "¿Ves la diferencia?",
        "difference_1": "El Scan B se dibuja en naranja. Hay algo nuevo en medio del fondo marino.",
        "difference_2": "Y fíjate bien: los dos escaneos no coinciden exactamente. Ninguna inmersión empieza "
                        "exactamente en el mismo punto.",
        "compare_eyebrow": "Comparar",
        "toggle_heading": "Antes y después.",
        "toggle_body": "Pulsa 1 y 2 para apagar y volver a encender cada escaneo. Es la forma más rápida de "
                       "compararlos a simple vista.",
        "toggle_hint": "Ahora vuelve a encender los dos escaneos para seguir.",
        "align_eyebrow": "Alinear",
        "align_heading": "Haz que coincidan.",
        "align_body": "El programa puede deslizar el Scan B sobre el Scan A él solo, comparando la forma del fondo. "
                      "Pulsa {command} L y mira cómo encuentra el encaje.",
        "aligned_heading": "Encaje perfecto.",
        "aligned_1": "El Scan B se deslizó {moved} m y giró hasta su sitio en {steps} pequeños pasos. Ahora los dos "
                     "escaneos coinciden con unos {rmse} cm de diferencia.",
        "aligned_2": "Es más preciso que el propio ruido del sonar, así que lo que aún difiere es real.",
        "find_eyebrow": "Encontrar los cambios",
        "detect_heading": "¿Y qué ha cambiado?",
        "detect_body": "Pulsa {command} D. Cada punto se compara con el otro escaneo, y todo lo nuevo o lo que falta "
                       "se ilumina.",
        "found_heading": "Encontrado.",
        "found_1": "Un contenedor de 20 pies, {size}, en el fondo marino a 50 m de profundidad. Las consecuencias "
                   "del accidente, encontradas automáticamente.",
        "found_size": "unos {volume} m³ contando la arena que desplazó",
        "found_size_unknown": "lo bastante grande para verlo",
        "found_2": "El amarillo marca los puntos que cambiaron, y el recuadro muestra la zona con su tamaño.",
        "found_nothing": "Esta vez no ha cambiado nada. Raro, ¡pero posible!",
        "panel_eyebrow": "El panel lateral",
        "panel_heading": "Todo lo demás está aquí.",
        "panel_body": "Todos los ajustes, resultados y la ayuda están en el panel lateral. Pulsa la barra "
                      "espaciadora (Space) para abrirlo, y otra vez cuando quieras recuperar el espacio.",
        "tab_eyebrow": "El panel lateral  ·  {i} de 4",
        "tab_settings": "Todo sobre lo que ves: qué escena, los escaneos y sus colores, la alineación, la detección "
                        "de cambios, la cámara y la pantalla.",
        "tab_areas": "Cada cambio encontrado, con su tamaño, su volumen y lo seguro que está el programa. Haz clic "
                     "en uno para volar hasta allí y ponle una etiqueta o un comentario para el informe.",
        "tab_guide": "El manual, dentro de la aplicación: cada herramienta y cada atajo explicados. Si más tarde te "
                     "atascas, mira aquí.",
        "tab_history": "Aquí aparece cada paso que das. Haz clic en uno anterior para volver atrás en el tiempo, o "
                       "simplemente pulsa {command} Z.",
        "end_eyebrow": "Tutorial completado",
        "end_heading": "Listo para sumergirte.",
        "end_1": "Explora por tu cuenta: un muelle de puerto real de 60 metros, con siete cambios escondidos. Ya "
                 "está todo desbloqueado.",
        "end_2": "O sigue directamente con el tutorial avanzado <b>The Storm Season</b> (en inglés): la "
                 "cimentación de un aerogenerador escaneada cuatro veces, seis capítulos, unos 15 minutos.",
        "end_3": "Los dos tutoriales están siempre en el menú Help. ¡Buena caza!",
        "end_button": "Explorar por mi cuenta",
        "end_second": "Tutorial avanzado   A",
    },
    "pl": {
        "step": "Krok {n} z {total}",
        "leave_button": "Zakończ samouczek    Esc",
        "press": "NACIŚNIJ",
        "continue": "Dalej",
        "next_tab": "Następna karta",
        "drag": "Przeciągnij",
        "leave_eyebrow": "Zakończyć samouczek?",
        "leave_heading": "Już wypływasz?",
        "leave_body": "Samouczek możesz w każdej chwili uruchomić ponownie z {menu}.",
        "leave_key": "zakończ",
        "stay_key": "zostań",
        "welcome_eyebrow": "Samouczek  ·  około 5 minut",
        "welcome_heading": "Witaj na pokładzie.",
        "welcome_1": "W ciągu kilku minut zanurkujesz 50 metrów w dół, rozejrzysz się po skanie sonarowym dna "
                     "morskiego i znajdziesz coś, czego wcześniej tam nie było.",
        "welcome_2": "Na razie wszystko jest wyłączone. Będziemy włączać wszystko krok po kroku.",
        "welcome_key": "pokaż pierwszy skan",
        "scan_a_eyebrow": "Scan A  ·  dno morskie",
        "scan_a_heading": "50 metrów w dół.",
        "scan_a_1": "To skan sonarowy dna morskiego, około 50 m pod powierzchnią, nagrany przez Subdrona "
                    "unoszącego się nad nim.",
        "scan_a_2": "Każdy z tych 40 000 punktów to echo odbite od piasku.",
        "look_eyebrow": "Rozejrzyj się",
        "rotate_heading": "Rozejrzyj się wokół.",
        "rotate_body": "Przeciągnij myszą, aby obrócić kamerę wokół skanu. Śmiało, możesz obejść go dookoła.",
        "with_mouse": "myszą",
        "pan_heading": "Przesuń się w bok.",
        "pan_body": "Przytrzymaj Shift podczas przeciągania, a widok przesunie się w bok zamiast się obracać.",
        "move_eyebrow": "Ruch",
        "fly_heading": "Przepłyń przez niego.",
        "fly_body": "<b>W A S D</b> przesuwają cię do przodu, w lewo, do tyłu i w prawo. <b>Q</b> i <b>E</b> w dół "
                    "i w górę. Przytrzymaj <b>Shift</b>, aby płynąć szybciej. Wypróbuj kilka z nich.",
        "reset_heading": "Zgubiony na morzu?",
        "reset_body": "Naciśnij R w dowolnej chwili, a kamera płynnie wróci na początek.",
        "reset_key": "z powrotem na start",
        "scan_b_eyebrow": "Scan B  ·  kilka miesięcy później",
        "scan_b_heading": "Tymczasem na nabrzeżu…",
        "scan_b_body": "Dźwig miał zły dzień. Kilka miesięcy później Subdron znów zanurkował, aby zeskanować to samo "
                       "miejsce. Naciśnij 2, aby pokazać drugi skan.",
        "scan_b_key": "pokaż drugi skan",
        "difference_heading": "Widzisz różnicę?",
        "difference_1": "Scan B jest pomarańczowy. Na środku dna leży coś nowego.",
        "difference_2": "I przyjrzyj się: oba skany nie leżą dokładnie na sobie. Żadne nurkowanie nie zaczyna się "
                        "dokładnie w tym samym miejscu.",
        "compare_eyebrow": "Porównaj",
        "toggle_heading": "Przed i po.",
        "toggle_body": "Naciskaj 1 i 2, aby wyłączać i włączać każdy skan. To najszybszy sposób, by porównać je "
                       "na oko.",
        "toggle_hint": "Teraz włącz z powrotem oba skany, aby kontynuować.",
        "align_eyebrow": "Dopasuj",
        "align_heading": "Dopasuj je do siebie.",
        "align_body": "Program sam może przesunąć Scan B na Scan A, porównując kształt dna. Naciśnij {command} L i "
                      "zobacz, jak znajduje dopasowanie.",
        "aligned_heading": "Idealnie pasuje.",
        "aligned_1": "Scan B przesunął się o {moved} m i obrócił na miejsce w {steps} małych krokach. Oba skany "
                     "zgadzają się teraz z dokładnością do około {rmse} cm.",
        "aligned_2": "To dokładniej niż szum samego sonaru, więc to, co nadal się różni, jest prawdziwe.",
        "find_eyebrow": "Znajdź zmiany",
        "detect_heading": "Co się zmieniło?",
        "detect_body": "Naciśnij {command} D. Każdy punkt jest porównywany z drugim skanem, a wszystko, co nowe lub "
                       "brakujące, się podświetla.",
        "found_heading": "Znalezione.",
        "found_1": "20-stopowy kontener, {size}, leży na dnie na głębokości 50 m. Skutki wypadku, znalezione "
                   "automatycznie.",
        "found_size": "około {volume} m³ razem z piaskiem, który odsunął",
        "found_size_unknown": "wystarczająco duży, by go zobaczyć",
        "found_2": "Żółty oznacza zmienione punkty, a ramka pokazuje obszar i jego rozmiar.",
        "found_nothing": "Tym razem nic się nie zmieniło. Dziwne, ale możliwe!",
        "panel_eyebrow": "Panel boczny",
        "panel_heading": "Cała reszta jest tutaj.",
        "panel_body": "Wszystkie ustawienia, wyniki i pomoc są w panelu bocznym. Naciśnij spację (Space), aby go "
                      "otworzyć, i jeszcze raz, gdy zechcesz odzyskać miejsce.",
        "tab_eyebrow": "Panel boczny  ·  {i} z 4",
        "tab_settings": "Wszystko o tym, co widzisz: która scena, skany i ich kolory, dopasowanie, wykrywanie zmian, "
                        "kamera i wyświetlanie.",
        "tab_areas": "Każda znaleziona zmiana z rozmiarem, objętością i tym, jak pewny jest program. Kliknij jedną, "
                     "aby tam polecieć, i dodaj etykietę lub komentarz do raportu.",
        "tab_guide": "Instrukcja w samej aplikacji: każde narzędzie i każdy skrót wyjaśnione. Jeśli później "
                     "utkniesz, zajrzyj tutaj.",
        "tab_history": "Tu zapisany jest każdy twój krok. Kliknij wcześniejszy, aby cofnąć się w czasie, albo po "
                       "prostu naciśnij {command} Z.",
        "end_eyebrow": "Samouczek ukończony",
        "end_heading": "Gotowe do nurkowania.",
        "end_1": "Odkrywaj sam: prawdziwe nabrzeże portowe o długości 60 metrów, z siedmioma ukrytymi zmianami. "
                 "Teraz wszystko jest odblokowane.",
        "end_2": "Albo od razu przejdź do zaawansowanego samouczka <b>The Storm Season</b> (po angielsku): "
                 "fundament turbiny wiatrowej zeskanowany cztery razy, sześć rozdziałów, około 15 minut.",
        "end_3": "Oba samouczki są zawsze w menu Help. Udanych poszukiwań!",
        "end_button": "Odkrywaj sam",
        "end_second": "Zaawansowany   A",
    },
    "ro": {
        "step": "Pasul {n} din {total}",
        "leave_button": "Ieși din tutorial    Esc",
        "press": "APASĂ",
        "continue": "Continuă",
        "next_tab": "Fila următoare",
        "drag": "Trage",
        "leave_eyebrow": "Ieși din tutorial?",
        "leave_heading": "Ieși deja la suprafață?",
        "leave_body": "Poți porni tutorialul din nou oricând din {menu}.",
        "leave_key": "ieși",
        "stay_key": "rămâi",
        "welcome_eyebrow": "Tutorial  ·  aproximativ 5 minute",
        "welcome_heading": "Bine ai venit la bord.",
        "welcome_1": "În următoarele minute vei coborî 50 de metri, vei explora o scanare sonar a fundului mării "
                     "și vei găsi ceva ce nu era acolo înainte.",
        "welcome_2": "Deocamdată totul este oprit. Îl vom porni bucată cu bucată.",
        "welcome_key": "arată prima scanare",
        "scan_a_eyebrow": "Scan A  ·  fundul mării",
        "scan_a_heading": "50 de metri adâncime.",
        "scan_a_1": "Aceasta este o scanare sonar a fundului mării, la aproximativ 50 m sub suprafață, înregistrată "
                    "de un Subdron care plutea deasupra.",
        "scan_a_2": "Fiecare dintre aceste 40.000 de puncte este un ecou întors de nisip.",
        "look_eyebrow": "Privește în jur",
        "rotate_heading": "Uită-te în jur.",
        "rotate_body": "Trage cu mouse-ul ca să rotești camera în jurul scanării. Poți face și o tură completă.",
        "with_mouse": "cu mouse-ul",
        "pan_heading": "Alunecă lateral.",
        "pan_body": "Ține apăsat Shift în timp ce tragi, iar imaginea alunecă lateral în loc să se rotească.",
        "move_eyebrow": "Deplasare",
        "fly_heading": "Înoată prin ea.",
        "fly_body": "<b>W A S D</b> te duc înainte, la stânga, înapoi și la dreapta. <b>Q</b> și <b>E</b> te duc în "
                    "jos și în sus. Ține <b>Shift</b> ca să mergi mai repede. Încearcă câteva.",
        "reset_heading": "Pierdut pe mare?",
        "reset_body": "Apasă R oricând și camera revine lin la început.",
        "reset_key": "înapoi la început",
        "scan_b_eyebrow": "Scan B  ·  câteva luni mai târziu",
        "scan_b_heading": "Între timp, sus pe chei…",
        "scan_b_body": "O macara a avut o zi proastă. Câteva luni mai târziu, Subdronul a coborât din nou să "
                       "scaneze același loc. Apasă 2 ca să afișezi a doua scanare.",
        "scan_b_key": "arată a doua scanare",
        "difference_heading": "Vezi diferența?",
        "difference_1": "Scan B este desenat cu portocaliu. Ceva nou stă în mijlocul fundului mării.",
        "difference_2": "Și privește atent: cele două scanări nu se suprapun exact. Nicio scufundare nu începe "
                        "exact din același loc.",
        "compare_eyebrow": "Compară",
        "toggle_heading": "Înainte și după.",
        "toggle_body": "Apasă 1 și 2 ca să oprești și să pornești din nou fiecare scanare. E cel mai rapid mod de "
                       "a le compara cu ochiul liber.",
        "toggle_hint": "Acum pornește din nou ambele scanări ca să continui.",
        "align_eyebrow": "Aliniere",
        "align_heading": "Aliniază-le.",
        "align_body": "Programul poate muta singur Scan B peste Scan A, potrivind forma fundului mării. Apasă "
                      "{command} L și urmărește cum găsește potrivirea.",
        "aligned_heading": "Potrivire perfectă.",
        "aligned_1": "Scan B a alunecat {moved} m și s-a rotit la locul lui în {steps} pași mici. Cele două scanări "
                     "se potrivesc acum la aproximativ {rmse} cm.",
        "aligned_2": "E mai precis decât zgomotul sonarului însuși, deci ce încă diferă este real.",
        "find_eyebrow": "Găsește schimbările",
        "detect_heading": "Ce s-a schimbat?",
        "detect_body": "Apasă {command} D. Fiecare punct este comparat cu cealaltă scanare, iar tot ce e nou sau "
                       "lipsește se aprinde.",
        "found_heading": "Găsit.",
        "found_1": "Un container de 20 de picioare, {size}, stă pe fundul mării la 50 m adâncime. Urmările "
                   "accidentului, găsite automat.",
        "found_size": "aproximativ {volume} m³ cu tot cu nisipul împins la o parte",
        "found_size_unknown": "destul de mare ca să se vadă",
        "found_2": "Galbenul marchează punctele schimbate, iar caseta arată zona și dimensiunea ei.",
        "found_nothing": "De data asta nu s-a schimbat nimic. Ciudat, dar posibil!",
        "panel_eyebrow": "Panoul lateral",
        "panel_heading": "Restul e aici.",
        "panel_body": "Toate setările, rezultatele și ajutorul sunt în panoul lateral. Apasă tasta spațiu (Space) "
                      "ca să-l deschizi, și din nou când vrei spațiul înapoi.",
        "tab_eyebrow": "Panoul lateral  ·  {i} din 4",
        "tab_settings": "Totul despre ce vezi: ce scenă, scanările și culorile lor, alinierea, detectarea "
                        "schimbărilor, camera și afișarea.",
        "tab_areas": "Fiecare schimbare găsită, cu mărimea, volumul și cât de sigur e programul. Dă clic pe una ca "
                     "să zbori acolo și adaugă o etichetă sau un comentariu pentru raport.",
        "tab_guide": "Manualul, chiar în aplicație: fiecare unealtă și fiecare scurtătură explicate. Dacă te "
                     "blochezi mai târziu, uită-te aici.",
        "tab_history": "Fiecare pas pe care îl faci apare aici. Dă clic pe unul mai vechi ca să te întorci în timp, "
                       "sau apasă pur și simplu {command} Z.",
        "end_eyebrow": "Tutorial încheiat",
        "end_heading": "Gata de scufundare.",
        "end_1": "Explorează singur: un chei de port în mărime reală, lung de 60 de metri, cu șapte schimbări "
                 "ascunse. Acum totul este deblocat.",
        "end_2": "Sau continuă direct cu tutorialul avansat <b>The Storm Season</b> (în engleză): fundația unei "
                 "turbine eoliene scanată de patru ori, șase capitole, aproximativ 15 minute.",
        "end_3": "Ambele tutoriale sunt oricând în meniul Help. Vânătoare plăcută!",
        "end_button": "Explorez singur",
        "end_second": "Tutorial avansat   A",
    },
    "lt": {
        "step": "{n} žingsnis iš {total}",
        "leave_button": "Išeiti iš mokymo    Esc",
        "press": "SPAUSKITE",
        "continue": "Toliau",
        "next_tab": "Kitas skirtukas",
        "drag": "Vilkite",
        "leave_eyebrow": "Išeiti iš mokymo?",
        "leave_heading": "Jau iškylate?",
        "leave_body": "Mokymą bet kada galite pradėti iš naujo per {menu}.",
        "leave_key": "išeiti",
        "stay_key": "likti",
        "welcome_eyebrow": "Mokymas  ·  apie 5 minutes",
        "welcome_heading": "Sveiki atvykę į laivą.",
        "welcome_1": "Per kelias minutes nusileisite 50 metrų gylyn, apžiūrėsite jūros dugno sonaro skenavimą ir "
                     "rasite tai, ko anksčiau ten nebuvo.",
        "welcome_2": "Kol kas viskas išjungta. Įjungsime viską po truputį.",
        "welcome_key": "rodyti pirmą skenavimą",
        "scan_a_eyebrow": "Scan A  ·  jūros dugnas",
        "scan_a_heading": "50 metrų gylyje.",
        "scan_a_1": "Tai jūros dugno sonaro skenavimas, maždaug 50 m po paviršiumi, įrašytas virš jo kybančio "
                    "Subdron.",
        "scan_a_2": "Kiekvienas iš šių 40 000 taškų yra aidas, atsimušęs nuo smėlio.",
        "look_eyebrow": "Apsidairykite",
        "rotate_heading": "Apsidairykite aplink.",
        "rotate_body": "Vilkite pele, kad pasuktumėte kamerą aplink skenavimą. Galite apsukti ir visą ratą.",
        "with_mouse": "pele",
        "pan_heading": "Pasislinkite į šoną.",
        "pan_body": "Laikykite Shift, kol vilkite, ir vaizdas slinks į šoną, o ne suksis.",
        "move_eyebrow": "Judėjimas",
        "fly_heading": "Plaukite pro jį.",
        "fly_body": "<b>W A S D</b> nuneša jus pirmyn, kairėn, atgal ir dešinėn. <b>Q</b> ir <b>E</b> – žemyn ir "
                    "aukštyn. Laikykite <b>Shift</b>, kad judėtumėte greičiau. Išbandykite kelis.",
        "reset_heading": "Pasiklydote jūroje?",
        "reset_body": "Bet kada paspauskite R, ir kamera sklandžiai grįš į pradžią.",
        "reset_key": "atgal į pradžią",
        "scan_b_eyebrow": "Scan B  ·  po kelių mėnesių",
        "scan_b_heading": "Tuo metu krantinėje…",
        "scan_b_body": "Kranui pasitaikė bloga diena. Po kelių mėnesių Subdron vėl nusileido nuskenuoti tos pačios "
                       "vietos. Paspauskite 2, kad parodytumėte antrą skenavimą.",
        "scan_b_key": "rodyti antrą skenavimą",
        "difference_heading": "Matote skirtumą?",
        "difference_1": "Scan B nupieštas oranžine spalva. Dugno viduryje guli kažkas naujo.",
        "difference_2": "Ir įsižiūrėkite: du skenavimai tiksliai nesutampa. Joks nardymas neprasideda lygiai toje "
                        "pačioje vietoje.",
        "compare_eyebrow": "Palyginkite",
        "toggle_heading": "Prieš ir po.",
        "toggle_body": "Spauskite 1 ir 2, kad išjungtumėte ir vėl įjungtumėte kiekvieną skenavimą. Taip greičiausia "
                       "juos palyginti akimis.",
        "toggle_hint": "Dabar vėl įjunkite abu skenavimus, kad tęstumėte.",
        "align_eyebrow": "Sulygiavimas",
        "align_heading": "Sulygiuokite juos.",
        "align_body": "Programa pati gali pastumti Scan B ant Scan A, palygindama dugno formą. Paspauskite "
                      "{command} L ir stebėkite, kaip ji randa atitikimą.",
        "aligned_heading": "Tobulai sutampa.",
        "aligned_1": "Scan B pasislinko {moved} m ir per {steps} mažus žingsnius pasisuko į vietą. Dabar abu "
                     "skenavimai sutampa maždaug {rmse} cm tikslumu.",
        "aligned_2": "Tai tiksliau nei paties sonaro triukšmas, todėl tai, kas dar skiriasi, yra tikra.",
        "find_eyebrow": "Raskite pokyčius",
        "detect_heading": "Tai kas pasikeitė?",
        "detect_body": "Paspauskite {command} D. Kiekvienas taškas palyginamas su kitu skenavimu, ir viskas, kas "
                       "nauja ar dingę, nušvinta.",
        "found_heading": "Radome.",
        "found_1": "20 pėdų jūrinis konteineris, {size}, guli dugne 50 m gylyje. Tai avarijos padariniai, rasti "
                   "automatiškai.",
        "found_size": "apie {volume} m³ kartu su smėliu, kurį jis nustūmė",
        "found_size_unknown": "pakankamai didelis, kad būtų matomas",
        "found_2": "Geltona žymi pasikeitusius taškus, o rėmelis rodo sritį ir jos dydį.",
        "found_nothing": "Šį kartą niekas nepasikeitė. Keista, bet įmanoma!",
        "panel_eyebrow": "Šoninis skydelis",
        "panel_heading": "Visa kita – čia.",
        "panel_body": "Visi nustatymai, rezultatai ir pagalba yra šoniniame skydelyje. Paspauskite tarpo klavišą "
                      "(Space), kad jį atidarytumėte, ir dar kartą, kai norėsite vietos.",
        "tab_eyebrow": "Šoninis skydelis  ·  {i} iš 4",
        "tab_settings": "Viskas apie tai, ką matote: kokia scena, skenavimai ir jų spalvos, sulygiavimas, pokyčių "
                        "paieška, kamera ir vaizdas.",
        "tab_areas": "Kiekvienas rastas pokytis su dydžiu, tūriu ir tuo, kiek programa tikra. Spustelėkite vieną, "
                     "kad nuskristumėte ten, ir pridėkite žymą ar komentarą ataskaitai.",
        "tab_guide": "Vadovas pačioje programoje: paaiškinti visi įrankiai ir klavišų deriniai. Jei vėliau "
                     "užstrigsite, žiūrėkite čia.",
        "tab_history": "Čia surašytas kiekvienas jūsų žingsnis. Spustelėkite ankstesnį, kad grįžtumėte laiku "
                       "atgal, arba tiesiog paspauskite {command} Z.",
        "end_eyebrow": "Mokymas baigtas",
        "end_heading": "Pasiruošę nerti.",
        "end_1": "Tyrinėkite patys: tikro dydžio uosto krantinė, 60 metrų ilgio, su septyniais paslėptais "
                 "pokyčiais. Dabar viskas atrakinta.",
        "end_2": "Arba iškart tęskite su pažengusiųjų mokymu <b>The Storm Season</b> (anglų kalba): vėjo jėgainės "
                 "pamatas, nuskenuotas keturis kartus, šeši skyriai, apie 15 minučių.",
        "end_3": "Abu mokymai visada yra meniu Help. Sėkmingos paieškos!",
        "end_button": "Tyrinėti pačiam",
        "end_second": "Pažengusiems   A",
    },
    "ka": {
        "step": "ნაბიჯი {n} / {total}",
        "leave_button": "გაკვეთილიდან გასვლა    Esc",
        "press": "დააჭირეთ",
        "continue": "გაგრძელება",
        "next_tab": "შემდეგი ჩანართი",
        "drag": "გადაათრიეთ",
        "leave_eyebrow": "გავიდეთ გაკვეთილიდან?",
        "leave_heading": "უკვე ამოდიხართ ზედაპირზე?",
        "leave_body": "გაკვეთილის თავიდან დაწყება ნებისმიერ დროს შეგიძლიათ აქედან: {menu}.",
        "leave_key": "გასვლა",
        "stay_key": "დარჩენა",
        "welcome_eyebrow": "გაკვეთილი  ·  დაახლოებით 5 წუთი",
        "welcome_heading": "კეთილი იყოს თქვენი მობრძანება ბორტზე.",
        "welcome_1": "რამდენიმე წუთში 50 მეტრის სიღრმეზე ჩაყვინთავთ, ზღვის ფსკერის სონარულ სკანს დაათვალიერებთ "
                     "და იპოვით რაღაცას, რაც იქ ადრე არ იყო.",
        "welcome_2": "ჯერჯერობით ყველაფერი გამორთულია. ნელ-ნელა ჩავრთავთ.",
        "welcome_key": "პირველი სკანის ჩვენება",
        "scan_a_eyebrow": "Scan A  ·  ზღვის ფსკერი",
        "scan_a_heading": "50 მეტრის სიღრმეზე.",
        "scan_a_1": "ეს არის ზღვის ფსკერის სონარული სკანი, ზედაპირიდან დაახლოებით 50 მ სიღრმეზე, რომელიც ჩაწერა "
                    "მის ზემოთ მოლივლივე Subdron-მა.",
        "scan_a_2": "ამ 40 000 წერტილიდან თითოეული ქვიშიდან არეკლილი ექოა.",
        "look_eyebrow": "მიმოიხედეთ",
        "rotate_heading": "მიმოიხედეთ ირგვლივ.",
        "rotate_body": "გადაათრიეთ მაუსით, რომ კამერა სკანის გარშემო მოატრიალოთ. თუ გინდათ, სრული წრეც შემოუარეთ.",
        "with_mouse": "მაუსით",
        "pan_heading": "გვერდზე გადაწევა.",
        "pan_body": "გადათრევისას დაიჭირეთ Shift და ხედი მობრუნების ნაცვლად გვერდზე გადაიწევს.",
        "move_eyebrow": "მოძრაობა",
        "fly_heading": "გაცურეთ მასში.",
        "fly_body": "<b>W A S D</b> გადაგაადგილებთ წინ, მარცხნივ, უკან და მარჯვნივ. <b>Q</b> და <b>E</b> — ქვემოთ "
                    "და ზემოთ. დაიჭირეთ <b>Shift</b> უფრო სწრაფად მოძრაობისთვის. სცადეთ რამდენიმე.",
        "reset_heading": "ზღვაში დაიკარგეთ?",
        "reset_body": "ნებისმიერ დროს დააჭირეთ R-ს და კამერა რბილად დაბრუნდება საწყის წერტილში.",
        "reset_key": "დასაწყისში დაბრუნება",
        "scan_b_eyebrow": "Scan B  ·  რამდენიმე თვის შემდეგ",
        "scan_b_heading": "ამასობაში, ზემოთ, ნავმისადგომზე…",
        "scan_b_body": "ამწეს ცუდი დღე ჰქონდა. რამდენიმე თვის შემდეგ Subdron კვლავ ჩაეშვა იმავე ადგილის "
                       "დასასკანერებლად. დააჭირეთ 2-ს მეორე სკანის საჩვენებლად.",
        "scan_b_key": "მეორე სკანის ჩვენება",
        "difference_heading": "ხედავთ განსხვავებას?",
        "difference_1": "Scan B ნარინჯისფრადაა დახატული. ფსკერის შუაში რაღაც ახალი დევს.",
        "difference_2": "და კარგად დააკვირდით: ორი სკანი ზუსტად ერთმანეთზე არ დევს. არცერთი ჩაყვინთვა ზუსტად "
                        "იმავე ადგილიდან არ იწყება.",
        "compare_eyebrow": "შედარება",
        "toggle_heading": "მანამდე და შემდეგ.",
        "toggle_body": "დააჭირეთ 1-ს და 2-ს, რომ თითოეული სკანი გამორთოთ და ისევ ჩართოთ. ასე ყველაზე სწრაფად "
                       "შეადარებთ მათ თვალით.",
        "toggle_hint": "ახლა ორივე სკანი ისევ ჩართეთ, რომ გააგრძელოთ.",
        "align_eyebrow": "გასწორება",
        "align_heading": "გაასწორეთ ისინი.",
        "align_body": "პროგრამას თავად შეუძლია Scan B-ის Scan A-ზე გადაწევა, ფსკერის ფორმის შედარებით. დააჭირეთ "
                      "{command} L-ს და უყურეთ, როგორ პოულობს დამთხვევას.",
        "aligned_heading": "იდეალური დამთხვევა.",
        "aligned_1": "Scan B {moved} მ-ით გადაიწია და {steps} პატარა ნაბიჯში თავის ადგილზე მობრუნდა. ახლა ორი "
                     "სკანი დაახლოებით {rmse} სმ სიზუსტით ემთხვევა.",
        "aligned_2": "ეს თავად სონარის ხმაურზე უფრო ზუსტია, ასე რომ, რაც ჯერ კიდევ განსხვავდება, ნამდვილია.",
        "find_eyebrow": "ცვლილებების პოვნა",
        "detect_heading": "მაშ, რა შეიცვალა?",
        "detect_body": "დააჭირეთ {command} D-ს. თითოეული წერტილი მეორე სკანს ედარება და ყველაფერი ახალი ან "
                       "გამქრალი ანათებს.",
        "found_heading": "ვიპოვეთ.",
        "found_1": "20-ფუტიანი საზღვაო კონტეინერი, {size}, 50 მ სიღრმეზე ფსკერზე დევს. ეს ავარიის შედეგია, "
                   "ავტომატურად ნაპოვნი.",
        "found_size": "დაახლოებით {volume} მ³, მის მიერ გადაწეულ ქვიშასთან ერთად",
        "found_size_unknown": "საკმარისად დიდი, რომ დაინახოთ",
        "found_2": "ყვითელი აღნიშნავს შეცვლილ წერტილებს, ხოლო ჩარჩო აჩვენებს არეს და მის ზომას.",
        "found_nothing": "ამჯერად არაფერი შეცვლილა. უცნაურია, მაგრამ შესაძლებელი!",
        "panel_eyebrow": "გვერდითა პანელი",
        "panel_heading": "დანარჩენი ყველაფერი აქ არის.",
        "panel_body": "ყველა პარამეტრი, შედეგი და დახმარება გვერდითა პანელშია. დააჭირეთ ჰარის ღილაკს (Space) "
                      "მის გასახსნელად და კიდევ ერთხელ, როცა ადგილი დაგჭირდებათ.",
        "tab_eyebrow": "გვერდითა პანელი  ·  {i} / 4",
        "tab_settings": "ყველაფერი იმის შესახებ, რასაც ხედავთ: რომელი სცენა, სკანები და მათი ფერები, გასწორება, "
                        "ცვლილებების ძიება, კამერა და ეკრანი.",
        "tab_areas": "თითოეული ნაპოვნი ცვლილება, ზომით, მოცულობით და იმით, რამდენად დარწმუნებულია პროგრამა. "
                     "დააწკაპუნეთ ერთზე, რომ იქ გადაფრინდეთ, და დაურთეთ ჭდე ან კომენტარი ანგარიშისთვის.",
        "tab_guide": "სახელმძღვანელო პირდაპირ აპლიკაციაში: ახსნილია ყველა ინსტრუმენტი და ყველა მალსახმობი. თუ "
                     "მოგვიანებით გაიჭედებით, აქ ჩაიხედეთ.",
        "tab_history": "აქ ჩამოწერილია თქვენი ყველა ნაბიჯი. დააწკაპუნეთ ადრინდელზე, რომ დროში უკან დაბრუნდეთ, ან "
                       "უბრალოდ დააჭირეთ {command} Z-ს.",
        "end_eyebrow": "გაკვეთილი დასრულდა",
        "end_heading": "მზად ხართ ჩასაყვინთად.",
        "end_1": "გამოიკვლიეთ თავად: ნამდვილი ზომის საპორტო ნავმისადგომი, 60 მეტრის სიგრძის, შვიდი დამალული "
                 "ცვლილებით. ახლა ყველაფერი განბლოკილია.",
        "end_2": "ან პირდაპირ გააგრძელეთ რთული გაკვეთილით <b>The Storm Season</b> (ინგლისურად): ქარის "
                 "ტურბინის საძირკველი, ოთხჯერ დასკანერებული, ექვსი თავი, დაახლოებით 15 წუთი.",
        "end_3": "ორივე გაკვეთილი ყოველთვის Help მენიუშია. წარმატებულ ძიებას გისურვებთ!",
        "end_button": "თავად გამოკვლევა",
        "end_second": "რთული გაკვეთილი   A",
    },
    "tr": {
        "step": "Adım {n} / {total}",
        "leave_button": "Eğitimden çık    Esc",
        "press": "BASIN",
        "continue": "Devam",
        "next_tab": "Sonraki sekme",
        "drag": "Sürükleyin",
        "leave_eyebrow": "Eğitimden çıkılsın mı?",
        "leave_heading": "Yüzeye çıkıyor musunuz?",
        "leave_body": "Eğitimi istediğiniz zaman {menu} üzerinden yeniden başlatabilirsiniz.",
        "leave_key": "çık",
        "stay_key": "kal",
        "welcome_eyebrow": "Eğitim  ·  yaklaşık 5 dakika",
        "welcome_heading": "Gemiye hoş geldiniz.",
        "welcome_1": "Birkaç dakika içinde 50 metre derine dalacak, deniz tabanının bir sonar taramasını "
                     "inceleyecek ve daha önce orada olmayan bir şey bulacaksınız.",
        "welcome_2": "Şimdilik her şey kapalı. Her şeyi adım adım açacağız.",
        "welcome_key": "ilk taramayı göster",
        "scan_a_eyebrow": "Scan A  ·  deniz tabanı",
        "scan_a_heading": "50 metre derinde.",
        "scan_a_1": "Bu, yüzeyin yaklaşık 50 m altındaki deniz tabanının, üzerinde süzülen bir Subdron tarafından "
                    "kaydedilmiş sonar taramasıdır.",
        "scan_a_2": "Bu 40.000 noktanın her biri kumdan geri yansıyan bir yankıdır.",
        "look_eyebrow": "Etrafa bakın",
        "rotate_heading": "Etrafa bir göz atın.",
        "rotate_body": "Kamerayı taramanın etrafında döndürmek için fareyle sürükleyin. İsterseniz tam bir tur atın.",
        "with_mouse": "fareyle",
        "pan_heading": "Yana kaydırın.",
        "pan_body": "Sürüklerken Shift tuşunu basılı tutun; görüntü dönmek yerine yana kayar.",
        "move_eyebrow": "Hareket",
        "fly_heading": "İçinden yüzün.",
        "fly_body": "<b>W A S D</b> sizi ileri, sola, geri ve sağa götürür. <b>Q</b> ve <b>E</b> aşağı ve yukarı. "
                    "Daha hızlı gitmek için <b>Shift</b> tuşunu basılı tutun. Birkaçını deneyin.",
        "reset_heading": "Denizde kayboldunuz mu?",
        "reset_body": "İstediğiniz zaman R tuşuna basın, kamera yumuşakça başlangıca döner.",
        "reset_key": "başa dön",
        "scan_b_eyebrow": "Scan B  ·  birkaç ay sonra",
        "scan_b_heading": "Bu sırada, rıhtımda…",
        "scan_b_body": "Bir vinç kötü bir gün geçirdi. Birkaç ay sonra Subdron aynı yeri yeniden taramak için tekrar "
                       "daldı. İkinci taramayı göstermek için 2'ye basın.",
        "scan_b_key": "ikinci taramayı göster",
        "difference_heading": "Farkı görüyor musunuz?",
        "difference_1": "Scan B turuncu çizilmiştir. Deniz tabanının ortasında yeni bir şey duruyor.",
        "difference_2": "Ve dikkatli bakın: iki tarama tam olarak üst üste oturmuyor. Hiçbir dalış tam olarak aynı "
                        "noktadan başlamaz.",
        "compare_eyebrow": "Karşılaştır",
        "toggle_heading": "Öncesi ve sonrası.",
        "toggle_body": "Her taramayı kapatıp yeniden açmak için 1 ve 2'ye basın. Gözle karşılaştırmanın en hızlı "
                       "yolu budur.",
        "toggle_hint": "Devam etmek için şimdi iki taramayı da yeniden açın.",
        "align_eyebrow": "Hizala",
        "align_heading": "Onları hizalayın.",
        "align_body": "Yazılım, deniz tabanının şeklini eşleştirerek Scan B'yi kendiliğinden Scan A'nın üzerine "
                      "kaydırabilir. {command} L'ye basın ve uyumu nasıl bulduğunu izleyin.",
        "aligned_heading": "Mükemmel uyum.",
        "aligned_1": "Scan B {moved} m kaydı ve {steps} küçük adımda yerine döndü. İki tarama artık yaklaşık "
                     "{rmse} cm içinde örtüşüyor.",
        "aligned_2": "Bu, sonarın kendi gürültüsünden daha hassas; yani hâlâ farklı olan şey gerçek.",
        "find_eyebrow": "Değişiklikleri bul",
        "detect_heading": "Peki ne değişti?",
        "detect_body": "{command} D'ye basın. Her nokta diğer taramayla karşılaştırılır; yeni olan ya da eksik olan "
                       "her şey parlar.",
        "found_heading": "Bulundu.",
        "found_1": "20 fitlik bir konteyner, {size}, 50 m derinlikte deniz tabanında yatıyor. Kazanın sonucu, "
                   "otomatik olarak bulundu.",
        "found_size": "ittiği kumla birlikte yaklaşık {volume} m³",
        "found_size_unknown": "görülecek kadar büyük",
        "found_2": "Sarı, değişen noktaları işaretler; kutu ise alanı ve boyutunu gösterir.",
        "found_nothing": "Bu sefer hiçbir şey değişmedi. Garip ama mümkün!",
        "panel_eyebrow": "Yan panel",
        "panel_heading": "Geri kalan her şey burada.",
        "panel_body": "Tüm ayarlar, sonuçlar ve yardım yan paneldedir. Açmak için boşluk tuşuna (Space) basın, yer "
                      "açmak istediğinizde yeniden basın.",
        "tab_eyebrow": "Yan panel  ·  {i} / 4",
        "tab_settings": "Gördüğünüz her şey hakkında: hangi sahne, taramalar ve renkleri, hizalama, değişiklik "
                        "tespiti, kamera ve ekran.",
        "tab_areas": "Bulunan her değişiklik; boyutu, hacmi ve yazılımın ne kadar emin olduğu ile. Oraya uçmak için "
                     "birine tıklayın, rapor için etiket ya da yorum ekleyin.",
        "tab_guide": "Kılavuz, doğrudan uygulamanın içinde: her araç ve her kısayol açıklanmış. Sonra takılırsanız "
                     "buraya bakın.",
        "tab_history": "Attığınız her adım burada listelenir. Zamanda geri gitmek için daha eski birine tıklayın ya "
                       "da sadece {command} Z'ye basın.",
        "end_eyebrow": "Eğitim tamamlandı",
        "end_heading": "Dalmaya hazırsınız.",
        "end_1": "Kendi başınıza keşfedin: içinde yedi değişiklik saklı, 60 metre uzunluğunda gerçek boyutlu bir "
                 "liman rıhtımı. Artık her şey açık.",
        "end_2": "Ya da doğrudan ileri düzey eğitime geçin, <b>The Storm Season</b> (İngilizce): dört kez taranmış "
                 "bir rüzgâr türbini temeli, altı bölüm, yaklaşık 15 dakika.",
        "end_3": "İki eğitim de her zaman Help menüsünde. İyi avlar!",
        "end_button": "Kendim keşfedeceğim",
        "end_second": "İleri düzey   A",
    },
    "ar": {
        "step": "الخطوة {n} من {total}",
        "leave_button": "مغادرة الدرس    Esc",
        "press": "اضغط",
        "continue": "متابعة",
        "next_tab": "التبويب التالي",
        "drag": "اسحب",
        "leave_eyebrow": "مغادرة الدرس؟",
        "leave_heading": "هل تصعد إلى السطح بالفعل؟",
        "leave_body": "يمكنك بدء الدرس من جديد في أي وقت من {menu}.",
        "leave_key": "مغادرة",
        "stay_key": "البقاء",
        "welcome_eyebrow": "درس تعليمي  ·  نحو 5 دقائق",
        "welcome_heading": "مرحبًا بك على متن السفينة.",
        "welcome_1": "في الدقائق القليلة القادمة ستغوص 50 مترًا إلى الأسفل، وتتجول في مسح سونار لقاع البحر، "
                     "وتجد شيئًا لم يكن موجودًا من قبل.",
        "welcome_2": "كل شيء مطفأ الآن. سنشغّله قطعة قطعة.",
        "welcome_key": "إظهار المسح الأول",
        "scan_a_eyebrow": "Scan A  ·  قاع البحر",
        "scan_a_heading": "على عمق 50 مترًا.",
        "scan_a_1": "هذا مسح سونار لقاع البحر، على عمق نحو 50 م تحت السطح، سجّلته طائرة Subdron تحوم فوقه.",
        "scan_a_2": "كل نقطة من هذه النقاط الأربعين ألفًا صدى ارتدّ عن الرمل.",
        "look_eyebrow": "انظر حولك",
        "rotate_heading": "ألقِ نظرة حولك.",
        "rotate_body": "اسحب بالفأرة لتدوير الكاميرا حول المسح. هيا، دُر حوله بالكامل إن شئت.",
        "with_mouse": "بالفأرة",
        "pan_heading": "انزلق جانبًا.",
        "pan_body": "اضغط مع الاستمرار على Shift أثناء السحب، فينزلق المنظر جانبًا بدلًا من أن يدور.",
        "move_eyebrow": "التحرك",
        "fly_heading": "اسبح خلاله.",
        "fly_body": "<b>W A S D</b> تأخذك إلى الأمام واليسار والخلف واليمين. <b>Q</b> و<b>E</b> للأسفل والأعلى. "
                    "اضغط مع الاستمرار على <b>Shift</b> للإسراع. جرّب بعضها.",
        "reset_heading": "تائه في البحر؟",
        "reset_body": "اضغط R في أي وقت فتعود الكاميرا بسلاسة إلى نقطة البداية.",
        "reset_key": "العودة إلى البداية",
        "scan_b_eyebrow": "Scan B  ·  بعد بضعة أشهر",
        "scan_b_heading": "في هذه الأثناء، على الرصيف…",
        "scan_b_body": "مرّت رافعة بيوم سيئ. بعد بضعة أشهر نزلت Subdron مرة أخرى لمسح المكان نفسه. اضغط 2 لإظهار "
                       "المسح الثاني.",
        "scan_b_key": "إظهار المسح الثاني",
        "difference_heading": "هل ترى الفرق؟",
        "difference_1": "يُرسم Scan B باللون البرتقالي. هناك شيء جديد في وسط قاع البحر.",
        "difference_2": "وانظر جيدًا: المسحان لا ينطبقان تمامًا. لا تبدأ أي غطسة من النقطة نفسها تمامًا.",
        "compare_eyebrow": "المقارنة",
        "toggle_heading": "قبل وبعد.",
        "toggle_body": "اضغط 1 و2 لإطفاء كل مسح وتشغيله من جديد. إنها أسرع طريقة لمقارنتهما بالعين.",
        "toggle_hint": "أعد الآن تشغيل المسحين معًا للمتابعة.",
        "align_eyebrow": "المحاذاة",
        "align_heading": "طابِق بينهما.",
        "align_body": "يستطيع البرنامج أن يزلق Scan B فوق Scan A بنفسه، بمطابقة شكل قاع البحر. اضغط {command} L "
                      "وشاهده يجد التطابق.",
        "aligned_heading": "تطابق مثالي.",
        "aligned_1": "انزلق Scan B مسافة {moved} م ودار إلى مكانه في {steps} خطوة صغيرة. يتطابق المسحان الآن "
                     "بدقة نحو {rmse} سم.",
        "aligned_2": "هذا أدق من ضجيج السونار نفسه، لذا فكل ما لا يزال مختلفًا حقيقي.",
        "find_eyebrow": "إيجاد التغييرات",
        "detect_heading": "إذن، ما الذي تغيّر؟",
        "detect_body": "اضغط {command} D. تُقارن كل نقطة بالمسح الآخر، ويضيء كل ما هو جديد أو مفقود.",
        "found_heading": "وجدناه.",
        "found_1": "حاوية شحن بطول 20 قدمًا، {size}، ملقاة على قاع البحر على عمق 50 م. إنها آثار الحادث، وقد "
                   "عُثر عليها تلقائيًا.",
        "found_size": "نحو {volume} م³ مع الرمل الذي أزاحته",
        "found_size_unknown": "كبيرة بما يكفي لتُرى",
        "found_2": "يُعلِّم اللون الأصفر النقاط التي تغيّرت، ويُظهر الإطار المنطقة وحجمها.",
        "found_nothing": "لم يتغيّر شيء هذه المرة. غريب، لكنه ممكن!",
        "panel_eyebrow": "اللوحة الجانبية",
        "panel_heading": "كل شيء آخر هنا.",
        "panel_body": "كل الإعدادات والنتائج والمساعدة موجودة في اللوحة الجانبية. اضغط مفتاح المسافة (Space) "
                      "لفتحها، واضغطه مرة أخرى متى أردت استعادة المساحة.",
        "tab_eyebrow": "اللوحة الجانبية  ·  {i} من 4",
        "tab_settings": "كل ما يخص ما تراه: أي مشهد، والمسوح وألوانها، والمحاذاة، واكتشاف التغييرات، والكاميرا "
                        "والعرض.",
        "tab_areas": "كل تغيير عُثر عليه، مع أبعاده وحجمه ومدى ثقة البرنامج. انقر على أحدها للطيران "
                     "إليه، وأضف له وسمًا أو تعليقًا للتقرير.",
        "tab_guide": "الدليل داخل التطبيق نفسه: شرح لكل أداة وكل اختصار. إذا تعثّرت لاحقًا، فابحث هنا.",
        "tab_history": "كل خطوة تخطوها مسجلة هنا. انقر على خطوة سابقة للعودة بالزمن، أو اضغط ببساطة {command} Z.",
        "end_eyebrow": "اكتمل الدرس",
        "end_heading": "أنت جاهز للغوص.",
        "end_1": "استكشف بنفسك: رصيف ميناء بحجمه الحقيقي، طوله 60 مترًا، وفيه سبعة تغييرات مخفية. كل شيء متاح "
                 "الآن.",
        "end_2": "أو تابع مباشرة مع الدرس المتقدم <b>The Storm Season</b> (بالإنجليزية): أساس توربين رياح مُسح "
                 "أربع مرات، ستة فصول، نحو 15 دقيقة.",
        "end_3": "الدرسان موجودان دائمًا في قائمة Help. صيدًا موفقًا!",
        "end_button": "سأستكشف بنفسي",
        "end_second": "الدرس المتقدم   A",
    },
}


def language_name(code):
    return dict(LANGUAGES).get(code, code)


def text(code, key, **values):
    """The text for key in a language (English when it has none), with the {placeholders} filled in."""
    template = TEXTS.get(code, {}).get(key) or TEXTS["en"][key]
    return template.format(**values) if values else template

