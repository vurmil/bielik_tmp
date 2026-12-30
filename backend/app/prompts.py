"""Polecenia dla Bielika w trzech stylach: zwykłym, zabawnym i poważnym."""

from itertools import product


def split(items: str) -> list[str]:
    return items.replace("\n", "|").split("|")


SIZES = {
    "short": "jedno zwykłe zdanie, około 9 słów",
    "medium": "dwa lub trzy zwykłe zdania, razem około 25 słów",
    "long": "pięć zwykłych zdań, razem około 60 słów",
}
TOPICS = split("""codzienne zakupy|podróż pociągiem|gotowanie obiadu|pogoda|piłka nożna|dawne czasy|spacer po lesie|praca w biurze|lekcja w szkole|wizyta u lekarza
koncert|film w kinie|ulubiona książka|spotkanie rodzinne|remont mieszkania|ogród|pies|kot|ptaki za oknem|komputer
wystawa malarstwa|wakacje nad morzem|wyprawa w góry|jezioro|sprawa w urzędzie|konto w banku|naprawa samochodu|wycieczka rowerowa|gwiazdy na niebie|mapa
nauka języka|życie na wsi|życie w mieście|teatr|stolarstwo|pieczenie chleba|poranna kawa|grzybobranie|wędkowanie|pływanie
bieganie|szachy|gry planszowe|fotografia|taniec|gra na gitarze|śpiew w chórze|szycie|robienie na drutach|ceramika
urodziny|ślub|przeprowadzka|nowi sąsiedzi|przyjaźń|zgubione klucze|list na poczcie|paczka od kuriera|biblioteka|muzeum
zamek|stary młyn|latarnia morska|lotnisko|autobus|tramwaj|statek|kajaki|namiot i ognisko|narty
targ warzywny|piekarnia|restauracja|przepis na zupę|domowe ciasto|przetwory na zimę|pszczoły i miód|konie|gospodarstwo rolne|sad owocowy
telefon|zegar|parasol|rower dziecięcy|stare zdjęcia|pamiętnik|zabawki|meble|porządki w domu|pranie
oszczędzanie energii|segregowanie śmieci|wolontariat|egzamin|studia|pierwsza praca|rozmowa o pracę|sport szkolny|plac zabaw|sen""")
FORMS = split("""fragment listu|notatka|fragment opowiadania|wiadomość do znajomego|wpis w dzienniku|instrukcja
ogłoszenie|opis miejsca|opis osoby|wspomnienie|porada|prośba|podziękowanie|relacja z wydarzenia""")
EXTRAS = split("""Podaj konkretną datę.|Podaj dwie liczby zapisane cyframi.|Wymień z imienia i nazwiska zmyśloną, zwyczajną osobę.
Wymień polską miejscowość.|Zadaj jedno pytanie.|Podaj godzinę.|Opisz kolory i dźwięki.|Podaj cenę w złotych.""")
TIMES = split("wiosna|lato|jesień|zima|wczesny ranek|południe|wieczór|noc|weekend|deszczowy dzień")

