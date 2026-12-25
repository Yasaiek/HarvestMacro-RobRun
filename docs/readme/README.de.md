<p align="center"><img src="../img/icon.svg" width="104" alt=""></p>
<h1 align="center">Harvest Macro</h1>
<p align="center">Ein kleines Windows-Makro für Rob Run. Es wartet, bis die Pflanzen auf deinen Grow Tables reif sind, erntet sie und legt die Beutel in den Tresor. Es schaut nur auf den Bildschirm und drückt Tasten – das Spiel selbst rührt es nicht an.</p>
<p align="center"><a href="../../README.md" title="English"><img src="../flags/en.svg" width="24" alt="English"></a> <a href="README.pl.md" title="Polski"><img src="../flags/pl.svg" width="24" alt="Polski"></a> <a href="README.de.md" title="Deutsch"><img src="../flags/de.svg" width="24" alt="Deutsch"></a> <a href="README.es.md" title="Español"><img src="../flags/es.svg" width="24" alt="Español"></a> <a href="README.fr.md" title="Français"><img src="../flags/fr.svg" width="24" alt="Français"></a> <a href="README.pt.md" title="Português"><img src="../flags/pt.svg" width="24" alt="Português"></a> <a href="README.ru.md" title="Русский"><img src="../flags/ru.svg" width="24" alt="Русский"></a> <a href="README.uk.md" title="Українська"><img src="../flags/uk.svg" width="24" alt="Українська"></a></p>
<p align="center">
  <a href="https://github.com/Yasaiek/HarvestMacro-RobRun/releases/latest"><b>⬇ Für Windows herunterladen</b></a> &nbsp;·&nbsp;
  <a href="https://yasaiek.github.io/HarvestMacro-RobRun/?lang=de"><b>🌐 Website</b></a> &nbsp;·&nbsp;
  <a href="https://github.com/Yasaiek/HarvestMacro-RobRun/issues/new">Fehler melden</a> &nbsp;·&nbsp;
  <a href="#support">☕ Unterstützen</a>
</p>

> [!WARNING]
> **Nur zu Lernzwecken.** Dieses Projekt zeigt am Beispiel von Rob Run, wie Bildschirmlesen und automatische Eingaben funktionieren. Solche Makros in Online-Spielen zu benutzen **verstößt gegen die Regeln der meisten Spiele** und **kann zum Bann führen**, manchmal für immer. Der Autor rät nicht zur Nutzung im Spiel und **haftet nicht** für Banns, verlorenen Fortschritt oder andere Folgen. Wenn du es startest, ist das deine Entscheidung und dein Risiko.

<p align="center"><img src="../img/panel-de.png" alt="Fenster von Harvest Macro" width="820"></p>

