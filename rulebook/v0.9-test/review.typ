#set page(paper: "us-letter", margin: (x: 0.55in, top: 0.45in, bottom: 0.4in))
#set text(font: "Crimson Text", size: 10pt, fill: rgb("#1a1209"))
#set par(leading: 0.46em, spacing: 0.6em)
#set list(body-indent: 4pt, spacing: 0.5em)
#let hd(t, x: none) = block(above: 0.85em, below: 0.45em, [#text(size: 12.5pt, weight: "bold", fill: rgb("#8b1a1a"), t) #x])
#let tag(t, c) = box(fill: c, inset: (x: 3pt, y: 0pt), outset: (y: 2pt), radius: 2pt, text(size: 7.5pt, fill: white, weight: "bold", t))
#let sim = tag("SIMULATED", rgb("#2b5d8a")); #let slc = tag("SLICED", rgb("#3b7a3b")); #let op = tag("OPINION", rgb("#8a6f45"))
#let tb(cols, ..c) = table(columns: cols, inset: (x: 4pt, y: 2.4pt), stroke: 0.4pt + rgb("#c4a87a"), fill: (x, y) => if y == 0 { rgb("#3c2415") } else if calc.even(y) { rgb("#faf3e0") }, ..c)
#let th(..x) = x.pos().map(t => text(fill: white, weight: "bold", t))
#text(size: 18pt, weight: "bold")[v0.9 review]
#v(-4pt) #line(length: 100%, stroke: 0.8pt + rgb("#a8801a"))
Every number here is either from the simulator #sim or from OrcaSlicer #slc. The rest is my opinion #op. Nobody has played v0.9 yet, and the simulator can't tell you if it's fun.

#hd(x: [#op])[How v0.8 plays]
- *Fun:* pushing real ships around, lining up a shot, pressing the cannon, and pulling a piece off someone's ship.
- *Drags:* waiting, mostly. Each player moves a whole fleet, so with four players I estimate you wait nearly 5 minutes between turns. After first contact there's no reason to go anywhere, since a hit scores for good from where you sit.
- *Confusing:* Dead in the Water, boarding, capturing, scuttling, giving prizes back, collecting from a distance, waiting a turn to raise a flag, and six kinds of coin. A dead ship is no fun either. You wait your turn to maybe shoot, then sink.

#hd[What to change]
*Salvage* is the big one. A fitting you shoot off floats where the ball stopped, and the first ship to touch it takes it. The gunfight now leaves points scattered over the table and everyone has to sail for them, including people who weren't in the fight. It needs no new parts. The rest of v0.9 is mostly removal.
#tb((auto, 1fr, 1fr), ..th([Rule], [Why], [With it taken out of v0.9 #text(weight: "regular")[(2 players / 4 players)]]),
  [Salvage], [Reason to sail, and hits aren't safe points], [Ships sail 39″ / 29″ instead of 58″ / 39″. Islands change hands a third as often],
  [One ship at a time], [Less waiting], [Wait between goes is 91 s / 280 s instead of 37 s / 104 s],
  [Reload], [Shoot, then move], [Ships sail 48″ / 34″ instead of 58″ / 39″],
  [Wrecks, no dead ships], [Fewer rules], [Same sailing. 4-player games run 11 minutes longer],
  [No island guns, no staying put], [Fewer rules, simpler island], [Islands change hands 1.0 / 1.8 times instead of 1.5 / 3.3],
  [Faster fleets (+2 or so)], [You said more speed is fine], [Helps a bit: 2-player ships sail 52″ instead of 43″ (tested on an earlier mix)],
)
#text(size: 8.8pt)[Tested before the coin prices went in, 105 to 126 games per line.]

