import json
import re
from datetime import datetime, timedelta, time, date
from zoneinfo import ZoneInfo
import requests
from bs4 import BeautifulSoup
from ics import Calendar, Event

URL = "https://rkhaarlem.nl/vieringen/"
KOORSCHOOL_URL = "https://www.koorschoolhaarlem.nl/agenda/"
CAL_API_BASE = "https://calapi.inadiutorium.cz/api/v0/en/calendars/general-en"
UNIVERSALIS_MASS_BASE = "https://universalis.com"
EVANGELIZO_READER_URL = "https://feed.evangelizo.org/v2/reader.php"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "nl-NL,nl;q=0.9,en;q=0.8",
}

DUTCH_MONTHS = {
    "januari": 1, "februari": 2, "maart": 3, "april": 4,
    "mei": 5, "juni": 6, "juli": 7, "augustus": 8,
    "september": 9, "oktober": 10, "november": 11, "december": 12
}

DUTCH_MONTHS_SHORT = [
    "", "jan", "feb", "mrt", "apr", "mei", "jun",
    "jul", "aug", "sep", "okt", "nov", "dec"
]

DUTCH_DAYS_SHORT = ["ma", "di", "wo", "do", "vr", "za", "zo"]

WEEKDAYS = {
    "maandag": 0,
    "dinsdag": 1,
    "woensdag": 2,
    "donderdag": 3,
    "vrijdag": 4,
    "zaterdag": 5,
    "zondag": 6,
}

COLOR_NAMES_NL = {
    "violet": "Paars",
    "purple": "Paars",
    "white": "Wit",
    "green": "Groen",
    "red": "Rood",
    "rose": "Roze",
}

SEASON_NAMES_NL = {
    "advent": "Advent",
    "christmas": "Kersttijd",
    "lent": "Veertigdagentijd",
    "easter": "Paastijd",
    "ordinary": "Tijd door het jaar",
}

RANK_NAMES_NL = {
    "solemnity": "Hoogfeest",
    "feast": "Feest",
    "memorial": "Verplichte gedachtenis",
    "optional memorial": "Vrije gedachtenis",
    "feria": "Feria",
}

