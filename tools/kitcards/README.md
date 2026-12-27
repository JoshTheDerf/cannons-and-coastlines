# Kit cards for the small parts

Turns the existing CubbyCAD parts into cards you press out, and stacks them for the Snapmaker U1. Colors, counts and plates are all in `cards.yml`.

Coins, masts, sails and flags are press-out cards in frames, all one size (`card-press-*`). Crates, barrels, wheels and cannons keep their shapes and stack in tied blocks (`card-block-*`, `card-cannons`, `card-wheels*`). The older cards without frames are still here too.

The flags are flat pieces that cross the top of a mast in a half-lap, with a slot in each. They're 12 to a card, 6 for each player. `flags` in `cards.yml` has the joint sizes and each fleet's colors, shape and emblem. Only the Queen's Fleet and Corsairs have finished art (from the paper flags), the other five are drafts.

Print `kit-cards/plates/fit-test-centauri.3mf` first. It's for the Centauri Carbon in any PLA, 10 g and 21 minutes, to check the press-out, the fit and the flick. `fit-test-centauri-sails.3mf` is the sails in PETG. It still has the mast for a paper flag. `test-flags-masts.3mf` is the test card for the waving flags, two tall masts, a short one and four flags at 0.2 mm layers (`flag_shape.py`, `flag_test` in `cards.yml`). The full cards still have the older square flags until that one's been tried. `fit-test-centauri-flags.3mf` is just the older flag joint with three clearances (one hole is 0.05 mm, two is 0.1, three is 0.2). Put the one you like in `loose`. `fit-test.3mf` is for the U1, two levels of everything to check that they peel apart.

Five Queen's Fleet sets are `press-queens-5.3mf` and `guns-5.3mf`.

The files in `kit-cards/plates` have the printer, filaments and 0.28 mm settings in them already. On the U1 the heads are brown, gold and black PLA, then white PETG (`guns-5` is black, then PETG). Leave the stacks where they are, the strip on the right is for the wipe tower.

There's a draft of flat chests and barrels that slot together in commit 6d6c4db, in case the solid stacks don't work out.

## Changing something

1. Edit `cards.yml`. `colors` picks a filament for each part, `counts` says what's on each card, and `rules` switches between the v0.9 and v0.8 counts.
2. `python3 cubby.py get part-coins part-mast part-cargo part-barrel part-cannon-v2 part-movement-wheel part-sails` (needs a signed-in cubbycad.com tab in a browser on port 9222)
3. `python3 make_cards.py` builds the cards, then `python3 cubby.py put card-masts-coins ...` uploads them and makes them private. Don't have the card open in the editor when you do, or it saves over yours.
4. Export each card from CubbyCAD as 3MF into `build/kitcards/v0.9/`.
5. `python3 stack.py press-queens-5`, then `./slice.sh --open build/kitcards/plates/press-queens-5.3mf` for a file you can open, or `./slice.sh` without `--open` to slice it.

You can also change the counts of the cards without frames right in CubbyCAD with the card's parameters.

## Checks

- `measure.py` - grams, hours, waste and tool changes from a sliced plate
- `layers.py` - anything printed over air
- `layers.py --joined` - every card is held together in one piece
- `fit.py` - masts and coins against the loose parts and every hull, and the flags in the masts

`flags.py --trace` reads the lion and skull out of the paper flags' SVGs into `flag-art.json`. `make_cards.py` and `fit.py` read the coin, sail and cannon STLs and the hulls, so the paid sets have to be in the main checkout for `fit.py`.