FUNNY_TOPICS = split("""parawany na plaży o szóstej rano|niedzielny rosół|spór o rodzynki w serniku|reklamówka pełna reklamówek|pudełko po ciastkach, w którym są nici|kolejka do lekarza i ktoś, kto chce tylko zapytać|opóźniony pociąg|grill na działce w deszczu|talerze tylko dla gości|sąsiad wierci w sobotę rano
bigos odgrzewany piąty dzień|pani w okienku ma przerwę|kapcie dla gości|słoiki od mamy|pożegnanie w drzwiach, które trwa godzinę|grzybiarz nie chce zdradzić miejsca|zakupy przed niedzielą bez handlu|karp w wannie przed świętami|dwanaście potraw i jeden żołądek|sałatka jarzynowa na cały tydzień
remont, który miał trwać tydzień|meble do złożenia i jedna śrubka za dużo|kanapki z jajkiem w pociągu|wesele i drugi obiad o północy|zdjęcia z wakacji oglądane do rana|szafa, w której wszystko się jeszcze przyda|pilot od telewizora w folii|nowy odkurzacz oglądany przez całą rodzinę|miejsce parkingowe pod blokiem|winda nie działa od świąt
zebranie wspólnoty mieszkaniowej|kartka od sąsiadów na klatce|zapach obiadu na całej klatce|gołąb na balkonie|pomidory na parapecie|ogórki kiszone lepsze niż u sąsiadki|przepis na oko i do smaku|pierogi liczone na sztuki|kto zjadł ostatniego pączka|dieta od poniedziałku
czapka na głowę, bo wieje|przeciąg jako źródło wszystkich chorób|herbata z malinami na wszystko|skarpetki do sandałów|sweter od cioci|kurtka kupiona na wyrost|paragon trzymany od dziesięciu lat|promocja, na której trzeba dużo wydać|kolejka do jedynej otwartej kasy|wózek sklepowy, który skręca w lewo
urząd i brakujący załącznik|numerek w kolejce|podpis długopisem na sznurku|hasło do komputera na karteczce|wnuk naprawia telefon|rozmowa wideo z sufitem|wiadomość głosowa na dziesięć minut|grupa rodzinna i zdjęcie kawy|drukarka czuje strach|zebranie, które mogło być listem
kserokopiarka i pan od kserokopiarki|owocowy czwartek w biurze|urlop i telefon z pracy|remont drogi od zawsze|objazd przez trzy wsie|nawigacja kontra tata|pakowanie bagażnika|wyjazd o czwartej rano, żeby nie było korków|postój na kanapki po dziesięciu minutach|góry w klapkach
gofry nad morzem za majątek|zimny Bałtyk i dzielny wujek|kemping i jeden prysznic|mewa kradnie frytki|komar w namiocie|wędkarz i ryba, która była taka duża|działka i wieczna walka z kretem|szwagier naprawia kran|instrukcja jest dla słabych|młotek pożyczony trzy lata temu
kot zajął fotel|pies udaje głodnego|imieniny cioci i pięć ciast|dokładka, której nie można odmówić|prezent podany dalej|obrus, na który nie wolno chuchać|zegar, który zawsze spóźnia się kwadrans|prognoza pogody z bolącego kolana|śnieg w kwietniu|pierwszy ciepły dzień i cały kraj w parku
mecz oglądany przez ekspertów na kanapie|trening od jutra|siłownia w styczniu|szkolne przedstawienie i brokat wszędzie|strój na jutro zgłoszony o dwudziestej drugiej|wywiadówka|nitka makaronu w plecaku od września|dziadek i gra planszowa bez litości|krzyżówka rozwiązywana przez całą rodzinę|kosz na śmieci, którego nikt nie wyniesie""")
HEROES = split(
    "babcia|dziadek|mama|tata|szwagier|ciocia Krysia|wujek Staszek|sąsiadka z parteru|sąsiad z góry|kuzynka|kolega z pracy|listonosz|teściowa|student|cała rodzina"
)
SERIOUS_TOPICS = split("""wymiana dowodu osobistego|przegląd instalacji gazowej|czad w mieszkaniu|susza w rolnictwie|jakość powietrza zimą|bezpieczeństwo na przejściu dla pieszych|pierwsza pomoc|badania profilaktyczne|oddawanie krwi|opieka nad osobą starszą
samotność w dużym mieście|odpowiedzialność za słowo|pamięć o przodkach|szacunek dla cudzej pracy|granice wolności|sens uczenia się|upływ czasu|odwaga cywilna|zaufanie między ludźmi|pożegnanie starego domu
umowa najmu|zwrot wadliwego towaru|odwołanie od decyzji|wniosek o urlop|zmiana godzin pracy urzędu|podatek od nieruchomości|spadek po dziadkach|ubezpieczenie mieszkania|rachunek za energię|pozwolenie na budowę
przerwa w dostawie wody|remont mostu|zamknięcie drogi|ewakuacja budynku|ostrzeżenie przed burzą|powódź i pomoc sąsiedzka|pożar lasu|zaginięcie turysty w górach|kontrola lodu na jeziorze|ćwiczenia straży pożarnej
odbudowa zabytkowego dworu|archiwum państwowe|konserwacja starych książek|odkrycie archeologiczne|historia miasta|rocznica założenia szkoły|ochrona zabytków|dawny cmentarz|kronika rodzinna|język regionalny
zmiany klimatu|ochrona pszczół|czystość rzek|wycinka drzew|energia ze słońca|gospodarowanie wodą|powrót wilków|hałas w mieście|odpady niebezpieczne|parki narodowe
badania kosmosu|nowe leki|sztuczna inteligencja w szkole|bezpieczne hasła|oszustwa telefoniczne|prywatność w internecie|fałszywe wiadomości|matematyka w codziennym życiu|sen a zdrowie|szczepienia zwierząt
brak nauczycieli|czytelnictwo|dostępność budynków|transport na wsi|praca zdalna|bezpieczeństwo na budowie|pierwsze mieszkanie|oszczędzanie na starość|kolejki do specjalistów|młodzież i telefony
egzamin dojrzałości|wybór zawodu|przyjęcie do szpitala|rehabilitacja po wypadku|zdrowe odżywianie|ruch po pięćdziesiątce|schronisko dla zwierząt|wypadek przy pracy|zbiórka żywności|dom dziecka
porządek obrad|sprawozdanie finansowe|regulamin biblioteki|plan ewakuacji|zebranie rodziców|konkurs na stanowisko|otwarcie przychodni|przekazanie obowiązków|list motywacyjny|podziękowanie dla wolontariuszy""")
SERIOUS_FORMS = split("""pismo urzędowe|apel|esej|oficjalny komunikat|wiadomość prasowa|fragment przemówienia|refleksja
ostrzeżenie|fragment reportażu|sprawozdanie|list|fragment wykładu|opinia eksperta|notatka służbowa""")
DETAILS = split("""Wpleć w zdanie datę.|Wpleć w zdanie dwie liczby zapisane cyframi.|Wymień zmyśloną osobę z imienia i nazwiska.|Wymień polską miejscowość.
Zadaj w tekście pytanie.|Wpleć w zdanie godzinę.|Wspomnij o kolorach i dźwiękach.|Wpleć w zdanie cenę w złotych.""")

