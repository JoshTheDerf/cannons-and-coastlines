// Cannons & Coastlines v0.9 test sheet: rules on the front, notes on the back. Build:
//   typst compile --root ../.. --font-path ../typst/fonts test-sheet.typ test-sheet.pdf
#set page(paper: "us-letter", margin: (x: 0.5in, top: 0.42in, bottom: 0.36in))
#set text(font: "Crimson Text", size: 10.7pt, fill: rgb("#1a1209"))
#set par(leading: 0.44em, spacing: 0.55em)
#set list(indent: 0pt, body-indent: 4pt, spacing: 0.55em)
#set enum(indent: 0pt, body-indent: 4pt, spacing: 0.5em)
#let h(t) = block(above: 0.82em, below: 0.45em, text(size: 13.5pt, weight: "bold", fill: rgb("#8b1a1a"), t))
#grid(columns: (1fr, auto), align: (left + bottom, right + bottom),
  text(size: 19pt, weight: "bold")[Cannons & Coastlines v0.9 test sheet],
  text(size: 9pt, fill: rgb("#5a3a1e"))[2–6 players · untested at a table · use instead of the v0.8 rulebook])
#line(length: 100%, stroke: 0.8pt + rgb("#a8801a"))
#v(-2pt)
#columns(2, gutter: 0.28in)[
#h[Set up]
- *Leave in the box:* the coin bag, reefs, wind dial and v0.8 faction cards. Rocks are optional.
- *Fleets.* Use the table below. Queen's Fleet ships leave one cargo off. Give every ship its own cannon if you can.
- *Flags.* Bring your flags (the flag card has six). They slot into the top of a mast. Put one on your spare mast.
- *Coins.* Any coin works, they're all the same now. Take your starting coins and leave a pile in reach.
- *Islands.* Each player places one, at least 6″ apart and 12″ from the edge (on a narrow table, down the middle).
- *Ships.* Line up touching the table edge, fleets spread evenly. Two players sit a quarter of the way round a round table, or diagonally on a folding one. Three on a folding table? The two on the long sides start a foot nearer the one at the end.

#h[A round]
The youngest player starts every round. Go round the table, *each player moving one ship*, until every ship has gone. If yours have all gone, you're skipped.

#h[When a ship goes]
+ *Turn* up to 90° *or fire*.
+ *Sail* straight ahead, 1 click (one turn of the wheel) up to its Move Count.
+ *Touch.* Board a ship or take a wreck, then plant your flag.

Stop when you run into a ship, an island, a rock or the table edge. A rock reaches out to its tips, so don't nose in between.

#h[Firing]
Plug a cannon into any slot and shoot. It fires straight out of the slot (that's the side on most ships), so line the ship up a turn early.

*Reload.* Leave the cannon in the ship. It counts as part of the ship. Next time that ship goes, take it out. It can turn and sail that turn, but it can't fire. (If the turret is shot off with the cannon in it, the ship still has to reload.)

#h[Hits and salvage]
- *A hit* is the ball touching an enemy ship before any other ship, island or rock. (Bouncing off the table is fine.) It *knocks one fitting off* (a mast, crate, barrel, smokestack or turret), and the shooter picks which. Put back anything else that fell off.
- *The fitting floats right behind that ship's stern*, wherever the ball went, and stays there when the ship sails on. Lay a mast in line with the ship. A second piece goes behind the first.
- *No room there?* (Table edge, island or another ship.) Slide it up along the hull to the first open spot.
- *Sail into it and it's yours.* A ship that sails into a floating piece picks it up and keeps going. Sailing away from one it just lost doesn't count. Floating pieces don't block anything.
- *Keep it as a prize*, or plug it into an empty socket on that ship if it fits. It doesn't matter whose it was.

#colbreak()
#h[Wrecks]
A ship that loses its last fitting is a wreck. Take its cannon back and leave it there. It doesn't turn, sail, fire or guard an island, and shots at it do nothing. *If all your ships are wrecks, you're out* and can't win. Your flags stay up until someone takes them.
- *Capture.* End your move touching an enemy wreck, and choose: take the hull for a point, or plug in your spare mast and *it sails for you* from the next round. It keeps its own Move Count and guns, with no special. If it's wrecked again, it's your wreck. A captured ship isn't worth a point, and you can only have one.
- *Scuttle.* From the round after it was wrecked, you can pay 2 coins on your turn to sink your own wreck. Nobody gets it.

#h[Islands]
End your move touching an island that isn't yours, with no enemy ship touching it, and you *plant your flag and take 2 coins*. (Lift the island's mast out first so you don't bump the ships.) Next turn, sail on. Islands have no guns, and nobody has to stay there.

#h[Coins]
Spend them when one of your ships goes, each of these once a turn. Spent coins go back to the pile.
- *1 coin: Sail again.* After its normal turn, the ship turns, sails and touches once more.
- *2 coins: Brace.* Put one in its coin slot and pay the other. It cancels the next hit on that ship. One per ship.
- *2 coins: Fire again* right after a shot, from any slot.
- *2 coins: Board.* If the ship ends its move touching an enemy ship, that's a hit. (You can't take the wreck on the same turn.)
- *2 coins: Scuttle* your own wreck.

