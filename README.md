# Marcel’s Agent Skills

Herbruikbare werkwijzen voor Claude, Codex en andere AI-assistenten. Je mag deze skills downloaden, installeren en gebruiken, ook bij je eigen dj-werk. Elke skill staat in een eigen map onder `skills/` en volgt het open [Agent Skills-formaat](https://agentskills.io/specification).

## Rekordbox-tracks offline beschikbaar maken

Selecteer een playlist en geef de gewenste tracknummers op. De assistent opent per track het bijbehorende audiobestand via **Show in Finder**, kiest de offline-optie van Dropbox en controleert de status. Je hebt een Mac met rekordbox en Dropbox nodig en een assistent die rekordbox én Finder op die Mac kan bedienen. [Bekijk de skill](skills/rekordbox-offline-tracks/SKILL.md) · [Download de skill voor Claude](https://github.com/DJMarceles/marcel-agent-skills/releases/download/rekordbox-offline-tracks-v1.0.0/rekordbox-offline-tracks.zip)

> Maak tracks 105 tot en met 115 van de open rekordbox-playlist offline beschikbaar via Finder. Controleer of alle elf bestanden lokaal staan.

**For DJs using English menus.** Ask “Make tracks 20 through 28 of my open rekordbox playlist available offline in Dropbox on this Mac.” The skill matches the selected audio file and mix, then verifies each download in Finder.

## Een dj-playlist voorbereiden

| Skill | Wat je kunt vragen | Download voor Claude |
| --- | --- | --- |
| [Op Camelot-volgorde zetten](skills/dj-camelot-volgorde/SKILL.md) | “Zet deze Beatport- of rekordbox-playlist van 1 naar 12 en geef me de tracklijst met de Camelot-code achter elke titel.” | [Camelot-ZIP](https://github.com/DJMarceles/marcel-agent-skills/releases/download/dj-playlist-skills-v1.0.0/dj-camelot-volgorde.zip) |
| [Hotcues A–D plaatsen](skills/rekordbox-hot-cues/SKILL.md) | “Vul de lege hotcues in. A op de eerste break, B op de eerste drop na A, C op de laatste drop en D precies 64 beats na het begin van die laatste drop.” | [Hotcues-ZIP](https://github.com/DJMarceles/marcel-agent-skills/releases/download/rekordbox-hot-cues-v1.1.0/rekordbox-hot-cues.zip) |
| [Energy per track toevoegen](skills/rekordbox-energy-tags/SKILL.md) | “Geef elke track een energiescore van 1–10 in de aparte My Tag Energy. Laat de cues en de volgorde staan.” | [Energy-ZIP](https://github.com/DJMarceles/marcel-agent-skills/releases/download/dj-playlist-skills-v1.0.0/rekordbox-energy-tags.zip) |

Je kunt de drie opdrachten combineren of er één kiezen. Voor alleen een lijst met Camelot-codes volstaat de tracklijst met toonsoorten. Om wijzigingen op te slaan heeft de assistent toegang nodig tot de bedoelde Beatport-playlist of de Mac met de rekordbox-bibliotheek.

## Welke tracks uit mijn playlist moet ik nog kopen?

De aankoopcheck vergelijkt de exacte mix uit je Beatport-playlist met je muziekbestanden, Dropbox, eerdere Beatport-aankopen en gratis promos in Inflyte en de Promo Locker. Je krijgt per track een vindplaats of koopadvies. Als een versie of bron nog gecontroleerd moet worden, zie je dat bij de track. [Bekijk de skill](skills/dj-aankoopcheck/SKILL.md) · [Download de skill voor Claude](https://github.com/DJMarceles/marcel-agent-skills/releases/download/dj-aankoopcheck-v1.0.0/dj-aankoopcheck.zip)

> Controleer mijn Beatport-playlist. Welke mixes heb ik al in Dropbox, welke kan ik gratis via Inflyte ophalen en welke moet ik nog kopen?

## Gebruiken in je assistent

**Claude Chat of Cowork.** Download de ZIP van de gewenste skill. Open **Customize → Skills → + → Create skill → Upload a skill**, upload de ZIP en zet de skill aan. Kies voor de uitvoering een sessie die de apps op je Mac kan bedienen. [Claude-installatiegids](https://support.claude.com/en/articles/12512180-use-skills-in-claude)

**Claude Code en Codex op de Mac.** Onderstaande commando’s koppelen dezelfde skill aan beide assistenten. Voer ze eenmalig uit vanuit de map waarin je deze verzameling wilt bewaren. Heb je de repository al gekloond, begin dan bij `cd marcel-agent-skills`.

```sh
git clone https://github.com/DJMarceles/marcel-agent-skills.git
cd marcel-agent-skills
# Kies de naam van de gewenste skillmap onder skills/
skill=rekordbox-offline-tracks
mkdir -p "$HOME/.agents/skills" "$HOME/.claude/skills"
ln -s "$PWD/skills/$skill" "$HOME/.agents/skills/$skill"
ln -s "$PWD/skills/$skill" "$HOME/.claude/skills/$skill"
```

Herhaal de koppeling voor elke gewenste skillnaam. In een nieuwe sessie roep je bijvoorbeeld de Camelot-skill op met `$dj-camelot-volgorde` in Codex of `/dj-camelot-volgorde` in Claude Code. Een `git pull --ff-only` in de repository werkt beide lokale koppelingen bij. [Codex-skills](https://developers.openai.com/codex/skills/) · [Claude Code-skills](https://code.claude.com/docs/en/skills)

**Andere assistenten.** Importeer de skillmap als je assistent Agent Skills ondersteunt. Je kunt ook het bestand `SKILL.md` als werkinstructie meegeven en de playlist en tracknummers erbij noemen. De computerbediening komt van de assistent.

## Een skill toevoegen

Maak `skills/naam-van-de-skill/SKILL.md`. Gebruik kleine letters, cijfers en koppeltekens voor de mapnaam. Begin het bestand met onderstaande velden en gebruik bij `name` precies de mapnaam. Beschrijf daarna de handelingen en hoe de assistent controleert dat de taak gelukt is.

```yaml
---
name: naam-van-de-skill
description: Beschrijf wat deze skill doet en bij welk verzoek hij past.
---
```

Voeg een link naar de nieuwe skill toe aan deze README. Wil je hem ook als Claude-download aanbieden, verpak dan de afzonderlijke skillmap in een ZIP en voeg die toe aan een GitHub-release. In het archief staat `naam-van-de-skill/SKILL.md`. [Anthropic over de ZIP-indeling](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills)
