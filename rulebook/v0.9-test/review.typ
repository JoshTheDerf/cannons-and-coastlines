#set page(paper: "us-letter", margin: (x: 0.55in, top: 0.4in, bottom: 0.32in))
#set text(font: "Crimson Text", size: 10pt, fill: rgb("#1a1209"))
#set par(leading: 0.46em, spacing: 0.6em)
#set list(body-indent: 4pt, spacing: 0.45em)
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
- *Confusing:* Dead in the Water, giving prizes back, collecting from a distance, waiting a turn to raise a flag, and six kinds of coin. A dead ship is no fun either. You wait your turn to maybe shoot, then sink.

#hd[What to change]
*Salvage* is the big one. A fitting you shoot off floats right behind the ship that lost it, and the first ship to touch it takes it. The gunfight now leaves points scattered over the table and everyone has to sail for them, including people who weren't in the fight. It needs no new parts. The rest of v0.9 is mostly removal.
#tb((auto, 1fr, 1.5fr), ..th([Rule], [Why], [With it taken out of v0.9 #text(weight: "regular")[(2 players / 4 players)]]),
  [Salvage], [Reason to sail, and hits aren't safe points], [Ships sail 39″ / 29″ instead of 58″ / 39″. Islands change hands a third as often],
  [One ship at a time], [Less waiting], [Wait between goes is 91 s / 280 s instead of 37 s / 104 s],
  [Reload], [Shoot, then move], [Ships sail 48″ / 34″ instead of 58″ / 39″],
  [Wrecks, no dead ships], [Something to race for, and nobody waits in one], [Same sailing. 4-player games run 11 minutes longer],
  [No island guns, no staying put], [Fewer rules, simpler island], [Islands change hands 1.0 / 1.8 times instead of 1.5 / 3.3],
)
#text(size: 8.8pt)[Tested before the coin prices and wrecks went in, 105 to 126 games per line. The fleets are also 1 or 2 clicks faster, which helps a bit.]

#hd(x: [#sim #text(size: 9pt)[70 to 252 games per line for each version]])[v0.8 against v0.9]
#tb((1.5fr, 1fr, 1fr, 1fr, 1fr, 1fr, 1fr), ..th([Table], [Inches sailed per ship], [Ships that got 3 ft out], [Island takeovers per game], [Wait between goes], [Minutes (rough)], [Halfway leader wins]),
  [2, 6 ft round], [35 → 56], [20 → 49%], [0.1 → 1.6], [97 → 37 s], [37 → 43], [83 → 57%],
  [2, 6 ft folding], [28 → 44], [9 → 22%], [0.1 → 1.7], [96 → 37 s], [35 → 41], [79 → 62%],
  [3, 6 ft round], [34 → 46], [20 → 47%], [0.5 → 2.8], [186 → 70 s], [55 → 53], [61 → 33%],
  [3, 6 ft folding], [16 → 30], [1 → 6%], [0.5 → 2.2], [206 → 75 s], [42 → 46], [65 → 45%],
  [4, 6 ft round], [27 → 42], [10 → 37%], [0.4 → 3.7], [292 → 106 s], [65 → 65], [44 → 32%],
  [4, 8 ft folding], [16 → 30], [1 → 7%], [0.5 → 3.2], [310 → 107 s], [53 → 63], [52 → 40%],
  [6, 6 ft round], [20 → 35], [3 → 19%], [0.4 → 5.2], [526 → 186 s], [82 → 88], [33 → 18%],
)
- *Seats.* With four players each seat wins 20 to 29% on both tables (v0.8 was 18 to 36%). With six it's 10 to 29% (v0.8 was 6 to 29%). Last time I said the first player won 57% on a 6 ft folding table. That was luck. Over 504 games it's 49 and 48%, so it needs no rule.
- *First game.* Full fleets, first to 5, takes about 33 minutes with two players and 48 with four. With two ships each, 11 of 80 two-player games weren't done after 40 rounds, against 2 of 80.
- *Three on a folding table.* The two on the long sides start a foot nearer the player at the end. Without that, the end player won half the games.
- *Fleets.* With two to four players nearly all of them win 0.8 to 1.25 times their share (the Shadow Fleet wins 1.4 with three). The Treasure Fleet with four players went from 1.6 to 1.1 (faster ships, but 3 coins a flag instead of 4). The Industry is up from 0.4 to 0.7 with three players and about 0.8 with two (one more Move, two more coins). It's still the weakest, and a turret that never reloads or comes off last made it far too strong with two.
- *It isn't easy to break.* Ignoring salvage wins 0.4 to 0.6 of a fair share. With clumsy players, or balls that bounce and roll a lot farther, the numbers hardly move.

