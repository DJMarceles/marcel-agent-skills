---
name: rekordbox-hot-cues
description: Bepaal, plaats en controleer Hot Cues in rekordbox voor tracks of een playlist. Gebruik bij DJ-verzoeken over de eerste break, de eerste en laatste drop en een D-cue precies 64 beats na de inzet van de laatste drop.
---

# Hot Cues in rekordbox

Volg de padindeling van de gebruiker. Gebruik bij een verzoek om deze vier mixpunten de indeling hieronder. Bij een verzoek om alleen tijden of een voorstel volstaat een cueplan. Voer een opdracht om de cues daadwerkelijk te zetten door tot de opgeslagen posities zijn gecontroleerd.

## Bepaal de vier muzikale grenzen

| Pad | Plaatsing | Waarop letten |
| --- | --- | --- |
| A | Eerste beat van de eerste echte break | Zoek waar een al gevestigde groove daadwerkelijk ruimte maakt voor een nieuw, rustiger deel. Een spaarzaam intro, een drumfill of een enkele weggelaten kick is op zichzelf onvoldoende. |
| B | Eerste beat van de eerste drop **na de opgeslagen A** | Zoek waar de opbouw of break overgaat in de dragende groove. Een eerdere drop vóór A valt buiten de zoekperiode. Als A al bestaat, gebruik dan de werkelijke opgeslagen tijd van A. |
| C | Eerste beat van de laatste drop na de laatste muzikale opbouw | Een laat refreinlabel of een terugkerend motief kan boven dezelfde doorlopende groove liggen. Zoek een nieuwe inzet die muzikaal een drop is. Als er na A maar één drop is, mogen B en C op exact dezelfde beat liggen. |
| D | **64 beats na de eerste beat van de laatste drop** | Neem de inzet van de laatste drop als tel nul. Tel vanaf daar 64 volledige beatintervallen vooruit op het beatgrid. Bij 4/4 kom je precies 16 maten later op dezelfde tel van de maat uit. |

Als C op de eerste beat van de laatste drop staat, kun je in rekordbox vanaf C één Beat Jump van 64 beats of twee van 32 beats vooruit maken. Controleer de bereikte beat op de waveform. Bij een tempowisseling volg je het lokale grid door de wisseling heen. Voorbeeld bij constant 128 BPM: begint de laatste drop op 03:00,000, dan valt D op 03:30,000.

Bij een verzoek om alleen D bepaal je de inzet van de laatste drop ook als C leeg is. Staat een te behouden C op een andere plek, gebruik dan de muzikaal bevestigde drop als anker en laat C staan. Eindigt de track op of vóór het berekende punt, of is de drop of het grid onvoldoende duidelijk, laat een lege D open en meld de betreffende track. Een bestaande D blijft onder de gebruikelijke behoudregel vallen.

## Werk per track

