<p align="center"><img src="../img/icon.svg" width="104" alt=""></p>
<h1 align="center">Harvest Macro</h1>
<p align="center">Małe makro na Windowsa do gry Rob Run. Czeka, aż rośliny na stołach (Grow Table) urosną, zbiera je i przekłada woreczki do sejfu. Tylko patrzy na ekran i naciska klawisze – nie dotyka samej gry.</p>
<p align="center"><a href="../../README.md" title="English"><img src="../flags/en.svg" width="24" alt="English"></a> <a href="README.pl.md" title="Polski"><img src="../flags/pl.svg" width="24" alt="Polski"></a> <a href="README.de.md" title="Deutsch"><img src="../flags/de.svg" width="24" alt="Deutsch"></a> <a href="README.es.md" title="Español"><img src="../flags/es.svg" width="24" alt="Español"></a> <a href="README.fr.md" title="Français"><img src="../flags/fr.svg" width="24" alt="Français"></a> <a href="README.pt.md" title="Português"><img src="../flags/pt.svg" width="24" alt="Português"></a> <a href="README.ru.md" title="Русский"><img src="../flags/ru.svg" width="24" alt="Русский"></a> <a href="README.uk.md" title="Українська"><img src="../flags/uk.svg" width="24" alt="Українська"></a></p>
<p align="center">
  <a href="https://github.com/Yasaiek/HarvestMacro-RobRun/releases/latest"><b>⬇ Pobierz na Windowsa</b></a> &nbsp;·&nbsp;
  <a href="https://yasaiek.github.io/HarvestMacro-RobRun/?lang=pl"><b>🌐 Strona</b></a> &nbsp;·&nbsp;
  <a href="https://github.com/Yasaiek/HarvestMacro-RobRun/issues/new">Zgłoś błąd</a> &nbsp;·&nbsp;
  <a href="#support">☕ Wsparcie</a>
</p>

> [!WARNING]
> **Tylko w celach edukacyjnych.** Ten projekt pokazuje na przykładzie Rob Run, jak działa czytanie ekranu i automatyczne sterowanie klawiaturą i myszą. Używanie takich makr w grach online **jest zabronione przez regulaminy większości gier** i **może skończyć się banem**, nawet na stałe. Autor nie zachęca do używania go w grze i **nie odpowiada** za bany, utracony postęp ani żadne inne skutki. Jeśli go uruchamiasz, to Twoja decyzja i Twoje ryzyko.

<p align="center"><img src="../img/panel-pl.png" alt="Okno Harvest Macro" width="820"></p>