#hd(x: [#sim #text(size: 9pt)[70 to 168 games per line for each version, 420 for three on a folding table]])[v0.8 against v0.9]
#tb((1.5fr, 1fr, 1fr, 1fr, 1fr, 1fr, 1fr), ..th([Table], [Inches sailed per ship], [Ships that got 3 ft out], [Island takeovers per game], [Wait between goes], [Minutes (rough)], [Halfway leader wins]),
  [2, 6 ft round], [35 → 54], [20 → 47%], [0.1 → 1.8], [97 → 38 s], [37 → 42], [83 → 61%],
  [2, 6 ft folding], [28 → 42], [9 → 18%], [0.1 → 1.9], [96 → 37 s], [35 → 40], [79 → 60%],
  [3, 6 ft round], [34 → 48], [20 → 47%], [0.5 → 3.4], [186 → 71 s], [55 → 56], [61 → 38%],
  [3, 6 ft folding], [16 → 29], [1 → 7%], [0.5 → 2.2], [206 → 76 s], [42 → 45], [65 → 48%],
  [4, 6 ft round], [27 → 42], [10 → 32%], [0.4 → 4.3], [292 → 109 s], [65 → 65], [44 → 29%],
  [4, 8 ft folding], [16 → 29], [1 → 5%], [0.5 → 3.1], [310 → 109 s], [53 → 62], [52 → 43%],
  [6, 6 ft round], [20 → 34], [3 → 17%], [0.4 → 4.9], [526 → 190 s], [82 → 87], [33 → 25%],
)
- *Seats.* With four players each seat wins 20 to 33% on both tables (v0.8 was 18 to 36%). With six it's 11 to 23% (v0.8 was 6 to 29%). With two on a 6 ft folding table the first player wins 57%, which is a bit high.
- *Three on a folding table* was the odd one. The player at the end won half the games, because the two facing each other start fighting right away. Starting those two a foot nearer the end makes it 35, 35 and 30%.
- *Fleets.* Most win 0.7 to 1.4 times their share. The Industry is weak with two or three players (0.4 to 0.8 on most tables), and the Treasure Fleet is strong with four on a round table (1.6).
- *It isn't easy to break.* Ignoring salvage wins half a fair share or less, and chasing it twice as hard wins about 1.1. Parking on islands wins about a fair share. With clumsy players who miss a lot more, the gain is the same size.

#hd(x: [#sim #text(size: 9pt)[168 games per line, 2 players / 4 players]])[One coin with different prices]
#tb((2.2fr, 1fr, 1fr, 1fr, 1.9fr), ..th([], [Island takeovers], [Lead changes], [Worst and best fleet, 4 players], [What gets bought most]),
  [Six kinds of coin, as now], [1.6 / 2.9], [0.9 / 1.3], [0.7 to 1.5], [Whatever you drew],
  [One coin, everything costs 1], [1.3 / 2.7], [0.5 / 1.1], [0.6 to 1.2], [Brace, half of everything],
  [Sail 1, Fire again 3, the rest 2 (Evasive 1)], [1.8 / 4.5], [0.9 / 1.4], [0.4 to 1.6], [Sail again. Fire again only 2 to 4%],
  [Dearer, up to 4, with 3 coins a flag], [1.8 / 4.6], [0.9 / 1.4], [0.7 to 1.7], [Sail again, almost two thirds],
  [*Sail again 1, Brace 2, Fire again 2*], [*1.9 / 4.4*], [*0.9 / 1.4*], [*0.7 to 1.4*], [*Sail 46 / 52%, Brace 34 / 31%, Fire 20 / 17%*],
)
*Yes, use one coin with prices.* The short list on the last line is on the test sheet. Flags pay 2 coins so there's something to spend.
- *Nothing takes over.* When everything costs 1, Brace is the best buy by a long way. At 2 it's a real choice.
- *Three actions can go.* Hardly anyone buys Repair, Boarding or Evasive at any price above 1, and salvage already repairs ships.
- *Sail again had to get better.* Today's Full Sail gives up your shot, and the computer loses by buying it. Now it's an extra turn and sail after a normal turn.
- *Hoarding loses.* A saver wins 0.9 (2 players) or 0.7 (4 players) of a fair share, and someone who never spends wins 0.5 to 0.75.
- *Favored coins* turn into starting coins. A discount came out just as even, and it's one more thing to remember. The Treasure Fleet takes 4 coins per flag instead of 2.
- *Five or six coins per player* is enough. The table rarely needs more than 4.5 each, though one player can hold 7 or 8.

#hd[Rocks and reefs as kit cards]
#grid(columns: (1fr, 2.75in), gutter: 10pt, [
*Rocks: yes*, using your two-piece X. A card with two rocks slices to 12.8 g and 19 minutes. That's about 6 g and 10 minutes each, against 18 g and 54 minutes now, or 11 g and 35 minutes for a light solid one. #slc
- One half-lap, 25 mm deep in each piece, with 6 mm of sheet beside it.
- It's 50 mm tall, same as now, so it stops the same shots. From the worst angle it's still 40 mm wide.
- By my math a ball won't tip it, but it could slide a centimeter or two, since it's a third of the weight. Put it back if it moves.
- The arm tips are 40 mm apart and a hull is 36 mm wide, so a bow fits in between. The rule has to be "stop level with the tips".

