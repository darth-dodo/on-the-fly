"""Make the first case's 12 images through OpenRouter.

python3 make_art.py [name ...]   e.g. title city-london
python3 make_art.py "city-lima=scene to draw"   for a generated case
Existing files are skipped: delete one to redo it.

python3 make_art.py --webp       the WebP copies that are missing, for free. The game shows those
"""
import base64, json, os, re, subprocess, sys, urllib.error, urllib.request
from pathlib import Path

MODEL = os.environ.get("IMAGE_MODEL", "meta/muse-image-2")
CAP = 5.00       # US dollars, all runs together
RESERVE = 0.25   # booked before each call, replaced by the real cost after it
MAX_BYTES = 350_000
ENV = Path(__file__).resolve().parents[2] / "cantastorie/.env"
OUT = Path(__file__).resolve().parent / "assets"
TMP = Path(__file__).resolve().parent / ".art"
LEDGER = TMP / "spend.json"
API = os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

STYLE = (
    "Full bleed flat screen-print illustration in a mid-century travel art style. Bold simplified shapes, "
    "hard edges, flat areas of colour, no outlines, no gradients, no photorealism. Strictly limited palette: "
    "ink navy, brick red, mustard yellow, warm cream, muted teal. Light paper grain. "
    "Full bleed: the scene and its background colour run off all four edges of the canvas. "
    "No border, no margin, no frame, no paper edge around the picture. "
    "Absolutely no text, letters, numbers, signage, logos, flags, signatures or watermarks anywhere. "
)
CITY = STYLE + ("Wide landscape scene. The lower third is calm and simple, large quiet flat shapes "
                "with little detail. No people in the foreground. Scene: ")
# The cover of one case: a poster for a crime, not a picture of each word in the title. docs/DESIGN.md has the rule.
# On a phone the top and the bottom are cut off, so what matters stays in the middle.
COVER = (
    "Full bleed flat screen-print illustration, a mid-century film noir mystery poster without words. One single bold idea that reads in one second, "
    "even when the picture is as small as a stamp. Few, very large, simplified shapes with hard edges, flat areas of colour, no outlines, no gradients, "
    "no photorealism. Strictly limited palette: ink navy, brick red, mustard yellow, warm cream, muted teal. Light paper grain. "
    "The stolen object is the hero: one real, believable thing of its kind, whole, easy to recognise, in the centre, between a third and half of the height, the brightest and sharpest shape. "
    "It is lit hard against one large, flat, dark and empty field that fills at least half of the picture. "
    "One thing tells that it is being stolen or holds a secret: its light, its shadow, its reflection, what is inside it or the place where it hangs. "
    "Its name is only a name and may mislead, so draw the kind of thing it is: a painting is a framed picture, never the thing in its title. "
    "The place named last is one small, simple, quiet outline, far away or through a window. "
    "No clouds, no birds, no leaves, no plants, no big sun, no decoration that the idea does not need. No people, no faces, no hands. "
    "Everything important sits in the middle half of the height, because the top and the bottom are cut off. "
    "The scene runs off all four edges: no border, no margin, no frame around the picture. Anything written on the object is only plain flat lines. "
    "Absolutely no text, letters, numbers, signage, logos, flags, signatures or watermarks anywhere. Object and place: ")
TRAVEL = STYLE + ("Wide scene with a strong feeling of movement and a large calm area of sky in the upper left. "
                  "No landmark, no famous building, no people, no licence plate. Scene: ")
FACE = STYLE + (
    "Square head and shoulders portrait of one invented adult, a charming rogue with a sly, warm half smile, "
    "facing the viewer in three quarter view, fully clothed, no hat, centred, whole head visible with space above. "
    "Plain flat muted teal background with one large mustard circle behind the head. "
    "Natural human skin tone in flat colour, simple well formed face. "
    "Not based on any real person or existing character. Person: ")
CAST = FACE.replace("Person: ", "Hair and skin are a few large smooth flat shapes with clean edges, no fine strands. "
                    "The head fills at most half the height, shoulders and chest visible. Person: ")

