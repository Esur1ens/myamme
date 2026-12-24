"""Tell German from English, one short line at a time.

Chat lines are often two or three words, too short for general language
detectors, so this counts everyday words that belong to only one of the two.
"""

import re

_GERMAN = set("""
ab aber alle allem allen aller alles als also am an andere anderen auch auf aus bald bei beim bekommen besser bin bis
bist bitte brauche brauchen brauchst bruder da dabei dachte dafür dagegen daheim damit danach dank danke dann daran
darauf darf darfst das dass davon dazu dein deine deinem deinen deiner dem den denke denken denkst denn der des
deutsch deutschland dich die dies diese diesem diesen dieser dieses digga digger dir doch dort dran drauf du durch
dürfen echt ein eine einem einen einer eines einfach einmal erst erste ersten es essen etwas euch euer eure fast
fertig finde finden findest frage fragen frau freund freunde freundin freut früh für ganz gar geben gefällt gegen geh
gehe gehen gehst geht geil gekommen gemacht genau genug gerade gern gerne gesagt gesehen gestern gewesen gewonnen gib
gibt gibts ging glaub glaube glaubst gleich glück gleiche groß große gute guten guter gutes hab habe haben habt halt
hallo hast hat hatte hatten hattest hause heißt helfen heute hier hilf hilfe hin hinter hoch hoffe holen hör ich ihm
ihn ihnen ihr ihre ihren ihrer im immer ins irgendwie ist ja jahr jahre jede jeden jeder jemand jetzt junge kam kann
kannst kaputt kaum kein keine keinen keiner klar kleine komm komme kommen kommst kommt können könnte könntest konnte
krank krass kriege kriegen kurz lange langsam lass lassen lasst laufen laut leben leid leider letzte leute lieb liebe
lieber links los lust mach mache machen machst macht machts mag magst mal man manchmal mehr mein meine meinem meinen
meiner meinst mensch menschen mich mir mit möchte möchtest möglich morgen müde muss müssen musst musste mutter nach
nacht nachher nächste nächsten nah naja name natürlich ne neben nee nehmen nein nett neu neue neuen nicht nichts nie
niemand nimm nix noch nochmal nö nur ob oben obwohl oder ohne okay paar passiert platz qualle quatsch raus recht
rechts rein richtig rum sache sachen sag sage sagen sagst sagt schade schaffen schau schauen scheiß scheiße schlafen
schlecht schnell schon schön schöne schönen schreib schreiben schule schuld schwer sehe sehen sehr sei seid sein seine
seinem seinen seiner seit selber selbst sich sicher sie sieht sind so sofort sogar soll sollen sollte sollten solltest
sonst spaß spät später spiel spiele spielen spielst spielt sprechen stimmt tag tage tschüss tun tut über überhaupt
uhr um und uns unser unsere unten unter vater verdammt vergessen verloren verstehe verstehen verstehst viel viele
vielen vielleicht vom von vor vorbei wann warte warten warum was weg wegen weil weiß weißt weit weiter welche welcher
welches wem wen wenig weniger wenn wer werde werden wie wieder wieso will willst willkommen wir wird wirklich wirst
wo woche woher wohin wohl wollen wollte wollten wünsche würde würden würdest wurde wurden zeit ziemlich zu zuerst zum
zur zurück zusammen zwei zwischen abend arbeit auto buch geburtstag geld gemeinsam gruppe hund katze kind kinder
nachricht runde schatz straße stunde stunden tür wasser welt wetter wochenende
""".split())
_ENGLISH = set("""
a about after again all already always am an and another any anyone anything are aren't around as ask at away back bad
be because been before being best better big both bro but buy by bye call came can can't cause cannot come coming
could couldn't day did didn't do does doesn't doing don't done down eat even ever every everyone everything feel few
find first for forgot found friend friends from fuck fucking funny game gave get getting girl give go goes going gone
gonna good got great guess guy guys had happen happened happy hard has hate have haven't having he hear heard hello
help her here hey hi him his home hope how i i'll i'm i've if i'd in into is isn't it it's its just keep kind knew
know last later leave left let let's like little live lol long look looking lost lot love made make making man many
maybe me mean mine miss month more morning most much must my myself need never new next nice night no nobody not
nothing now of off oh old on once one only or other our out over own people place play played playing please pretty
put ready real really right said same saw say saying says see seen send she should shouldn't show shut sleep so some
someone something soon sorry still stop stupid stuff such sure take talk talking tell than thank thanks that that's
the their them then there there's these they they're thing things think this those though thought through time tired
to today together told tomorrow tonight too tried true try trying two under understand until up us use very wait
waiting wanna want wanted wants was wasn't watch water way we we're week well went were what what's when where which
while who whole why will win with without won won't work working world would wouldn't wow wrong wtf yeah year years
yes yesterday yet you you're you've your yours impressed eating next watchu
""".split())
# Words both languages use say nothing about which one it is.
_BOTH = (_GERMAN & _ENGLISH) | {"in", "die", "so", "man", "war", "hat", "will", "bad", "also", "am", "an", "was",
                               "warm", "arm", "hand", "okay", "ok", "name", "ne", "kind", "links", "los", "tag",
                               "hey", "hi", "bald", "her", "not", "wow", "lol", "bro"}
_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?")
_GERMAN_SPELLING = re.compile(r"[äöüß]|sch|ung$|keit$|heit$|lich$|^ge\w+t$|cht|tz|pf|ieren$")


def language_of(line: str) -> str:
    """"de", "en", or "" when it looks like neither."""
    words = [w.lower().replace("’", "'") for w in _WORD.findall(line)]
    if not words:
        return ""
    german = sum(w in _GERMAN and w not in _BOTH for w in words)
    english = sum(w in _ENGLISH and w not in _BOTH for w in words)
    if german != english:
        return "de" if german > english else "en"
    # Only shared or unknown words left: judge by what German words look like.
    shared = sum(w in _BOTH for w in words)
    unknown = [w for w in words if w not in _GERMAN and w not in _ENGLISH]
    if any(_GERMAN_SPELLING.search(w) for w in unknown):
        return "de"
    if german or (shared and len(words) > 1 and any(w in _GERMAN for w in words)):
        return "de"
    return ""
