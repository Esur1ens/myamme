"""Our own phrasebook: short replies and slang the translation model gets wrong.

The model learned from formal text and books. On its own it turns "nein" into
"yes" and "geil" into "horny", so whole short messages are looked up here first,
and slang inside longer ones is swapped for standard words before translating.
"""

import re


def _book(text: str) -> dict[str, str]:
    book = {}
    for entry in text.strip().splitlines():
        phrases, meaning = entry.split(" = ")
        for phrase in phrases.split(" | "):
            book[phrase.strip()] = meaning.strip()
    return book


GERMAN = _book("""
ja | jo | jap | jup | joa = yes
nein | ne | nee | nö | nope = no
doch = yes it is
vielleicht = maybe
klar | ja klar | na klar | klaro = sure
okay | ok | oke = ok
gut = good
sehr gut = very good
schlecht = bad
genau = exactly
richtig = right
falsch = wrong
stimmt | stimmt so = true
echt | wirklich = really
echt? | wirklich? | ernsthaft? = really?
hallo = hello
hi | hey | hey du | na | na du = hey
moin | moin moin | servus = hi
guten morgen = good morning
morgen = morning / tomorrow
guten tag = good day
guten abend = good evening
gute nacht | gn = good night
tschüss | tschau | ciao | tschö = bye
bis später | bis dann | bis nachher = see you later
bis morgen = see you tomorrow
bis gleich = see you in a bit
danke | dankeschön | danke dir | thx = thanks
vielen dank | danke schön | danke sehr = thank you very much
bitte = please / you're welcome
bitte schön | bitteschön | gerne | gern | kein ding | kein problem | kp = no problem
entschuldigung | sorry | tut mir leid = sorry
warte | warte mal | warte kurz | moment | moment mal | sekunde = wait a second
stopp | stop | halt = stop
was | was? | hä | hä? | wie bitte? = what?
wer | wer? = who?
wo | wo? = where?
wann | wann? = when?
warum | warum? | wieso | wieso? | weshalb? = why?
wie | wie? = how?
warum nicht | warum nicht? | wieso nicht? = why not?
und du | und du? | und dir? = and you?
ich auch = me too
ich auch nicht = me neither
ich nicht = not me
du auch = you too
keine ahnung | ka | k.a. | kein plan = no idea
weiß nicht | weiß ich nicht | ich weiß nicht | weiß nich = I don't know
ich weiß = I know
egal | ist egal | mir egal | is egal = doesn't matter
alles gut | alles klar | passt | passt schon = all good
alles gut? | alles klar? = you good?
schon gut = it's fine
wie gehts | wie geht's | wie gehts? | wie geht's? | wie geht es dir? | wie gehts dir? = how are you?
was geht | was geht? | was geht ab | was geht ab? | was los | was los? | was ist los | was ist los? | was läuft? = what's up?
was machst du | was machst du? | was machste | was machst du grad | was machst du gerade? = what are you doing?
wo bist du | wo bist du? = where are you?
bin da | ich bin da | bin hier = I'm here
bin gleich da | bin gleich zurück | bin gleich wieder da = be right back
bin weg | ich bin weg = I'm off
komm | komm her = come here
komm schon | komm jetzt = come on
los | los gehts | los geht's | auf gehts | auf geht's = let's go
schnell = quick
hilfe = help
geil | mega geil | richtig geil | hammer | krass geil = awesome
krass = crazy
nice | cool = nice
süß = cute
schön = nice
schade = too bad
scheiße | scheisse | mist | kacke = shit
verdammt = damn
leck mich | verpiss dich = fuck off
halt die fresse | halt die klappe | halt dein maul | hdf | halts maul = shut up
halt die fresse! | halt die klappe! = shut up!
idiot = idiot
dummkopf | trottel | depp = idiot
arschloch = asshole
quatsch | blödsinn = nonsense
haha | hahaha = haha
ich liebe dich | ild = I love you
hdl | hab dich lieb = love ya
hdgdl = love you lots
lass mal | lass das | lass es = leave it
lass mich in ruhe = leave me alone
kein bock | keinen bock | keine lust | hab kein bock | hab keinen bock | ich hab keinen bock = I don't feel like it
gut gespielt = well played
viel glück = good luck
viel spaß = have fun
herzlichen glückwunsch | glückwunsch = congratulations
alles gute zum geburtstag | alles gute = happy birthday
frohe weihnachten = merry Christmas
guten rutsch | frohes neues | frohes neues jahr = happy new year
gute besserung = get well soon
guten appetit | mahlzeit = enjoy your meal
""")