PROMPTS = {
    "city-london": CITY + "London, Tower Bridge over the Thames at dusk, seen from the river bank, calm river below. "
                   "Teal and navy sky and teal water, both touching the left and right edges of the canvas.",
    "city-budapest": CITY + "Budapest, the Hungarian Parliament building with its central dome and spires, "
                     "seen across a calm Danube at golden hour. "
                     "Solid mustard sky filling the top corners, plain teal water filling the bottom corners.",
    "city-istanbul": CITY + "Istanbul, skyline with a great domed mosque and slender minarets, Galata Tower on a hill, "
                     "one small ferry on the calm Bosphorus, gulls in the sky.",
    "city-nairobi": CITY + "Nairobi, the modern city skyline with the round tower of the Kenyatta International Convention Centre, "
                    "seen from the grassland of Nairobi National Park, flat topped acacia trees and one giraffe in the middle distance.",
    "city-kyoto": CITY + "Kyoto, the five storey Yasaka Pagoda above traditional tiled wooden rooftops, "
                  "soft teal hills behind, "
                  "one maple branch in an upper corner. Solid mustard sky filling the top corners. The bottom third is only "
                  "a wide, plain, empty stone lane in flat cream and teal, reaching both side edges.",
    "city-lisbon": CITY + "Lisbon, a yellow vintage tram climbing a steep street of tiled pastel houses, the river Tagus beyond, calm cobbled street below. No readable signs.",
    "city-mexicocity": CITY + "Mexico City, the Palacio de Bellas Artes with its layered dome, jacaranda trees, distant volcanoes, calm empty plaza below. No readable signs.",
    "city-quebeccity": CITY + "Quebec City in winter, the Chateau Frontenac on its cliff above old stone houses and ramparts, calm snowy ground below. No readable signs.",
    "city-marrakech": CITY + "Marrakech, the square Koutoubia minaret above low red walls and palm trees, Atlas mountains beyond, calm sandy ground below. No readable signs.",
    "city-valletta": CITY + "Valletta, honey coloured harbour bastions, the large dome and slim spire of the skyline, a small painted boat, calm harbour water below. No readable signs.",
    "city-wrong": CITY + "a generic modern airport arrivals hall, empty baggage carousel with one lonely suitcase, "
                  "tall windows with a parked plane outside, wide empty floor. All screens are blank flat colour.",
    # Places in space, for the stories from atlas-space.json. A postcard shows the middle of the picture.
    "city-olympusmons": CITY + "Olympus Mons on Mars, one immense, very broad shield volcano with gentle slopes, a wide flat summit with a sunken crater and a steep cliff around its foot, in the centre. Brick red plains, a plain butterscotch mustard sky with two tiny pale moons. A small cream dome settlement with lit windows at its foot.",
    "city-tychocrater": CITY + "Tycho Crater on the Moon, a great round crater with terraced walls and one sharp mountain peak in the centre of its floor, seen from the rim. Cream and teal grey ground with hard navy shadows, a plain deep navy sky. The Earth hangs above the peak as a small teal and cream ball. One small domed station with lit windows on the crater floor.",
    "city-maxwellmountains": CITY + "The Maxwell Mountains on Venus, a massive steep mountain range in the centre, its highest slopes capped with a pale cream metallic frost, above dark brick red lowlands with old lava flows. A thick plain mustard orange sky, heavy flat bands of cloud, no sun, no moon. One small round navy station with lit windows on a ledge.",
    "city-moontitan": CITY + "Titan, the moon of Saturn, a calm dark navy lake of liquid methane between low brick red hills and dunes, under a thick hazy mustard orange sky. The huge pale ball of Saturn with its thin rings seen faintly through the haze in the centre. One small boat and a small dome with a lit window on the far shore.",
    "city-mooneuropa": CITY + "Europa, the moon of Jupiter, a smooth bright cream ice plain crossed by long curved brick red cracks that run to the horizon. Huge Jupiter with mustard, cream and brick red bands and its red spot stands in the centre of a plain deep navy sky. A small teal domed harbour with lit windows at the edge of a crack.",
    "city-enceladus": CITY + "Enceladus, the moon of Saturn, a very bright cream ice field with teal cracks, and a row of tall pale geysers shooting up from the ground into a plain deep navy sky in the centre. High in the sky behind them the whole of Saturn, one complete smooth round ball in mustard and cream bands, with one thin level ring as a straight line across its middle. One small station with lit windows on the ice.",
    "city-crabnebula": CITY + "The Crab Nebula in deep space, one large oval cloud in the centre, a pale teal and cream glow inside a tangled net of brick red and mustard threads, with one tiny bright cream star in the middle. All around it, down to the bottom edge, only plain deep navy space with a few small stars: no ground, no hills, no horizon. Low in the middle one tiny ring shaped space station with lit windows floats freely.",
    "city-horseheadnebula": CITY + "The Horsehead Nebula in deep space, a dark navy cloud of dust in the centre shaped like the head and neck of a horse in profile, rising from a dark bank of cloud, in front of a glowing brick red curtain of gas with faint stripes. A few cream stars. Below it, one tiny rocket with a mustard window light.",
    "city-andromedagalaxy": CITY + "The Andromeda Galaxy in deep space, one large tilted spiral disc in the centre, a bright cream core, mustard and teal arms and brick red dust lanes, with two small round companion galaxies beside it. All around it, down to the bottom edge, only plain deep navy space with a few small stars: no ground, no hills, no horizon. Low in the middle one tiny rocket with lit windows flies freely.",
    # Between two places. They must not look like any real one, or a player would take them for a clue.
    "travel-air-day": TRAVEL + "high above a sea of large rounded clouds at sunset, seen from a passenger's seat. One long airliner wing "
                      "reaches in from the lower right. A big low mustard sun, cream and brick red sky, teal cloud tops.",
    "travel-air-night": TRAVEL + "high above a sea of large rounded clouds at night, seen from a passenger's seat. One long airliner wing "
                        "reaches in from the lower right. A big cream moon and a few stars, deep navy sky, dark teal cloud tops.",
    "travel-road-day": TRAVEL + "an ordinary tree lined city street at sunset seen from behind, with one mustard yellow taxi driving away down the "
                       "middle of the wide empty road, plain apartment houses on both sides, a big low mustard sun at the end of the street, long shadows.",
    "travel-road-night": TRAVEL + "an ordinary tree lined city street at night seen from behind, with one mustard yellow taxi driving away down the "
                         "middle of the wide empty road, plain dark apartment houses on both sides with some lit windows, street lamps, a cream moon, deep navy sky.",
    "thief-ines": FACE + "a woman in her fifties, sleek chin length silver hair, plain solid navy high collared coat with no red on it, light natural skin, "
                  "one hand raised to her chin wearing a bright green glove, the green glove clearly visible.",
    "thief-bruno": FACE + "a broad shouldered man in his forties, wavy black hair and a neat black moustache, "
                   "mustard jacket, a thick brick red scarf wrapped around his neck. No glasses. Hands not visible.",
    "thief-odette": FACE + "a woman in her thirties, big curly red hair, cream blouse and navy waistcoat, "
                    "one hand raised to her collar wearing a bright green glove, the green glove clearly visible. No scarf.",
    "thief-casper": FACE + "a lean man in his sixties, swept back silver hair and short silver beard, navy sailor's pea coat, "
                    "a brick red scarf knotted at his neck. No glasses. Hands not visible.",
    "thief-mina": FACE + "a woman in her late twenties, short black bob with a straight fringe, large round glasses "
                  "with thin dark frames, mustard roll neck jumper and navy jacket. No scarf. Hands not visible.",
    "thief-perin": CAST + "a slim Indian woman in her late sixties, silver hair in a neat low bun, light brown skin, long elegant nose, cream high necked blouse and navy cardigan, large round glasses with thin dark frames. No scarf. Hands not visible.",
    "thief-omkar": CAST + "a big, heavy, round faced Indian man in his thirties, short thick black hair and a full black beard, brown skin, cream jacket, a large mustard yellow bow tie at the collar of a dark navy shirt, the bow tie big and clearly visible. No glasses, no scarf. Hands not visible.",
    "thief-lourdes": CAST + "a full figured Indian woman in her forties, shoulder length wavy red hair dyed with henna, brown skin, smooth plain cheeks with no highlight patches, cream velvet jacket, a large mustard yellow bow tie at the collar of a dark navy shirt, the bow tie big and clearly visible. No glasses, no scarf. Hands not visible.",
    "thief-haroon": CAST + "a tall thin Indian man in his late fifties, short curly silver hair in flat cool light grey with mid grey shadows, not cream and not yellow, clean shaven with thick dark eyebrows, brown skin, cream linen jacket, a thick brick red scarf wrapped around the neck. No glasses. Hands not visible.",
    "thief-meenal": CAST + "a young Indian woman in her early twenties, one long thick black braid over the front of her shoulder, dark brown skin, mustard jacket, a thick brick red scarf wrapped around the neck. No glasses. Hands not visible.",
    "thief-wilma": CAST + "a sturdy woman in her seventies, very short cropped spiky silver hair in flat cool light grey with mid grey shadows, not cream and not yellow, light skin with laugh lines, muted teal boiler suit, a large mustard yellow bow tie at the collar of a dark navy shirt, the bow tie big and clearly visible. No glasses, no scarf. Hands not visible.",
    "thief-deniz": CAST + "a slender Turkish German man in his late twenties, chin length straight black hair tucked behind his ears, light olive skin, clean shaven, cream roll neck jumper, one hand raised to his chin wearing a bright green glove, the green glove clearly visible. No glasses, no scarf.",
    "thief-linh": CAST + "a Vietnamese woman in her forties with clearly East Asian features, dark brown eyes and dark eyebrows, short asymmetric golden blond dyed hair, warm tan skin, muted teal jacket, a large mustard yellow bow tie at the collar of a dark navy shirt, the bow tie big and clearly visible. No glasses, no scarf. Hands not visible.",
    "thief-kojo": CAST + "a broad Black German man in his fifties, tall flat top black hair and a black goatee, dark brown skin, brick red roll neck jumper and navy jacket, large round glasses with thin dark frames. No scarf. Hands not visible.",
    "thief-jagoda": CAST + "a plump round faced woman in her thirties, long straight bright red hair with a centre parting, fair skin with freckles, navy dress with a cream collar, one hand raised to her chin wearing a bright grass green glove, not teal, the green glove clearly visible. No glasses, no scarf.",
    "thief-ifeoma": CAST + "a Nigerian woman in her forties with very short cropped bleached blond hair, dark brown skin, high cheekbones, brick red tailored jacket, a large mustard yellow bow tie at the collar of a dark navy shirt, the bow tie big and clearly visible. No glasses, no scarf. Hands not visible.",
    "thief-evaristo": CAST + "a stout Uruguayan man in his sixties, round face, combed back thick silver hair and a short silver moustache, both in flat cool light grey with mid grey shadows, not cream and not yellow, tanned skin, cream waistcoat, a large mustard yellow bow tie at the collar of a dark navy shirt, the bow tie big and clearly visible. No glasses, no scarf. Hands not visible.",
    "thief-nabil": CAST + "a slim Lebanese man in his twenties, bleached blond curly hair with short sides and dark eyebrows, light brown skin, light stubble, brick red bomber jacket and cream shirt, large round glasses with thin dark frames. No scarf. Hands not visible.",
    "thief-fenella": CAST + "a big, broad shouldered Scottish woman in her sixties, golden yellow blond hair piled up in a loose high bun, fair skin with plain cheeks, navy knitted cardigan and cream blouse, large round glasses with thin dark frames. No scarf. Hands not visible.",
    "thief-anton": CAST + "a tall Estonian man in his forties, short red hair and a long full red beard in one plain red shape, closed mouth, no highlights in the beard, fair skin, navy roll neck jumper and mustard waistcoat, large round glasses with thin dark frames. No scarf. Hands not visible.",
    "thief-bhavesh": CAST + "a small, wiry Indian man in his forties, bleached golden blond hair combed up into a tall smooth quiff, dark eyebrows and a thin dark moustache, brown skin, narrow face, plain navy jacket and cream shirt, a thick brick red scarf wrapped around the neck. No glasses. Hands not visible.",
    "thief-revathi": CAST + "a tall, stately Indian woman in her fifties, thick black hair with no grey in a large round bun high on the head, deep brown skin, strong jaw, plain cheeks, brick red high necked tunic, one hand raised to her chin wearing a bright grass green glove, not teal, the green glove clearly visible. No glasses, no scarf.",
    "city-smallmagellaniccloud": CITY + "The Small Magellanic Cloud, a small galaxy seen from a harbour that floats in open space. One glowing irregular galaxy, a soft lopsided cream and pale teal cloud made of hundreds of tiny dots of stars, densest in the middle and thinning out at the edges, with only a few very small mustard and brick red dots and no large patches, large in the centre of a plain deep navy sky. Below it in the middle one long dark dock floats in space, with a row of small round mustard lights and a few rounded cream and teal domes with lit windows. Under the dock only plain navy space with a few stars: no ground, no water, no hills, no plants.",
    "city-thehyades": CITY + "The Hyades star cluster in deep space. In the centre about twenty five separate round stars of many different sizes, scattered loosely and unevenly like a flock of birds that only roughly forms a wide wedge lying on its side, with gaps and strays, never a neat line and never a letter: four large orange ones with brick red rims, the others small and pale cream. Plain deep navy sky. Below them in the middle one round platform floats in space with a small late night bar under a glass dome, a little empty stage lit by one lamp, a few empty stools and warm mustard light. Under the platform only plain navy space with a few stars: no ground, no water, no hills, no trees. Nobody in it.",
    "city-lagoonnebula": CITY + "The Lagoon Nebula in deep space. In the centre one large glowing cloud of gas in soft brick rose and mustard gold, with a dark navy curved lane running through its middle and a cluster of small cream stars. Plain deep navy sky around it. Below it one long flat deck floats in space and carries a night market, a row of stalls with striped awnings in cream, brick red and teal and round hanging lamps. Under the deck only plain navy space with a few stars: no ground, no beach, no water, no hills, no trees, no plants. All the stalls are plain, nobody in the foreground.",
    "city-aldebaran": CITY + "Aldebaran, a giant orange star. One huge round star in flat mustard orange with a thin brick red rim stands low in the centre of a plain deep navy sky with a few small stars. In front of it the dark outline of one last long landing platform with small lit lamps, and three simple invented rounded ships parked on it, plain and without markings.",
    "city-argyreplain": CITY + "The Argyre Plain on Mars, a wide flat dusty brick red plain ringed by a long low line of rugged hills on the horizon, under a plain butterscotch mustard sky. In the centre a small group of three rounded cream market halls with lit mustard windows and one tall simple open landing gate. Dry bare dust and a few stones only: no water, no river, no teal streaks on the ground, no plants, no clouds.",
    "city-beethovencrater": CITY + "The Beethoven Crater on Mercury, a vast shallow crater whose low worn rim curves in a wide arc through the picture, bare cream and warm grey ground with many small craters and hard navy shadows, under a plain deep navy sky with a few stars. In the centre on the edge of the rim stands one small round observatory with an open dome and lit windows. Bare rock only: no water, no plants, no clouds.",
    "city-seaofcrises": CITY + "The Sea of Crises on the Moon, a completely flat dark teal grey plain of smooth old lava with a few tiny craters and a gently curved horizon, under a plain deep navy sky. In the centre of the sky hangs the full Earth as one perfect circle, fully lit, a teal disc with simple cream shapes of land, with no shadow, no dark side and nothing behind it. Below it in the middle a row of five low cream domes with lit mustard windows. Only grey and teal rock, nothing red: dry and bare, no water, no waves, no reflections, no plants, no clouds.",
    "city-mounthuygens": CITY + "Mount Huygens on the Moon, one very tall broad rounded mountain in cream and grey with hard navy shadows in the centre, rising above a flat dark plain, under a plain deep navy sky with a few stars. A thin cable lift with two small brick red cabins runs up its side to one small glass station with lit windows near the top. Dry bare rock only: no snow, no water, no plants, no clouds.",
    "city-raditladicrater": CITY + "The Raditladi Crater on Mercury, a smooth pale cream crater floor with a few long curved navy cracks and a broken inner ring of small sharp peaks in the centre, seen from above its rim, under a plain deep navy sky. One very large mustard sun stands in the sky above the peaks. On the rim in front one small dock with a row of round lit lamps. Dry bare rock only: no water, no plants, no clouds.",
}