RULES = "Nie wspominasz o znanych osobach. Piszesz poprawną, naturalną polszczyzną, jednym akapitem ciągłego tekstu, bez cudzysłowów, gwiazdek, emoji i komentarzy."
SERIOUS_ROLE = "Piszesz krótkie teksty poważne i rzeczowe, bez żartów i patosu. " + RULES
FUNNY_ROLE = (
    "Piszesz krótkie, śmieszne teksty o polskiej codzienności. Humor jest ciepły, suchy i oparty na przesadzie, a ostatnie zdanie zaskakuje. "
    "Unikasz polityki, religii, alkoholu, wulgaryzmów i okrucieństwa. " + RULES
)
# Mały model naśladuje wzory dużo lepiej, niż wykonuje opis żartu.
FUNNY_EXAMPLES = {
    "short": [
        ("cieknący kran", "Szwagier naprawił kran i teraz mamy w kuchni basen."),
        ("obiad u babci", "Babcia uznała, że po czterech kotletach jestem jeszcze głodny."),
        ("miejsce na plaży", "Nasz parawan ma 12 metrów i własny kod pocztowy."),
        (
            "remont łazienki",
            "Remont miał trwać tydzień, a właśnie obchodzimy jego trzecie urodziny.",
        ),
    ],
    "medium": [
        (
            "obiad u babci",
            "Rosół u babci je się punktualnie o 13:00, bo o 13:05 na stole stoi już drugie danie. Kto odmówi dokładki, musi pokazać zaświadczenie od lekarza.",
        ),
        (
            "stary telewizor",
            "Pilot leży w folii od 1998 roku i wygląda jak nowy. Telewizor zmienialiśmy już trzy razy, ale pilota tata nie odda nikomu, bo jeszcze się przyda.",
        ),
        (
            "przychodnia",
            "W przychodni w Radomiu wszyscy chcieli tylko o coś zapytać. Pan Zenon Wrona pytał czterdzieści minut i wyszedł z receptą, zwolnieniem oraz przepisem na ogórki.",
        ),
    ],
    "long": [
        (
            "obiad na działce",
            "Tata rozpalał grill przez dwie godziny i nie chciał żadnej pomocy. Szwagier stał obok i powtarzał, że on zrobiłby to zupełnie inaczej. Mama na wszelki wypadek usmażyła kotlety w domu. O 18:00 lunął deszcz, więc cała rodzina zjadła je pod jednym parasolem w paski. Wszyscy zgodnie uznali, że był to najlepszy grill od lat, i umówili się na następną sobotę.",
        ),
        (
            "koniec wizyty",
            "O 20:00 wujek klepnął się w kolana i ogłosił, że będą się zbierać. O 20:30 stał już w butach i opowiadał o cenach węgla. O 21:15 ciocia przypomniała sobie, że nie widziała zdjęć z wesela, więc wszyscy wrócili na chwilę do stołu. Wyszli przed północą. Pięć minut później zadzwonili z klatki, bo zapomnieli słoików, i mama od razu wstawiła wodę na herbatę.",
        ),
    ],
}

