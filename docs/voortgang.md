# Voortgang media ingest

Deze lijst volgt de opties die in de chat zijn aangevinkt. Alleen een optie die echt in de
software zit staat op af; twijfel telt als open.

## Stand van zaken

- Aangevinkt: **218** opties (35 uit het 50-boek, 150 nummers uit het 250-boek, de groepen F en M uit het 250-boek).
- Af: **12**.
- Gedeeltelijk: **12**.
- Open: **194**.

> Naast deze lijst staat de fundering die eerder apart is gevraagd — aanmelden, vier rollen met
> rechten, gebruikersbeheer en de OneDrive-uploadwachtrij — als versie 0.3.0, en het
> robuustheidsblok als versie 0.4.0 in de release.

## Af

- **Pauzeren en doorgaan** (250-boek 25) — pauzeren, doorgaan en stoppen; de tussenstand blijft bewaard
- **Vooraf inventariseren** (250-boek 28) — vooraf inventariseren: bestandslijst, totale omvang en ruimteprognose voor het kopiëren
- **Tussenstand bewaren** (250-boek 29) — tussenstand bewaren in een journaal per bestemming
- **Trage kaart melden** (250-boek 33) — waarschuwing als de overdracht onder de twintig MB/s blijft
- **Doorvoerplafond** (250-boek 34) — doorvoerplafond in MB/s
- **Herstel zonder dataverlies** (250-boek 36) — herstel zonder dataverlies: niets wordt overschreven en de tussenstand blijft staan
- **Ruimte begroten per draaidag** (250-boek 51) — ruimte begroten per draaidag: nodig, vrij en welk deel van de schijf
- **Leesfoutenrapport** (50-boek 2) — leesfoutenrapport per bestand; de rest wordt wel overgezet en gecontroleerd
- **Bestandsfilters en uitsluitlijsten** (50-boek 4) — systeembestanden, thumbnails en tijdelijke bestanden worden overgeslagen, met eigen patronen
- **Onderbrekingspunt** (50-boek 9) — onderbrekingspunt met journaal per bestemming; opnieuw starten gaat verder
- **Rustiger kopiëren** (50-boek 10) — rust tussen bestanden en een doorvoerplafond in MB/s
- **Ruimteprognose** (50-boek 17) — ruimteprognose per bestemming, ook los te bekijken zonder te kopiëren

## Gedeeltelijk af

- **Snelheidsmeting per schijf** (250-boek 23) — doorvoer wordt over de hele ingest gemeten, nog niet per schijf apart
- **Schrijfcache uitzetten** (250-boek 32) — elke schrijfactie wordt geforceerd naar de schijf, maar er is nog geen schakelaar voor de systeemcache
- **Bestandsteller** (250-boek 35) — tellers in het resultaat en in de voortgang, nog geen aparte tellerweergave
- **Wachtwoordbeleid** (250-boek 92) — PBKDF2-HMAC-SHA256 met eigen salt en blokkade na vijf pogingen; verloop- en hergebruikregels ontbreken
- **Aanmeldmelding** (250-boek 93) — aanmeldingen staan in het logboek; een melding naar buiten toe is er nog niet
- **Geweigerde handeling melden** (250-boek 99) — geweigerde handelingen staan als 'geweigerd' in het logboek; nog geen bericht daarover
- **Reserve-beheerder** (250-boek 101) — meerdere beheerders kunnen bestaan en de laatste beheerder is beschermd; een reserve vastleggen ontbreekt
- **Onveranderlijk logboek** (250-boek 104) — het logboek groeit alleen maar aan in de praktijk, maar is nog niet aantoonbaar verzegeld
- **Periodieke hercontrole** (250-boek 120) — verify_manifest rekent een kopie na; een planning of herinnering daarvoor ontbreekt
- **Duidelijke wachtrijstatus** (50-boek 21) — de wachtrij toont de status per taak; sorteren op leeftijd ontbreekt nog
- **Cloudmap per klant** (50-boek 23) — de cloudmap is per machine instelbaar, nog niet automatisch per klant, productie en datum
- **Doorzoekbaar logboek** (50-boek 35) — het logboek is er en is volledig; filteren op gebruiker, kaart, productie en datum ontbreekt