**Wypróbuj cały program w przeglądarce, bez instalowania: [yasaiek.github.io/HarvestMacro-RobRun](https://yasaiek.github.io/HarvestMacro-RobRun/?lang=pl#try)**

## Co robi

- **Czeka na zbiór**: patrzy na ramkę „Harvest” i rusza dopiero, gdy roślina jest gotowa.
- **Chodzi po Twojej trasie**: stół → stół → sejf → z powrotem, dowolna liczba stołów i sejfów.
- **Opróżnia plecak**: otwiera sejf i przekłada woreczki Ctrl+klikiem.
- **6 gotowych tras**, od 1 do 6 stołów. Możesz też nagrać własną: przejdź ją raz z F4, a makro będzie powtarzać te same kroki.
- **Tryb automatyczny (beta)**: bez wybierania i nagrywania trasy. Sprawdza, które stoły masz, odczytuje rośliny i ulepszenia, zbiera i odkłada do sejfu.
- **Wszystko widać w 3D**: pokój, postać, trasa, zegar nad każdym stołem (cyfrowy albo okrągły) i miejsce, w którym masz stanąć przed startem.
- **Twoje stoły**: klikasz stół na mapce i zmieniasz wiatrak, pompę wodną, lampę UV i każdą z 6 roślin osobno (zielona, fioletowa, złota albo puste miejsce). Zegary liczą czas według ulepszeń, od 60 do 40 minut.
- **Sejf jak w grze**: Kliknij sejf w pokoju 3D, a otworzy się okno z miejscami i woreczkami: ile masz którego rodzaju i ile to jest warte. Działa dla T1, T2 i T3, czyli 54, 108 i 162 miejsc.
- **Discord**: Wklej adres webhooka, a program będzie pisał na Twoim kanale, w swoim języku. Wybierasz, co ile i o czym: wartość sejfu, jego zapełnienie, okrążenia, zarobek. Da też znać, gdy makro samo się zatrzyma.
- **12 motywów, pogoda i efekty** albo wszystko wyłączone jednym kliknięciem (*Ustawienia → Wydajność*).
- **Małe okienko** na wierzchu gry: pokój w 3D, co się teraz dzieje i co wcisnąć.
- **Samo się poprawia**: po każdym odcinku sprawdza kompas i ramki na ekranie, żeby trasa się nie rozjeżdżała.
- **Nic do instalowania**: jeden plik `.exe`, bez Pythona.
- **8 języków**: polski, angielski, niemiecki, hiszpański, francuski, portugalski, rosyjski i ukraiński.
- **Sam się aktualizuje**: przy starcie sprawdza nowe wydanie na GitHubie, weryfikuje sumę SHA-256 i dopiero wtedy podmienia plik. Można to wyłączyć w ustawieniach.

## Jak zacząć

1. **Pobierz** `HarvestMacro.exe` i wrzuć do osobnego folderu: obok zapisują się ustawienia i trasy.
2. **Kliknij go dwa razy**. Plik nie ma podpisu, więc Windows może pokazać niebieskie okno: *Więcej informacji → Uruchom mimo to*.
3. **W grze** stań przy pierwszym stole, tak żeby było widać ramkę „Harvest”.
4. **Wciśnij F8.** Gotowe.

Gra działa jako administrator? Kliknij program prawym → *Uruchom jako administrator*.

**W czym to jest napisane?** Okno, ustawienia, trasy i aktualizacje są w Ruście (`src/`), a samo makro w Pythonie (`core/macro.py`, `core/auto.py`). Potrzebny mu Python jest już w środku pliku `.exe`. Każde wydanie buduje z tego kodu GitHub.

### Tryb automatyczny (beta)

W głównym oknie przełącz *Trasy* na *Automatyczny*. Nie trzeba niczego nagrywać:

1. Stań przy stole 1 i wyceluj w stół, aż pokaże się „Harvest”.
2. Wciśnij **F5**, żeby zrobić próbny obchód, albo od razu **F8**.
3. Na pierwszym okrążeniu makro sprawdza każde miejsce na stół i wpisuje kolory roślin, wiatrak, pompę i lampę w zakładce *Stoły*. Potem czeka przy stole 1 i rusza, gdy coś jest gotowe.

**Co daje**  
Niczego nie nagrywasz i nie wybierasz trasy. Makro samo sprawdza, które stoły masz, omija puste i samo wpisuje kolory roślin, wiatrak, pompę i lampę UV. Pamięta, kiedy który stół będzie gotowy, więc rusza dopiero wtedy, gdy jest co zbierać, i idzie tylko tak daleko, jak trzeba.

**Jak działa**  
Pierwsze okrążenie to rozpoznanie: makro podchodzi do każdego miejsca na stół i patrzy, czy jest tam ramka „Harvest”, a potem zagląda do okna stołu. Chodzi przejściami nagranymi przez człowieka, tymi samymi co w gotowych trasach, a kompas i ramki poprawiają każdy krok. Potem czeka przy stole 1. Zna pokój z 6 stołami w dwóch rzędach, przy innym ustawieniu nagraj własną trasę. Zaglądanie do stołów możesz wyłączyć w głównym oknie, wtedy makro od razu zbiera.

**Czy gra może to wykryć?**  
Może. Makro nie czyta pamięci gry, nie zmienia jej plików i niczego do niej nie wstrzykuje: robi zrzuty ekranu i naciska klawisze przez Windows. Gra może jednak rozpoznać sztuczne naciśnięcia albo wielogodzinne granie w kółko tak samo, a inni gracze mogą Cię zgłosić. Ryzyko bana jest takie jak przy trasach i nikt nie może obiecać, że go nie ma.

To wersja eksperymentalna. Może się zgubić albo zahaczyć o coś w pokoju, więc na początku miej ją na oku.

### Własna trasa

Najpierw wybierz gotową trasę w zakładce *Trasy*. Jeśli masz stoły ustawione inaczej, nagraj swoją:

1. Stań przy pierwszym stole i wciśnij **F4**.
2. Podejdź do każdego kolejnego stołu i do sejfu, przy każdym wciśnij **F4**.
3. Wróć do pierwszego stołu i wciśnij **F3**.
4. Wciśnij **F5**, żeby sprawdzić trasę, a potem **F8**.

**Przy nagrywaniu tylko chodzisz i się obracasz.** Nie zbierasz (E), nie otwierasz sejfu ani ekwipunku i nie przekładasz woreczków – makro robi to wszystko samo. Każdy ruch myszy zapisuje się jako obrót kamery, więc ruszanie kursorem w ekwipunku rozjechałoby trasę.

### Klawisze

| Klawisz | Co robi |
|---|---|
| **F8** | **Start / stop.** Czeka przy stole 1, aż roślina urośnie, zbiera, idzie Twoją trasą, przekłada woreczki do sejfu i zaczyna od nowa. Drugie naciśnięcie zatrzymuje to, co działa – pracę, test albo nagrywanie (tak przerwane nagranie się nie zapisuje). |
| **F5** | **Test trasy.** Przechodzi całą trasę kilka razy bez czekania na rośliny, zbiera tylko to, co gotowe, i pisze w dzienniku, co widzi przy każdym przystanku. |
| **F4** | **Nagraj trasę / zapisz punkt.** Przy stole 1 zaczyna nagrywanie (Ty chodzisz, makro zapisuje ruch); potem naciskasz go przy każdym kolejnym stole i przy sejfie. |
| **F3** | **Koniec nagrywania** po powrocie do stołu 1. |
| **F7** | **Kalibracja myszy** na kompasie, żeby obroty były dokładne. Stój w miejscu. |
| **F6** | **Diagnoza:** pisze w dzienniku, co makro widzi, i zapisuje obok programu obrazki do sprawdzenia. |
| **F9** | **Wyjście.** |
| **E** | W grze: trzymany przy stole do zbioru, naciskany do otwarcia sejfu. |
| **Z** | W grze: naciskany co kilka minut w spokojnej chwili (0 = wyłączone). |
| **Esc**, **Ctrl** | W grze: Ctrl+klik przenosi woreczki do sejfu, Esc zamyka ekwipunek. |
| **W A S D**, **Shift**, **Spacja**, **C**, **Ctrl** | Zapisywane z Twoją trasą przy nagrywaniu i odtwarzane 1:1. |

**Klawisze możesz zmienić:** w programie *Ustawienia → Klawisze → Zmień…* – klawisze makra F3–F9 i klawisze gry E i Z.

### Anonimowy licznik

Strona pokazuje, ile osób teraz zbiera, na ilu stołach i ile średnio procesora i pamięci zużywa program. W tym celu program co 10 minut (oraz przy starcie i zatrzymaniu) wysyła: czy makro pracuje, liczbę stołów na trasie, liczbę zbiorów, średnie zużycie procesora i pamięci oraz swoją wersję. Używa losowego numeru, tworzonego od nowa przy każdym uruchomieniu. Żadnych nazw, kont ani niczego z gry; adresy IP nie są zapisywane; żeby nikt nie nabijał liczb, serwer trzyma do 3 dni skrót adresu i daty. Wyłączysz go w *Ustawienia → Program → Anonimowy licznik*. Kod serwera jest w [`worker/`](../../worker/worker.js).

## Pytania

**Czy to dozwolone?**  
W większości gier online nie. Automatyzowanie gry łamie regulamin i może skończyć się banem konta. To repozytorium służy do nauki, jak takie narzędzia działają.

**Czy wpina się w grę albo czyta jej pamięć?**  
Nie. Robi zrzut fragmentu okna gry i patrzy na piksele. Klawisze i mysz idą zwykłą drogą przez Windowsa.

**Nie widzi ramki / kompasu.**  
Gra musi być widoczna (w oknie albo pełny ekran bez ramki). Działa w każdej rozdzielczości – 1280×720, 1920×1080, 2560×1440, 4K; najpewniej w proporcjach 16:9, inne (16:10, 21:9) makro dopasowuje. Nakładki (Discord, licznik FPS) nie mogą zasłaniać środka ekranu ani kompasu. Wciśnij F6, żeby zobaczyć, co widzi makro; szczegóły trafiają do `makro_harvest_log.txt`.

<h2 id="support">☕ Wesprzyj autora</h2>

Projekt jest darmowy i robiony przez jedną osobę po godzinach. Jeśli Ci się przydał, kawa bardzo pomaga. Dzięki! ♥

<p align="center">
  <a href="https://buycoffee.to/yasai"><img src="https://buycoffee.to/btn/buycoffeeto-btn-primary.svg" alt="buycoffee.to" height="40"></a>&nbsp;
  <a href="https://ko-fi.com/E1E411UW1V"><img src="https://storage.ko-fi.com/cdn/brandasset/v2/support_me_on_kofi_blue.png" alt="Ko-fi" height="40"></a>&nbsp;
  <a href="https://buymeacoffee.com/qvhowcvxc3"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="40"></a>
</p>

## Zastrzeżenie

Projekt powstał wyłącznie w celach edukacyjnych. Używanie go w grze online łamie jej regulamin i może skończyć się banem. Autor nie zachęca do jego używania i nie odpowiada za bany, utracone postępy ani inne skutki. Harvest Macro nie jest powiązane z Rob Run ani twórcami tej gry. Licencja MIT.
