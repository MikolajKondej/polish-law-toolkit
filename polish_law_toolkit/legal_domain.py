"""Which fields of law an act belongs to (tax law, criminal law, ...), as a list filter.

The source does not classify acts into fields of law.  What it does give is the
act's title and a free list of subject keywords (ELI `keywords`, e.g.
"podatki", "ulgi podatkowe", "kodeks karny"), which is enough to sort acts into a
dozen broad fields without a hand-kept list of acts.  An act can belong to several
fields (the act on tax on goods and services is tax law and also a bit of
trade), so this is a set of tags, not a tree.

The title is read first and the keywords only when the title says nothing.
The keywords of a big act are broad and noisy - the VAT act lists "rolnictwo"
and "transport morski" among forty others, and tagging it as agricultural law
would make the filter useless - while the title of an act is its own claim
about what it is.  A regulation whose title says "w sprawie wypłat z żeglugi
śródlądowej" tells us less, and there the keywords decide.

Like `act_type`, kept in the core and made of pure functions, so every module
that lists acts can offer the same filter without importing another.
"""

from __future__ import annotations

import json
import re
from typing import Iterable, Mapping

#: key, label shown on the page, pattern on the title, pattern on a single keyword.
#: Patterns run on lower-case text; a pattern is a stem, not a whole word, because
#: Polish endings change ("podatek", "podatku", "podatkowa").
_FIELDS = (
    ("podatkowe", "Podatkowe",
     r"podat|ordynacj\w* podatkow|akcyz|opłat\w* skarbow|opłat\w* paliwow|krajowej administracji skarbowej|"
     r"administracji skarbowej|\bceł|celn|kasach rejestrując|ryczałt|świadczeni\w* pieniężn\w* z tytułu .*podat",
     r"podat|ulgi podatkowe|akcyz|opłata skarbowa|urzędy i izby skarbowe|ryczałt|cła|celne|kasy rejestrujące|"
     r"ordynacja"),
    ("karne", "Karne i wykroczenia",
     r"kodeks karn|kodeks wykroczeń|postępowania karnego|wykonawcz\w* kodeks|przestępczości|prokuratur|"
     r"policj|więzienn|zakład\w* karn|karny skarbowy|odpowiedzialności za czyny",
     r"karne|kodeks karny|wykroczenia|przestępstw|prokuratur|policja|więziennictwo|kary|karne skarbowe"),
    ("cywilne", "Cywilne i rodzinne",
     r"kodeks cywiln|kodeks rodzinn|postępowania cywilnego|księgach wieczystych|prawo spadkow|prawo o notariacie|"
     r"kodeks spółek|prawo upadłościowe|restrukturyzacyjne|prawo własności|prawo autorskie|własności przemysłowej",
     r"cywilne prawo|kodeks cywilny|rodzina|prawo rodzinne|spadki|księgi wieczyste|upadłość|własność intelektualna|"
     r"prawo autorskie|notariat"),
    ("pracy", "Pracy i ubezpieczeń społecznych",
     r"kodeks pracy|ubezpieczeń społecznych|ubezpieczeniu społecznym|emerytur|rent z |zatrudnieni|\bpłac|"
     r"wynagrodzeni|związk\w* zawodow|bhp|bezpieczeństwie i higienie pracy|urlop|pracown|świadczeń rodzinnych|"
     r"pomocy społecznej|zasiłk",
     r"praca|prawo pracy|zatrudnienie|ubezpieczenia społeczne|emerytury i renty|wynagrodzenia|pracownicy|bezrobocie|"
     r"pomoc społeczna|związki zawodowe|renty"),
    ("administracyjne", "Administracyjne i ustrojowe",
     r"konstytuc|kodeks postępowania administracyjnego|samorządzie|gminie|powiecie|województw|sejmu|senatu|wybor|"
     r"referendum|rady ministrów|służbie cywilnej|dostępie do informacji publicznej|ochronie danych osobowych|"
     r"o cudzoziemcach|obywatelstw|dowodach osobistych|ewidencji ludności|prawa o ruchu",
     r"ustrój państwa|samorząd terytorialny|wybory|referendum|konstytucja|administracja publiczna|"
     r"naczelne i centralne organy administracji|służba cywilna|obywatelstwo|cudzoziemcy|dane osobowe"),
    ("finansowe", "Finanse publiczne, banki, rynek kapitałowy",
     r"finansach publicznych|budżet|bankow|nbp|narodowym banku polskim|obrocie instrumentami|funduszach inwestycyjn|"
     r"ubezpieczeniow\w* działalno|rachunkowości|kredyt|nadzorze nad rynkiem finansowym|walut|dewiz|"
     r"papierach wartościowych|pieniężn",
     r"finanse publiczne|budżet|banki|bankowość|papiery wartościowe|giełda|ubezpieczenia gospodarcze|kredyty|"
     r"rachunkowość|waluta|finansowa gospodarka|fundusze inwestycyjne"),
    ("gospodarcze", "Gospodarcze i handel",
     r"przedsiębiorc|zamówień publicznych|konkurencj|konsument|działalności gospodarczej|spółek|rzemiosł|"
     r"handl|zwalczaniu nieuczciwej|zagraniczn\w* handl|inwestycjach zagranicznych|partnerstwie publiczno",
     r"działalność gospodarcza|zamówienia publiczne|handel|konkurencja|ochrona konsumentów|przedsiębiorcy|"
     r"spółki|przemysł|rzemiosło"),
    ("nieruchomosci", "Nieruchomości, budownictwo, planowanie",
     r"prawo budowlane|gospodarce nieruchomościami|zagospodarowaniu przestrzennym|ochronie lokatorów|"
     r"własności lokali|spółdzielni\w* mieszkaniow|geodezyjn|kataster|wywłaszcz|mieszkani|lokali",
     r"nieruchomości|budownictwo|zagospodarowanie przestrzenne|mieszkalnictwo|spółdzielczość mieszkaniowa|"
     r"geodezja|budynki|lokale"),
    ("zdrowie", "Zdrowie i farmacja",
     r"zdrow|leczni|lekarz|farmaceut|leków|lecznicz|produktach leczniczych|chorób|zakaźn|narkomani|"
     r"pacjent|szpital|pielęgniar|ratownictw\w* medyczn|wyrobach medycznych",
     r"zdrowie|służba zdrowia|leki|farmaceutyczne środki|choroby|zawody medyczne|pacjenci|szpitale|"
     r"ratownictwo medyczne|opieka zdrowotna"),
    ("rolnictwo-srodowisko", "Rolnictwo i środowisko",
     r"rolnic|rolnik|leśn|lasach|ochronie środowiska|ochronie przyrody|odpadach|wodne|łowieck|rybołówstw|"
     r"nasiennictw|weterynar|zwierząt|emisji|klimat|gruntów rolnych",
     r"rolnictwo|ochrona środowiska|leśnictwo|ochrona przyrody|odpady|gospodarka wodna|łowiectwo|rybołówstwo|"
     r"zwierzęta|weterynaria|gospodarstwa rolne"),
    ("edukacja", "Edukacja, nauka, kultura",
     r"oświat|szkoln|szkolnictw\w* wyższ|nauk|uczni|nauczyciel|kultur|zabytk|bibliotek|mediach|radiofonii|"
     r"sportu|archiw",
     r"oświata|szkolnictwo|nauczyciele|nauka|kultura|zabytki|biblioteki|sport|szkoły wyższe|edukacja"),
    ("transport", "Transport i łączność",
     r"transport|drogow|kolej|lotnicz|żegluga|żeglugi|morsk|pocztow|telekomunikac|łączności|ruchu drogowym|"
     r"drogach publicznych|pojazd|kierowc|przewozu|spedycj",
     r"transport|drogi|koleje|lotnictwo|żegluga|ruch drogowy|poczta|telekomunikacja|łączność|pojazdy|"
     r"transport lotniczy|transport morski"),
    ("energia", "Energetyka, górnictwo, cyfryzacja",
     r"energ|paliw|\bgaz|górnicz|geologiczn|elektryczn|jądrow|atomow|informatyzacj|cyfrow|usługach drogą elektroniczną|"
     r"krajowym systemie cyberbezpieczeństwa|podpisie elektronicznym",
     r"energetyka|energia|paliwa|gaz|górnictwo|informatyzacja|cyfryzacja|internet|ochrona informacji"),
    ("obrona", "Obrona i bezpieczeństwo",
     r"obrony|wojsk|żołnierz|służb\w* wojskow|straży|bezpieczeństw|stan\w* wyjątkow|stan\w* wojenn|"
     r"obronności|ochronie ludności|zarządzaniu kryzysowym|broni|amunicj|agencji wywiadu|agencji bezpieczeństwa",
     r"obronność|wojsko|żołnierze|służby mundurowe|bezpieczeństwo państwa|straż pożarna|stan wyjątkowy|"
     r"zarządzanie kryzysowe|broń|bezpieczeństwo publiczne"),
)

