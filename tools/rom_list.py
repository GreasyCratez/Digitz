"""What is in Digitz's sample ROM (Content/digitz.rom), in order. The order is permanent once released: a project stores
the wave's number. tools/make_rom.py prints it, tools/panel.py puts the names in the wave list after the cyclic waves.

Every recorded note is a render of one of our own instruments (MIT, GreasyCratez) or is made from numbers here. Nothing
comes from any other maker's instrument, ROM, card or library.

(name, kind, source plugin, source program, lowest root, highest root, step, options)
options: len = seconds before the loop, vel, skip = seconds cut off a slow start, notes = the source plays single notes,
shift = the source sounds that many semitones below its key, so it is played higher; fold = ... only from this root up by 12
kind: tone  = attack, then a short loop of whole periods with its decay taken out (the envelope does the fading)
      bed   = attack, then a long cross-faded loop (sections, choirs)
      shot  = plays once
      piece = only the first moment of a tone (option of=name), for layering on a cyclic wave
      back  = a tone or bed played backwards (option of=name)
      made / kit / loop = built in make_rom.py
"""
T, B, S = "tone", "bed", "shot"
SOUNDS = [
    # keys
    ("House Grand", T, "Grandz", "House Chords", 28, 98, 7, dict(len=1.3)),
    ("Soft Grand", T, "Grandz", "First Light", 28, 98, 7, dict(len=1.3, vel=62)),
    ("Tack Grand", T, "Grandz", "Ragtime Tacks", 34, 96, 9, dict(len=1.0)),
    ("Tine Piano", T, "Tinez", "Brass and Steel", 32, 95, 9, dict(len=1.2)),
    ("Reed Piano", T, "Tinez", "Reed Bark", 32, 95, 9, dict(len=1.0)),
    ("Funk Clav", T, "Clavz", "Tight Pocket", 30, 86, 8, dict(len=0.7)),
    ("Quill Keys", T, "Clavz", "Parlour", 32, 88, 8, dict(len=0.8)),
    ("Ping Organ", T, "Drawbarz", "Just The Ping", 36, 96, 10, dict(len=0.6)),
    ("Bop Organ", T, "Drawbarz", "Hard Bop", 36, 96, 10, dict(len=0.6)),
    ("Full Organ", B, "Drawbarz", "Full Tilt", 36, 96, 12, dict(len=0.9)),
    ("Hush Organ", B, "Drawbarz", "Theatre Hush", 36, 96, 12, dict(len=0.9)),
    ("Squeeze Box", T, "Breathz", "Squeeze Box", 41, 89, 8, dict(len=0.7)),
    # basses
    ("Slap Bass", T, "Bassz", "Bright Slap", 28, 60, 5, dict(len=0.8, notes=1, fold=43)),
    ("Pick Bass", T, "Bassz", "Pick Rock", 28, 60, 5, dict(len=0.8, notes=1, fold=43)),
    ("Finger Bass", T, "Bassz", "Finger Bass", 28, 60, 5, dict(len=0.8, notes=1, fold=43)),
    ("Fretless", T, "Bassz", "Singing Fretless", 28, 60, 5, dict(len=1.0, notes=1, fold=43)),
    ("Upright", T, "Uprightz", "Old Carved Bass", 28, 60, 5, dict(len=0.8, notes=1, fold=43)),
    ("Rubber Bass", T, "Monoz", "Round Mound", 24, 60, 9, dict(shift=12, len=0.6)),
    ("Neon Bass", T, "Juicez", "Eighties Bass", 24, 60, 9, dict(len=0.6)),
    ("Boom Bass", T, "Undertonez", "Sub Pedal", 24, 60, 12, dict(len=0.6)),
    # strings that are plucked
    ("Nylon", T, "Acousticz", "Concert Nylon", 40, 82, 7, dict(len=0.9, notes=1)),
    ("Steel String", T, "Acousticz", "Clean Dreadnought", 40, 82, 7, dict(len=0.9, notes=1)),
    ("Mute Guitar", T, "Breathz", "Muted Guitar", 40, 82, 7, dict(len=0.5)),
    ("Clean Guitar", T, "Electricz", "Straight Into The Desk", 40, 82, 7, dict(len=0.9, notes=1)),
    ("Lead Guitar", T, "Electricz", "Brit Lead", 40, 82, 7, dict(len=0.9, notes=1)),
    ("Koto", T, "Breathz", "Koto", 43, 85, 7, dict(len=0.9)),
    ("Sitar", T, "Breathz", "Sitar Twang", 43, 79, 7, dict(len=0.9)),
    ("Harp", T, "Harpz", "Ebony and Gold", 36, 96, 10, dict(len=1.0)),
    ("Pizzicato", T, "Formantz", "Pizz Strings", 40, 88, 12, dict(len=0.5)),
    # bows, brass, reeds, pipes
    ("Violins", B, "Velvetz", "Violins 4'", 43, 91, 8, dict(shift=-12, skip=0.10)),
    ("Strings", B, "Velvetz", "Velvet Ensemble", 36, 88, 8, dict(skip=0.10)),
    ("Quartet", B, "Breathz", "String Quartet", 40, 88, 8, dict(skip=0.05)),
    ("Cello", T, "Breathz", "Solo Cello", 36, 72, 6, dict(shift=12, len=0.9)),
    ("Brass Row", B, "Breathz", "Brass Section", 38, 86, 8, dict(skip=0.02)),
    ("Stab Brass", T, "Juicez", "Jump Stab", 38, 86, 12, dict(len=0.7)),
    ("Trumpet", T, "Breathz", "Blazing Trumpet", 50, 86, 6, dict(len=0.7)),
    ("Mute Brass", T, "Breathz", "Muted Mile", 50, 86, 6, dict(len=0.7)),
    ("Soft Horn", T, "Breathz", "Soft Horn", 38, 77, 7, dict(len=0.7)),
    ("Tenor Sax", T, "Saxz", "Last Train Tenor", 42, 78, 6, dict(len=0.8)),
    ("Alto Sax", T, "Saxz", "Bright Alto", 48, 84, 6, dict(len=0.8)),
    ("Clarinet", T, "Saxz", "Black Wood", 48, 90, 7, dict(len=0.7)),
    ("Oboe", T, "Breathz", "Morning Oboe", 56, 91, 7, dict(len=0.7)),
    ("Flute", T, "Breathz", "Concert Flute", 58, 94, 6, dict(len=0.8)),
    ("Pan Pipe", T, "Breathz", "Pan Pipes", 48, 90, 6, dict(len=0.8)),
    ("Bottle", T, "Breathz", "Bottle", 43, 79, 6, dict(shift=12, len=0.8)),
    ("Bamboo", T, "Breathz", "Temple Shaku", 50, 86, 6, dict(len=1.0)),
    # voices
    ("Choir", B, "Velvetz", "Human Voices", 41, 89, 6, dict(skip=0.08)),
    ("Oohs", B, "Formantz", "Oo Choir", 41, 89, 8, dict(skip=0.08)),
    ("Men", B, "Velvetz", "Men Low", 36, 66, 6, dict(skip=0.08)),
    ("Women", B, "Velvetz", "Women High", 55, 91, 6, dict(skip=0.08)),
    ("Whispers", B, "Velvetz", "Whispered", 43, 91, 12, dict(skip=0.05)),
    ("Doo", T, "Formantz", "Doo Choir", 41, 89, 8, dict(len=0.6)),
    # bars and bells
    ("Marimba", T, "Malletz", "Yarn and Rosewood", 36, 96, 10, dict(len=0.6)),
    ("Xylophone", T, "Malletz", "Bright Xylophone", 48, 98, 10, dict(len=0.4)),
    ("Vibes", T, "Malletz", "No Motor", 41, 91, 10, dict(len=0.9)),
    ("Kalimba", T, "Malletz", "Thumbs", 48, 94, 8, dict(len=0.7)),
    ("Tubes", T, "Malletz", "Tower Tubes", 41, 91, 8, dict(len=1.4)),
    ("Music Box", T, "Malletz", "Wind It Up", 55, 103, 8, dict(shift=-12, len=0.8)),
    ("Celeste", T, "Malletz", "Paper Celeste", 48, 98, 10, dict(len=0.8)),
    ("Oil Drum", T, "Malletz", "Oil Drum Sun", 43, 91, 8, dict(len=0.7)),
    ("Bronze", T, "Malletz", "Bronze Kettles", 43, 91, 8, dict(len=1.2)),
    ("Wine Glass", T, "Malletz", "Wine Glass Row", 48, 98, 10, dict(len=1.0)),
    ("Glass Bell", T, "Formantz", "Glass Bell", 43, 98, 11, dict(len=1.0)),
    ("Log Drum", T, "Malletz", "Hollow Log", 36, 84, 12, dict(shift=12, len=0.5)),
    # one moment of a sound
    ("Hammer", "piece", "", "", 0, 0, 0, dict(of="House Grand", len=0.11)),
    ("Thumb", "piece", "", "", 0, 0, 0, dict(of="Slap Bass", len=0.10)),
    ("Pluck", "piece", "", "", 0, 0, 0, dict(of="Steel String", len=0.12)),
    ("Quill", "piece", "", "", 0, 0, 0, dict(of="Quill Keys", len=0.10)),
    ("Chiff", "piece", "", "", 0, 0, 0, dict(of="Pan Pipe", len=0.17)),
    ("Blip", "piece", "", "", 0, 0, 0, dict(of="Ping Organ", len=0.13)),
    ("Mallet", "piece", "", "", 0, 0, 0, dict(of="Marimba", len=0.12)),
    ("Lip", "piece", "", "", 0, 0, 0, dict(of="Trumpet", len=0.14)),
    ("Tick", "made", "", "", 0, 0, 0, {}),
    ("Clank", "made", "", "", 0, 0, 0, {}),
    ("Grand Hit", "made", "", "", 0, 0, 0, {}),
    ("Breath", "made", "", "", 0, 0, 0, {}),
    ("White Noise", "made", "", "", 0, 0, 0, {}),
    # backwards
    ("Back Grand", "back", "", "", 0, 0, 0, dict(of="House Grand")),
    ("Back Bell", "back", "", "", 0, 0, 0, dict(of="Tubes")),
    ("Back Choir", "back", "", "", 0, 0, 0, dict(of="Choir")),
    # drums: one drum a key; loops: one bar
    ("Kit Studio", "kit", "GreasyDrumz", "Crate", 0, 0, 0, {}),
    ("Kit Club", "kit", "GreasyDrumz", "Warehouse", 0, 0, 0, {}),
    ("Kit Hands", "kit", "Handz", "Shaker Drawer", 0, 0, 0, {}),
    ("Loop Lantern", "loop", "", "", 0, 0, 0, {}),
    ("Loop Rattle", "loop", "", "", 0, 0, 0, {}),
    ("Loop Voices", "loop", "", "", 0, 0, 0, {}),
    ("Loop Works", "loop", "", "", 0, 0, 0, {}),
    # ---- added in 0.2.0, always at the end
    ("Vibe Tap", "piece", "", "", 0, 0, 0, dict(of="Vibes", len=0.13)),
    ("Glass Tap", "piece", "", "", 0, 0, 0, dict(of="Glass Bell", len=0.11)),
    ("Tine Tap", "piece", "", "", 0, 0, 0, dict(of="Kalimba", len=0.12)),
    ("Log Tap", "piece", "", "", 0, 0, 0, dict(of="Log Drum", len=0.13)),
    ("Bow Bite", "piece", "", "", 0, 0, 0, dict(of="Cello", len=0.18)),
    ("Reed Bite", "piece", "", "", 0, 0, 0, dict(of="Tenor Sax", len=0.13)),
    ("Horn Bite", "piece", "", "", 0, 0, 0, dict(of="Stab Brass", len=0.13)),
    ("Pipe Spit", "piece", "", "", 0, 0, 0, dict(of="Bamboo", len=0.22)),
    ("Steam", "made", "", "", 0, 0, 0, {}),
    ("Scrape", "made", "", "", 0, 0, 0, {}),
    ("Shimmer", "made", "", "", 0, 0, 0, {}),
    ("Spectrum", "made", "", "", 0, 0, 0, {}),
    ("Loop Chatter", "loop", "", "", 0, 0, 0, {}),
    ("Loop Carousel", "loop", "", "", 0, 0, 0, {}),
    ("Loop Piston", "loop", "", "", 0, 0, 0, {}),
]
NAMES = [s[0] for s in SOUNDS]
FIRST = NAMES.index("Loop Works") + 1             # how many there were in 0.1.0
assert len(set(NAMES)) == len(NAMES)
