<p align="center"><img src="docs/img/icon.svg" width="104" alt=""></p>
<h1 align="center">Harvest Macro</h1>
<p align="center">A small Windows macro for Rob Run. It waits for the plants on your Grow Tables, harvests them and moves the bags to your safe. It only reads the screen and presses keys – it never touches the game itself.</p>
<p align="center"><a href="README.md" title="English"><img src="docs/flags/en.svg" width="24" alt="English"></a> <a href="docs/readme/README.pl.md" title="Polski"><img src="docs/flags/pl.svg" width="24" alt="Polski"></a> <a href="docs/readme/README.de.md" title="Deutsch"><img src="docs/flags/de.svg" width="24" alt="Deutsch"></a> <a href="docs/readme/README.es.md" title="Español"><img src="docs/flags/es.svg" width="24" alt="Español"></a> <a href="docs/readme/README.fr.md" title="Français"><img src="docs/flags/fr.svg" width="24" alt="Français"></a> <a href="docs/readme/README.pt.md" title="Português"><img src="docs/flags/pt.svg" width="24" alt="Português"></a> <a href="docs/readme/README.ru.md" title="Русский"><img src="docs/flags/ru.svg" width="24" alt="Русский"></a> <a href="docs/readme/README.uk.md" title="Українська"><img src="docs/flags/uk.svg" width="24" alt="Українська"></a></p>
<p align="center">
  <a href="https://github.com/Yasaiek/HarvestMacro-RobRun/releases/latest"><b>⬇ Download for Windows</b></a> &nbsp;·&nbsp;
  <a href="https://yasaiek.github.io/HarvestMacro-RobRun/"><b>🌐 Website</b></a> &nbsp;·&nbsp;
  <a href="https://github.com/Yasaiek/HarvestMacro-RobRun/issues/new">Report a bug</a> &nbsp;·&nbsp;
  <a href="#support">☕ Support</a>
</p>

> [!WARNING]
> **For educational purposes only.** This project shows how screen reading and input automation work, with Rob Run as the example. Using macros like this in online games **is against most games' rules** and **can get your account banned**, sometimes for good. The author does not encourage using it in a game and **takes no responsibility** for bans, lost progress or any other consequences. If you run it, it is your decision and your risk.

<p align="center"><img src="docs/img/panel.png" alt="Harvest Macro window" width="820"></p>