ENGLISH = _book("""
yes | yeah | yep | yea | yup = ja
no | nope | nah = nein
maybe = vielleicht
sure = klar
ok | okay | k = ok
hi | hey = hey
hello = hallo
good morning = guten Morgen
morning = Morgen
good night | gn = gute Nacht
bye | cya = tschüss
see you | see ya | see you later | see u later = bis später
see you tomorrow = bis morgen
thanks | thx | ty = danke
thank you | thank you very much | thank you so much | tysm = vielen Dank
please | pls | plz = bitte
you're welcome | np | no problem | yw = kein Problem
sorry | my bad = sorry
wait | wait a second | one sec | hold on = warte kurz
stop = stopp
what | what? = was?
who? = wer?
where? = wo?
when? = wann?
why | why? = warum?
how? = wie?
why not | why not? = warum nicht?
really? | for real? | fr? = echt?
and you? | wbu | hbu | wbu? | hbu? | what about you? = und du?
me too | same = ich auch
idk | i don't know | i dont know | dunno = keine Ahnung
idc | i don't care | i dont care = mir egal
nvm | never mind | nevermind = egal
all good = alles gut
how are you | how are you? | how r u | hru = wie geht's?
what's up | whats up | what's up? | sup | wsp | wassup = was geht?
what are you doing | what are you doing? | wyd | wyd? | watchu doing | whatcha doing? = was machst du?
where are you | where are you? | wya | wru = wo bist du?
brb | be right back = bin gleich wieder da
gtg | g2g | i gotta go | i have to go = ich muss los
omw | on my way | i'm on my way | im on my way = bin unterwegs
wait for me = warte auf mich
let's go | lets go | lfg = los geht's
come on = komm schon
nice | cool = nice
awesome | sick | dope = geil
crazy | wild = krass
cute = süß
shit = Scheiße
damn = verdammt
wtf | wth | what the fuck | what the hell = was zum Teufel
wtf? | what the fuck? = was zum Teufel?
omg = oh mein Gott
stfu | shut up = halt die Klappe
fuck off = verpiss dich
lol | lmao | xd | haha | rofl = lol
gg | wp = gg
ggwp | well played = gut gespielt
glhf | gl hf = viel Glück und viel Spaß
gl | good luck = viel Glück
have fun | hf = viel Spaß
i love you | ily = ich liebe dich
help = Hilfe
true | facts = stimmt
wrong = falsch
bro = Bruder
impressed = beeindruckt
congrats | congratulations = Glückwunsch
happy birthday = alles Gute zum Geburtstag
merry christmas = frohe Weihnachten
happy new year = frohes neues Jahr
i'm tired | im tired = ich bin müde
""")

# (pattern, standard wording) applied inside longer messages.
_GERMAN_SLANG = [(re.compile(rf"(?<!\w)(?:{pattern})(?!\w)", re.IGNORECASE), plain) for pattern, plain in [
    (r"(?:digga|digger|diggah|diggi|dicker)", "Bruder"),
    (r"kein(?:en)? bock(?: mehr)? (?:auf|zu)", "keine Lust auf"),
    (r"kein(?:en)? bock mehr", "keine Lust mehr"),
    (r"kein(?:en)? bock", "keine Lust"),
    (r"bock", "Lust"),
    (r"zocken", "spielen"),
    (r"zockst", "spielst"),
    (r"zocke", "spiele"),
    (r"zockt", "spielt"),
    (r"gezockt", "gespielt"),
    (r"was los", "was ist los"),
    (r"geil", "toll"),
    (r"geile[rsnm]?", "tolle"),
    (r"nich", "nicht"),
    (r"grad", "gerade"),
    (r"hab", "habe"),
    (r"is", "ist"),
    (r"nix", "nichts"),
    (r"vllt|vlt|vielleich", "vielleicht"),
    (r"iwie", "irgendwie"),
    (r"iwas", "irgendwas"),
    (r"wg", "wegen"),
    (r"mega", "sehr"),
    (r"alter(?=[!?.]*$)", "Mann"),
    (r"labern", "reden"),
    (r"laber", "rede"),
    (r"pennen", "schlafen"),
    (r"penn", "schlafe"),
    (r"checkst", "verstehst"),
    (r"checke", "verstehe"),
]]
_ENGLISH_SLANG = [(re.compile(rf"(?<!\w)(?:{pattern})(?!\w)", re.IGNORECASE), plain) for pattern, plain in [
    (r"u", "you"), (r"ur", "your"), (r"r", "are"), (r"idk", "I don't know"), (r"rn", "right now"),
    (r"tmrw|tmr", "tomorrow"), (r"pls|plz", "please"), (r"thx|ty", "thanks"), (r"bc|cuz|cause", "because"),
    (r"wanna", "want to"), (r"gonna", "going to"), (r"gotta", "have to"), (r"dont", "don't"), (r"cant", "can't"),
    (r"im", "I'm"), (r"i", "I"), (r"btw", "by the way"), (r"ngl", "honestly"), (r"tbh", "to be honest"),
    (r"mom", "mum"), (r"omw", "on my way"), (r"wtf", "what the hell"),
]]
_EDGES = re.compile(r"^(.*?)([.!…]*)$")


def look_up(sentence: str, source: str) -> str | None:
    """The meaning of a whole short message, or None if it isn't in the book."""
    book = GERMAN if source == "de" else ENGLISH
    wanted = sentence.lower().replace("’", "'")
    if wanted in book:
        return book[wanted]
    words, ending = _EDGES.match(wanted).groups()
    return book[words.strip()] + ending if ending and words.strip() in book else None


# Chat rarely has question marks, and without one the model writes a statement.
_QUESTION = {
    "de": re.compile(r"(?:\w+, )?(?:(?:was|wer|wo|wann|warum|wieso|weshalb|wie|woher|wohin|wem|wen|welche[rsnm]?)\b"
                     r"|\w+(?:st|t) (?:du|ihr)\b|(?:sollen|wollen|können|gehen|müssen|spielen) wir\b"
                     r"|(?:kann|darf|soll|muss) (?:ich|man|er|sie)\b)", re.IGNORECASE),
    "en": re.compile(r"(?:what|who|where|when|why|how|which|are|is|do|does|did|can|could|will|would|should|have|has)"
                     r" (?:you|i|we|they|he|she|it|is|are|do|does|did|the|your|my|that|this|many|much|long|old)\b",
                     re.IGNORECASE),
}


def standard(sentence: str, source: str) -> str:
    """Rewrite chat style as the full sentences the model was trained on."""
    for pattern, plain in _GERMAN_SLANG if source == "de" else _ENGLISH_SLANG:
        sentence = pattern.sub(plain, sentence)
    sentence = sentence[:1].upper() + sentence[1:]
    if sentence[-1:].isalnum():
        sentence += "?" if _QUESTION[source].match(sentence) else "."
    return sentence
