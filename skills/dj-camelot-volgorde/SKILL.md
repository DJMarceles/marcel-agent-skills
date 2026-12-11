---
name: dj-camelot-volgorde
description: Zet een dj-playlist uit Beatport of rekordbox oplopend op het Camelot-wiel (1–12), maakt desgewenst een tracklijst met de code achter elke titel en controleert de opgeslagen speelvolgorde. Gebruik bij verzoeken om op key te sorteren of een harmonische volgorde voor een bestaande playlist te maken.
---

# Een playlist op Camelot-volgorde zetten

Bij “geef me de lijst” lever je de lijst in de chat. Bij “zet mijn playlist op volgorde” sla je de volgorde op in de genoemde app. Een opdracht voor Beatport geldt voor die playlist. Bij een afzonderlijk verzoek voor rekordbox lees je de plaatselijke collectie opnieuw in. Titels, mixversies, aantallen en geanalyseerde toonsoorten kunnen verschillen.

## Lees de bronlijst

Open de exacte playlist en controleer ook achtervoegsels zoals “rustig”. Lees alle pagina’s of scroll tot het getoonde aantal is bereikt. Leg per positie vast welke track er staat, inclusief artiest, titel, mix en de toonsoort uit die app. Gebruik een track-ID of een andere betrouwbare identiteit voor de opname en houd elk voorkomen in de playlist apart. Twee exemplaren van dezelfde mix tellen als twee posities. Bewaar deze momentopname voor de eindcontrole.

## Maak de speelvolgorde

Gebruik het **getal** van de Camelot-code als eerste sorteersleutel. Zo komt 2 vóór 10. A staat voor mineur en B voor majeur. A mineur is bijvoorbeeld 8A en C majeur is 8B. De klassieke overgangen zijn dezelfde code, hetzelfde nummer met de andere letter, of een buurgetal met dezelfde letter. Op het wiel grenzen 12 en 1 aan elkaar. Bij een oplopende lijst begint de telling één keer bij het laagste aanwezige nummer. [Officieel Camelot-wiel](https://mixedinkey.com/camelot-wheel/)

De meegeleverde [planner en controle](scripts/camelot.py) werkt lokaal met Python 3. Maak bijvoorbeeld onderstaande invoer. Voeg `occurrence_id` toe als de bron een stabiele identiteit voor de afzonderlijke playlistregel biedt.

```json
[
  {"track_id":"track-c","title":"Derde plaat (Club Mix)","key":"10A"},
  {"track_id":"track-a","title":"Eerste plaat (Extended Mix)","key":"A♭ minor"},
  {"track_id":"track-b","title":"Tweede plaat (Original Mix)","key":"B major"}
]
```

```sh
python3 scripts/camelot.py plan invoer.json --output plan.json
```

Lees de genormaliseerde codes en de gemelde sprongen. Geef bij invoer de modus expliciet mee als de bron hoofd- en kleine letters door elkaar gebruikt. Bij een noot zonder toevoeging behandelt de helper een hoofdletter als majeur en een kleine letter als mineur. De planner behoudt de relatieve bronvolgorde van tracks met exact dezelfde code. Binnen één nummer kiest hij de A/B-volgorde die de meeste klassieke overgangen toelaat. Hij kan bijvoorbeeld twee 2A-tracks aan weerszijden van 2B leggen om aan te sluiten op zowel 1A als 3A. In het voorbeeld zijn de codes in speelvolgorde **1A, 1B, 10A**. Tussen 1B en 10A ontbreekt een klassieke overgang. Noem zo’n grens aan de dj. Als de bron een toonsoort mist of onduidelijk weergeeft, controleer die opname of vermeld de openstaande positie. Weeg een vaste openingsplaat, BPM-verloop of afstand tussen duplicaten mee wanneer de dj dit vraagt. Als zo’n eis bewust tot een andere route leidt, vergelijk de opgeslagen ID-reeks rechtstreeks met dat afgesproken plan. De ingebouwde optimumcontrole veronderstelt uitsluitend oplopende nummers en klassieke Camelot-overgangen.

## Sla de volgorde op

- **Beatport.** Open de bewerkbare playlist in de aangemelde browser en gebruik de handgreep met drie streepjes op de trackrij. Beweeg naar de handgreep tot het handje zichtbaar is, houd de muisknop ingedrukt, sleep naar de invoegpositie en laat daar los. Begin bovenaan en werk vanuit het al juiste deel verder. Lees na de eerste verplaatsing de nieuwe buren terug. Meldt Beatport “17 naar 17” terwijl de doelrij 19 was, bepaal de handgreep en doelpositie opnieuw vanuit het actuele scherm. Lees na scrollen de rijen opnieuw. Gebruik **Save** als de interface die actie aanbiedt.
- **rekordbox.** Open de gewone playlist, toon `#` en `Key` en controleer de zichtbare volgorde tegen het plan. Als de Key-kolom precies de gewenste volgorde geeft, kies **Playlist → Renumber Track Order** om die op te slaan. Verschilt de volgorde van de A/B-groepen of andere afgesproken posities, werk in oplopende `#`-volgorde en versleep de betreffende rijen op basis van hun identiteit. Keer terug naar oplopend `#` en heropen de playlist. [rekordbox-handleiding, Playlist-menu](https://cdn.rekordbox.com/files/20251202174516/rekordbox7.2.8_manual_EN.pdf#page=250)

## Controleer de opgeslagen lijst

Lees na heropenen of vernieuwen de **hele** playlist opnieuw uit de app. Vergelijk aantal, volgorde en alle herhalingen. Voor de helper gebruik je bijvoorbeeld `{"track_ids":["track-a","track-b","track-c"]}` als onafhankelijke teruglezing. Gebruik `occurrence_ids` als de afzonderlijke playlistregels hieraan herkenbaar zijn.

```sh
python3 scripts/camelot.py verify plan.json teruggelezen.json
```

Een verschil betekent dat de volgorde nog openstaat. Controleer of er intussen tracks zijn toegevoegd voordat je een verplaatsing herhaalt. Rapporteer hoeveel posities overeenkomen, de eventuele minder vloeiende overgangen en, wanneer gevraagd, elke regel als **artiest — titel (versie) · Camelot-code**. Houd hotcues en Energy-tags buiten een sorteeropdracht.