#hd(x: [#sim #text(size: 9pt)[times per game]])[Boarding, capturing and scuttling]
#tb((1fr, 1fr, 1fr, 1fr, 1.2fr, 2fr), ..th([Players], [Board], [Capture], [Scuttle], [Games with any], [Capturer goes on to win, if ahead / behind then]),
  [2], [0.3], [0.7], [0.3], [75%], [78 / 63% #text(size: 8.5pt)[(halfway leader wins 59%)]],
  [3], [0.3], [1.2], [0.5], [86%], [42 / 42%],
  [4], [0.4], [1.3], [0.5], [88%], [37 / 36%],
  [6], [0.4], [1.6], [0.5], [92%], [20 / 22%],
)
- *Capturing is a point or a ship.* If capturing is the only thing you can do with a wreck, a player who's already ahead and captures wins 90% of two-player games, and four-player games run about 12 minutes longer. If it costs coins, nobody has them when it matters. When the ship costs you the point it's a real choice, game length doesn't change, and capturing doesn't help the leader with three or more. (A captured ship gets no special. That changes nothing here.)
- *Boarding costs 2 coins and counts as a hit.* When the piece went straight to your pile, saving every coin for boarding was the best way to play with four. At 3 coins it happened once in 12 games.
- *Scuttling costs 2 coins, from the next round on,* so the others get a chance to reach the wreck first.
- *Wrecks don't fire.* It made games 1 to 6 minutes longer and didn't make any of the three happen more. This way nobody spends a turn in one.
- *Behind the stern* works about as well as where the ball stopped. About a quarter of the pieces have to go somewhere else because something's in the way, so that line on the sheet matters.

#hd(x: [#sim #text(size: 9pt)[168 games per line, 2 players / 4 players]])[One coin with different prices]
#text(size: 8.8pt)[Tested before boarding and scuttling had prices.]
#tb((2.2fr, 1fr, 1fr, 1fr, 1.9fr), ..th([], [Island takeovers], [Lead changes], [Worst and best fleet, 4 players], [What gets bought most]),
  [Six kinds of coin, as now], [1.6 / 2.9], [0.9 / 1.3], [0.7 to 1.5], [Whatever you drew],
  [One coin, everything costs 1], [1.3 / 2.7], [0.5 / 1.1], [0.6 to 1.2], [Brace, half of everything],
  [Sail 1, Fire again 3, the rest 2 (Evasive 1)], [1.8 / 4.5], [0.9 / 1.4], [0.4 to 1.6], [Sail again. Fire again only 2 to 4%],
  [*Sail again 1, Brace 2, Fire again 2*], [*1.9 / 4.4*], [*0.9 / 1.4*], [*0.7 to 1.4*], [*Sail 46 / 52%, Brace 34 / 31%, Fire 20 / 17%*],
)
*Yes, use one coin with prices.* The short list on the last line is on the test sheet. When everything costs 1, Brace is the best buy by a long way, and at 2 it's a real choice. Hardly anyone buys Repair or Evasive above 1 coin, so those can go. Sail again used to give up your shot, which wasn't worth it, so now it comes on top of a normal turn. Hoarding loses: someone who only pays to board and scuttle wins 0.9 (2 players) or 0.8 (4 players) of a fair share. Favored coins turn into starting coins. *Six coins per player* is enough (the table rarely needs more than 5.5 each, though one player can hold 8).

#hd[Rocks and reefs as kit cards]
#grid(columns: (1fr, 2.75in), gutter: 10pt, [
*Rocks: yes*, using your two-piece X. A card with two rocks slices to 12.8 g and 19 minutes. That's about 6 g and 10 minutes each, against 18 g and 54 minutes now, or 11 g and 35 minutes for a light solid one. #slc
- It's 50 mm tall, same as now, so it stops the same shots.
- By my math a ball won't tip it, but it could slide a centimeter or two, since it's a third of the weight. Put it back if it moves.
- The arm tips are 40 mm apart and a hull is 36 mm wide, so a bow fits in between. The rule has to be "stop level with the tips".