def prompt_of(name, scene):
    """A cover has the name that onthefly/writing/pictures.py made for it. All the others are places."""
    return (COVER if re.fullmatch(r"city-cover[a-p]{20}", name) else CITY) + scene


def api_key():
    if "OPENROUTER_API_KEY" in os.environ:  # empty when a Sprites connector adds the key
        return os.environ["OPENROUTER_API_KEY"]
    found = re.search(r"^(?:export\s+)?OPENROUTER_API_KEY\s*=\s*[\"']?([^\"'\s#]+)", ENV.read_text(), re.M)
    if not found:
        sys.exit("OPENROUTER_API_KEY not found")
    return found.group(1)


def spent():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else 0.0


def generate(name, key, **more):
    """`more` goes into the request, such as the character sheets from characters/draw.py."""
    before = spent()
    if before + RESERVE > CAP:
        sys.exit(f"Stopped at the spending cap: ${before:.4f} used")
    LEDGER.write_text(json.dumps(before + RESERVE))
    body = {"model": MODEL, "prompt": PROMPTS[name], "resolution": "1K",
            "aspect_ratio": "1:1" if name.startswith("thief") else "3:2", **more}
    request = urllib.request.Request(
        API + "/images", json.dumps(body).encode(),
        {"Content-Type": "application/json", **({"Authorization": "Bearer " + key} if key else {})})
    try:
        with urllib.request.urlopen(request, timeout=240) as response:
            reply = json.load(response)
    except urllib.error.HTTPError as error:
        LEDGER.write_text(json.dumps(before))  # failed generations are not billed
        sys.exit(f"{name}: HTTP {error.code} {error.read(500).decode(errors='replace')}")
    cost = reply.get("usage", {}).get("cost")
    if cost is None:
        cost = RESERVE
    LEDGER.write_text(json.dumps(before + cost))
    raw = TMP / f"{name}.raw"
    raw.write_bytes(base64.b64decode(reply["data"][0]["b64_json"]))
    print(f"{name}: ${cost:.4f}, total ${before + cost:.4f}", flush=True)
    return raw