**Try the whole program in your browser, without installing it: [yasaiek.github.io/HarvestMacro-RobRun](https://yasaiek.github.io/HarvestMacro-RobRun/#try)**

## What it does

- **Waits for the harvest**: watches the "Harvest" prompt and acts only when the plant is ready.
- **Walks your route**: table → table → safe → back, as many tables and safes as you like.
- **Empties the bag**: opens the safe and Ctrl+clicks the bags into it.
- **6 ready-made routes**, for 1 to 6 tables. Or record your own: walk it once with F4, and it repeats the same steps.
- **Automatic mode (beta)**: no route to pick or record. It checks which tables you have, reads the plants and upgrades, harvests and fills the safe.
- **Shows everything in 3D**: your room, the character, the route, a clock above every table (digital or round) and where to stand before you start.
- **Your tables**: click a table on the map to change its fan, water pump and UV lamp, and each of its 6 plants on its own (green, purple, gold or empty). The clocks follow the upgrades, from 60 down to 40 minutes.
- **Safe like in the game**: Click the safe in the 3D room and a window opens with its slots and bags: how many of each kind and what they are worth. Works for T1, T2 and T3, with 54, 108 or 162 slots.
- **Discord**: Paste a webhook address and the program writes on your channel, in its own language. You choose how often and what: the value of the safe, how full it is, laps, earnings. It also tells you when the macro stops by itself.
- **12 themes, weather and effects**, or everything off in one click (*Settings → Performance*).
- **A small window** that stays on top of the game: the 3D room, what is happening now and which key to press.
- **Corrects itself**: checks the compass and the on-screen prompts after every leg, so the route doesn't drift.
- **Nothing to install**: one `.exe` file, no Python needed.
- **8 languages**: English, Polish, German, Spanish, French, Portuguese, Russian and Ukrainian.
- **Updates itself**: at start it checks GitHub for a new release, verifies its SHA-256, and only then replaces itself. You can turn it off in the settings.

## How to start

1. **Download** `HarvestMacro.exe` and put it in its own folder: settings and routes are kept next to it.
2. **Double-click it**. The file is not signed, so Windows may show a blue window: *More info → Run anyway*.
3. **In the game**, stand at your first table so the "Harvest" prompt shows.
4. **Press F8.** That's it.

If the game runs as administrator, right-click the program → *Run as administrator*.

**What is it written in?** The window, settings, routes and updates are in Rust (`src/`); the macro itself is in Python (`core/macro.py`, `core/auto.py`), and the Python it needs is inside the `.exe`. GitHub builds every release from this code.

### Automatic mode (beta)

In the main window, switch from *Routes* to *Automatic*. There is nothing to record:

1. Stand at table 1 and aim at the table until “Harvest” shows up.
2. Press **F5** for a trial round, or go straight to **F8**.
3. On the first lap the macro checks every table spot and fills in the plant colours, fan, pump and lamp in the *Tables* tab. Then it waits at table 1 and sets off when something is ready.

**What you get**  
You don't record anything or pick a route. The macro checks which tables you have, skips the empty ones and fills in the plant colours, fan, pump and UV lamp by itself. It remembers when each table will be ready, so it sets off only when there is something to harvest and goes only as far as it has to.

**How it works**  
The first lap is for getting to know the room: the macro walks up to every table spot, checks for the “Harvest” prompt and looks into the table’s window. It walks on paths recorded by a person, the same ones the built-in routes use, and the compass and the prompts correct every step. Then it waits at table 1. It knows the room with 6 tables in two rows; if yours stand differently, record your own route. You can turn off looking into the tables in the main window; the macro then harvests right away.

**Can the game detect it?**  
Yes, it can. The macro doesn't read the game's memory, change its files or inject anything: it takes screenshots and presses keys through Windows. Still, a game can recognise simulated key presses or many hours of the same loop, and other players can report you. The ban risk is the same as with routes, and nobody can promise there is none.

This is an experimental version. It can get lost or snag on something in the room, so keep an eye on it at first.

### Your own route

Pick a ready-made route in the *Routes* tab first. If your tables stand differently, record yours:

1. Stand at the first table and press **F4**.
2. Walk to every next table and to the safe, and press **F4** at each.
3. Walk back to the first table and press **F3**.
4. Press **F5** to test the route, then **F8** to run it.

**While recording, just walk and turn.** Don't harvest (E), don't open the safe or the inventory and don't move the bags – the macro does all that itself. Every mouse movement is saved as a camera turn, so moving the cursor in the inventory would make the route drift.

### Keys

| Key | What it does |
|---|---|
| **F8** | **Start / stop.** Waits at table 1 until the plant is ready, harvests, walks your route, puts the bags into the safe and starts again. Pressed again, it stops whatever is running – the work, the test or a recording (a recording stopped like this isn't saved). |
| **F5** | **Route test.** Walks the whole route a few times without waiting for the plants, harvests only what is ready and writes in the log what it sees at every stop. |
| **F4** | **Record a route / save a point.** At table 1 it starts recording (you walk, the macro saves the movement); then press it at every next table and at the safe. |
| **F3** | **Finish recording** once you're back at table 1. |
| **F7** | **Mouse calibration** on the compass, so turns are exact. Stand still. |
| **F6** | **Diagnosis:** writes in the log what the macro sees and saves debug pictures next to the program. |
| **F9** | **Quit.** |
| **E** | In the game: held at a table to harvest, pressed to open the safe. |
| **Z** | In the game: pressed every few minutes at a calm moment (0 = off). |
| **Esc**, **Ctrl** | In the game: Ctrl+click moves the bags into the safe, Esc closes the inventory. |
| **W A S D**, **Shift**, **Space**, **C**, **Ctrl** | Saved with your route while recording and played back 1:1. |

**You can change the keys:** in the program, *Settings → Keys → Change…* – the macro keys F3–F9 and the game keys E and Z.

### Anonymous counter

The website shows how many people are harvesting right now, on how many tables, and how much CPU and memory the program uses on average. For that, the program sends every 10 minutes (and when you start or stop): whether the macro is running, the number of tables on the route, the number of harvests, its average CPU and memory use, and its version. It uses a random number made up anew at every start. No names, accounts or anything from the game; IP addresses are not stored; to stop anyone from faking the numbers, the server keeps a hash of the address and date for up to 3 days. Turn it off in *Settings → Program → Anonymous counter*. The server's code is in [`worker/`](worker/worker.js).

## Questions

**Is it allowed?**  
In most online games, no. Automating gameplay breaks their rules and can get the account banned. This repository is for learning how such tools work.

**Does it inject into the game or read its memory?**  
No. It takes a screenshot of part of the game window and looks at the pixels. Input goes through the normal Windows keyboard and mouse.

**It can't see the prompt / the compass.**  
The game must be visible (windowed or borderless). Any resolution works – 1280×720, 1920×1080, 2560×1440, 4K; 16:9 is the safest, other shapes (16:10, 21:9) are adapted. Overlays (Discord, FPS counters) must not cover the middle of the screen or the compass. Press F6 to see what the macro sees; details go to `makro_harvest_log.txt`.

**Which languages does it speak?**  
English, Polish, German, Spanish, French, Portuguese, Russian and Ukrainian: *Settings → Program → Language*. The first time it picks your Windows language.

**What is the window made of?**  
It is a page inside the macro's own file, shown by Microsoft Edge (or Chrome) without the address bar. It works only on your PC, and nothing else can control the macro through it.

<h2 id="support">☕ Support the author</h2>

This is free and made by one person after hours. If you found it interesting, a coffee helps. Thank you! ♥

<p align="center">
  <a href="https://buycoffee.to/yasai"><img src="https://buycoffee.to/btn/buycoffeeto-btn-primary.svg" alt="buycoffee.to" height="40"></a>&nbsp;
  <a href="https://ko-fi.com/E1E411UW1V"><img src="https://storage.ko-fi.com/cdn/brandasset/v2/support_me_on_kofi_blue.png" alt="Ko-fi" height="40"></a>&nbsp;
  <a href="https://buymeacoffee.com/qvhowcvxc3"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="40"></a>
</p>

## Disclaimer

This project is for educational purposes only. Using it in an online game breaks that game's rules and can get your account banned. The author does not encourage using it and is not responsible for any bans, lost progress or other consequences. Harvest Macro is not affiliated with Rob Run or its developers. MIT licence.