## Als eerste aan de beurt

1. Parallelle stromen en buffergrootte: naar beide bestemmingen tegelijk schrijven (250-boek 20, 21).
2. Voorrang voor kleine bestanden en volgorde op grootte, zodat een preview snel compleet is (50-boek 8, 250-boek 27).
3. SMART-controle vooraf en temperatuurbewaking van beide schijven (50-boek 11, 250-boek 24, 41).
4. Afleverbewijs als PDF en de hashlijst als spreadsheet per draaidag (50-boek 32, 33, 34).
5. Doorzoekbaar logboek met filters op gebruiker, kaart, productie en datum (50-boek 35).
6. Melding bij een mislukte controle en de wekelijkse samenvatting (50-boek 36, 37).

## 50-boek

| Nr | Optie | Status |
| --- | --- | --- |
| 2 | Leesfoutenrapport | af |
| 4 | Bestandsfilters en uitsluitlijsten | af |
| 8 | Voorrang voor kleine bestanden | open |
| 9 | Onderbrekingspunt | af |
| 10 | Rustiger kopiëren | af |
| 11 | SMART-controle vooraf | open |
| 12 | NAS- of serverbestemming | open |
| 13 | Vooraf mappen aanmaken | open |
| 14 | Veilig ontkoppelen | open |
| 15 | Twee kaarten tegelijk | open |
| 17 | Ruimteprognose | af |
| 18 | Extra clouddoelen | open |
| 21 | Duidelijke wachtrijstatus | gedeeltelijk |
| 22 | Uploadbewijs per bestand | open |
| 23 | Cloudmap per klant | gedeeltelijk |
| 24 | Netwerkshare als bestemming | open |
| 25 | Eigen rollen samenstellen | open |
| 30 | Productietoewijzing per gebruiker | open |
| 31 | Rechten per productie | open |
| 32 | Afleverbewijs als PDF | open |
| 33 | Hashlijst als CSV | open |
| 34 | Schermafdruk in het rapport | open |
| 35 | Doorzoekbaar logboek | gedeeltelijk |
| 36 | Melding bij een mislukte controle | open |
| 37 | Wekelijkse samenvatting | open |
| 38 | Proxykeuze | open |
| 39 | Contactsheet per kaart | open |
| 40 | Geluidscontrole | open |
| 41 | Metadatacontrole | open |
| 44 | Werkbon per kaart | open |
| 45 | Draaidagplanning | open |
| 47 | Sjablonen per klant | open |
| 48 | Automatisch bijwerken | open |
| 49 | Instellingen exporteren | open |
| 50 | Diagnosebundel | open |

## 250-boek

