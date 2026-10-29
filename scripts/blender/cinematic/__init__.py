"""Building blocks for Cycles cinematics of the game's pieces at sea.

A scene script (hero_battle.py is the first) owns the story: which ships,
where they sail, when they fire, what the cameras see. This package owns
everything that story is made of and that a second film would need again:

    core       the Film context (scale, frame rate, weather, wind) and small
               Blender utilities every module uses
    materials  node helpers, FDM plastic, the kit's filament palette, the
               sea, volumes
    ocean      the tiled FFT sea, reading its height, floating a hull on it,
               wakes in the sea shader, baking
    ships      ships assembled from ship-assemblies.json, their guns, flags
               and firing a shot
    fx         closed-form point-cloud effects: splash, spray, splinters,
               muzzle flash, smoke, rain
    camera     cameras standing on a deck, hiding a camera's own rig
    world      sky, sun and lightning per weather, and the land
    render     Cycles and compositor setup, progress logging
    weather    the weather presets (sunny, showers, storm, sunrise, sunset,
               night, and the first render's looks), as plain data
    lanterns   ship lanterns that light a ship at night

Nothing here keeps module state: whatever a helper needs to know about the
film comes in on the Film object, and memoised datablocks live in its cache.
"""
