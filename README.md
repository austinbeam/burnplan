# Burnplan

Fuel tank switching planner and in-flight tracker for piston aircraft with more than one tank.

Open it at https://austinbeam.github.io/burnplan/. It runs in your phone's browser, installs like an app and works with no signal.

| Set up | Plan | Fly | Fuel check |
| --- | --- | --- | --- |
| ![Flight setup](docs/img/setup.png) | ![Tank switching plan](docs/img/plan.png) | ![Fly page in flight](docs/img/fly.png) | ![Engine monitor fuel check](docs/img/check.png) |

*Screenshots use sample data: tail N12345, a made-up route from KAAA to KBBB.*

## What it does

- **Plan**: type in ForeFlight's ETE and total fuel. Burnplan builds a tank switching plan with the longest legs that keep every tank above its floor, keep the sides within the imbalance limit and land with your reserve.
- **Fly**: shows the live tank levels, the next planned switch and when it's due. You record what actually happens (switches, climbs, descents, engine monitor readings, new ETEs) and the estimate and plan follow along.
- **Fuel**: records fuelings tank by tank from the pump readings (or just the total, if you weren't there), and fills in the next flight's starting fuel.
- **Log**: keeps every flight with its plan next to what really happened, so you can see how your planning compares over time.

Burnplan is a planning aid, not an approved fuel management system. Always check the aircraft's gauges, engine monitor and POH.

## Install on your phone

1. Open the link above in Chrome (Android) or Safari (iPhone).
2. Chrome: **⋮ → Add to Home screen** (or **Install app**). Safari: **Share → Add to Home Screen**.
3. Open it once while you have a connection. After that it works offline.

Updates download on their own the next time you open the app with a connection. The version number is at the bottom of Settings.

## First time: add your aircraft

On first open Burnplan asks for your aircraft.

1. Pick the **type**. Built-in types include the PA-32 (mains and tips), Cessna 172, 182, 206H and 210, PA-28 Warrior, Archer and Arrow, Saratoga, A36 Bonanza (with or without pumped tip tanks), SR22 and M20J.
2. Enter the **tail number**.
3. Confirm the **cruise fuel burn** (gph). It's prefilled from the type. Change it if your airplane burns differently.

The type gives the tanks, burn profile and rules. You can change any of them for your own tail later: tap the tail under **Settings → Your aircraft**. If your type isn't listed, copy a similar one under **Settings → Aircraft types** to make your own, or tap **Request an aircraft type**.

## Plan a flight

1. On **Plan**, pick the aircraft and enter From and To.
2. From ForeFlight, enter the **ETE** (takeoff to landing) and the **total fuel** (including taxi).
3. Check the starting fuel in each tank. It's filled in from your last fueling or last flight.
4. Optionally open **Burn profile** to adjust taxi, climb, descent or cruise gph, or **Reserve & alternate** to change the reserve or add an alternate. Each shows a one-line summary when folded.
5. Tap **Build plan** at the bottom. The bar above it shows the block time, burn and what you'll land with.

The plan shows each leg: which tank, when it runs, how long, fuel burned, what's left in the tank, and the left/right imbalance. The colored bar shows the whole flight at a glance.

Tap any leg to edit it: change the tank, the minutes, or the gallons the tank should have left after it (**Gal after**), and the other is calculated. The same sheet has **Keep legs 1–N, rebuild the rest**, to lock in the plan through that leg and rebalance everything after it, and **Delete leg**. Broken rules are flagged in orange or red, but never blocked; you're the pilot. **Regenerate** goes back to a fresh plan.

### Fill in a flight from a link

Instead of typing the ForeFlight numbers, you can open a link that fills in Setup for you. Tap the link on your phone, Burnplan opens with From, To, ETE and total fuel filled in, and you check them and tap **Build plan**.

```
https://austinbeam.github.io/burnplan/#import?from=KAAA&to=KBBB&ete=3:57&fuel=58.0&tail=N12345
```

| Part | What to put | From ForeFlight |
|---|---|---|
| `from` | Departure airport | Departure |
| `to` | Destination airport | Destination |
| `ete` | ETE, takeoff to landing, as `h:mm` or minutes | Flight time (ETE) |
| `fuel` | Total fuel in gallons, including taxi | Total fuel (fuel to destination plus taxi, no reserve) |
| `tail` | Tail number (optional) | Aircraft |

Every part is optional, but a link without `ete` leaves the ETE for you to type. Burnplan tells you what was filled in and what was missing.

**What a link never does**

- It never builds a plan. You always check it and tap **Build plan**.
- It never changes a flight in progress. If one is active, Burnplan says so and does nothing. Tap the link again after you shut down.
- If you already have a planned flight to a different place, Burnplan asks before replacing it, and the old one stays in the Log.
- It never sets a cruise burn. Setup works out the plan from the total fuel just as if you typed it in.
- If `tail` doesn't match one of your aircraft, the aircraft already picked in Setup is used, and Burnplan says so.

**Your data stays on your phone.** Everything after the `#` is read by the app on your phone and is never sent to any server, so a link is as private as typing the numbers.

**Ways to make a link**

- **By hand:** copy the example above and change the values from your ForeFlight Navlog. Save it as a bookmark or a note if you fly the same trip often.
- **With an assistant that can read ForeFlight:** if you use Claude with the ForeFlight connector, ask it to "make a Burnplan link for my next flight" and give it the format above. It reads the flight from ForeFlight and sends you the link. You can also have it add the link to a daily flight brief.
- **Anything else that can make a web link,** such as a spreadsheet or a shortcut, works the same way.

### How the plan is built

- **Floor**: no tank is planned below its floor (4 gal by default).
- **Balance**: the sides are burned evenly and kept within the imbalance limit (15 gal on the PA-32).
- **Long legs**: legs are made as long as the rules allow, so you switch as rarely as possible.
- **Reserve**: you land with at least the reserve (60 minutes at cruise burn by default) plus any alternate fuel.
- **Timeline**: taxi, climb, cruise, descent, then taxi-in. ForeFlight's fuel includes taxi, and Burnplan works out the cruise burn so the total matches. Taxi-in is added on top.

On types with a BOTH selector position (the 172, 182 and 206H) the plan runs on Both, and Both appears as a choice in the tank pickers.

### Pumped tip tanks

On a type whose tips are pumped into the mains (the **A36 Bonanza + pumped tip tanks**), the tips are never on the fuel selector and never a plan leg. The plan burns the mains down to the point where the pumps should go on, and shows that time as a "Tip pumps on" line under the leg it falls in. On the Fly page a **tip pumps** card shows when to turn them on, and while they run, how much is left and when to turn them off. You get an alert at both times. Tap **Pumps on** / **Pumps off** (or tap a tip gauge) to log it; like every entry, you can backdate it.

Under **Settings → Your aircraft** (tap the tail), **Tip pumps** chooses when you're reminded to turn them on:

- **Main has room** (default): when each main has room for the whole tip, plus 1 gal.
- **Main level**: when the main is down to a level you pick (above the floor).
- **Timer time**: at a flight timer reading, or earlier if the mains would reach the floor first.

And whether both tips go on together (default) or each side on its own, plus the pump rate (15 gph per pump by default). If a main would fill before its tip is empty, the plan says so, the alert tells you to turn that pump off, and the rest is planned for later. Fuel still in a tip that isn't planned to be pumped doesn't count as landing fuel.

## In flight

Tap **Start flight** on the Plan page. Enter the flight timer reading (h:mm:ss, colons are added for you). By default the timer reads 0:00:00 at **takeoff**, like a GTX 345. You can change that to engine start in **Settings → Flight timer**.

The **Fly** page shows:

- at the top, the next planned switch with a big countdown, and alerts 2 minutes before and at the switch (the screen stays on). When a switch is due the card turns amber,
- the tanks with live estimated levels, the floor as a dashed line, and the total, left/right and imbalance in the middle,
- the current burn rate and fuel used (tap it to **Set burn**), and what you'll land with (tap it to **Update ETE**),
- the switches still to come.

The buttons you need most sit at the bottom, in reach of your thumb: a big **Record switch** button and a row that changes with the phase of flight (Climb, Descend, GI 275, ETE in cruise; Level off and Landed in the descent; Shut down after landing). **More** holds everything else: log gauges, set burn, notes, mark a tank done, another moment, route, GPS touchdown, time zone, edit history, end flight and undo start.

Record things as they happen. Every entry asks for the time it happened, so you can catch up later if you're busy.

| Button | Use it when |
| --- | --- |
| **Record switch** (or tap a tank) | You switch tanks. |
| **Pumps on** / **Pumps off** (or tap a tip) | You turn the tip pumps on or off (pumped tip tanks only). |
| **Climb** / **Level off** | You start or finish a climb. Climbs are flown on one tank. |
| **Descend** / **Level off** | You start a descent, including stepped descents with their own burn rates. |
| **GI 275** | You read fuel used from the engine monitor (see below). |
| **Set burn** | You lean or change power and want a new cruise gph. |
| **Update ETE** | ForeFlight's ETE changes, or you divert to a fuel stop. |
| **Log gauges** (under the tanks, or More) | You want to note the panel gauge readings (for calibration only). |
| **Mark tank done** (More, or the Plan page) | A tank is done for this flight; rebuilds leave it where it is. |
| **Landed**, **Shut down** / **End flight** | You land, then shut down. |

### Touchdown time from GPS

If you tap **Landed** after you've taxied in, Burnplan can find your actual touchdown time for you. Tap **Turn on GPS** on the Fly page once, or turn it on in **Settings → Touchdown from GPS**, and allow location when the phone asks.

- About 30 minutes before your expected landing, or once you tap **Descend**, Burnplan starts watching the phone's GPS groundspeed.
- When you slow from flying speed to taxi speed and stay there, the Fly page shows **Touchdown from GPS** with the time.
- Tap **Log landing**. The Landed sheet starts from that time, and you check it and save. Nothing is logged until you save.
- Keep Burnplan open on the Fly page during the approach. Android stops GPS for apps in the background, and the screen stays on while the Fly page is showing.
- Your location is only used on the phone. It is never sent anywhere or saved.

### Engine monitor fuel checks

The engine monitor's "fuel used" figure is treated as correct. Any difference from Burnplan's estimate goes **to climb first** (the least certain part of the estimate), and only what's left is spread over the rest of the flight. If you also type in the current fuel flow, that becomes the cruise burn from then on. You can rebuild the rest of the plan with the corrected levels in the same step.

### Cruise burn is never guessed

Burnplan only changes your cruise burn when you tell it to: with **Set burn**, a fuel flow typed into a fuel check, or a gph typed into **Update ETE**. It never works a burn rate out of fuel used or ForeFlight's fuel figures.

### Viewing another moment

Tap the big timer at the top of the Fly page (or **More → Another moment**) and type a time to see the tanks at that moment. The timer turns amber while you're not live. Alerts still run on real time, and **Go live** returns to now. **Clock** / **Timer** under it switches between the flight timer and clock time.

## Fuel tab

Record a fueling at the pump: top off, specific amounts, or tips full with the mains to the tabs. Enter the **cumulative** pump reading after each tank, in the order you fill them, and Burnplan works out each tank. The next flight starts with those levels. Optional gauge readings help you learn how your gauges read; they never change any calculation.

If you weren't there to see each tank filled, switch to **Total only** and type the total gallons added. If you were told what one or two tanks took, enter those too: they get their own comparison, and the rest of the total is compared with the other tanks together. On a top-off or tabs fill, each tank is set to its target, and Burnplan compares the total with what it calculated the tanks needed. That difference, and its share of the calculated burn since the last fueling, shows how close your burn estimate is. It's for your information only: Burnplan never changes your cruise burn from it. With specific amounts, the total is only checked against what you asked for.

## Log

Every flight is kept with its plan, every plan change and every recorded event. Open a flight to see the plan beside what actually happened, edit its history, or export it. Ended flights can be reactivated if you ended them too early. Forgot From or To? Tap the route at the top of the Fly page or a logged flight (or **Set route** when one is missing) to set or fix it; it never changes any entry.

## Your data

Everything stays on your phone unless you export it or tap a Send button. There's no account, no server and no analytics. GPS touchdown detection reads location only on the phone and doesn't keep it.

- **Settings → Backup → Export backup** saves a file with all your flights, aircraft and settings. Keep a copy, or use it to move to a new phone.
- **Import** reads a backup, flight, tail or type file. Imports are merged and never delete anything.
- Clearing your browser's site data deletes everything, so export a backup first.

### Send fuel used to airworthy

[airworthy](https://github.com/austinbeam/airworthy) is a separate, self-hosted tracker for an airplane's maintenance and logbooks. If you run it, enter its address under **Settings → airworthy**. A finished flight in the Log then has a **Send** button, and the Log page has one for every flight you haven't sent yet.

- The button is a link. It opens airworthy with the tail, date, airports, gallons used and engine time filled in, and you tap **Save** there.
- Those numbers are in the link after the `#`, so they go only to the address you entered. Burnplan never sends anything by itself.
- Your phone has to be able to reach airworthy, for example on your home Wi-Fi. Flights wait in the Log until you send them.
- Sending a flight again after a correction replaces the old number.

## Guide in the app

This page is built into the app, so it's there offline too. Open it from **Guide** at the top of the Plan page.

## For developers

No build step and no dependencies: plain JavaScript modules and a service worker.

```
python3 -m http.server          # then open http://localhost:8000
node --test test/planner.test.mjs   # planner tests
test/ui/run.sh                      # planner tests plus the Playwright UI scripts
python3 docs/shots.py               # regenerate the README screenshots (sample data)
```

- `js/planner.js` is the planning and estimation logic (no DOM, unit tested). `js/app.js` is the UI, `js/store.js` the on-device storage, `js/types.js` the built-in aircraft types.
- Pushing to `main` runs the tests and deploys to GitHub Pages.
- When you change app files, bump `APP_VERSION` in `js/app.js` and `VERSION` in `sw.js` so installed copies update.
- This repo is public. Use sample data (like tail N12345) in tests, docs and screenshots, never a real registration.

`CLAUDE.md` has the full set of design rules and the data model.
