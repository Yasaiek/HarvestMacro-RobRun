# Changelog

## 1.9.2

- **Steps while waiting no longer push you away from the table**: The character slowly slid off its spot until the macro lost table 1 and ended up somewhere else. Now it compares the picture after every step and moves back to where it stood. If it cannot check that, it does not move at all.
- **A lost table no longer means hours of waiting**: When the frame of table 1 disappears, the macro looks for it right next to the spot and no longer walks forward. If it cannot find it for 5 minutes, it stops and says why.

## 1.9.1

- **The macro keeps harvesting even when the safe is full**: Turn on “Throw out of the bag too” under “Swap for pricier weed”. When the bag has no room for the next harvest, the macro throws the cheapest stacks out of it instead of stopping. It never throws out gold. It is off by default.
- **Swapping also works in a safe full of one color**: When almost the whole safe was gold, the macro could not read it and swapped nothing.

## 1.9.0

- **A full safe swaps in pricier weed**: Turn on “Swap for pricier weed” in Settings or in the safe window. When space runs out, the macro looks through the whole safe, throws out the cheapest stacks and puts in pricier ones from the bag. It is off by default, because what is thrown out is gone for good.
- **A small step while waiting**: While the macro waits at table 1, it takes a step every 2–7 minutes and goes straight back. It never does this while harvesting or walking. You can turn it off in Settings.
- **An open safe is always recognized**: Sometimes the macro stood in front of an open safe and said that it did not open. Now it also recognizes it by its title, and a large safe (T3) is set in the program by itself.

## 1.8.1

- **An empty table no longer stops automatic mode**: The macro closes the window of an empty table and moves on. Before, it left the window open, so the camera did not turn and it missed the safe.
- **The right direction in every room**: The macro reads from the compass how the room is turned and corrects its direction on the way, on routes too. Before, it could drift off in a room turned differently than in the recording.
- **Better at finding the safe**: When it does not see the safe right away, it looks around from a few spots and remembers where it found it. In automatic mode it does not look for the safe at all when there is nothing to put away.

## 1.8.0

- **A safe window like in the game**: Click the safe in the 3D room and a window with slots and bags opens: how many you have, which kinds and what they are worth.
- **Notifications on Discord**: Paste a webhook address in Settings and the program writes on your channel, in its own language. You also get a message when the macro stops by itself or the safe is almost full.
- **You choose what comes and when**: An update every few minutes, every lap, every table or after bags go into the safe. It shows what you tick: the value of the safe, how full it is in % or in numbers, laps, earnings and more.

## 1.7.5

- **The program no longer opens twice**: Click it a second time and the window you already have open comes up, even if it was minimized. Before, a second one opened and both reacted to the same keys.

## 1.7.4

- **Updating works with two windows open too**: When the program was open twice, the older window could not update and showed an error. Now it simply switches to the new version.

## 1.7.3

- **You can turn off checking the tables**: When you switch to automatic mode, a switch appears on the main screen. Turn it off and the macro harvests right away instead of looking into the tables.
- **It remembers earlier harvests**: After a restart, automatic mode knows when the tables were last harvested, on a route too, so it makes fewer trips for nothing.

## 1.7.2

- **Automatic mode no longer gets lost**: It now walks the same paths as the built-in routes instead of guessing from the icons. You start at table 1, just like with routes.
- **It waits instead of wandering**: It remembers when each table will be ready and sets off only when there is something to harvest.

## 1.7.1

- **A soft glow at the start spot**: The green glow at “Stand here” is round and soft. Before, its rectangular edge was showing.

## 1.7.0

- **Automatic mode (beta)**: The macro works without a route: it looks around the room, walks to the tables, checks the plants, fan, pump and lamp, harvests what is ready and puts it in the safe. Turn it on with the switch in the main window. This is an experimental version, and routes work as before.
- **Smooth camera moves**: In automatic mode the camera turns softly: it starts slowly, speeds up and slows down, without jerking.
- **A room like in the game**: The 3D room is drawn anew after the game: purple foil on the walls, pipes, stairs, mats and the table with tape.
- **A nicer plant while updating**: The plant grows smoothly from a sprout to flowers and stays sharp at any window size.

## 1.6.0

- **Rewritten in Rust**: The window, settings, routes and updates are written anew in Rust. The program starts several times faster and its file is half the size. The macro itself has not changed, and your settings and routes stay.
- **Tidy after an update**: Once the new version is running, the old .bak file is deleted and no longer takes up space.
- **One file**: The separate edition with the Python script (`makro_harvest.pyw` and the .zip) ends with 1.5.14. Put `HarvestMacro.exe` in the same folder and it takes over your settings and routes.

## 1.5.14

- **Direction after calibration**: After calibration the camera goes back exactly to where you were aiming, even if the game stutters meanwhile. Before, it could stay turned and the macro walked off at an angle. If the camera cannot be set, the macro stops and tells you what to do.
- **Table numbers**: The numbers are now the same everywhere: the right column from the top is 1, 2, 3 and the left one 4, 5, 6. This changed in the Tables tab, on the route thumbnails, in the 3D room and in the log.

## 1.5.13

- **More reliable calibration**: When the game stutters for a moment, the macro no longer saves a wrong sensitivity or keeps spinning the camera. One turn is now usually enough to check it, and a wrong value from the previous version fixes itself.
- **A plant grows while updating**: During an update a plant grows in the window and you can see the progress. The program no longer disappears halfway: the new version shows up in the same place.

## 1.5.12