1. **Leg de beginsituatie vast.** Identificeer de juiste bibliotheek, playlist, eventuele bovenliggende map en exacte mix of remix. Gebruik een track-ID of bestandslocatie naast titel en artiest. Maak bij een plaatsingsopdracht een volledige collectie-export met de playlist, bestaande Hot Cues, memory-markers en beatgrids als referentie. Leg ook vast welke tracks of pads de gebruiker heeft aangewezen. Bij een bezette pad blijft de bestaande cue inclusief naam, positie en eventuele lus behouden, tenzij de gebruiker uitdrukkelijk die pad wil wijzigen. Een bewaarde A blijft het anker voor B.
2. **Toets kandidaatposities.** Bekijk het beatgrid, de waveform en beschikbare fraselabels. Vergelijk bij twijfel enkele maten vóór en na elke overgang. Volg de puls, inzet van de bas en kick, verandering in arrangement en het aanhouden van de nieuwe groove. Een roll of enkele pickup-beats kunnen al vóór de drop klinken. Een drop kan ook op tel twee, drie of vier beginnen. Luister bij voorkeur rond concurrerende grenzen en controleer de beat op detailniveau. Wie uitsluitend signaalanalyse heeft gebruikt, vermeldt dat. Als twee posities muzikaal geloofwaardig blijven, noteer beide tijden met het hoorbare verschil of de benodigde luistercheck. Laat de betreffende nieuwe pad open als de juiste keuze nog niet te onderbouwen is.
3. **Noteer een controleerbaar plan.** Houd per track de identiteit, bestaande pads, gewenste pads, seconden vanaf het trackbegin, en zo nodig de maat/tel en onderbouwing bij. Controleer voor nieuwe posities A < B ≤ C en controleer of D precies 64 beats na de bevestigde laatste drop ligt. Als een te behouden bestaande cue de gevraagde volgorde onmogelijk maakt, behoud die cue en benoem het conflict. Geef bij een track zonder aantoonbare break of drop aan welke cue daardoor openblijft.
4. **Plaats vanuit de actuele bediening.** Identificeer het actieve deck, de geladen trackversie, de actuele bediening voor Hot Cues en de vrije pad. Zoek de gekozen tijd/beat op, controleer de marker op de waveform en controleer of Quantize de positie verschuift. Gebruik de zichtbare bediening of een door de gebruiker toegestane, ondersteunde route. Controleer na de eerste plaatsing en na elke trackwissel de geladen identiteit en de waarde van de werkelijk opgeslagen pad. Controleer bij een bestaande pad de uitgelezen positie voordat je vervolgt. Werk in hervatbare stappen. Bij een onverwacht effect lees je de toestand opnieuw uit vóór een herstelactie. Bij **stop** breek je de uitvoering meteen af en annuleer je eventuele wachtende acties. Hervat pas op verzoek en lees dan de huidige pads opnieuw uit.
5. **Verifieer wat is opgeslagen.** Herlaad een bewerkte track en controleer de markers in rekordbox. Maak vervolgens vanuit de gewijzigde bibliotheek een **nieuwe, volledige collectie-export** met de Hot Cues. Vergelijk deze met de referentie-export en het plan. Controleer de juiste playlist en versies, alle bedoelde padletters en posities, behouden bestaande cues en eventuele onverwachte toevoegingen. Vergelijk bij alle geëxporteerde collectietracks ook de overige Hot Cues, Hot Loops, Memory Cues, Memory Loops en het beatgrid. Zo valt een onbedoelde plaatsing op het andere deck ook op als die track buiten de playlist ligt. Bij ontbrekende, toegevoegde of niet eenduidig koppelbare tracks kan de volledige collectie niet worden bevestigd. Benoem de afwijking. Controleer in de exportdialoog dat beide exports de volledige bibliotheek omvatten. Beide bestanden kunnen immers dezelfde selectie weglaten. Een klaargezette import-XML of het ingevulde plan kan niet aantonen dat de bibliotheek de wijziging heeft opgeslagen. Als de omgeving alleen een schermcontrole toelaat, vermeld precies wat zo is gecontroleerd en dat een onafhankelijke exportvergelijking ontbreekt.

Gebruik voor twee rekordbox-XML-exports desgewenst [de lokale exportcontrole](scripts/verify_cues.py). Deze werkt met Python 3 en de standaardbibliotheek. Voer het script uit met `--help` voor het formaat van het JSON-plan. Een afwijking groter dan de ingestelde tolerantie geeft een foutmelding. Kies een tolerantie die past bij de uitleesprecisie en ruim onder een beat ligt. Vertaal een symbolische maat/tel eerst via het feitelijke beatgrid naar een tijd. Gebruik exportprecisie in seconden. Een afgeronde schermtijd alleen kan geen plaatsing op de exacte beat bewijzen. De tolerantie geldt voor het bereiken van doelposities. Bestaande pads, memory-markers en tempoankers worden op ongewijzigde waarden vergeleken.

Voor een nieuwe D gebruikt de exportcontrole normaal de bevestigde tijd van C. Geef bij een ontbrekende of afwijkende bewaarde C de onafhankelijk bepaalde inzet als `last_drop_s` in het plan. Als de afgeronde XML-trackduur de grens onzeker maakt, kun je ook de gemeten audiolengte als `duration_s` opgeven. Een voorbeeld van één trackregel bij 128 BPM:

```json
{"id":"123","last_drop_s":180.0,"duration_s":242.75,"pads":{"D":210.0}}
```

Rapporteer hoeveel tracks en padposities zijn bevestigd, welke bestaande pads zijn behouden en welke concrete fragmenten of afwijkingen nog aandacht vragen. Benoem expliciet tot waar de verificatie reikt als de uitvoering is onderbroken.