#: The filter's values as they appear in the address (`?dziedzina=`), with the page's label.
FIELDS = tuple((key, label) for key, label, _t, _k in _FIELDS)
_KEYS = {key for key, _ in FIELDS}
_COMPILED = tuple((key, re.compile(title, re.I), re.compile(kw, re.I)) for key, _l, title, kw in _FIELDS)


def keywords_of(raw: str | Iterable[str] | None) -> list[str]:
    """The keyword list from what the database holds (`keywords_json`) or an already read list."""
    if not raw:
        return []
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            return []
    return [str(k) for k in raw if k]


def fields_of(title: str | None, keywords: str | Iterable[str] | None = None) -> tuple[str, ...]:
    """The fields of law an act belongs to, in the order of `FIELDS`; empty when none fits.

    The title decides when it says anything; the keywords only when it does not.
    """
    text = (title or "").lower()
    by_title = tuple(key for key, t, _k in _COMPILED if t.search(text))
    if by_title:
        return by_title
    words = keywords_of(keywords)
    return tuple(key for key, _t, k in _COMPILED if any(k.search(w.lower()) for w in words))


def clean_fields(values: Iterable[str]) -> tuple[str, ...]:
    """The values of `?dziedzina=` we offer, once each, in the order sent."""
    seen: list[str] = []
    for value in values:
        if value in _KEYS and value not in seen:
            seen.append(value)
    return tuple(seen)


def keywords_column(row: Mapping):
    """The row's `keywords_json`, or nothing for a row that does not carry the column."""
    try:
        return row["keywords_json"]
    except (KeyError, IndexError):
        return None


def fields_of_row(row: Mapping) -> tuple[str, ...]:
    """The fields of an inventory row: what a person chose for the act, else the automatic guess."""
    try:
        chosen = row["fields_override"]
    except (KeyError, IndexError):
        chosen = None
    if chosen is not None:
        return clean_fields(keywords_of(chosen))
    return fields_of(row["title"], keywords_column(row))


def field_counts(rows: Iterable[Mapping]) -> dict[str, int]:
    """How many of the rows (`title`, `keywords_json`) fall under each field, every field present."""
    counts = {key: 0 for key, _ in FIELDS}
    for row in rows:
        for key in fields_of_row(row):
            counts[key] += 1
    return counts