- **Check for updates**: Settings, Program tab, now has a "Check for updates" button. You see right away whether you have the latest version.
- **No more "Only one table"**: That option is gone. The macro harvests every table on the chosen route.

## 1.5.11

- **The mini window stays on top**: The program now watches the mini window, so it is on top of the game also when it opens right at the start. Its button is bigger and there is a tip about it on the map.

## 1.5.10

- **The safe gets more tries**: If the game misses the E press, the macro keeps trying (up to 5 times) before it stops. It then also saves a screenshot, so you can see what went wrong.

## 1.5.9

- **Click outside to close**: You can now close the table and safe windows by clicking next to them, not only with ✕ or Esc. Changing plants and colours still keeps them open.

## 1.5.8

- **The safe matches the game**: After putting bags away, the macro checks what is really in the safe and recognises the T2 safe (Medium Safe) by itself. Every plant now shows the sum, e.g. 2 × $8k = $16k, and "~" appears only when something is a rough count.

## 1.5.7

- **Value straight from the game**: While putting bags into the safe, the macro reads the plants and amounts from your bag and, if needed, compares the bag's value before and after. The grey announcement bar no longer gets in the way.

## 1.5.6

- **A sharp icon**: The program's icon on the taskbar is no longer blurry.

## 1.5.5

- **The small window remembers its place**: Move the small window wherever you like. Next time it opens in the same place, on a second monitor too.

## 1.5.4

- **New ready-made routes**: All 6 ready-made routes are recorded again, with an exactly measured mouse sensitivity. The macro now lines up the camera at the start and after every lap, so it reaches the next tables.

## 1.5.3

- **Calibration first, then the route**: On the first F8 or F5 after you open the program, the macro makes a full camera turn, measures the mouse sensitivity and adapts the route to it. It no longer turns the wrong way after you change the game settings.
- **Snow no longer piles up**: Snow and leaves no longer settle on the tiles. Settings and the Look tab have a switch that turns off falling snow, rain and all other weather.

## 1.5.2

- **People counter only on the website**: The number of people harvesting right now is gone from the program window. You can check it on the website.

## 1.5.1

- **The table window stays open**: After you change a plant the window stays open; close it yourself with ✕ or Esc. On the map you can click the whole plant, not just the pot.

## 1.5.0

- **A normal .exe file**: HarvestMacro.exe runs with one click, without installing Python and without START.bat. It updates itself.
- **Every plant on its own**: One table can hold different colours, and spots can be empty. The value of the harvest and the safe is worked out from what really grows.
- **Quick changes on the map**: Click a table in the Preview to add or remove plants and change colours and upgrades. You can click the spots right on the 3D table.
- **Resetting the counters**: A Reset button next to the numbers at the top and a separate one next to the total earned.
- **My routes and ready-made ones apart**: Two tabs instead of one list. You can hide all ready-made routes at once.
- **A smoother character**: Almost three times as many frames of movement, soft turns and stops, and even frames in the background too.
- **Clearer names**: Instead of "to the safe" it now says "bags stored" and "value of the bags". Hover to see what each number means.
- **A clearer round clock**: No more red hand.
- **No more levels**: The level bar did nothing, so it is gone.

## 1.4.0

- **A completely new window**: Tabs on the left, a big 3D preview on the right. Animations are smooth and minimizing no longer stutters.
- **A character on the map**: It walks along with the macro, harvests and puts the bags into the safe. A glowing spot shows where to stand before the start.
- **12 themes and effects**: Every theme has its own colours, landscape and weather. Snow piles up on the tiles and you can sweep it with the mouse.
- **Christmas**: At Christmas Santa does the harvesting, there is a tree in the room and a sleigh behind the cursor. Turn it off in the Look tab.
- **Six ready-made routes**: From 1 to 6 tables, no recording needed. They can't be deleted, only hidden. You can have as many routes of your own as you like.
- **Timers above the tables**: They show how long until the harvest. Only a rough guide: the macro always waits for the prompt in the game. Pick digital ones or a round clock that fills up.
- **Upgrades and colours**: The fan, pump and UV lamp of each table change the map and the time on its timer. Plants can be green, purple or gold.
- **Safe T1, T2 and T3**: Pick the size of your safe and the window works out roughly how many packages are in it, what they are worth and how many cycles still fit.
- **How many people are harvesting**: The program and the website show how many people use the macro and how many tables they are harvesting. The counter is anonymous: a random number on every start, no names or accounts. Turn it off in Settings → Program.
- **What the program uses**: The performance settings show how much CPU and memory the macro takes now and on average.
- **Performance settings**: Full, light or everything off in one click. You can also turn off each effect separately and set how smooth the window is in the background.
- **Small window**: Just the 3D view with a caption: what the macro is doing and which key to press.
- **8 languages**: Polish, English, German, Spanish, French, Portuguese, Russian and Ukrainian.
- **Simpler settings**: Split into work, keys, app and advanced.
- **Routes and mouse sensitivity**: A route from someone else is converted to your sensitivity by itself.

## 1.2.2

- **A hint before recording**: You see right away that while recording you only walk and turn.

## 1.2.1

- **Clearer recording**: The app says what to record and what not to do.

## 1.2.0

- **Your own keys**: Change the macro keys and the ones used in the game.
- **Any resolution**: The game image is fitted to the window size.

## 1.1.0

- **Automatic updates**: The app downloads a new version by itself and verifies its checksum.
- **English and Polish**: The first start picks the Windows language.

## 1.0.0

- **First version**: Recording a route, harvesting and putting things into the safe.
