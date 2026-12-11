<p align="center"><img src="docs/img/icon.svg" width="104" alt=""></p>
<h1 align="center">Harvest Macro</h1>
<p align="center">A small Windows macro that waits for the plants on your Grow Tables, harvests them and moves the bags to your safe. It only reads the screen and presses keys, just like you would. It never touches the game itself.</p>
<p align="center"><a href="README.md" title="English"><img src="docs/flags/en.svg" width="24" alt="English"></a> <a href="docs/readme/README.pl.md" title="Polski"><img src="docs/flags/pl.svg" width="24" alt="Polski"></a></p>
<p align="center">
  <a href="https://github.com/Yasaiek/HarvestMacro-RobRun/releases/latest/download/Harvest_Macro.zip"><b>⬇ Download for Windows</b></a> &nbsp;·&nbsp;
  <a href="https://yasaiek.github.io/HarvestMacro-RobRun/"><b>🌐 Website</b></a> &nbsp;·&nbsp;
  <a href="https://github.com/Yasaiek/HarvestMacro-RobRun/issues/new">Report a bug</a> &nbsp;·&nbsp;
  <a href="#support">☕ Support</a>
</p>

> [!WARNING]
> **For educational purposes only.** This project shows how screen reading and input automation work in Python. Using macros like this in online games **is against most games' rules** and **can get your account banned**, sometimes permanently. The author does not encourage using it in a game and takes no responsibility for what happens to your account. If you run it, that is your own decision and your own risk.

<p align="center"><img src="docs/img/panel.png" alt="Harvest Macro window" width="560"></p>

## What it does

- **Waits for the harvest**: watches the "Harvest" prompt and acts only when the plant is ready.
- **Walks your route**: table → table → safe → back, as many tables and safes as you like.
- **Empties the bag**: opens the safe and Ctrl+clicks the bags into it.
- **Records your own route**: walk it once with F4, and it repeats the same steps.
- **Corrects itself**: checks the compass and the on-screen prompts after every leg, so the route doesn't drift.
- **Nothing to install**: plain Python, no extra packages. `START.bat` installs Python for you if it's missing.
- **English and Polish**: switch with the flags in the top-right corner of the window.
- **Updates itself**: at start it checks GitHub for a new release, verifies its SHA-256 and keeps the previous version as `.bak`. You can turn it off in the settings.

## How to start

1. **Download** `Harvest_Macro.zip` and unpack the whole folder.
2. **Run `START.bat`**. The first time, it may offer to install Python; press **Y** and wait a minute.
3. **In the game**, stand at your first table so the "Harvest" prompt shows.
4. **Press F8.** That's it.

If the game runs as administrator, right-click `START.bat` → *Run as administrator*.

### Record your route (do this first)

Everyone's tables stand in different places, so the macro has to see how you walk.

1. Stand at the first table and press **F4**.
2. Walk to every next table and to the safe, and press **F4** at each.
3. Walk back to the first table and press **F3**.
4. Press **F5** to test the route, then **F8** to run it.

### Keys

| Key | What it does |
|---|---|
| **F8** | start / stop |
| **F4** | record a route / save the next table or safe |
| **F3** | finish recording |
| **F5** | test the route |
| **F7** | mouse calibration |
| **F6** | diagnosis, when something doesn't work |
| **F9** | quit |

## Questions

**Is it allowed?**  
In most online games, no. Automating gameplay breaks their rules and can get the account banned. This repository is for learning how such tools work.

**Does it inject into the game or read its memory?**  
No. It takes a screenshot of part of the game window and looks at the pixels. Input goes through the normal Windows keyboard and mouse.

**It can't see the prompt / the compass.**  
The game must be visible (windowed or borderless) and 16:9, e.g. 1920×1080 or 1600×900. Overlays (Discord, FPS counters) must not cover the middle of the screen or the compass. Press F6 to see what the macro sees; details go to `makro_harvest_log.txt`.

**Which languages does it speak?**  
English and Polish. Click a flag in the top-right corner of the window; the first time it picks your Windows language.

<h2 id="support">☕ Support the author</h2>

This is free and made by one person after hours. If you found it interesting, a coffee helps. Thank you! ♥

<p align="center">
  <a href="https://buycoffee.to/yasai"><img src="https://buycoffee.to/btn/buycoffeeto-btn-primary.svg" alt="buycoffee.to" height="40"></a>&nbsp;
  <a href="https://ko-fi.com/E1E411UW1V"><img src="https://storage.ko-fi.com/cdn/brandasset/v2/support_me_on_kofi_blue.png" alt="Ko-fi" height="40"></a>&nbsp;
  <a href="https://buymeacoffee.com/qvhowcvxc3"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="40"></a>
</p>

## Disclaimer

This project is for educational purposes only. Using it in an online game breaks that game's rules and can get your account banned. The author does not encourage using it and is not responsible for any bans, lost progress or other consequences. Harvest Macro is not affiliated with any game or its developers. MIT licence.