FIXED_FEASTS_NL = {
    "01-01": ("H. Maria Moeder van God", "Wit", "Hoogfeest"),
    "01-02": ("HH. Basilius de Grote en Gregorius van Nazianze, bisschoppen en kerkleraren", "Wit", "Verplichte gedachtenis"),
    "01-03": ("Allerheiligste Naam van Jezus", "Wit", "Vrije gedachtenis"),
    "01-06": ("Openbaring des Heren – Driekoningen", "Wit", "Hoogfeest"),
    "01-07": ("H. Raymundus van Peñafort, priester", "Wit", "Vrije gedachtenis"),
    "01-13": ("H. Hilarius, bisschop en kerkleraar", "Wit", "Vrije gedachtenis"),
    "01-17": ("H. Antonius, abt", "Wit", "Verplichte gedachtenis"),
    "01-20": ("HH. Fabianus, paus, en Sebastianus, martelaren", "Rood", "Vrije gedachtenis"),
    "01-21": ("H. Agnes, maagd en martelares", "Rood", "Verplichte gedachtenis"),
    "01-22": ("H. Vincentius, diaken en martelaar", "Rood", "Vrije gedachtenis"),
    "01-24": ("H. Franciscus van Sales, bisschop en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "01-25": ("Bekering van de H. apostel Paulus", "Wit", "Feest"),
    "01-26": ("HH. Timoteüs en Titus, bisschoppen", "Wit", "Verplichte gedachtenis"),
    "01-27": ("H. Angela Merici, maagd", "Wit", "Vrije gedachtenis"),
    "01-28": ("H. Thomas van Aquino, priester en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "01-31": ("H. Johannes Bosco, priester", "Wit", "Verplichte gedachtenis"),
    "02-02": ("Opdracht van de Heer (Maria Lichtmis)", "Wit", "Feest"),
    "02-03": ("H. Blasius, bisschop en martelaar / H. Ansgarius, bisschop", "Rood", "Vrije gedachtenis"),
    "02-05": ("H. Agatha, maagd en martelares", "Rood", "Verplichte gedachtenis"),
    "02-06": ("HH. Paulus Miki en gezellen, martelaren", "Rood", "Verplichte gedachtenis"),
    "02-08": ("H. Hiëronymus Emiliani / H. Jozefina Bakhita, maagd", "Wit", "Vrije gedachtenis"),
    "02-10": ("H. Scholastica, maagd", "Wit", "Verplichte gedachtenis"),
    "02-11": ("O.L. Vrouw van Lourdes", "Wit", "Vrije gedachtenis"),
    "02-14": ("HH. Cyrillus en Methodius, patronen van Europa", "Wit", "Feest"),
    "02-21": ("H. Petrus Damiani, bisschop en kerkleraar", "Wit", "Vrije gedachtenis"),
    "02-22": ("Sint-Petrus' Stoel", "Wit", "Feest"),
    "02-23": ("H. Polycarpus, bisschop en martelaar", "Rood", "Verplichte gedachtenis"),
    "03-04": ("H. Casimir", "Wit", "Vrije gedachtenis"),
    "03-07": ("HH. Perpetua en Felicitas, martelaressen", "Rood", "Verplichte gedachtenis"),
    "03-08": ("H. Johannes de Deo, kloosterstichter", "Wit", "Vrije gedachtenis"),
    "03-09": ("H. Francisca van Rome, kloosterlinge", "Wit", "Vrije gedachtenis"),
    "03-17": ("H. Patricius (Saint Patrick), bisschop", "Wit", "Vrije gedachtenis"),
    "03-18": ("H. Cyrillus van Jeruzalem, bisschop en kerkleraar", "Wit", "Vrije gedachtenis"),
    "03-19": ("H. Jozef, bruidegom van de H. Maagd Maria", "Wit", "Hoogfeest"),
    "03-25": ("Aankondiging van de Heer (Maria Boodschap)", "Wit", "Hoogfeest"),
    "04-02": ("H. Franciscus van Paola, kluizenaar", "Wit", "Vrije gedachtenis"),
    "04-04": ("H. Isidorus, bisschop en kerkleraar", "Wit", "Vrije gedachtenis"),
    "04-07": ("H. Johannes Baptist de la Salle, priester", "Wit", "Verplichte gedachtenis"),
    "04-11": ("H. Stanislaus, bisschop en martelaar", "Rood", "Verplichte gedachtenis"),
    "04-13": ("H. Martinus I, paus en martelaar", "Rood", "Vrije gedachtenis"),
    "04-14": ("H. Lidwina van Schiedam, maagd", "Wit", "Vrije gedachtenis"),
    "04-21": ("H. Anselmus, bisschop en kerkleraar", "Wit", "Vrije gedachtenis"),
    "04-23": ("H. Georgius (Sint-Joris), martelaar / H. Adalbert", "Rood", "Vrije gedachtenis"),
    "04-24": ("H. Fidelis van Sigmaringen, priester en martelaar", "Rood", "Vrije gedachtenis"),
    "04-25": ("H. Marcus, evangelist", "Rood", "Feest"),
    "04-28": ("H. Petrus Chanel / H. Louis-Marie Grignion de Montfort", "Wit", "Vrije gedachtenis"),
    "04-29": ("H. Catharina van Siena, maagd en kerklerares", "Wit", "Feest"),
    "04-30": ("H. Pius V, paus", "Wit", "Vrije gedachtenis"),
    "05-01": ("H. Jozef, arbeider", "Wit", "Vrije gedachtenis"),
    "05-02": ("H. Athanasius, bisschop en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "05-03": ("HH. Filippus en Jakobus, apostelen", "Rood", "Feest"),
    "05-12": ("HH. Nereus en Achilleus / H. Pancratius, martelaar", "Rood", "Vrije gedachtenis"),
    "05-13": ("O.L. Vrouw van Fatima / H. Servatius, bisschop", "Wit", "Vrije gedachtenis"),
    "05-14": ("H. Matthias, apostel", "Rood", "Feest"),
    "05-18": ("H. Johannes I, paus en martelaar", "Rood", "Vrije gedachtenis"),
    "05-20": ("H. Bernardinus van Siena, priester", "Wit", "Vrije gedachtenis"),
    "05-22": ("H. Rita van Cascia, kloosterlinge", "Wit", "Vrije gedachtenis"),
    "05-25": ("H. Beda de Eerbiedwaardige / H. Gregorius VII / H. Maria Magdalena de' Pazzi", "Wit", "Vrije gedachtenis"),
    "05-26": ("H. Filippus Neri, priester", "Wit", "Verplichte gedachtenis"),
    "05-27": ("H. Augustinus van Canterbury, bisschop", "Wit", "Vrije gedachtenis"),
    "05-31": ("Maria Visitatie (Maria Bezoek)", "Wit", "Feest"),
    "06-01": ("H. Justinus, martelaar", "Rood", "Verplichte gedachtenis"),
    "06-02": ("HH. Marcellinus en Petrus, martelaren", "Rood", "Vrije gedachtenis"),
    "06-03": ("HH. Carolus Lwanga en gezellen, martelaren", "Rood", "Verplichte gedachtenis"),
    "06-05": ("H. Bonifatius, bisschop en martelaar", "Rood", "Feest"),
    "06-06": ("H. Norbertus, bisschop", "Wit", "Vrije gedachtenis"),
    "06-09": ("H. Efrem de Syriër, diaken en kerkleraar", "Wit", "Vrije gedachtenis"),
    "06-11": ("H. Barnabas, apostel", "Rood", "Verplichte gedachtenis"),
    "06-13": ("H. Antonius van Padua, priester en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "06-19": ("H. Romualdus, abt", "Wit", "Vrije gedachtenis"),
    "06-21": ("H. Aloysius Gonzaga, kloosterling", "Wit", "Verplichte gedachtenis"),
    "06-22": ("H. Paulinus van Nola / HH. John Fisher en Thomas More, martelaren", "Rood", "Vrije gedachtenis"),
    "06-24": ("Geboorte van de H. Johannes de Doper", "Wit", "Hoogfeest"),
    "06-27": ("H. Cyrillus van Alexandrië, bisschop en kerkleraar", "Wit", "Vrije gedachtenis"),
    "06-28": ("H. Ireneüs, bisschop en martelaar", "Rood", "Verplichte gedachtenis"),
    "06-29": ("HH. Petrus en Paulus, apostelen", "Rood", "Hoogfeest"),
    "06-30": ("Eerste martelaren van de Kerk van Rome", "Rood", "Vrije gedachtenis"),
    "07-03": ("H. Thomas, apostel", "Rood", "Feest"),
    "07-04": ("H. Elisabeth van Portugal", "Wit", "Vrije gedachtenis"),
    "07-05": ("H. Antonius Maria Zaccaria, priester", "Wit", "Vrije gedachtenis"),
    "07-06": ("H. Maria Goretti, maagd en martelares", "Rood", "Vrije gedachtenis"),
    "07-09": ("HH. Martelaren van Gorcum", "Rood", "Feest"),
    "07-11": ("H. Benedictus, abt, patroon van Europa", "Wit", "Feest"),
    "07-13": ("H. Hendrik, keizer", "Wit", "Vrije gedachtenis"),
    "07-14": ("H. Camillus de Lellis, priester", "Wit", "Vrije gedachtenis"),
    "07-15": ("H. Bonaventura, bisschop en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "07-16": ("O.L. Vrouw van de berg Karmel", "Wit", "Vrije gedachtenis"),
    "07-20": ("H. Apollinaris, bisschop en martelaar", "Rood", "Vrije gedachtenis"),
    "07-21": ("H. Laurentius van Brindisi, priester en kerkleraar", "Wit", "Vrije gedachtenis"),
    "07-22": ("H. Maria Magdalena", "Wit", "Feest"),
    "07-23": ("H. Birgitta van Zweden, kloosterlinge, patrones van Europa", "Wit", "Feest"),
    "07-24": ("H. Sharbel Makhlouf, priester", "Wit", "Vrije gedachtenis"),
    "07-25": ("H. Jakobus, apostel", "Rood", "Feest"),
    "07-26": ("HH. Joachim en Anna, ouders van de H. Maagd Maria", "Wit", "Verplichte gedachtenis"),
    "07-29": ("HH. Marta, Maria en Lazarus", "Wit", "Verplichte gedachtenis"),
    "07-30": ("H. Petrus Chrysologus, bisschop en kerkleraar", "Wit", "Vrije gedachtenis"),
    "07-31": ("H. Ignatius van Loyola, priester", "Wit", "Verplichte gedachtenis"),
    "08-01": ("H. Alfonsus van Liguori, bisschop en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "08-02": ("H. Eusebius van Vercelli / H. Petrus Julianus Eymard", "Wit", "Vrije gedachtenis"),
    "08-04": ("H. Johannes Maria Vianney (Pastoor van Ars), priester", "Wit", "Verplichte gedachtenis"),
    "08-05": ("Kerkwijding van de Basiliek van Santa Maria Maggiore", "Wit", "Vrije gedachtenis"),
    "08-06": ("Gedaanteverandering van de Heer", "Wit", "Feest"),
    "08-07": ("HH. Sixtus II en gezellen / H. Cajetanus", "Rood", "Vrije gedachtenis"),
    "08-08": ("H. Dominicus, priester", "Wit", "Verplichte gedachtenis"),
    "08-09": ("H. Teresia Benedicta van het Kruis (Edith Stein), patrones van Europa", "Rood", "Feest"),
    "08-10": ("H. Laurentius, diaken en martelaar", "Rood", "Feest"),
    "08-11": ("H. Clara, maagd", "Wit", "Verplichte gedachtenis"),
    "08-12": ("H. Johanna Francisca de Chantal, kloosterlinge", "Wit", "Vrije gedachtenis"),
    "08-13": ("HH. Pontianus, paus, en Hippolytus, priester, martelaren", "Rood", "Vrije gedachtenis"),
    "08-14": ("H. Maximiliaan Maria Kolbe, priester en martelaar", "Rood", "Verplichte gedachtenis"),
    "08-15": ("Maria Tenhemelopneming", "Wit", "Hoogfeest"),
    "08-16": ("H. Stefanus van Hongarije", "Wit", "Vrije gedachtenis"),
    "08-19": ("H. Johannes Eudes, priester", "Wit", "Vrije gedachtenis"),
    "08-20": ("H. Bernardus, abt en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "08-21": ("H. Pius X, paus", "Wit", "Verplichte gedachtenis"),
    "08-22": ("Maria Koningin", "Wit", "Verplichte gedachtenis"),
    "08-23": ("H. Rosa van Lima, maagd", "Wit", "Vrije gedachtenis"),
    "08-24": ("H. Bartolomeüs, apostel", "Rood", "Feest"),
    "08-25": ("H. Lodewijk / H. Jozef van Calasanz", "Wit", "Vrije gedachtenis"),
    "08-27": ("H. Monica", "Wit", "Verplichte gedachtenis"),
    "08-28": ("H. Augustinus, bisschop en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "08-29": ("Marteldood van de H. Johannes de Doper", "Rood", "Verplichte gedachtenis"),
    "09-03": ("H. Gregorius de Grote, paus en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "09-08": ("Maria Geboorte", "Wit", "Feest"),
    "09-09": ("H. Petrus Claver, priester", "Wit", "Vrije gedachtenis"),
    "09-12": ("Allerheiligste Naam van Maria", "Wit", "Vrije gedachtenis"),
    "09-13": ("H. Johannes Chrysostomus, bisschop en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "09-14": ("Kruisverheffing", "Rood", "Feest"),
    "09-15": ("O.L. Vrouw van Smarten", "Wit", "Verplichte gedachtenis"),
    "09-16": ("HH. Cornelius, paus, en Cyprianus, bisschop, martelaren", "Rood", "Verplichte gedachtenis"),
    "09-17": ("H. Robertus Bellarminus / H. Hildegard van Bingen / H. Lambertus", "Wit", "Vrije gedachtenis"),
    "09-19": ("H. Januarius, bisschop en martelaar", "Rood", "Vrije gedachtenis"),
    "09-20": ("HH. Andreas Kim Taegon, Paulus Chong Hasang en gezellen, martelaren", "Rood", "Verplichte gedachtenis"),
    "09-21": ("H. Matteüs, apostel en evangelist", "Rood", "Feest"),
    "09-23": ("H. Pius van Pietrelcina (Pater Pio), priester", "Wit", "Verplichte gedachtenis"),
    "09-26": ("HH. Cosmas en Damianus, martelaren", "Rood", "Vrije gedachtenis"),
    "09-27": ("H. Vincentius a Paulo, priester", "Wit", "Verplichte gedachtenis"),
    "09-28": ("H. Wenceslaus / HH. Laurentius Ruiz en gezellen", "Rood", "Vrije gedachtenis"),
    "09-29": ("HH. Michaël, Gabriël en Rafaël, aartsengelen", "Wit", "Feest"),
    "09-30": ("H. Hiëronymus, priester en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "10-01": ("H. Bavo, patroon van het Bisdom Haarlem-Amsterdam / H. Teresia van het Kind Jezus", "Wit", "Hoogfeest"),
    "10-02": ("HH. Engelbewaarders", "Wit", "Verplichte gedachtenis"),
    "10-04": ("H. Franciscus van Assisi, kloosterstichter", "Wit", "Verplichte gedachtenis"),
    "10-05": ("H. Faustina Kowalska, maagd", "Wit", "Vrije gedachtenis"),
    "10-06": ("H. Bruno, priester", "Wit", "Vrije gedachtenis"),
    "10-07": ("O.L. Vrouw van de Rozenkrans", "Wit", "Verplichte gedachtenis"),
    "10-09": ("HH. Dionysius en gezellen / H. Johannes Leonardi", "Rood", "Vrije gedachtenis"),
    "10-11": ("H. Johannes XXIII, paus", "Wit", "Vrije gedachtenis"),
    "10-14": ("H. Callistus I, paus en martelaar", "Rood", "Vrije gedachtenis"),
    "10-15": ("H. Teresia van Avila, maagd en kerklerares", "Wit", "Verplichte gedachtenis"),
    "10-16": ("H. Hedwig / H. Margareta Maria Alacoque", "Wit", "Vrije gedachtenis"),
    "10-17": ("H. Ignatius van Antiochië, bisschop en martelaar", "Rood", "Verplichte gedachtenis"),
    "10-18": ("H. Lucas, evangelist", "Rood", "Feest"),
    "10-19": ("HH. Johannes de Brébeuf, Isaak Jogues en gezellen / H. Paulus van het Kruis", "Rood", "Vrije gedachtenis"),
    "10-22": ("H. Johannes Paulus II, paus", "Wit", "Vrije gedachtenis"),
    "10-23": ("H. Johannes van Capestrano, priester", "Wit", "Vrije gedachtenis"),
    "10-24": ("H. Antonius Maria Claret, bisschop", "Wit", "Vrije gedachtenis"),
    "10-28": ("HH. Simon en Judas, apostelen", "Rood", "Feest"),
    "11-01": ("Allerheiligen", "Wit", "Hoogfeest"),
    "11-02": ("Allerzielen", "Paars", "Gedachtenis"),
    "11-03": ("H. Martinus de Porres, kloosterling / H. Hubertus, bisschop", "Wit", "Vrije gedachtenis"),
    "11-04": ("H. Carolus Borromeus, bisschop", "Wit", "Verplichte gedachtenis"),
    "11-07": ("H. Willibrord, bisschop, geloofsverkondiger van onze streken", "Wit", "Feest"),
    "11-09": ("Kerkwijding van de Basiliek van Lateranen", "Wit", "Feest"),
    "11-10": ("H. Leo de Grote, paus en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "11-11": ("H. Martinus (Sint-Maarten), bisschop", "Wit", "Verplichte gedachtenis"),
    "11-12": ("H. Josafat, bisschop en martelaar", "Rood", "Verplichte gedachtenis"),
    "11-15": ("H. Albertus de Grote, bisschop en kerkleraar", "Wit", "Vrije gedachtenis"),
    "11-16": ("H. Margareta van Schotland / H. Gertrudis, maagd", "Wit", "Vrije gedachtenis"),
    "11-17": ("H. Elisabeth van Hongarije, kloosterlinge", "Wit", "Verplichte gedachtenis"),
    "11-18": ("Kerkwijding van de Basilieken van Sint-Pieter en Sint-Paulus", "Wit", "Vrije gedachtenis"),
    "11-21": ("Opdracht van de H. Maagd Maria", "Wit", "Verplichte gedachtenis"),
    "11-22": ("H. Cecilia, maagd en martelares", "Rood", "Verplichte gedachtenis"),
    "11-23": ("H. Clemens I, paus / H. Columbanus, abt", "Rood", "Vrije gedachtenis"),
    "11-24": ("HH. Andreas Dung-Lac en gezellen, martelaren", "Rood", "Verplichte gedachtenis"),
    "11-25": ("H. Catharina van Alexandrië, maagd en martelares", "Rood", "Vrije gedachtenis"),
    "11-30": ("H. Andreas, apostel", "Rood", "Feest"),
    "12-03": ("H. Franciscus Xaverius, priester", "Wit", "Verplichte gedachtenis"),
    "12-04": ("H. Johannes van Damascus, priester en kerkleraar / H. Barbara, martelares", "Paars", "Vrije gedachtenis"),
    "12-06": ("H. Nicolaas, bisschop", "Paars", "Vrije gedachtenis"),
    "12-07": ("H. Ambrosius, bisschop en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "12-08": ("Onbevlekte Ontvangenis van de H. Maagd Maria", "Wit", "Hoogfeest"),
    "12-09": ("H. Juan Diego Cuauhtlatoatzin", "Wit", "Vrije gedachtenis"),
    "12-10": ("O.L. Vrouw van Loreto", "Wit", "Vrije gedachtenis"),
    "12-11": ("H. Damasus I, paus", "Wit", "Vrije gedachtenis"),
    "12-12": ("O.L. Vrouw van Guadalupe", "Wit", "Vrije gedachtenis"),
    "12-13": ("H. Lucia, maagd en martelares", "Rood", "Verplichte gedachtenis"),
    "12-14": ("H. Johannes van het Kruis, priester en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "12-21": ("H. Petrus Canisius, priester en kerkleraar", "Wit", "Vrije gedachtenis"),
    "12-23": ("H. Johannes van Kenty, priester", "Wit", "Vrije gedachtenis"),
    "12-25": ("Geboorte van de Heer – Kerstmis", "Wit", "Hoogfeest"),
    "12-26": ("H. Stefanus, eerste martelaar", "Rood", "Feest"),
    "12-27": ("H. Johannes, apostel en evangelist", "Wit", "Feest"),
    "12-28": ("HH. Onnozele Kinderen, martelaren", "Rood", "Feest"),
    "12-29": ("H. Thomas Becket, bisschop en martelaar", "Rood", "Vrije gedachtenis"),
    "12-31": ("H. Silvester I, paus", "Wit", "Vrije gedachtenis"),
}

CHURCH_FEEDS = {
    "st-bavo-kathedraal.ics": (
        "Kathedrale Basiliek St. Bavo, Leidsevaart 146, 2014 HE Haarlem",
        ["st. bavo", "bavo"]
    ),
    "st-joseph.ics": (
        "St. Josephkerk, Jansstraat 43, 2011 RT Haarlem",
        ["st. joseph", "josephkerk"]
    ),
    "moeder-van-de-verlosser.ics": (
        "Moeder van de Verlosser, Professor Eijkmanlaan 48, 2035 XB Haarlem",
        ["moeder van de verlosser"]
    ),
    "antonius-groenmarkt.ics": (
        "H. Antonius, Groenmarkt 13, 2011 ED Haarlem",
        ["groenmarkt"]
    ),
    "drie-eenheid-bloemendaal.ics": (
        "H. Drie-Eenheid, Zomerzorgerlaan 32, 2061 CX Bloemendaal",
        ["bloemendaal"]
    ),
    "olv-overveen.ics": (
        "O.L.V. Onbevlekt Ontvangen, Korte Zijlweg 7, 2051 BD Overveen",
        ["overveen"]
    ),
    "antonius-aerdenhout.ics": (
        "H. Antonius, Sparrenlaan 9, 2111 AE Aerdenhout",
        ["aerdenhout"]
    ),
    "st-agatha-zandvoort.ics": (
        "St. Agatha, Grote Krocht 45, 2042 LV Zandvoort",
        ["zandvoort"]
    ),
}


def compute_ordo_rules(target: date, raw_season: str, rank_nl: str, title: str) -> dict:
    is_sunday = target.weekday() == 6
    is_friday = target.weekday() == 4
    low_title = title.lower()
    low_rank = rank_nl.lower()

    fasting = ""
    if "aswoensdag" in low_title or "ash wednesday" in low_title or "goede vrijdag" in low_title or "good friday" in low_title:
        fasting = "Strenge vasten- en onthoudingsdag"
    elif is_friday and "hoogfeest" not in low_rank:
        fasting = "Wekelijkse onthoudingsdag (vrijdag)"

    if target.weekday() in (2, 4, 5):
        if target.month == 12 and 14 <= target.day <= 23:
            fasting = (fasting + " • " if fasting else "") + "Quatertemperdag van de Advent"
        elif target.month == 9 and 15 <= target.day <= 24:
            fasting = (fasting + " • " if fasting else "") + "Quatertemperdag van september"

    is_solemnity = "hoogfeest" in low_rank
    is_feast = low_rank == "feest"
    is_penitential_sunday = is_sunday and raw_season in ("advent", "lent")

    gloria = is_solemnity or is_feast or (is_sunday and not is_penitential_sunday)
    credo = is_solemnity or is_sunday

    return {
        "fasting": fasting,
        "gloria": gloria,
        "credo": credo,
    }


def make_stable_uid(start_dt: datetime, location: str, title: str) -> str:
    loc_slug = re.sub(r"[^a-z0-9]+", "", location.lower())[:25]
    title_slug = re.sub(r"[^a-z0-9]+", "", title.lower())[:20]
    return f"{start_dt.strftime('%Y%m%d-%H%M')}-{loc_slug}-{title_slug}@rkhaarlem.nl"


def match_church_feed(text: str):
    t = text.lower()
    for filename, (full_location, keywords) in CHURCH_FEEDS.items():
        if any(kw in t for kw in keywords):
            return filename, full_location
    return None, None


def is_english_celebration(title: str, description: str = "") -> bool:
    combined = f"{title} {description}".lower()
    return any(kw in combined for kw in ["english", "engels", "international mass"])


def format_dutch_dt(dt: datetime) -> str:
    day_name = DUTCH_DAYS_SHORT[dt.weekday()]
    month_name = DUTCH_MONTHS_SHORT[dt.month]
    return f"{day_name} {dt.day} {month_name}, {dt.strftime('%H:%M')} uur"


def save_calendar(events: list, filename: str):
    cal = Calendar(events=sorted(events, key=lambda e: e.begin))
    with open(filename, "w", encoding="utf-8") as f:
        f.writelines(cal.serialize_iter())
    print(f"Saved {len(events)} events to {filename}")


def scrape_koorschool_agenda(today: date) -> list:
    """Haalt de actuele optredens en concerten op van Koorschool Haarlem (koorschoolhaarlem.nl/agenda/)."""
    events = []
    try:
        resp = requests.get(KOORSCHOOL_URL, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        month_pattern = "|".join(DUTCH_MONTHS.keys())
        date_regex = re.compile(rf"(\d{{1,2}})\s+({month_pattern})(?:\s+(\d{{4}}))?", re.IGNORECASE)

        seen = set()
        for link in soup.find_all("a", href=True):
            href = link["href"]
            if "/agenda/" not in href or href.rstrip("/") == KOORSCHOOL_URL.rstrip("/"):
                continue

            container = link.find_parent(["article", "div", "li", "section"]) or link
            text_lines = [line.strip() for line in container.get_text("\n").splitlines() if line.strip()]
            full_text = " ".join(text_lines)

            m = date_regex.search(full_text)
            if not m:
                continue

            day_num = int(m.group(1))
            month_num = DUTCH_MONTHS[m.group(2).lower()]
            year_num = int(m.group(3)) if m.group(3) else (
                today.year + 1 if (month_num < today.month and today.month >= 11) else today.year
            )

            try:
                ev_date = date(year_num, month_num, day_num)
            except ValueError:
                continue

            if ev_date < today:
                continue

            # Zoek de titel en korte beschrijving in het kaartje
            heading_el = container.find(["h2", "h3", "h4"])
            title = heading_el.get_text(" ", strip=True) if heading_el else ""
            if not title:
                for line in text_lines:
                    if not date_regex.search(line) and "lees meer" not in line.lower() and len(line) > 3:
                        title = line
                        break

            if not title:
                continue

            dedup_key = f"{ev_date.isoformat()}:{title.lower()}"
            if dedup_key in seen:
                continue
            seen.add(dedup_key)

            summary = ""
            for p_el in container.find_all("p"):
                p_txt = p_el.get_text(" ", strip=True)
                if p_txt and p_txt.lower() != title.lower() and not date_regex.fullmatch(p_txt) and "lees meer" not in p_txt.lower():
                    summary = p_txt
                    break

            location = "Kathedrale Basiliek St. Bavo, Haarlem"
            low_combined = f"{title} {summary}".lower()
            if "joseph" in low_combined:
                location = "St. Josephkerk, Haarlem"
            elif "bavo" in low_combined or "kathedraal" in low_combined or "kerstnacht" in low_combined or "lessons and carols" in low_combined or "jesus college" in low_combined:
                location = "Kathedrale Basiliek St. Bavo, Leidsevaart 146, Haarlem"

            full_url = href if href.startswith("http") else f"https://www.koorschoolhaarlem.nl{href}"
            date_label = f"{DUTCH_DAYS_SHORT[ev_date.weekday()]} {ev_date.day} {DUTCH_MONTHS_SHORT[ev_date.month]} {ev_date.year}"

            events.append({
                "date": date_label,
                "iso_date": ev_date.isoformat(),
                "title": title,
                "summary": summary or "Optreden van de Koorschool Haarlem",
                "location": location,
                "url": full_url,
            })

        events.sort(key=lambda x: x["iso_date"])
        print(f"Scraped {len(events)} Koorschool Haarlem performances")
    except Exception as exc:
        print(f"Warning: could not scrape Koorschool Haarlem agenda: {exc}")

    return events


def fetch_daily_liturgical_data(start_date: date, days_back: int = 3, days_ahead: int = 14) -> dict:
    daily_data = {}
    evangelizo_map = [
        ("first", "FR", "lt"),
        ("psalm", "PS", "sr"),
        ("second", "SR", "lt"),
        ("gospel", "GSP", "lt"),
    ]

    for offset in range(-days_back, days_ahead + 1):
        target = start_date + timedelta(days=offset)
        date_str = target.strftime("%Y%m%d")
        iso_key = target.strftime("%Y-%m-%d")

        entry = {}

        try:
            r_la = requests.get(f"{UNIVERSALIS_MASS_BASE}/L/{date_str}/jsonpmass.js", headers=HEADERS, timeout=8)
            if r_la.ok:
                json_str = re.sub(r"^[^(]+\(|\);?\s*$", "", r_la.text.strip())
                data_la = json.loads(json_str)
                collect_text = BeautifulSoup(data_la.get("Mass_C", ""), "html.parser").get_text("\n", strip=True)
                if collect_text:
                    entry["title"] = data_la.get("day", "Oratio Collecta")
                    entry["collect_la"] = collect_text
        except Exception:
            pass

        readings = {}
        reading_texts = {}
        for key, r_code, r_type in evangelizo_map:
            try:
                ref_url = f"{EVANGELIZO_READER_URL}?date={date_str}&type=reading_{r_type}&lang=NL&content={r_code}"
                txt_url = f"{EVANGELIZO_READER_URL}?date={date_str}&type=reading&lang=NL&content={r_code}"
                r_ref = requests.get(ref_url, headers=HEADERS, timeout=8)
                r_txt = requests.get(txt_url, headers=HEADERS, timeout=8)
                if r_ref.ok and r_txt.ok:
                    clean_ref = BeautifulSoup(r_ref.text, "html.parser").get_text(" ", strip=True)
                    clean_txt = BeautifulSoup(r_txt.text, "html.parser").get_text("\n", strip=True)
                    if clean_ref and "not available" not in clean_ref.lower() and len(clean_ref) < 120:
                        readings[key] = clean_ref
                    if clean_txt and "not available" not in clean_txt.lower() and len(clean_txt) > 20:
                        reading_texts[key] = clean_txt
            except Exception:
                continue

        if readings:
            entry["readings"] = readings
        if reading_texts:
            entry["reading_texts"] = reading_texts

        if entry:
            daily_data[iso_key] = entry

    print(f"Fetched Dutch readings and prayers for {len(daily_data)} days")
    return daily_data


def generate_liturgical_calendar(today: date, daily_data: dict, filename: str = "liturgische-kalender.ics"):
    liturgical_events = []
    upcoming_saints = []
    seen_saints_keys = set()
    ordo_days = {}

    for offset in range(365):
        target = today + timedelta(days=offset)
        mmdd = f"{target.month:02d}-{target.day:02d}"
        iso_key = target.strftime("%Y-%m-%d")
        date_label = f"{target.day} {DUTCH_MONTHS_SHORT[target.month]}"

        title = None
        color_key = "green"
        color_nl = "Groen"
        raw_season = "ordinary"
        season_nl = "Romeinse kalender"
        rank_nl = ""
        secondary_list = []

        fixed_tuple = FIXED_FEASTS_NL.get(mmdd)
        if fixed_tuple and not (target.weekday() == 6 and target.month in (3, 12)):
            title, color_nl, rank_nl = fixed_tuple
            color_key = {"Paars": "violet", "Wit": "white", "Rood": "red", "Groen": "green"}.get(color_nl, "green")

        try:
            api_url = f"{CAL_API_BASE}/{target.year}/{target.month}/{target.day}"
            r = requests.get(api_url, headers=HEADERS, timeout=8)
            if r.ok:
                data = r.json()
                cels = data.get("celebrations") or []
                if cels:
                    main_cel = cels[0]
                    if not title:
                        title = main_cel.get("title", "Feria")
                    raw_col = (main_cel.get("colour") or data.get("season") or color_key).lower()
                    color_key = raw_col
                    color_nl = COLOR_NAMES_NL.get(raw_col, color_nl)
                    raw_season = (data.get("season") or raw_season).lower()
                    season_nl = SEASON_NAMES_NL.get(raw_season, season_nl)
                    if data.get("season_week"):
                        season_nl += f" (week {data['season_week']})"
                    raw_rank = (main_cel.get("rank") or "").lower()
                    rank_nl = RANK_NAMES_NL.get(raw_rank, main_cel.get("rank", rank_nl))
                    if len(cels) > 1:
                        secondary_list = [c.get("title", "") for c in cels[1:] if c.get("title")]
        except Exception:
            pass

        if not title:
            if (target.month == 11 and target.day >= 27) or (target.month == 12 and target.day <= 24):
                title = "Zondag van de Advent" if target.weekday() == 6 else "Feria van de Advent"
                color_key = "violet"
                color_nl = "Paars"
                raw_season = "advent"
                season_nl = "Advent"
            elif (target.month == 12 and target.day >= 25) or (target.month == 1 and target.day <= 12):
                title = "Kersttijd"
                color_key = "white"
                color_nl = "Wit"
                raw_season = "christmas"
                season_nl = "Kersttijd"
            else:
                title = "Zondag door het jaar" if target.weekday() == 6 else "Feria door het jaar"
                color_key = "green"
                color_nl = "Groen"
                raw_season = "ordinary"
                season_nl = "Tijd door het jaar"

        ordo_info = compute_ordo_rules(target, raw_season, rank_nl, title)
        day_extra = daily_data.get(iso_key, {})

        if -3 <= offset <= 14:
            ordo_days[iso_key] = {
                "fasting": ordo_info["fasting"],
                "gloria": ordo_info["gloria"],
                "credo": ordo_info["credo"],
                "readings": day_extra.get("readings", {}),
                "reading_texts": day_extra.get("reading_texts", {}),
                "collect_la": day_extra.get("collect_la", ""),
                "collect_title": day_extra.get("title", ""),
            }

        def add_saint_entry(s_name: str, s_rank: str, s_col_key: str, s_col_nl: str):
            if not s_name or s_name.lower().startswith(("feria", "zondag", "sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday")):
                return
            dedup_key = f"{mmdd}:{s_name.lower()[:28]}"
            if dedup_key in seen_saints_keys:
                return
            seen_saints_keys.add(dedup_key)
            upcoming_saints.append({
                "date": date_label,
                "mmdd": mmdd,
                "name": s_name,
                "rank": s_rank or "Gedachtenis",
                "color": s_col_key,
                "color_nl": s_col_nl,
            })

        add_saint_entry(title, rank_nl, color_key, color_nl)
        if fixed_tuple:
            f_title, f_col_nl, f_rank = fixed_tuple
            f_col_key = {"Paars": "violet", "Wit": "white", "Rood": "red", "Groen": "green"}.get(f_col_nl, "green")
            add_saint_entry(f_title, f_rank, f_col_key, f_col_nl)
        for sec_name in secondary_list:
            add_saint_entry(sec_name, "Vrije gedachtenis", color_key, color_nl)

        desc_lines = [
            f"Liturgische dag: {title}",
            f"Kerkelijke tijd: {season_nl}",
            f"Liturgische kleur: {color_nl}",
            f"Ordo: Gloria: {'Ja' if ordo_info['gloria'] else 'Nee'} • Credo: {'Ja' if ordo_info['credo'] else 'Nee'}",
        ]
        if rank_nl:
            desc_lines.append(f"Rang: {rank_nl}")
        if ordo_info["fasting"]:
            desc_lines.append(f"Boete / Onthouding: {ordo_info['fasting']}")
        if secondary_list:
            desc_lines.append("Commemoratio (gedachtenis): " + ", ".join(secondary_list))

        readings = day_extra.get("readings", {})
        if readings:
            desc_lines.append("")
            desc_lines.append("Mislezingen van de dag:")
            if readings.get("first"):
                desc_lines.append(f"- Eerste lezing: {readings['first']}")
            if readings.get("psalm"):
                desc_lines.append(f"- Antwoordpsalm: {readings['psalm']}")
            if readings.get("second"):
                desc_lines.append(f"- Tweede lezing: {readings['second']}")
            if readings.get("gospel"):
                desc_lines.append(f"- Evangelie: {readings['gospel']}")

        if day_extra.get("collect_la"):
            desc_lines.append("")
            desc_lines.append("Oratio Collecta (Latijn):")
            desc_lines.append(day_extra["collect_la"])

        desc_lines.append("")
        desc_lines.append("Bron: Romeinse kalender • Bisdom Haarlem-Amsterdam")

        ev = Event()
        ev.uid = f"liturgy-{target.strftime('%Y%m%d')}@rkhaarlem.nl"
        ev.name = f"{title} ({color_nl})"
        ev.begin = target.isoformat()
        ev.make_all_day()
        ev.description = "\n".join(desc_lines)
        liturgical_events.append(ev)

    save_calendar(liturgical_events, filename)
    return liturgical_events, upcoming_saints, ordo_days


def parse_weekly_schedule(soup: BeautifulSoup, tz: ZoneInfo, now: datetime, existing_slots: set):
    lines = [l.strip() for l in soup.get_text("\n").splitlines() if l.strip()]
    weekly_items = []
    current_day = None

    i = 0
    while i < len(lines):
        line = lines[i]
        low = line.lower()

        if low in WEEKDAYS:
            current_day = WEEKDAYS[low]
            i += 1
            continue

        if low.startswith("20 minuten voorafgaand") or low.startswith("wilt u op de hoogte"):
            break

        if current_day is not None and current_day <= 6:
            m = re.match(r"^(\d{1,2})[:.](\d{2})\s*uur\s*:?\s*(.*)$", line, re.IGNORECASE)
            if m:
                hour, minute, rest = int(m.group(1)), int(m.group(2)), m.group(3).strip()
                if not rest and i + 1 < len(lines):
                    i += 1
                    rest = lines[i].strip()

                extra_note = ""
                if i + 1 < len(lines):
                    next_low = lines[i + 1].lower()
                    if next_low.startswith("aansluitend") or next_low.startswith("("):
                        i += 1
                        extra_note = lines[i].strip()

                weekly_items.append((current_day, hour, minute, rest, extra_note))
        i += 1

    generated = []
    today = now.date()

    for weekday, hour, minute, title, extra_note in weekly_items:
        feed_file, full_location = match_church_feed(title)
        if not feed_file:
            continue

        days_ahead = (weekday - today.weekday()) % 7
        first_date = today + timedelta(days=days_ahead)
        duration = timedelta(minutes=15) if "angelus" in title.lower() else timedelta(minutes=45)

        for week in range(12):
            target_date = first_date + timedelta(weeks=week)
            start_dt = datetime.combine(target_date, time(hour, minute), tzinfo=tz)

            if start_dt < now:
                continue

            if (target_date, feed_file) in existing_slots and "angelus" not in title.lower():
                continue

            clean_title = f"{title} ({extra_note})" if extra_note else title
            desc_lines = [clean_title, f"Adres: {full_location}"]
            if "angelus" not in title.lower() and weekday <= 5:
                desc_lines.append("20 minuten voorafgaand aan de doordeweekse vieringen wordt de Rozenkrans gebeden.")
            desc_lines.append(f"Bron: {URL}")

            event = Event()
            event.uid = make_stable_uid(start_dt, full_location, title)
            event.name = clean_title
            event.begin = start_dt
            event.end = start_dt + duration
            event.location = full_location
            event.description = "\n".join(desc_lines)
            generated.append((feed_file, event))

    return generated


def scrape_celebrations():
    resp = requests.get(URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    tz = ZoneInfo("Europe/Amsterdam")
    now = datetime.now(tz)

    all_events = []
    english_events = []
    church_events = {filename: [] for filename in CHURCH_FEEDS}
    existing_slots = set()

    for card in soup.select("div.theme-portfolio-title-heading"):
        meta_el = card.select_one("div.ffb-html-1-2")
        title_el = card.select_one("h4.theme-portfolio-title")
        if not meta_el:
            continue

        meta_text = " ".join(meta_el.get_text(" ", strip=True).split())
        title_text = " ".join(title_el.get_text(" ", strip=True).split()) if title_el else ""

        match = re.search(
            r"(\d{1,2})\s+(" + "|".join(DUTCH_MONTHS.keys()) + r"),?\s+(\d{1,2}):(\d{2})\s*uur\s*-\s*(.+)$",
            meta_text,
            re.IGNORECASE
        )
        if not match:
            continue

        day_str, month_str, hour_str, minute_str, raw_location = match.groups()
        day, month = int(day_str), DUTCH_MONTHS[month_str.lower()]
        hour, minute = int(hour_str), int(minute_str)

        year = now.year + 1 if (month < now.month and now.month >= 11) else now.year
        start_dt = datetime(year, month, day, hour, minute, tzinfo=tz)

        feed_file, full_location = match_church_feed(raw_location)
        resolved_location = full_location if full_location else raw_location.strip()
        display_title = title_text if title_text else f"Viering ({raw_location.strip()})"

        event = Event()
        event.uid = make_stable_uid(start_dt, resolved_location, display_title)
        event.name = display_title
        event.begin = start_dt
        event.end = start_dt + timedelta(hours=1, minutes=15)
        event.location = resolved_location
        event.description = f"{meta_text}\n{display_title}\nAdres: {resolved_location}\nBron: {URL}".strip()

        all_events.append(event)

        if is_english_celebration(display_title, meta_text):
            english_events.append(event)

        if feed_file:
            church_events[feed_file].append(event)
            existing_slots.add((start_dt.date(), feed_file))

    weekly_events = parse_weekly_schedule(soup, tz, now, existing_slots)
    for feed_file, event in weekly_events:
        all_events.append(event)
        church_events[feed_file].append(event)
        if is_english_celebration(event.name, event.description):
            english_events.append(event)

    save_calendar(all_events, "rkhaarlem.ics")
    save_calendar(english_events, "english-mass.ics")
    for filename, events in church_events.items():
        save_calendar(events, filename)

    daily_data = fetch_daily_liturgical_data(now.date(), days_back=3, days_ahead=14)
    liturgical_events, upcoming_saints, ordo_days = generate_liturgical_calendar(now.date(), daily_data, "liturgische-kalender.ics")
    koorschool_events = scrape_koorschool_agenda(now.date())

    upcoming_all = sorted(
        [e for e in all_events if e.begin.datetime >= now],
        key=lambda e: e.begin
    )

    feed_summaries = {}
    all_feeds_map = {
        "rkhaarlem.ics": all_events,
        "english-mass.ics": english_events,
        **church_events
    }

    for fname, ev_list in all_feeds_map.items():
        future_evs = sorted([e for e in ev_list if e.begin.datetime >= now], key=lambda e: e.begin)
        next_ev = future_evs[0] if future_evs else None
        feed_summaries[fname] = {
            "count": len(future_evs),
            "next_title": next_ev.name if next_ev else None,
            "next_time": format_dutch_dt(next_ev.begin.datetime) if next_ev else None,
        }

    if liturgical_events:
        today_lit = liturgical_events[0]
        feed_summaries["liturgische-kalender.ics"] = {
            "count": len(liturgical_events),
            "next_title": today_lit.name,
            "next_time": "Vandaag (hele jaar)",
        }

    status_payload = {
        "updated_at": now.strftime("%d-%m-%Y om %H:%M uur"),
        "upcoming": [
            {
                "title": e.name,
                "time": format_dutch_dt(e.begin.datetime),
                "location": e.location.split(",")[0],
            }
            for e in upcoming_all[:12]
        ],
        "feeds": feed_summaries,
        "ordo_days": ordo_days,
        "upcoming_saints": upcoming_saints,
        "koorschool_events": koorschool_events,
    }

    with open("events.json", "w", encoding="utf-8") as jf:
        json.dump(status_payload, jf, ensure_ascii=False, indent=2)
    print(f"Saved live summary, {len(upcoming_saints)} saints and {len(koorschool_events)} Koorschool events to events.json")


if __name__ == "__main__":
    scrape_celebrations()
