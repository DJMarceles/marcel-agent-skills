---
name: rekordbox-energy-tags
description: Schat de energie van lokale 4/4-dancetracks op een schaal van 1 tot 10, ken de scores als aparte Energy My Tags toe in een rekordbox-playlist en controleer tags, volgorde en cuepunten met officiële exports.
---

# Energy-tags voor een rekordbox-playlist

Geef bij een vraag om scores het scoreplan. Vul de tags in bij een opdracht om de niveaus aan de playlist toe te voegen. Een ingevulde playlist is klaar zodra elke track de bedoelde Energy-tag heeft en een verse export dezelfde trackvolgorde, beatgrids en cue-markers laat zien.

## Neem de uitgangssituatie op

Selecteer de bedoelde playlist en noteer haar naam, map en aantal regels. Zet de weergave in oorspronkelijke playlistvolgorde. Exporteer vanuit rekordbox de **collectie als rekordbox-XML** naar een nieuw bestand. Deze export bevat de playlist, track-ID's, lokale audiolocaties, TEMPOnodes en POSITION_MARK-elementen. Neem ook bestaande Energy-aanwijzingen of handmatig gekozen ankertracks van de DJ mee bij de beoordeling. My Tags zijn collectiegegevens per track. Dezelfde TrackID heeft in alle playlists dezelfde tag.

## Maak een scoreplan

Gebruik Python 3, NumPy, SciPy en FFmpeg. Voer de opdrachten uit vanuit de skillmap. Vervang de voorbeeldpaden en playlistnaam.

```bash
python3 scripts/analyse.py voor.xml "Setnaam" plan.json
```

Het script leest iedere lokale audiotrack en schrijft een nieuw JSON-bestand met volgnummer, track-ID, artiest, volledige titel, afgeronde score, continue score, zes deelscores en hun meetwaarden. Bij gelijke playlistnamen accepteert het script het volledige XML-pad, bijvoorbeeld `ROOT/Club/Setnaam`. Los een ontbrekend audiobestand op via de bibliotheek en exporteer zo nodig opnieuw.

De analyse leest zowel TrackID- als locatieverwijzingen uit playlists. De analyse meet 12 frequentiebanden in mono op 22,05 kHz. Het 85e percentiel van de bandenergie in het meetvenster is de volumereferentie per track. Het beatgrid bepaalt waar de kick op de tel valt en waar andere aanvallen ertussen liggen. Acht-beatvensters geven een maat voor de aanhoudende drive. De schaal heeft vaste gewichten voor ritmische dichtheid (27%), kick en punch (26%), aanhoudende drive (17%), hoog (14%), basfundament (10%) en tempo (6%). Samen leveren ze `1 + 9 × gewogen deelscore`, afgerond op het dichtstbijzijnde gehele getal met halve punten omhoog. Een set met vergelijkbare tracks mag daardoor veel gelijke scores hebben.

Standaard meet het script het centrale gedeelte van 14% tot 86% van de track. Gebruik `--structural-cues` wanneer hot cue A de eerste break en C de laatste drop markeert. Dan kan het venster eerder beginnen bij A en verder doorlopen tot zestien beats na C. Ontbreken die bruikbare cues, dan toont `structural_cues_used: false` de terugval op het centrale venster. Bij meerdere TEMPOnodes controleert het model dat de tempospreiding hoogstens 0,5% is en opeenvolgende markers binnen 0,18 beat van de verwachte beatfase vallen. Daarna meet het vanaf de laatste node. Bij een kort segment, afwijkende maatsoort of sterk wisselend tempo is een muzikale beoordeling nodig.

Beluister bij voorkeur op vergelijkbaar volume de hoofdgroove en een terugkeer na de break. Vergelijk ook tracks dicht bij een afrondingsgrens, zeer lange breaks en nummers met drukke hi-hats maar een lichte kick. Hanteer bij een handmatige beoordeling als ankers: **1–3** voor weinig ritmische aandrijving, **4–6** voor een duidelijke groove met ruimte of afwisseling, **7–8** voor stevig aanhoudende dansvloerdruk, **9–10** voor een bijna doorlopend zeer hoge intensiteit. Houd door de DJ gekozen referentietracks leidend. Noteer een handmatige correctie in een kopie van het plan bij `score` met een korte reden en behoud de gemeten waarden. De score is een DJ-inschatting. De uitkomst hangt onder andere af van beatgrid, arrangement en het gekozen venster.

