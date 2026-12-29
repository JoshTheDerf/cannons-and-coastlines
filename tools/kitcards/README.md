# Kit cards for the small parts

Turns the existing CubbyCAD parts into cards you press out, and stacks them for the Snapmaker U1. Colors, counts and plates are all in `cards.yml`.

Coins, masts, sails and flags are press-out cards in frames (`card-press-*`). Crates, barrels, wheels and cannons keep their shapes and stack in tied blocks (`card-block-*`, `card-cannons`, `card-wheels*`). The older cards without frames are still here too.

The flags are waving swallowtails that cross the top of a mast in a half-lap, with a slot in each. A card has 6, one player's islands plus one for a captured ship and a spare. `flags` in `cards.yml` has the joint sizes and each fleet's colors and emblem, and `flag_shape.py` draws them. The joint has been printed and works, so leave those sizes alone. `cloth` is how big the cloth is against the one on the test card, `art` the same for the emblem.

## Printing

The files in `kit-cards/plates` have the printer, filaments and layer height in them already. Leave the stacks where they are, the strip on the right is for the wipe tower.

- `fit-test.3mf` and `fit-test-flags.3mf` come first on the U1. They're two levels of everything, to check that they peel apart.
- `press-queens-5.3mf` and `guns-queens-5.3mf` make five Queen's Fleet sets. It takes two plates because the masts, coins, flags and crates print at 0.2 mm layers, and the cannons, wheels and sails at 0.28.
- Every fleet has its own `press-*-5`. The Corsairs and the Shadow Fleet use `guns-corsairs-5`, the Islanders `guns-islanders-5`, and the rest `guns-5`. The Treasure, Stone and Islander sails aren't on a plate because they're in the paid sets.
- `press-*` heads are brown, gold and black PLA, then white PETG. `guns-*` is black PLA, then PETG.
- `card-one-color-*` in `kit-cards/stl` are for a printer with one nozzle: one card, one color, no PETG. The free download has them too.

`fit-test-centauri.3mf` (with the old mast) and `test-flags-masts.3mf` are the two that have been printed so far, on a Centauri Carbon. Everything else has only been checked in CAD and the slicer.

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
- `fit.py` - every fleet's flag in the masts, the masts in every hull, and the coins in their slots

`flags.py --trace` reads the lion and skull out of the paper flags' SVGs into `flag-art.json`. `make_cards.py` and `fit.py` read the coin, sail and cannon STLs and the hulls, so the paid sets have to be in the main checkout for `fit.py`.