| Nr | Optie | Status |
| --- | --- | --- |
| 1 | Cameraprofielen per merk | open |
| 2 | Kaarttype-herkenning | open |
| 3 | Meerdere kaarten per camera | open |
| 4 | Kaartserienummers vastleggen | open |
| 5 | Formaatcontrole | open |
| 7 | Verloren bestanden zoeken | open |
| 10 | Camera-klok afwijking | open |
| 11 | RAW- en proxykaarten scheiden | open |
| 12 | Audio-apparaten | open |
| 13 | Drone- en actioncam-profielen | open |
| 16 | Cameranaam in de structuur | open |
| 18 | Opnamelocatie | open |
| 20 | Parallelle stromen | open |
| 21 | Buffergrootte instellen | open |
| 22 | Netwerkopslag als eerste kopie | open |
| 23 | Snelheidsmeting per schijf | gedeeltelijk |
| 24 | Temperatuurbewaking | open |
| 25 | Pauzeren en doorgaan | af |
| 26 | Procesprioriteit | open |
| 27 | Bestandsvolgorde per grootte | open |
| 28 | Vooraf inventariseren | af |
| 29 | Tussenstand bewaren | af |
| 31 | Leespatroon optimaliseren | open |
| 32 | Schrijfcache uitzetten | gedeeltelijk |
| 33 | Trage kaart melden | af |
| 34 | Doorvoerplafond | af |
| 35 | Bestandsteller | gedeeltelijk |
| 36 | Herstel zonder dataverlies | af |
| 40 | Bewaarbeleid per productie | open |
| 41 | Schijfvervanging voorspellen | open |
| 42 | Opslaglabel genereren | open |
| 43 | Mapstructuur per klant | open |
| 44 | Archiefindex | open |
| 45 | Opslagrapport per maand | open |
| 46 | Schijfvergelijking | open |
| 47 | Behuizingen monitoren | open |
| 48 | Controle na een jaar | open |
| 50 | Quarantainemap | open |
| 51 | Ruimte begroten per draaidag | af |
| 52 | Meerdere archieflagen | open |
| 53 | Vaste stationsletters | open |
| 54 | Netwerkcontrole vooraf | open |
| 55 | SMB, NFS en SFTP | open |
| 56 | Netwerkdoorvoer meten | open |
| 57 | Verbindingsherstel | open |
| 58 | Meerdere netwerkpaden | open |
| 59 | Bandbreedteverdeling | open |
| 60 | VPN-koppeling | open |
| 61 | Netwerklogboek | open |
| 62 | Wifi afraden | open |
| 64 | Wake-on-LAN | open |
| 65 | Netwerkschijf-status | open |
| 66 | Prioriteit op de server | open |
| 67 | Naar meerdere bestemmingen tegelijk | open |
| 68 | Trage netwerklaag | open |
| 69 | Verbindingskwaliteit loggen | open |
| 70 | Dropbox en Box | open |
| 71 | Eigen S3-opslag | open |
| 72 | Cloudstructuur spiegelen | open |
| 73 | Slimme uploadvolgorde | open |
| 75 | Uploadgeschiedenis | open |
| 77 | Opslaglimiet bewaken | open |
| 81 | Uploadrapport per dag | open |
| 82 | Herstart na internetstoring | open |
| 84 | Meerdere cloudaccounts | open |
| 85 | Cloudcontrole | open |
| 86 | Spoedupload | open |
| 87 | Sleutelhanger of pincode | open |
| 88 | Sessieoverzicht | open |
| 89 | Sessie op afstand beëindigen | open |
| 90 | Rechten op tijdvenster | open |
| 91 | Rechten per machine | open |
| 92 | Wachtwoordbeleid | gedeeltelijk |
| 93 | Aanmeldmelding | gedeeltelijk |
| 94 | Vergrendeling bij inactiviteit | open |
| 95 | Sleutelbeheer | open |
| 96 | Beveiligde gegevensmap | open |
| 97 | Back-up van accounts | open |
| 98 | Noodtoegang | open |
| 99 | Geweigerde handeling melden | gedeeltelijk |
| 100 | Rolgeschiedenis | open |
| 101 | Reserve-beheerder | gedeeltelijk |
| 102 | Machinegebonden licentie | open |
| 103 | Licentie overdragen | open |
| 104 | Onveranderlijk logboek | gedeeltelijk |
| 105 | Logboek ondertekend | open |
| 106 | Naar een centrale logserver | open |
| 107 | Bewaarplicht instellen | open |
| 108 | Verklaring van herkomst | open |
| 109 | Register van persoonsgegevens | open |
| 110 | Toegangsrapport | open |
| 111 | Wijzigingsrapport | open |
| 112 | Bestandshistorie | open |
| 116 | Regels per land | open |
| 117 | Bewijs voor de verzekering | open |
| 118 | Doorzoekbaar logboek | open |
| 119 | Foutmeldingen bundelen | open |
| 120 | Periodieke hercontrole | gedeeltelijk |
| 121 | Rapport in eigen huisstijl | open |
| 122 | Rapport in klantstijl | open |
| 123 | Samenvatting van één pagina | open |
| 124 | Meertalig rapport | open |
| 125 | Leveringsnota | open |
| 126 | Schijflabel-generator | open |
| 128 | Maandoverzicht | open |
| 129 | Klantoverzicht | open |
| 130 | Bewijs van upload | open |
| 131 | Verzendrapport | open |
| 132 | Fotorapport | open |
| 133 | PDF en spreadsheet | open |
| 134 | Automatisch versturen | open |
| 135 | Jaaroverzicht | open |
| 136 | Uitzonderingenrapport | open |
| 137 | Voorblad met samenvatting | open |
| 138 | Proxies op specificatie | open |
| 139 | Tijdcode in het beeld | open |
| 140 | Audio-normalisatie | open |
| 141 | Contactsheet per clip | open |
| 142 | Posterframe kiezen | open |
| 143 | Kleurmetagegevens | open |
| 144 | HDR-detectie | open |
| 145 | Framerate-controle | open |
| 146 | Resolutiemix | open |
| 147 | Lengtecontrole | open |
| 148 | Geluid koppelen | open |
| 149 | Transcriptie | open |
| 151 | Watermerk op previews | open |
| 152 | Inventarisatie | open |
| 153 | Slimme thumbnails | open |
| 158 | Statusbord | open |
| 159 | Terugkoppeling naar de set | open |
| 160 | Wachttijd voorspellen | open |
| 165 | Defect melden | open |
| 171 | Sjabloon voor terugkerende klant | open |
| 176 | Voorrang per klant | open |
| 177 | Klantgeschiedenis | open |
| 178 | Contactpersonen | open |
| 179 | Kosten zichtbaar maken | open |
| 180 | Klaarzetten voor facturatie | open |
| 188 | Kioskmodus zonder uitgang | open |
| 189 | Grote aanraakknoppen | open |
| 190 | Statuslampje op de behuizing | open |
| 192 | Voedingscontrole | open |
| 193 | Nette afsluiting bij stroomuitval | open |
| 194 | Temperatuur in de behuizing | open |
| 195 | Behuizing met slot | open |
| 196 | Kabelcontrole | open |
| 197 | Direct opstarten in de app | open |
| 198 | Onderhoudsmodus | open |
| 200 | Aanraakkalibratie | open |
| 201 | Zonder toetsenbord | open |
| 202 | Nachtmodus | open |
| 203 | Stroomverbruik meten | open |
| 204 | Updates met terugroloptie | open |
| 205 | Updatekanaal | open |
| 206 | Bijwerken buiten draaidagen | open |
| 207 | Zelftest bij opstarten | open |
| 208 | Diagnosebundel | open |
| 209 | Foutcodes met uitleg | open |
| 210 | Hulp in de app | open |
| 211 | Sneltoetsen | open |
| 212 | Onderhoudsherinnering | open |
| 213 | Vorige instellingen terugzetten | open |
| 214 | Proefomgeving | open |
| 215 | Fout melden met één klik | open |
| 216 | Herstelmodus | open |
| 217 | Onderhoudslogboek | open |
| 218 | Reservekaartlezer | open |
| 219 | Testset voor de machine | open |
| 223 | Tijdcode-overzicht | open |
| 228 | Boekhouding | open |
| 229 | Weekrapport per e-mail | open |
| 230 | Statuskaart op een dashboard | open |
| 232 | Agenda | open |
| 233 | Backupsoftware | open |
| 236 | Prijslijst per dienst | open |
| 237 | Kosten per draaidag | open |
| 238 | Pakketten | open |
| 239 | Abonnement | open |
| 240 | Licentiemodel | open |
| 246 | Facturatie-overzicht | open |
| 249 | Opleiding en instructie | open |
| 250 | Demonstratiemodus | open |

---

Deze lijst wordt met `tools/maak_voortgang.py` opnieuw opgebouwd zodra er werk is
afgerond; de status staat in dat script, niet in dit bestand.