#h[Winning]
Every island flying your flag is 1 point, and so is every prize (a floating piece or a hull you kept). *At the end of a round, 7 or more points and the most at the table wins.* If it's tied, play another round. You also win if nobody else has a ship that isn't a wreck.

*First game?* First to 5.

#h[Fleets]
#set text(size: 9.6pt)
#table(columns: (auto, auto, auto, auto, auto, 1fr), align: (x, y) => if x in (1, 2, 3, 4) { center } else { left }, inset: (x: 2.5pt, y: 2.6pt), stroke: 0.4pt + rgb("#c4a87a"),
  fill: (x, y) => if y == 0 { rgb("#3c2415") } else if calc.even(y) { rgb("#faf3e0") },
  ..([Fleet], [Ships], [Fit.], [Move], [Coins], [Special]).map(x => text(fill: white, weight: "bold", x)),
  [Queen's], [3], [3], [4], [0], [Turns up to 180°.],
  [Corsairs], [3], [3], [6], [1], [A coin for every prize you keep and ship you capture.],
  [Treasure], [3], [3], [5], [2], [3 coins for planting a flag.],
  [Stone], [3], [4], [3], [1], [Just the extra fitting. No Stone Hulls.],
  [Shadow], [3], [3], [5], [2], [Scuttles for free. 1 coin brings back a ship that was scuttled or had its hull taken, with any spare fitting, at an island you hold. (If someone has the hull, they get the coin.)],
  [Industry], [3], [3], [6], [4], [The turret turns to fire any way except over its own stern. Without it, bow gun only. To capture one, lay your mast on its deck.],
  [Islanders], [5], [2], [6], [3], [Never reload. The gun faces the stern. No Home Waters.],
)
#set text(size: 10.7pt)
]
#pagebreak()
#set text(size: 12pt)
#set list(spacing: 0.8em)
#let h(t) = block(above: 1.3em, below: 0.8em, text(size: 14pt, weight: "bold", fill: rgb("#8b1a1a"), t))
#let blank(w) = box(width: w, line(length: 100%, stroke: 0.5pt))
#let lines(n) = for _ in range(n) { v(19pt); line(length: 100%, stroke: 0.4pt + rgb("#c4a87a")) }
#text(size: 17pt, weight: "bold")[Notes]
#v(2pt)
Players #blank(0.5in) #sym.space.en Table #blank(1.3in) #sym.space.en Rounds #blank(0.6in) #sym.space.en Start #blank(0.8in) #sym.space.en Finish #blank(0.8in)
#v(5pt)
Scores by fleet #blank(6.1in)

#h[Watch for (one person takes notes)]
- Does anyone sail for a floating piece? Who gets it?
- How many times does an island change hands?
- How many times does anyone board, capture or scuttle?
- Any argument about where a piece goes, or what counts as touching.
- Forgotten reloads, and forgetting which ships have gone.
- Is the player in front halfway through the one who wins?
#lines(5)

#h[Ask everyone afterward]
#let q(n, t) = block(breakable: false, above: 1.1em)[#n. #t #lines(2)]
#q(1)[What was your best moment?]
#q(2)[When were you bored or just waiting?]
#q(3)[Did you ever feel out of it? When?]
#q(4)[Which rule did you keep forgetting, or need to look up?]
#q(5)[What did you buy with coins? Was anything a waste?]