*Reefs: only if you like the look.* The flat reef uses your current reef's outline, and it's 6.1 g and 9 minutes against 12.5 g and 52 minutes. #slc But paper does the same job, and taking all the terrain out changed nothing I could measure, so I'd leave reefs out of the set.

*Islands: maybe.* Without guns an island only has to hold a flag. An X island is about 7 g, against 65 g now. Its arms are 79 mm apart, so a whole ship fits in between, and it won't look as good as the green ones. Try one before deciding.
], [#image("x-terrain.jpg", width: 100%) #text(size: 8.5pt)[Drafts next to a real hull, today's rock (white) and a cannonball. The green one is the X island.]])

#hd(x: [#slc])[Parts for one Queen's Fleet player]
#grid(columns: (1fr, 1.75in), gutter: 10pt, [
#tb((1.5fr, 1.25fr, 1.25fr, 1.25fr), ..th([], [Now], [v0.9, light solid island], [v0.9, X island]),
  [3 hulls], [92 g, 3.9 h], [62 g, 2.7 h], [62 g, 2.7 h],
  [Masts, cargo, sails, wheels], [33 g, 2.2 h, 27 pieces], [30 g, 2.0 h, 24 pieces], [30 g, 2.0 h, 24 pieces],
  [4 cannons and the balls], [13 g, 0.8 h, 10 balls], [10 g, 0.6 h, 5 balls], [10 g, 0.6 h, 5 balls],
  [Coins], [11 g, 0.7 h, 20], [3 g, 0.2 h, 5], [3 g, 0.2 h, 5],
  [Islands and flag masts], [136 g, 6.7 h, 2 of each], [45 g, 2.3 h, 1 of each], [on the card],
  [Rocks and reefs], [49 g, 2.7 h, 3 pieces], [13 g, 0.3 h, 1 card], [20 g, 0.5 h, 1 card],
  [*Total*], [*333 g, 17 h*], [*162 g, 8 h*], [*124 g, 6 h*],
)
"Light" means 2 walls and 5% infill. It doesn't depend on any rule, so you could do it now (print one hull first and check that it's strong enough).
], image("cards.png", width: 100%))
*What a v0.9 player set needs:* 3 hulls, 3 wheels with bands, 6 masts, 6 sails, 3 cargo, 3 cannons plus a spare, 5 cannonballs, 5 or 6 plain coins, 1 island with its flag mast, and 2 rocks if you want them. No reefs, coin bag or wind dial. The Queen's Fleet drops from 6 cargo to 3. The Stone Fleet needs 2 masts and 2 barrels a ship, and the Islanders need 5 hulls with 1 short mast and 1 cargo each.

#hd[Two alternatives]
- *v0.9 with no coins.* Before prices went in, it played the same in the simulator, and there's nothing to print or explain. The Corsairs, Treasure Fleet and Shadow Fleet would need new specials. I'd test with coins first, because spending one is a nice small decision.
- *A smaller step.* Keep v0.8 and add one ship at a time, 2 more clicks of Move Count and Reload. It fixes the waiting, and 4-player ships sail 36″ instead of 27″. But islands still barely change hands (0.5 a game), and every old rule stays.

*Tried and dropped* #sim: steering and firing on the same turn (Stone Fleet wins 1.8 times its share), sunk ships coming back every round (longer, less fair), lost masts costing speed (no help), a coin that repairs (no help), and a minimum sailing distance (barely matters once there's salvage).

#hd[Not tested]
- Anything at a real table, including whether people chase salvage the way the computer does.
- Where a ball really stops after a hit. I guessed 5 to 18 cm from the hull. Putting the piece just behind the ship plays about the same, if the ball turns out to be a pain.
- Shooters choosing the fitting. The computer always takes the turret first, then cargo.
- Fittings from one fleet plugging into another.
- Printing any card: pressing out, the slot fit, sliding, and a thin coin in the 3 mm Brace slot.
- Minutes and waits are guesses from seconds per action. Time a real game and I can fix them.
- I only saw the clips and photos in the repo. I haven't watched the full playtest recordings.
