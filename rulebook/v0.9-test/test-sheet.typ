// Cannons & Coastlines v0.9 test sheet, one letter page. Build:
//   typst compile --root ../.. --font-path ../typst/fonts test-sheet.typ test-sheet.pdf
#set page(paper: "us-letter", margin: (x: 0.5in, top: 0.42in, bottom: 0.36in))
#set text(font: "Crimson Text", size: 10.6pt, fill: rgb("#1a1209"))
#set par(leading: 0.44em, spacing: 0.55em)
#set list(indent: 0pt, body-indent: 4pt, spacing: 0.55em)
#set enum(indent: 0pt, body-indent: 4pt, spacing: 0.5em)
#let h(t) = block(above: 0.8em, below: 0.42em, text(size: 13.5pt, weight: "bold", fill: rgb("#8b1a1a"), t))
#grid(columns: (1fr, auto), align: (left + bottom, right + bottom),
  text(size: 19pt, weight: "bold")[Cannons & Coastlines v0.9 test sheet],
  text(size: 9pt, fill: rgb("#5a3a1e"))[2–6 players · untested at a table · use instead of the v0.8 rulebook])
#line(length: 100%, stroke: 0.8pt + rgb("#a8801a"))
#v(-2pt)
#columns(2, gutter: 0.28in)[
#h[Set up]
- *Leave in the box:* the coin bag, reefs, wind dial and v0.8 faction cards. Rocks are optional.
- *Fleets.* Use the table below. Queen's Fleet ships leave one cargo off. Give every ship its own cannon if you can, and keep one spare mast with your flag on it.
- *Coins.* Any coin works, they're all the same now. Take your starting coins and leave a pile in reach.
- *Islands.* One per player, at least 6″ apart and 12″ from the edge (on a narrow table, down the middle).
- *Ships.* Line up touching the table edge, fleets spread evenly. Two players sit a quarter of the way round a round table, or diagonally on a folding one. Three on a folding table? The two facing each other start a foot nearer the one at the end.

#h[A round]
The youngest player starts. Go round the table, *each player moving one ship*, until every ship has gone. If yours have all gone, you're skipped.

#h[When a ship goes]
+ *Turn* up to 90° *or fire*.
+ *Sail* straight ahead, 1 click up to its Move Count.

Stop when you touch a ship, an island, a rock or the table edge. A rock reaches out to its tips, so don't nose in between.

#h[Firing]
Plug a cannon into any slot and shoot. It fires where the ship already points, so line it up a turn early.

*Reload.* Leave the cannon in the ship. Next time that ship goes, take it out. It can turn and sail that turn, but it can't fire.

#h[Hits and salvage]
- *A hit knocks one fitting off.* The shooter picks which. It floats *right behind that ship's stern*, wherever the ball went, and stays there when the ship sails on. A second piece goes behind the first.
- *No room there?* (Table edge, island or another ship.) Slide it up along the hull to the first open spot.
- *Touch it and it's yours.* A ship that touches a floating piece while sailing picks it up and keeps going. Floating pieces don't block anything.
- *An enemy piece* is a prize. Keep it for a point, or plug it into an empty socket on that ship if it fits.
- *Your own fitting* goes back on that ship if there's room. Otherwise set it aside.

#h[Wrecks]
A ship that loses its last fitting is a wreck. Take its cannon back and leave it there. It doesn't turn, sail, fire or guard an island, and shots at it do nothing.
- *Capture.* End your move touching an enemy wreck, and choose: take the hull for a point, or plug in your spare mast and *it sails for you* from the next round. A captured ship isn't worth a point, and you can only have one.
- *Scuttle.* From the round after it was wrecked, you can pay 2 coins on your turn to sink your own wreck. Nobody gets it.

#h[Islands]
End your move touching an island with no enemy ship touching it, and you *plant your flag and take 2 coins*. Next turn, sail on. Islands have no guns, and nobody has to stay there.

#colbreak()
#h[Coins]
Spend them when one of your ships goes, each of these once a turn. Spent coins go back to the pile.
- *1 coin: Sail again.* After its normal turn, the ship turns and sails once more.
- *2 coins: Brace.* Put one in the ship's slot and pay the other. It cancels the next hit on that ship. One per ship.
- *2 coins: Fire again* right after a shot.
- *2 coins: Board.* If the ship ends its move touching an enemy ship, that's a hit. (You can't take the wreck on the same turn.)
- *2 coins: Scuttle* your own wreck.

#h[Winning]
Every island flying your flag is 1 point, and so is every prize. *At the end of a round, 7 or more points and the most at the table wins.* If it's tied, play another round. The last player with a ship that isn't a wreck wins too.

*First game?* Two ships each (three for the Islanders), first to 5.

#h[Fleets]
#set text(size: 9.6pt)
#table(columns: (auto, auto, auto, auto, auto, 1fr), align: (x, y) => if x in (1, 2, 3, 4) { center } else { left }, inset: (x: 2.5pt, y: 2.6pt), stroke: 0.4pt + rgb("#c4a87a"),
  fill: (x, y) => if y == 0 { rgb("#3c2415") } else if calc.even(y) { rgb("#faf3e0") },
  ..([Fleet], [Ships], [Fit.], [Move], [Coins], [Special]).map(x => text(fill: white, weight: "bold", x)),
  [Queen's], [3], [3], [4], [0], [Turns up to 180°.],
  [Corsairs], [3], [3], [6], [1], [A coin for every prize you keep and ship you capture.],
  [Treasure], [3], [3], [5], [2], [3 coins for planting a flag.],
  [Stone], [3], [4], [3], [1], [Just the extra fitting. No Stone Hulls.],
  [Shadow], [3], [3], [5], [2], [Scuttles for free. 1 coin raises a sunk ship, with 1 fitting, at an island you hold. (If someone has the hull, swap them the coin.)],
  [Industry], [3], [3], [6], [4], [The turret fires any way. Without it, bow gun only. No mast socket, so lay the mast on deck to capture one.],
  [Islanders], [5], [2], [6], [3], [Never reload. Guns face the stern. No Home Waters.],
)
#set text(size: 10.6pt)
#h[Watch for (one person takes notes)]
- Start and finish times, and the number of rounds.
- Does anyone sail for a floating piece? Who gets it?
- How many times does an island change hands?
- How many times does anyone board, capture or scuttle?
- Any argument about where a piece goes, or what counts as touching.
- Forgotten reloads, and forgetting which ships have gone.
- Is the player in front halfway through the one who wins?

#h[Ask everyone afterward]
+ What was your best moment?
+ When were you bored or just waiting?
+ Did you ever feel out of it? When?
+ Which rule did you keep forgetting, or need to look up?
+ What did you buy with coins? Was anything a waste?

#v(3pt)
#block(stroke: 0.5pt + rgb("#c4a87a"), inset: 5pt, width: 100%, text(size: 10pt)[
Players #box(width: 0.25in, line(length: 100%, stroke: 0.4pt)) #sym.space.en Table #box(width: 0.5in, line(length: 100%, stroke: 0.4pt)) #sym.space.en Rounds #box(width: 0.3in, line(length: 100%, stroke: 0.4pt)) #sym.space.en Minutes #box(width: 0.35in, line(length: 100%, stroke: 0.4pt)) \
#v(3pt) Scores by fleet #box(width: 2.4in, line(length: 100%, stroke: 0.4pt))])
]