## Vul de My Tags in

Open het **My Tag**-paneel van rekordbox. Maak of hergebruik de categorie **Energy** en daarin de labels die het plan gebruikt, letterlijk `Energy 1/10` tot en met `Energy 10/10`. Een bestaande gelijknamige tag kun je hergebruiken nadat je haar categorie hebt gecontroleerd. Behoud bestaande tags in andere categorieën.

1. Selecteer één track. Controleer artiest, volledige versie en playlistpositie. Lees de huidige Energy-vakjes voordat je iets aanvinkt. Bij “voeg toe” behoud je een bestaande handmatige Energy-score. Neem die score met reden over in het te verifiëren plan. Bij twee bestaande, tegenstrijdige Energy-tags leg je de keuze voor deze track voor en ga je verder met de overige tracks. Een verzoek om expliciet opnieuw te scoren kan ook vervanging van de oude score omvatten. Vink bij een lege Energy-categorie alleen de bedoelde tag aan.
2. Selecteer een andere track en keer terug. Controleer of alleen het bedoelde Energy-vakje is aangevinkt. Herhaal dit voor volgende tracks met de bevestigde werking van de interface. Houd bij bulkbediening rekening met gemengde selecties en de mogelijkheid dat een klik meerdere tracks wijzigt.
3. Maak de playlistkolom **My Tag** zichtbaar via het kolommenu en controleer tekstueel enkele herkenbare titels en scores. Op macOS kan dit menu een apart popupvenster zijn. Zoek de zichtbare menuoptie in het actuele rekordbox-venster of bijbehorende popup. Herken de rij, het label en de selectiestaat opnieuw na scrollen, een vensterwijziging of een andere schermschaal.
4. Houd tijdens het taggen de oorspronkelijke volgorde en cuepunten aan. De stappen lopen via de normale gebruikersinterface en vereisen geen bewerking van de database of van audiobestanden.

## Bewijs de opgeslagen uitkomst

Exporteer de playlist als **tekstbestand (.txt)** met zichtbare kolommen voor Track Title, Artist en My Tag. Een afzonderlijke kolom voor de categorie Energy is ook bruikbaar wanneer die de volledige tagtekst bevat. Exporteer daarna de volledige collectie opnieuw als rekordbox-XML naar een tweede bestand.

```bash
python3 scripts/controle.py plan.json voor.xml na.xml playlist.txt
```

De controle leest UTF-8 of UTF-16 met BOM, eist alle regels in de oorspronkelijke volgorde en verifieert de trackversie en precies één passende Energy-score per regel. Andere tags mogen in hetzelfde veld staan. Als verschillende track-ID's dezelfde zichtbare identiteit hebben, vraagt de controle om een extra identificerend veld. De XML-vergelijking verifieert de volgorde van de gekozen playlist inclusief herhaalde track-ID’s. Voor de **hele collectie** vergelijkt ze de verzameling track-ID’s, alle cue- en loopattributen met exacte tijden, alle beatgridnodes en de gemiddelde BPM. Een verschoven cue op een geladen track buiten de playlist geeft dus ook een fout. Een geslaagde controle print JSON met aantallen, scoreverdeling en de SHA-256 van de tekstexport. Bij een fout meldt ze de concrete afwijking. Controleer die in rekordbox en maak nieuwe exports na een correctie.

Rapporteer welke playlist is gecontroleerd, hoeveel regels en cue-markers zijn vergeleken en of een deel handmatig beoordeeld is. Zijn My Tags niet beschikbaar in de tekstexport van deze versie, controleer ze dan rechtstreeks door elke track opnieuw te selecteren en leg de beperking van de export vast. De collectie-XML alleen bewijst de toegewezen My Tags niet.
