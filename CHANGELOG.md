# Wijzigingen

## 0.2.0 — dashboard met kiesbare functies

- Desktopdashboard (Tkinter) met vier werkruimtes: overzicht, nieuwe ingest, kopie controleren en documenten.
- Ingest en controle lopen op de achtergrond; het venster blijft reageren en fouten komen in het scherm terecht.
- Nieuwe functie `verify_manifest`: controleert een bestaande kopie op ontbrekende, gewijzigde en niet-geregistreerde bestanden.
- Opdrachtregel uitgebreid met `--controleer MANIFEST`.
- Dashboard-`.exe` in de bouwpijplijn, met een rooktest op het gebouwde bestand en een schermafbeelding.
- Code, tests en documentatie in het Nederlands; de bronkaart blijft ongewijzigd en bestaande productiemappen worden niet overschreven.

## Repository-presentatie (code ongewijzigd)

- README vernieuwd met uitleg, downloadlinks en echte console-demo-afbeeldingen.
- Drie 1280×720-consolebeelden en een 15-secondenvideo toegevoegd; uitsluitend synthetische testbestanden gebruikt.
- Geen nieuwe GUI of gebruikersfunctie toegevoegd.

## 0.1.0 — eerste pilot

- Werdens Media-branded CLI voor kopiëren naar twee doelen en SHA-256-readbackverificatie.
- Manifest per doel, bronkaart ongemoeid, bestaande jobs worden niet overschreven.
- PDF-handleiding en hardware-/bouwplan.
- Windows `.exe` en niet-bootbare data-ISO via GitHub Actions.