**Probier das ganze Programm im Browser aus, ohne Installation: [yasaiek.github.io/HarvestMacro-RobRun](https://yasaiek.github.io/HarvestMacro-RobRun/?lang=de#try)**

## Was es macht

- **Wartet auf die Ernte**: Achtet auf den Hinweis „Harvest“ und legt erst los, wenn die Pflanze reif ist.
- **Läuft deine Route**: Tisch → Tisch → Tresor → zurück. So viele Tische und Tresore, wie du willst.
- **Leert die Tasche**: Öffnet den Tresor, legt die Beutel mit Strg+Klick hinein und geht zurück zum ersten Tisch.
- **Fertige oder eigene Route**: Nimm eine der 6 fertigen Routen oder lauf deine einmal mit F4 ab, und das Makro wiederholt sie.
- **Automatikmodus (Beta)**: ohne Route auszuwählen oder aufzunehmen. Er prüft, welche Tische du hast, liest Pflanzen und Upgrades aus, erntet und füllt den Tresor.
- **Zeigt alles in 3D**: Dein Raum, die Figur, die Route, eine Uhr über jedem Tisch und der Wert des Tresors.
- **Tische wie deine**: Klick einen Tisch an und ändere ihn sofort: Ventilator, Pumpe, UV-Lampe und jeden der 6 Plätze einzeln – grün, lila, gold oder leer.
- **Tresor wie im Spiel**: Klick im 3D-Raum auf den Tresor und es öffnet sich ein Fenster mit Plätzen und Beuteln: wie viele von jeder Sorte und was sie wert sind. Für T1, T2 und T3 mit 54, 108 oder 162 Plätzen.
- **Discord**: Füg eine Webhook-Adresse ein und das Programm schreibt in deinem Kanal, in seiner Sprache. Du bestimmst, wie oft und was: Wert des Tresors, wie voll er ist, Runden, Verdienst. Es meldet sich auch, wenn das Makro von selbst stoppt.
- **12 Designs, Wetter und Effekte** oder alles aus mit einem Klick (*Optionen → Leistung*).
- **Ein kleines Fenster**: Nur der 3D-Raum, was gerade passiert und welche Taste du drückst. Es bleibt über dem Spiel.
- **Korrigiert sich selbst**: Prüft nach jedem Abschnitt den Kompass und die Hinweise, damit die Route nicht abdriftet.
- **Nichts zu installieren**: Eine .exe-Datei. Kein Installer, kein Python.
- **8 Sprachen**: Deutsch, Englisch, Polnisch, Spanisch, Französisch, Portugiesisch, Russisch und Ukrainisch.
- **Aktualisiert sich selbst**: Lädt beim Start eine neue Version von GitHub, prüft ihre SHA-256-Summe und behält die alte als Kopie.

## So geht's los

1. **.exe herunterladen.** Lade HarvestMacro.exe herunter und leg sie in einen eigenen Ordner: Daneben werden deine Einstellungen und Routen gespeichert.
2. **Doppelklicken.** Keine Installation. Zeigt Windows ein blaues Fenster, klick auf „Weitere Informationen“ → „Trotzdem ausführen“. Der erste Start dauert ein paar Sekunden.
3. **Route wählen.** Nimm eine fertige Route für deine Anzahl Tische. Dein Raum ist anders? Drück F4 und nimm deine eigene auf.
4. **F8 drücken.** Stell dich so an den ersten Tisch, dass der Hinweis „Harvest“ zu sehen ist, und drück F8. Noch einmal F8 stoppt.

Läuft das Spiel als Administrator? Rechtsklick auf das Programm → *Als Administrator ausführen*.

**Womit ist es geschrieben?** Fenster, Einstellungen, Routen und Updates sind in Rust (`src/`), das Makro selbst in Python (`core/macro.py`, `core/auto.py`). Das nötige Python steckt schon in der `.exe`. Jede Version baut GitHub aus diesem Code.

### Automatikmodus (Beta)

Schalte im Hauptfenster von *Routen* auf *Automatisch* um. Aufnehmen musst du nichts:

1. Stell dich an Tisch 1 und ziele auf den Tisch, bis „Harvest“ erscheint.
2. Drück **F5** für eine Proberunde oder gleich **F8**.
3. In der ersten Runde prüft das Makro jeden Tischplatz und trägt Pflanzenfarben, Ventilator, Pumpe und Lampe im Tab *Tische* ein. Danach wartet es an Tisch 1 und läuft los, sobald etwas reif ist.

**Was es bringt**  
Du nimmst nichts auf und wählst keine Route. Das Makro prüft selbst, welche Tische du hast, lässt leere aus und trägt Pflanzenfarben, Ventilator, Pumpe und UV-Lampe ein. Es merkt sich, wann welcher Tisch reif ist, läuft also erst los, wenn es etwas zu ernten gibt, und nur so weit wie nötig.

**Wie es funktioniert**  
In der ersten Runde lernt es den Raum kennen: Das Makro geht zu jedem Tischplatz, schaut, ob dort der Hinweis „Harvest“ erscheint, und sieht dann ins Fenster des Tisches. Es läuft auf Wegen, die ein Mensch aufgenommen hat, denselben wie bei den fertigen Routen, und Kompass und Hinweise korrigieren jeden Schritt. Danach wartet es an Tisch 1. Es kennt den Raum mit 6 Tischen in zwei Reihen; stehen deine anders, nimm eine eigene Route auf. Den Blick in die Tische kannst du im Hauptfenster ausschalten, dann erntet das Makro sofort.

**Kann das Spiel es erkennen?**  
Ja, das kann es. Das Makro liest nicht den Speicher des Spiels, ändert keine Dateien und schleust nichts ein: Es macht Bildschirmfotos und drückt Tasten über Windows. Trotzdem kann ein Spiel künstliche Tastendrücke oder stundenlang gleiche Abläufe erkennen, und andere Spieler können dich melden. Das Bann-Risiko ist so hoch wie bei Routen, und niemand kann versprechen, dass es keins gibt.

Das ist eine experimentelle Version. Sie kann sich verlaufen oder irgendwo hängen bleiben, behalte sie also anfangs im Auge.

### Deine eigene Route

Schau zuerst im Tab *Routen* nach einer fertigen Route. Stehen deine Tische anders, nimm deine auf:

1. Stell dich an den ersten Tisch und drück **F4**.
2. Geh zu jedem weiteren Tisch und zum Tresor und drück jeweils **F4**.
3. Geh zurück zum ersten Tisch und drück **F3**.
4. Drück **F5**, um die Route zu testen, und dann **F8**, um sie zu starten.

**Was du nicht machst**

- **Nicht ernten** (E) – das macht das Makro selbst.
- **Weder Tresor noch Inventar öffnen** und keine Beutel verschieben – das macht das Makro an jedem Tresor.
- **Nicht auf die Pflanzen warten** – lauf die Route einfach einmal ab.

Warum? Beim Aufnehmen wird jede Mausbewegung als Kameradrehung gespeichert. Den Zeiger im Inventar zu bewegen würde die Route verschieben.

### Tasten

| Taste | Was sie macht |
|---|---|
| **F8** | **Start / Stopp.** Startet das Makro: Es wartet an Tisch 1, bis die Pflanze reif ist, erntet, läuft deine Route, legt die Beutel in den Tresor und fängt von vorn an. Noch einmal drücken stoppt, was gerade läuft – Arbeit, Routentest oder Aufnahme (eine so gestoppte Aufnahme wird nicht gespeichert). |
| **F5** | **Routentest.** Läuft die ganze Route ein paarmal ab, ohne auf die Pflanzen zu warten (Einstellung „Runden im Test“). Erntet nur, was reif ist, schreibt an jedem Halt ins Log, was es sieht, und endet mit einer Zusammenfassung. |
| **F4** | **Route aufnehmen / Punkt speichern.** Der erste Druck, an Tisch 1 mit sichtbarem Hinweis „Harvest“, startet die Aufnahme – du läufst, das Makro speichert die Bewegung. Danach drückst du es an jedem weiteren Tisch und am Tresor; das Makro erkennt am Hinweis, was davon es ist. |
| **F3** | **Aufnahme beenden.** Wenn du wieder an Tisch 1 bist, beendest und speicherst du damit die Route. Danach testet F5 sie und F8 startet die Arbeit. |
| **F7** | **Maus kalibrieren.** Misst deine Mausempfindlichkeit mit ein paar kleinen Kamerabewegungen am Kompass, damit die Drehungen stimmen. Bleib dabei stehen. Beim ersten Start passiert das von selbst. |
| **F6** | **Diagnose.** Schreibt ins Log, was das Makro gerade sieht – Hinweis, Inventar, Kompass, Beutel – und speichert debug_ramka.bmp und debug_kompas.bmp neben dem Programm. Praktisch, wenn etwas nicht klappt. |
| **F9** | **Beenden.** Schließt das Programm und lässt alle Tasten los, die es gehalten hat. |
| **E** | **Interagieren (ernten, Tresor öffnen).** Das Makro hält sie an einem Tisch, bis der Erntebalken voll ist (oder drückt sie einmal, wenn das Halten ausgeschaltet ist), und drückt sie, um den Tresor zu öffnen. |
| **Z** | **Alle paar Minuten gedrückt.** Wird alle paar Minuten gedrückt, immer in einem ruhigen Moment – beim Warten am Tisch, nie beim Ernten oder Laufen. Wie oft, stellst du in den Optionen ein (0 = aus). |
| **Esc** | **Inventar schließen.** Sind die Beutel im Tresor, drückt das Makro Esc, um das Inventar zu schließen, und geht zurück. |
| **Ctrl** | **Strg + Klick.** Das Makro hält Strg und klickt die Beutel an, damit sie sofort in den Tresor wandern. Beim Aufnehmen wird auch Ducken mit Strg gespeichert. |
| **W A S D**, **Shift**, **Space**, **C** | **Bewegung – mit der Route gespeichert.** Wenn du eine Route aufnimmst (F4), speichert das Makro diese Tasten und die Maus und spielt sie später 1:1 ab. Es läuft genau so, wie du gelaufen bist. |

**Tasten ändern:** im Programm unter *Optionen → Tasten* – die Makro-Tasten F3–F9 und die Spieltasten E und Z. **Sprache ändern:** *Optionen → Programm*. Beim ersten Start wird die Windows-Sprache genommen.

### Anonymer Zähler

Die Website zeigt, wie viele gerade ernten, an wie vielen Tischen, und wie viel CPU und Speicher das Programm im Schnitt braucht. Dafür sendet das Programm alle 10 Minuten (und beim Starten oder Stoppen): ob das Makro läuft, die Zahl der Tische auf der Route, die Zahl der Ernten, den durchschnittlichen CPU- und Speicherverbrauch und seine Version. Es benutzt eine Zufallszahl, die bei jedem Start neu erzeugt wird. Keine Namen, keine Konten, nichts aus dem Spiel; IP-Adressen werden nicht gespeichert. Damit niemand die Zahlen fälscht, behält der Server bis zu 3 Tage lang einen Hash aus Adresse und Datum. Abschalten: *Optionen → Programm → Anonymer Zähler*. Der Code des Servers liegt in [`worker/`](../../worker/worker.js).

## Fragen

**Ist das erlaubt?**  
In den meisten Online-Spielen nicht. Das Spielen zu automatisieren verstößt gegen die Regeln und kann zum Bann führen. Dieses Projekt zeigt, wie solche Werkzeuge funktionieren.

**Greift es ins Spiel ein oder liest es den Speicher?**  
Nein. Es macht ein Bild von einem Teil des Spielfensters und schaut auf die Pixel. Tasten und Maus laufen ganz normal über Windows.

**Es sieht den Hinweis oder den Kompass nicht.**  
Das Spiel muss sichtbar sein (Fenster oder randlos). Jede Auflösung geht, von 1280×720 bis 4K; 16:9 ist am sichersten, andere Formate werden angepasst. Overlays (Discord, FPS-Anzeige) dürfen weder die Bildmitte noch den Kompass verdecken. Drück F6, um zu sehen, was das Makro sieht; Details stehen in makro_harvest_log.txt.

**Windows warnt vor der .exe-Datei.**  
Die Datei ist nicht signiert, weil ein Zertifikat ein paar Hundert Dollar im Jahr kostet. Deshalb zeigt Windows beim ersten Mal ein blaues Fenster: Klick auf „Weitere Informationen“ → „Trotzdem ausführen“. Der Code ist offen, und zu jeder Version gibt es SHA-256-Prüfsummen. Du willst genau sehen, was läuft? Die .exe wird automatisch aus dem Code auf GitHub gebaut, und dort kannst du alles nachlesen.

**Woraus besteht das Fenster?**  
Es ist eine Seite in der Datei des Makros selbst, angezeigt von Microsoft Edge (oder Chrome) ohne Adressleiste. Sie funktioniert nur auf deinem PC, und nichts anderes kann das Makro darüber steuern.

<h2 id="support">☕ Unterstütze den Autor</h2>

Das Projekt ist kostenlos und wird von einer Person nach Feierabend gemacht. Wenn du es spannend fandest, hilft ein Kaffee. Danke! ♥

<p align="center">
  <a href="https://buycoffee.to/yasai"><img src="https://buycoffee.to/btn/buycoffeeto-btn-primary.svg" alt="buycoffee.to" height="40"></a>&nbsp;
  <a href="https://ko-fi.com/E1E411UW1V"><img src="https://storage.ko-fi.com/cdn/brandasset/v2/support_me_on_kofi_blue.png" alt="Ko-fi" height="40"></a>&nbsp;
  <a href="https://buymeacoffee.com/qvhowcvxc3"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="40"></a>
</p>

## Haftungsausschluss

Nur zu Lernzwecken. Die Nutzung in einem Online-Spiel verstößt gegen dessen Regeln und kann zum Bann führen. Der Autor rät nicht zur Nutzung und haftet nicht für Banns, verlorenen Fortschritt oder andere Folgen. Steht in keiner Verbindung zu Rob Run oder dessen Entwicklern. MIT-Lizenz.