SERIOUS_EXAMPLES = {
    "short": [
        (
            "komunikat, awaria prądu",
            "Dostawa prądu zostanie przywrócona dziś najpóźniej o godzinie 16:30.",
        ),
        ("refleksja, starość", "Z wiekiem coraz lepiej widać, co naprawdę było ważne."),
        ("wniosek, zaświadczenie", "Proszę o wydanie zaświadczenia o zatrudnieniu do 14 marca."),
    ],
    "medium": [
        (
            "reklamacja, pralka",
            "Zgłaszam usterkę pralki kupionej 3 lutego za 1450 zł. Urządzenie przerywa pracę podczas wirowania. Wnoszę o bezpłatną naprawę albo wymianę na sprawny egzemplarz.",
        ),
        (
            "wiadomość prasowa, wichura",
            "Nocna wichura uszkodziła dachy 12 domów pod Kielcami. Nikt nie został ranny, a strażacy do rana usuwali powalone drzewa z dróg.",
        ),
    ],
    "long": [
        (
            "fragment wykładu, woda",
            "Polska ma mniej wody na mieszkańca niż większość krajów Europy. Każda sucha zima pogłębia ten problem, bo gleba nie zdąży się nawodnić przed wiosną. Dlatego tak ważne są małe zbiorniki, mokradła i stare meandry rzek. Zatrzymują one deszcz tam, gdzie spadł. Pytanie nie brzmi już, czy warto je chronić, lecz ile czasu nam na to zostało.",
        ),
        (
            "list, przeprowadzka",
            "Piszę, ponieważ 30 czerwca kończy się nasza umowa najmu i nie będziemy jej przedłużać. Mieszkanie opróżnimy do godziny 12:00, a klucze przekażemy osobiście. Prosimy o wspólne spisanie stanu liczników oraz protokołu. Kaucję prosimy zwrócić na dotychczasowe konto w ciągu 30 dni. Dziękujemy za sześć lat zgodnej współpracy i życzymy wszystkiego dobrego.",
        ),
    ],
}


def _normal(length: str, form: str, topic: str, time: str, extra: str) -> str:
    return (
        f"Napisz po polsku {SIZES[length]}. Forma: {form}. Temat: {topic}. Pora: {time}. {extra} "
        "Pisz poprawną, naturalną polszczyzną, ciągłym tekstem w jednym akapicie. Nie wspominaj o znanych osobach. "
        "Bez tytułu, gwiazdek, emoji i komentarzy. Odpowiedz samym tekstem."
    )


def _funny(length: str, topic: str, hero: str, time: str, detail: str) -> str:
    return f"Temat: {topic}. Bohater: {hero}. Pora: {time}. {detail} Napisz {SIZES[length]}."


def _serious(length: str, form: str, topic: str, time: str, detail: str) -> str:
    return f"Temat: {form}, {topic}. Pora: {time}. {detail} Napisz {SIZES[length]}."


BUILD = {"normal": _normal, "funny": _funny, "serious": _serious}
VARIANTS = {
    "normal": list(product(FORMS, TOPICS, TIMES, EXTRAS)),
    "funny": list(product(FUNNY_TOPICS, HEROES, TIMES, DETAILS)),
    "serious": list(product(SERIOUS_FORMS, SERIOUS_TOPICS, TIMES, DETAILS)),
}
EXAMPLES = {"funny": (FUNNY_ROLE, FUNNY_EXAMPLES), "serious": (SERIOUS_ROLE, SERIOUS_EXAMPLES)}


def messages(style: str, length: str, prompt: str) -> list[dict]:
    """Rozmowa wysyłana do modelu. Styl zabawny i poważny poprzedzają rola i wzory."""
    chat = []
    if style in EXAMPLES:
        role, examples = EXAMPLES[style]
        chat.append({"role": "system", "content": role})
        for topic, answer in examples[length]:
            chat.append({"role": "user", "content": f"Temat: {topic}. Napisz {SIZES[length]}."})
            chat.append({"role": "assistant", "content": answer})
    return [*chat, {"role": "user", "content": prompt}]