*Reefs: only if you like the look.* The flat reef uses your current reef's outline, and it's 6.1 g and 9 minutes against 12.5 g and 52 minutes. #slc But paper does the same job, and taking all the terrain out changed nothing I could measure, so I'd leave reefs out of the set.

*Islands: maybe.* Without guns an island only has to hold a flag. An X island is about 7 g, against 65 g now. Its arms are 79 mm apart, so a whole ship fits in between, and it won't look as good as the green ones. Try one before deciding.
], [#image("x-terrain.jpg", width: 100%) #text(size: 8.5pt)[Drafts next to a real hull, today's rock (white) and a cannonball. The green one is the X island.]])

#hd(x: [#slc])[Parts for one Queen's Fleet player]
#grid(columns: (1fr, 1.75in), gutter: 10pt, [
#tb((1.5fr, 1.25fr, 1.25fr, 1.25fr), ..th([], [Now], [v0.9, light solid island], [v0.9, X island]),
  [3 hulls], [92 g, 3.9 h], [62 g, 2.7 h], [62 g, 2.7 h],
  [Masts, cargo, sails, wheels], [33 g, 2.2 h, 27 pieces], [32 g, 2.2 h, 25 pieces], [32 g, 2.2 h, 25 pieces],
  [4 cannons and the balls], [13 g, 0.8 h, 10 balls], [10 g, 0.6 h, 5 balls], [10 g, 0.6 h, 5 balls],
  [Coins], [11 g, 0.7 h, 20], [3 g, 0.2 h, 6], [3 g, 0.2 h, 6],
  [Islands and flag masts], [136 g, 6.7 h, 2 of each], [45 g, 2.3 h, 1 of each], [on the card],
  [Rocks and reefs], [49 g, 2.7 h, 3 pieces], [13 g, 0.3 h, 1 card], [20 g, 0.5 h, 1 card],
  [*Total*], [*333 g, 17 h*], [*165 g, 8 h*], [*127 g, 6 h*],
)
"Light" means 2 walls and 5% infill. It doesn't depend on any rule, so you could do it now (print one hull first and check that it's strong enough).
], image("cards.png", width: 100%))
*What a v0.9 player set needs:* 3 hulls, 3 wheels with bands, 7 masts (one is the spare that marks a captured ship, with one of your plastic flags in the top), 6 sails, 3 cargo, 3 cannons plus a spare, 5 cannonballs, 6 plain coins, 1 island with its flag mast, and 2 rocks if you want them. No reefs, coin bag or wind dial. The Queen's Fleet drops from 6 cargo to 3. The Stone Fleet needs 2 masts and 2 barrels a ship, and the Islanders need 5 hulls with 1 short mast and 1 cargo each. Every fleet gets the spare mast too. The Industry's hulls have a round smokestack hole and no mast socket, so on those it lies on deck.

#hd[Two alternatives]
- *v0.9 with no coins.* Before prices went in, it played the same in the simulator, and there's nothing to print or explain. But boarding and scuttling would need another cost. I'd test with coins first.
- *A smaller step.* Keep v0.8 and add one ship at a time, 2 more clicks of Move Count and Reload. It fixes the waiting, and 4-player ships sail 36″ instead of 27″. But islands still barely change hands (0.5 a game), and every old rule stays.

*Tried and dropped* #sim: steering and firing on the same turn (Stone Fleet wins 1.8 times its share), sunk ships coming back every round (longer, less fair), and lost masts costing speed (no help).

#hd[Not tested]
- Anything at a real table, including whether people chase salvage the way the computer does.
- Whether a mast fits the sockets on every hull (the pegs match in the files), and which fittings swap between fleets.
- Shooters choosing the fitting. The computer always takes the turret first, then cargo.
- Printing any card: pressing out, the slot fit, sliding, and a thin coin in the 3 mm Brace slot.
- Minutes and waits are guesses from seconds per action. Time a real game and I can fix them.
- I only saw the clips and photos in the repo. I haven't watched the full playtest recordings.