def save_card(picture):
    """A small copy for the front page, where a case is shown by its first place."""
    card = picture.name.replace("city-", "card-")
    if card == picture.name or (OUT / card).exists():
        return
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(picture), "-vf", "scale=640:-2", "-q:v", "5", str(TMP / card)],
                   check=True, capture_output=True)
    (TMP / card).replace(OUT / card)


def save_jpeg(raw, target):
    width = "600" if target.name.startswith("thief") else "1200"
    small = TMP / target.name
    for quality in (3, 5, 8, 12, 18):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-vf", f"scale={width}:-2",
                        "-q:v", str(quality), str(small)],
                       check=True, capture_output=True)
        if small.stat().st_size < MAX_BYTES:
            small.replace(target)  # in one step, because a picture that exists is never made again
            return
    sys.exit(f"{target.name}: still over {MAX_BYTES} bytes")


def save_webp(picture):
    """A copy of about half the size. The JPEG stays for link previews, which not every chat app shows as WebP."""
    copy = picture.with_suffix(".webp").name
    if (OUT / copy).exists() and (OUT / copy).stat().st_mtime >= picture.stat().st_mtime:
        return
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(picture), "-c:v", "libwebp", "-quality", "80",
                    "-compression_level", "6", str(TMP / copy)],
                   check=True, capture_output=True)
    (TMP / copy).replace(OUT / copy)


if __name__ == "__main__":
    if sys.argv[1:] == ["--webp"]:
        TMP.mkdir(parents=True, exist_ok=True)
        for picture in sorted(OUT.glob("*.jpg")):
            save_webp(picture)
        sys.exit()
    names = []
    for arg in sys.argv[1:] or list(PROMPTS):
        name, _, scene = arg.partition("=")
        if scene:
            if not re.fullmatch(r"city-[a-z]+", name):
                sys.exit(f"Bad name: {name}")
            PROMPTS[name] = prompt_of(name, scene)
        names.append(name)
    if unknown := set(names) - set(PROMPTS):
        sys.exit(f"Unknown: {', '.join(unknown)}")
    OUT.mkdir(exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    key = api_key()
    for name in names:
        target = OUT / f"{name}.jpg"
        if target.exists():
            print(f"{name}: exists, skipped")
        else:
            save_jpeg(generate(name, key), target)
        try:
            save_card(target)
            for picture in {target, OUT / target.name.replace("city-", "card-")}:
                save_webp(picture)
        except (OSError, subprocess.CalledProcessError) as error:  # the page then shows the full picture
            print(f"{name}: no small copies, {error!r}")
