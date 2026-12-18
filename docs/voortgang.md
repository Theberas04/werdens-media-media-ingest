# Voortgang media ingest

Deze lijst volgt de opties die in de chat zijn aangevinkt. Alleen een optie die echt in de
software zit staat op af; twijfel telt als open.

## Stand van zaken

- Aangevinkt: **1182** opties — 35 uit het 50-boek, 183 uit het 250-boek (losse nummers plus de groepen F en M), en 430 uit het 500-boek (losse nummers plus 19 hele groepen) en 222 uit het vierde boek 501-1000 (losse nummers plus 11 hele groepen), en 312 uit het zesde boek 2001-3000 (losse nummers plus 14 hele groepen, waarvan 10 gebouwd).
- Af: **922**.
- Gedeeltelijk: **88**.
- Open: **172**.

> Naast deze lijst staat de fundering die eerder apart is gevraagd — aanmelden, vier rollen met
> rechten, gebruikersbeheer en de OneDrive-uploadwachtrij — als versie 0.3.0, het
> robuustheidsblok als versie 0.4.0 en de bootbare schijf als versie 0.5.0 in de release.

## Af

- **Leesfoutenrapport** (50-boek 2) — leesfoutenrapport per bestand; de rest wordt wel overgezet en gecontroleerd
- **Bestandsfilters en uitsluitlijsten** (50-boek 4) — systeembestanden, thumbnails en tijdelijke bestanden worden overgeslagen, met eigen patronen
- **Voorrang voor kleine bestanden** (50-boek 8) — klein-eerst staat standaard aan, zodat een preview in de montage snel compleet is; ook groot-eerst en de volgorde van de kaart kunnen
- **Onderbrekingspunt** (50-boek 9) — onderbrekingspunt met journaal per bestemming; opnieuw starten gaat verder
- **Rustiger kopiëren** (50-boek 10) — rust tussen bestanden en een doorvoerplafond in MB/s
- **SMART-controle vooraf** (50-boek 11) — schijfcontrole vóór de ingest: gezondheid, slijtage, draaiuren en temperatuur, met een waarschuwing en vervangingsadvies
- **NAS- of serverbestemming** (50-boek 12) — NAS- of serverbestemming — `vijftig_ingest.NAS- of serverbestemming` Naast de SSD's automatisch een extra kopie naar een netwerkshare of server.
- **Vooraf mappen aanmaken** (50-boek 13) — Vooraf mappen aanmaken — `vijftig_ingest.Vooraf mappen aanmaken` De productiemap en beide kaartmappen worden volgens de conventie aangemaakt, zodat je niet handmatig hoeft te klikken.
- **Veilig ontkoppelen** (50-boek 14) — Veilig ontkoppelen — `vijftig_ingest.Veilig ontkoppelen` De kaart na een geslaagde ingest in één klik netjes loskoppelen in plaats van via Windows te zoeken.
- **Twee kaarten tegelijk** (50-boek 15) — Twee kaarten tegelijk — `vijftig_ingest.Twee kaarten tegelijk` Twee kaartlezers parallel innemen naar aparte mappen, voor draaidagen met veel kaarten.
- **Ruimteprognose** (50-boek 17) — ruimteprognose per bestemming, ook los te bekijken zonder te kopiëren
- **Extra clouddoelen** (50-boek 18) — Extra clouddoelen — `vijftig_netwerk.Extra clouddoelen` Naast OneDrive ook SharePoint, Google Drive of S3-compatibele opslag als bestemming.
- **Duidelijke wachtrijstatus** (50-boek 21) — de wachtrij toont per taak de status, de pogingen en hoe lang de taak al wacht; de lijst staat op leeftijd, oudste eerst (ook nieuwste-eerst en op kaartnummer)
- **Uploadbewijs per bestand** (50-boek 22) — Uploadbewijs per bestand — `vijftig_netwerk.Uploadbewijs per bestand` Een logboek met tijd, doelpad en controlesom per bestand, te exporteren als bewijs.
- **Cloudmap per klant** (50-boek 23) — de cloudmap is per machine én met een padsjabloon per klant, productie, kaart, datum, jaar en maand in te delen; ontbrekende waarden krijgen een nette plaatsvervanger in plaats van een lege mapnaam
- **Netwerkshare als bestemming** (50-boek 24) — Netwerkshare als bestemming — `vijftig_netwerk.Netwerkshare als bestemming` Direct naar de redactieserver kopiëren als alternatief voor of naast de cloud.
- **Eigen rollen samenstellen** (50-boek 25) — Eigen rollen samenstellen — `vijftig_rechten.Eigen rollen samenstellen` Zelf rollen bouwen uit losse rechten in plaats van de vier vaste rollen. Was gedeeltelijk, nu af.
- **Productietoewijzing per gebruiker** (50-boek 30) — Productietoewijzing per gebruiker — `vijftig_rechten.Productietoewijzing per gebruiker` Iemand ziet en bedient alleen de producties waaraan hij of zij is toegewezen.
- **Rechten per productie** (50-boek 31) — Rechten per productie — `vijftig_rechten.Rechten per productie` Upload toestaan voor de ene productie en niet voor de andere. Was gedeeltelijk, nu af.
- **Afleverbewijs als PDF** (50-boek 32) — afleverbewijs als PDF met kaart, productie, bestemmingen, controlelijst en een veld voor de handtekening
- **Hashlijst als CSV** (50-boek 33) — hashlijst als CSV per draaidag (puntkomma en UTF-8 met BOM, zodat Excel het direct goed opent)
- **Schermafdruk in het rapport** (50-boek 34) — het resultaatscherm wordt als afbeelding in het afleverbewijs gezet; lukt dat niet, dan staat dat er met de reden
- **Doorzoekbaar logboek** (50-boek 35) — logboek met filters op gebruiker, actie, kaart of productie en op periode, met een teller van het aantal getoonde regels
- **Melding bij een mislukte controle** (50-boek 36) — melding bij een mislukte controle of een ingest met leesfouten: via een webhook of per sms (CheapConnect), nooit stil
- **Wekelijkse samenvatting** (50-boek 37) — weekoverzicht uit de ingestgeschiedenis: kaarten, bestanden, verwerkte terabytes, mislukte innames en mislukte uploads
- **Proxykeuze** (50-boek 38) — Proxykeuze — `vijftig_media.Proxykeuze` Proxies in DNxHR of H.264 met instelbare kwaliteit per productie.
- **Contactsheet per kaart** (50-boek 39) — Contactsheet per kaart — `vijftig_media.Contactsheet per kaart` Eén vel met thumbnails van alle clips, zodat je in één blik ziet wat er op de kaart staat.
- **Geluidscontrole** (50-boek 40) — Geluidscontrole — `vijftig_media.Geluidscontrole` Waarschuwing bij clips zonder geluidsspoor, zodat je dat op de set nog kunt oplossen.
- **Metadatacontrole** (50-boek 41) — Metadatacontrole — `vijftig_media.Metadatacontrole` Tijdcode, cameranaam en clipnummer uit de bestanden lezen en naast de ingest leggen.
- **Werkbon per kaart** (50-boek 44) — Werkbon per kaart — `vijftig_media.Werkbon per kaart` Wie bracht de kaart, welke camera, welke scène; vastgelegd bij de ingest.
- **Draaidagplanning** (50-boek 45) — Draaidagplanning — `vijftig_media.Draaidagplanning` Geplande kaarten met een afvinklijst, zodat je ziet wat er nog moet komen.
- **Sjablonen per klant** (50-boek 47) — Sjablonen per klant — `vijftig_media.Sjablonen per klant` Vooraf ingestelde paden, namen en uploaddoelen per klant of terugkerende productie.
- **Automatisch bijwerken** (50-boek 48) — Automatisch bijwerken — `vijftig_media.Automatisch bijwerken` Nieuwe versies ophalen van een releasekanaal, met de mogelijkheid terug te rollen naar de vorige versie.
- **Instellingen exporteren** (50-boek 49) — Instellingen exporteren — `vijftig_media.Instellingen exporteren` Gebruikers, rechten en instellingen in één bestand bewaren en op een andere machine terugzetten.
- **Diagnosebundel** (50-boek 50) — Diagnosebundel — `vijftig_media.Diagnosebundel` Logboeken, schijfstatus en versie-info in één ZIP-bestand voor support.
- **Cameraprofielen per merk** (250-boek 1) — Cameraprofielen per merk — `cameras_kaarten.cameraprofiel` geeft per merk en model de vaste instellingen en de verwachte mapstructuur; `toets_mapstructuur` legt een echte kaart ernaast.
- **Kaarttype-herkenning** (250-boek 2) — Kaarttype-herkenning — `cameras_kaarten.kaarttype` en `kaarttype_uit_map` bepalen CFexpress, SD, CFast of SxS uit de mappen, bestanden en extensies, met het bewijs erbij en 'onbekend' als er niets sterk genoeg is.
- **Meerdere kaarten per camera** (250-boek 3) — Meerdere kaarten per camera — `cameras_kaarten.kaartset` brengt de A- en B-kaart van één camera samen en toetst of er niets dubbel of zoek is.
- **Kaartserienummers vastleggen** (250-boek 4) — Kaartserienummers vastleggen — `Kaartserienummers` houdt een echt register (JSONL) bij en waarschuwt als een nummer bij een andere productie opduikt.
- **Formaatcontrole** (250-boek 5) — Formaatcontrole — `cameras_kaarten.formaatcontrole` kijkt naar de bestandskoppen en zegt wat afwijkt; wat niet te controleren viel heet 'ongecontroleerd' in plaats van 'in orde'.
- **Verloren bestanden zoeken** (250-boek 7) — Verloren bestanden zoeken — `cameras_kaarten.verloren_bestanden` legt de gevonden paden naast het manifest en noemt wat er ontbreekt.
- **Camera-klok afwijking** (250-boek 10) — Camera-klok afwijking — `cameras_kaarten.klokafwijking` rekent het verschil tussen de cameraklok en de echte tijd uit en zegt of het te groot is.
- **RAW- en proxykaarten scheiden** (250-boek 11) — RAW- en proxykaarten scheiden — `cameras_kaarten.raw_en_proxy` groepeert de bestanden naar hun soort.
- **Audio-apparaten** (250-boek 12) — Audio-apparaten — `cameras_kaarten.audiobronnen` zoekt de geluidsbestanden bij elkaar en meldt wat er los staat.
- **Drone- en actioncam-profielen** (250-boek 13) — Drone- en actioncam-profielen — `cameras_kaarten.drone_actioncam_profiel` en `drone_actioncam_uit_map` herkennen de eigen mappen en bestandsnamen van die toestellen.
- **Cameranaam in de structuur** (250-boek 16) — Cameranaam in de structuur — `cameras_kaarten.doelstructuur` bouwt het doelpad op met klant, productie, datum, camera, kaartnummer en rol.
- **Opnamelocatie** (250-boek 18) — Opnamelocatie — `cameras_kaarten.opnamelocatie` leest de plaats uit de metagegevens en meldt het als die ontbreekt.
- **Parallelle stromen** (250-boek 20) — parallelle stromen: een tot acht bestanden tegelijk, instelbaar per machine en met --stromen op de opdrachtregel
- **Buffergrootte instellen** (250-boek 21) — buffergrootte instelbaar van 64 kB tot 64 MB (0 = automatisch), op de opdrachtregel met --buffer
- **Netwerkopslag als eerste kopie** (250-boek 22) — Netwerkopslag als eerste kopie — `ingest_prestaties.netwerk_eerste_kopie` zet de kopieerroute op langs netwerk en SSD's en waarschuwt als de tweede kopie in hetzelfde gebouw blijft.
- **Snelheidsmeting per schijf** (250-boek 23) — doorvoer over de hele ingest én per bestemming apart, met het aantal bestanden en de gemeten tijd per schijf; bij te weinig data blijft de snelheid leeg in plaats van verzonnen
- **Temperatuurbewaking** (250-boek 24) — temperatuurbewaking tijdens de ingest met een instelbare grens en een melding per schijf
- **Pauzeren en doorgaan** (250-boek 25) — pauzeren, doorgaan en stoppen; de tussenstand blijft bewaard
- **Procesprioriteit** (250-boek 26) — Procesprioriteit — `ingest_prestaties.procesprioriteit` rekent de nice- en ionice-waarden uit voor laag, gewoon, hoog of hoogst en meldt wat er werkelijk staat; toepassen is een aparte keuze.
- **Bestandsvolgorde per grootte** (250-boek 27) — bestandsvolgorde per machine instelbaar: klein-eerst, groot-eerst of de volgorde van de kaart
- **Vooraf inventariseren** (250-boek 28) — vooraf inventariseren: bestandslijst, totale omvang en ruimteprognose voor het kopiëren
- **Tussenstand bewaren** (250-boek 29) — tussenstand bewaren in een journaal per bestemming
- **Leespatroon optimaliseren** (250-boek 31) — Leespatroon optimaliseren — `ingest_prestaties.leespatroon` zet de bestanden in de orde waarin de schijf ze het snelst leest en meet de blokgrootte echt met `meet_blokgrootte`.
- **Schrijfcache uitzetten** (250-boek 32) — elke schrijfactie wordt geforceerd naar de schijf en met --direct-schrijven wordt de schrijfsysteemcache overgeslagen, zodat ook bij stroomuitval de tussenstand op de schijf staat
- **Trage kaart melden** (250-boek 33) — waarschuwing als de overdracht onder de twintig MB/s blijft
- **Doorvoerplafond** (250-boek 34) — doorvoerplafond in MB/s
- **Bestandsteller** (250-boek 35) — tellers in het resultaat én een eigen tellerweergave tijdens de ingest: aantal bestanden, omvang gedaan van totaal, tempo in MB/s, verstreken tijd en het aantal leesfouten, elke 120 ms bijgewerkt zonder de werkdraad aan het venster te laten komen
- **Herstel zonder dataverlies** (250-boek 36) — herstel zonder dataverlies: niets wordt overschreven en de tussenstand blijft staan
- **Bewaarbeleid per productie** (250-boek 40) — Bewaarbeleid per productie — `opslag_archief.bewaarbeleid` rekent de vervaldatum uit en zegt of het materiaal weg mag.
- **Schijfvervanging voorspellen** (250-boek 41) — vervangingsadvies op basis van slijtage, draaiuren, temperatuur en de gezondheidsmelding van het systeem
- **Opslaglabel genereren** (250-boek 42) — Opslaglabel genereren — `opslag_archief.opslaglabel` maakt een kaderlabel met productie, datum en kaartnummers.
- **Mapstructuur per klant** (250-boek 43) — Mapstructuur per klant — `opslag_archief.maak_klantstructuur` maakt de vaste mappen echt aan, alleen onder de opgegeven wortel.
- **Archiefindex** (250-boek 44) — Archiefindex — `opslag_archief.Archiefindex` schrijft en leest een echte index met zoeken en tellen.
- **Opslagrapport per maand** (250-boek 45) — Opslagrapport per maand — `opslag_archief.opslagrapport_per_maand` rekent de groei per klant en productie uit en schrijft het rapport weg.
- **Schijfvergelijking** (250-boek 46) — Schijfvergelijking — `opslag_archief.vergelijk_schijven` vergelijkt twee schijven punt voor punt en wijst de eerst te vervangen schijf aan.
- **Behuizingen monitoren** (250-boek 47) — Behuizingen monitoren — `opslag_archief.monitor_behuizingen` telt verbindingsfouten en herverbindingen bij elkaar op en noemt de verdachte behuizingen.
- **Controle na een jaar** (250-boek 48) — Controle na een jaar — `opslag_archief.controle_na_een_jaar` rekent uit welke oudere kopieën aan hercontrole toe zijn.
- **Quarantainemap** (250-boek 50) — Quarantainemap — `opslag_archief.verplaats_naar_quarantaine` verplaatst bestanden met een tijdstempel en gooit niets weg.
- **Ruimte begroten per draaidag** (250-boek 51) — ruimte begroten per draaidag: nodig, vrij en welk deel van de schijf
- **Meerdere archieflagen** (250-boek 52) — Meerdere archieflagen — `opslag_archief.kies_archieflaag` kiest warm, koud of offsite met het eigen medium, de termijn en de kosten per TB.
- **Vaste stationsletters** (250-boek 53) — Vaste stationsletters — `opslag_archief.stationsletter_toewijzen` geeft elke schijf een vaste letter of label en weigert een dubbele.
- **Netwerkcontrole vooraf** (250-boek 54) — Netwerkcontrole vooraf — `netwerk_verbindingen.netwerkcontrole` test een bestemming echt met een proefbestand voordat de ingest begint.
- **SMB, NFS en SFTP** (250-boek 55) — SMB, NFS en SFTP — `netwerk_verbindingen.protocol_bestemming` geeft per protocol het pad en de eisen.
- **Netwerkdoorvoer meten** (250-boek 56) — Netwerkdoorvoer meten — `netwerk_verbindingen.doorvoer_meten` schrijft en leest een proefbestand van 64 MB en zet de meting naast de verwachting (standaard 10 GbE).
- **Verbindingsherstel** (250-boek 57) — Verbindingsherstel — `netwerk_verbindingen.herstelplan` rekent de oplopende wachttijd uit en stopt na het maximum.
- **Meerdere netwerkpaden** (250-boek 58) — Meerdere netwerkpaden — `netwerk_verbindingen.kies_route` kiest het pad dat het beste past.
- **Bandbreedteverdeling** (250-boek 59) — Bandbreedteverdeling — `netwerk_verbindingen.bandbreedteverdeling` verdeelt de beschikbare bandbreedte over de ingest en de rest.
- **VPN-koppeling** (250-boek 60) — VPN-koppeling — `netwerk_verbindingen.vpn_koppeling` zet de eisen en de verwachte doorvoer op een rij.
- **Netwerklogboek** (250-boek 61) — Netwerklogboek — `netwerk_verbindingen.Netwerklog` houdt een echt logboek bij en `netwerksamenvatting` telt het samen.
- **Wifi afraden** (250-boek 62) — Wifi afraden — `netwerk_verbindingen.wifi_afraden` zet de verwachte doorvoer naast wat draadloos werkelijk haalt en raadt af waar dat moet.
- **Wake-on-LAN** (250-boek 64) — Wake-on-LAN — `netwerk_verbindingen.wol_pakket` bouwt een echt magic packet (honderdtwee bytes) op voor een mac-adres.
- **Netwerkschijf-status** (250-boek 65) — Netwerkschijf-status — `netwerk_verbindingen.netwerkschijf_status` waarschuwt vanaf de drempel (standaard negentig procent vol).
- **Prioriteit op de server** (250-boek 66) — Prioriteit op de server — `netwerk_verbindingen.serverprioriteit` verdeelt de link tussen de ingest en het andere verkeer.
- **Naar meerdere bestemmingen tegelijk** (250-boek 67) — Naar meerdere bestemmingen tegelijk — `netwerk_verbindingen.meerdere_bestemmingen` rekent de verdeling en de tijd per bestemming uit.
- **Trage netwerklaag** (250-boek 68) — Trage netwerklaag — `netwerk_verbindingen.trage_netwerklaag` wijst elke laag onder de drempel aan als de traagste schakel.
- **Verbindingskwaliteit loggen** (250-boek 69) — Verbindingskwaliteit — `netwerk_verbindingen.verbindingskwaliteit` vat de metingen samen tot een oordeel.
- **Dropbox en Box** (250-boek 70) — Extra synchronisatiediensten — `cloud_synchronisatie.extra_synchronisatiediensten` zet de diensten naast elkaar met hun transport, mapnaam, advies en een bron per regel.
- **Eigen S3-opslag** (250-boek 71) — S3-voorinstellingen — `cloud_synchronisatie.s3_voorinstellingen` geeft per dienst de instellingen en gebruikt de eigen S3-ondertekening uit `cloud.py`.
- **Cloudstructuur spiegelen** (250-boek 72) — Mapstructuur spiegelen — `cloud_synchronisatie.spiegel_structuur` bouwt dezelfde mappen op in de cloud als op de schijf.
- **Slimme uploadvolgorde** (250-boek 73) — Slimme uploadvolgorde — `cloud_synchronisatie.slimme_uploadvolgorde` zet de bestanden in de volgorde waarin ze het handigst binnenkomen.
- **Uploadgeschiedenis** (250-boek 75) — Uploadgeschiedenis — `cloud_synchronisatie.uploadgeschiedenis` houdt bij wat er wanneer is geüpload.
- **Opslaglimiet bewaken** (250-boek 77) — Opslaglimiet — `cloud_synchronisatie.opslaglimiet` waarschuwt voordat het account vol raakt.
- **Uploadrapport per dag** (250-boek 81) — Uploadrapport per dag — `cloud_synchronisatie.uploadrapport_dag` telt de dag bij elkaar op.
- **Herstart na internetstoring** (250-boek 82) — Hervatten na storing — `cloud_synchronisatie.hervat_na_storing` bepaalt waar een afgebroken upload verdergaat.
- **Meerdere cloudaccounts** (250-boek 84) — Accounts per klant — `cloud_synchronisatie.accounts_per_klant` koppelt elke klant aan een eigen account en meldt wat er ontbreekt.
- **Cloudcontrole** (250-boek 85) — Cloudcontrole — `cloud_synchronisatie.cloudcontrole` legt wat er in de cloud staat naast wat er verwacht werd.
- **Spoedupload** (250-boek 86) — Spoedupload — `cloud_synchronisatie.spoedupload` zet het voorrang voor de bestanden die de klant nu nodig heeft.
- **Sleutelhanger of pincode** (250-boek 87) — Sleutelhanger of pincode — `accounts_sleutels.Sleutelhanger of pincode` Aanmelden met een apparaatje of een korte code.
- **Sessieoverzicht** (250-boek 88) — Sessieoverzicht — `accounts_sleutels.Sessieoverzicht` Zien wie nu is aangemeld en op welke machine.
- **Sessie op afstand beëindigen** (250-boek 89) — Sessie op afstand beëindigen — `accounts_sleutels.Sessie op afstand beëindigen` Iemand direct uitloggen bij verdachte activiteit.
- **Rechten op tijdvenster** (250-boek 90) — Rechten op tijdvenster — `accounts_sleutels.Rechten op tijdvenster` Toegang alleen tijdens draaidagen of kantooruren.
- **Rechten per machine** (250-boek 91) — Rechten per machine — `accounts_sleutels.Rechten per machine` Dezelfde gebruiker mag op de ene machine meer dan op de andere.
- **Wachtwoordbeleid** (250-boek 92) — PBKDF2-HMAC-SHA256 met eigen salt en blokkade na vijf pogingen, plus een wachtwoordbeleid: na 365 dagen moet het vervangen worden en de laatste vijf wachtwoorden mogen niet terugkomen
- **Aanmeldmelding** (250-boek 93) — aanmeldingen staan in het logboek én gaan naar buiten: een mislukte aanmelding wordt altijd gemeld (met de reden en de machinenaam), een geslaagde aanmelding alleen als de beheerder dat zelf aanzet
- **Vergrendeling bij inactiviteit** (250-boek 94) — Vergrendeling bij inactiviteit — `accounts_sleutels.Vergrendeling bij inactiviteit` Het scherm sluiten na een instelbare tijd.
- **Sleutelbeheer** (250-boek 95) — Sleutelbeheer — `accounts_sleutels.Sleutelbeheer` Licentiesleutels per werkstation uitgeven en intrekken.
- **Beveiligde gegevensmap** (250-boek 96) — Beveiligde gegevensmap — `accounts_sleutels.Beveiligde gegevensmap` Accounts en instellingen extra afschermen op de machine.
- **Back-up van accounts** (250-boek 97) — Back-up van accounts — `accounts_sleutels.Back-up van accounts` Gebruikers en rechten veilig opslaan en terugzetten.
- **Noodtoegang** (250-boek 98) — Noodtoegang — `accounts_sleutels.Noodtoegang` Een speciale sleutel om binnen te komen als de beheerder uitvalt.
- **Geweigerde handeling melden** (250-boek 99) — een geweigerde handeling staat als 'geweigerd' in het logboek en gaat als bericht naar de beheerder, met wie het probeerde, zijn rol en wat hij wilde; uit te zetten in de instellingen
- **Rolgeschiedenis** (250-boek 100) — Rolgeschiedenis — `accounts_sleutels.Rolgeschiedenis` Zien wie iemands rol heeft gewijzigd en wanneer.
- **Reserve-beheerder** (250-boek 101) — meerdere beheerders kunnen bestaan, de laatste beheerder is beschermd en er kan één reservebeheerder worden aangewezen die de taak kan overnemen; die is tegen verwijderen en uitzetten beschermd
- **Machinegebonden licentie** (250-boek 102) — Machinegebonden licentie — `accounts_sleutels.Machinegebonden licentie` De software aan één machine binden.
- **Licentie overdragen** (250-boek 103) — Licentie overdragen — `accounts_sleutels.Licentie overdragen` Licenties verplaatsen bij vervanging van een werkstation.
- **Onveranderlijk logboek** (250-boek 104) — elke logregel krijgt een eigen zegel in een ketting (SHA-256 over de regel plus het zegel ervoor, met plaatsnummer); het dashboard toont of de ketting klopt en bij welke regel het misgaat
- **Logboek ondertekend** (250-boek 105) — Logboek ondertekend — `controle_naleving.<function dagzegel_logboek at 0x79ff7bf0a480>` Per dag een controlesom over het logboek.
- **Naar een centrale logserver** (250-boek 106) — Naar een centrale logserver — `controle_naleving.<function naar_centrale_logserver at 0x79ff7bf0a520>` Gebeurtenissen doorsturen naar één centrale plek.
- **Bewaarplicht instellen** (250-boek 107) — Bewaarplicht instellen — `controle_naleving.<function bewaarplicht at 0x79ff7bf0a5c0>` Hoe lang logboeken bewaard blijven.
- **Verklaring van herkomst** (250-boek 108) — Verklaring van herkomst — `controle_naleving.<function verklaring_van_herkomst at 0x79ff7bf0a660>` Vastleggen dat materiaal van een bepaalde kaart komt.
- **Register van persoonsgegevens** (250-boek 109) — Register van persoonsgegevens — `controle_naleving.<function persoonsgegevensregister at 0x79ff7bf0a700>` Bijhouden welk materiaal gevoelig kan zijn.
- **Toegangsrapport** (250-boek 110) — Toegangsrapport — `controle_naleving.<function toegangsrapport at 0x79ff7bf0a8e0>` Wie had toegang tot welke productie.
- **Wijzigingsrapport** (250-boek 111) — Wijzigingsrapport — `controle_naleving.<function wijzigingsrapport at 0x79ff7bf0a980>` Alle instellingenwijzigingen met wie en wanneer.
- **Bestandshistorie** (250-boek 112) — Bestandshistorie — `controle_naleving.<function bestandshistorie at 0x79ff7bf0a7a0>` Per bestand zien wanneer het is ingenomen en gecontroleerd.
- **Regels per land** (250-boek 116) — Regels per land — `controle_naleving.<function beoordeel_land at 0x79ff7bf0ade0>` Instellingen voor landen met strengere eisen.
- **Bewijs voor de verzekering** (250-boek 117) — Bewijs voor de verzekering — `controle_naleving.<function verzekeringsbewijs at 0x79ff7bf0ae80>` Aantonen dat materiaal veilig is opgeslagen.
- **Doorzoekbaar logboek** (250-boek 118) — Doorzoekbaar logboek — `controle_naleving.<function zoek_in_logboek at 0x79ff7bf0af20>` Filteren op gebruiker, kaart, datum en resultaat.
- **Foutmeldingen bundelen** (250-boek 119) — Foutmeldingen bundelen — `controle_naleving.<function bundel_foutmeldingen at 0x79ff7bf0afc0>` Dezelfde fout één keer samengevat in plaats van tien keer.
- **Periodieke hercontrole** (250-boek 120) — verify_manifest rekent een kopie na en de software zoekt zelf uit welke kopieën aan hercontrole toe zijn (--verificatieplanning MAP --dagen N, oudste eerst)
- **Rapport in eigen huisstijl** (250-boek 121) — Rapport in eigen huisstijl — `opleverrapport.Rapport in eigen huisstijl` Het rapport in de stijl van Werdens Media met logo en kleuren.
- **Rapport in klantstijl** (250-boek 122) — Rapport in klantstijl — `opleverrapport.Rapport in klantstijl` Een rapport in de stijl van de klant als dat gevraagd wordt.
- **Samenvatting van één pagina** (250-boek 123) — Samenvatting van één pagina — `opleverrapport.Samenvatting van één pagina` Alleen de kern voor de productie.
- **Meertalig rapport** (250-boek 124) — meertalig rapport: het rapport van de klant, de maand, het jaar, de productie en de kaart kan in het Nederlands, in het Engels of in beide talen naast elkaar; ook de opsomming, de tabelkoppen en de waarschuwingen zijn dan tweetalig
- **Leveringsnota** (250-boek 125) — Leveringsnota — `opleverrapport.Leveringsnota` Een formulier om samen met de schijf af te tekenen.
- **Schijflabel-generator** (250-boek 126) — Schijflabel-generator — `opleverrapport.Schijflabel-generator` Labels met productie, datum en inhoud.
- **Maandoverzicht** (250-boek 128) — Maandoverzicht — `opleverrapport.Maandoverzicht` Wat is er verwerkt en afgeleverd.
- **Klantoverzicht** (250-boek 129) — klantoverzicht: `--klantoverzicht --rapport-map MAP` laat per klant per maand zien wat er is geleverd (opleveringen, kaarten, terabytes) en wat het kost, met subtotaal, btw en totaal; met `--koers` er ook in dollars
- **Bewijs van upload** (250-boek 130) — Bewijs van upload — `opleverrapport.Bewijs van upload` Een document dat de cloudkopie bevestigt.
- **Verzendrapport** (250-boek 131) — Verzendrapport — `opleverrapport.Verzendrapport` Wat is waarheen gegaan en met welke controlesom.
- **Fotorapport** (250-boek 132) — Fotorapport — `opleverrapport.Fotorapport` Afbeeldingen van de ingest bij het rapport.
- **PDF en spreadsheet** (250-boek 133) — PDF en spreadsheet — `opleverrapport.PDF en spreadsheet` Beide formaten in één handeling.
- **Automatisch versturen** (250-boek 134) — Automatisch versturen — `opleverrapport.Automatisch versturen` Het rapport direct naar de klant of de productie.
- **Jaaroverzicht** (250-boek 135) — Jaaroverzicht — `opleverrapport.Jaaroverzicht` Een overzicht van alles wat is opgeslagen.
- **Uitzonderingenrapport** (250-boek 136) — Uitzonderingenrapport — `opleverrapport.Uitzonderingenrapport` Alleen de afwijkingen, voor snelle controle.
- **Voorblad met samenvatting** (250-boek 137) — Voorblad met samenvatting — `opleverrapport.Voorblad met samenvatting` Eén vel dat de hele draaidag samenvat.
- **Proxies op specificatie** (250-boek 138) — Proxies op specificatie — `media_preview.Proxies op specificatie` Resolutie, bitrate en codec per klant instellen.
- **Tijdcode in het beeld** (250-boek 139) — Tijdcode in het beeld — `media_preview.Tijdcode in het beeld` Tijdcode en clipnaam zichtbaar in het beeld van de preview.
- **Audio-normalisatie** (250-boek 140) — Audio-normalisatie — `media_preview.Audio-normalisatie` Geluid op een vast niveau zetten voor previews.
- **Contactsheet per clip** (250-boek 141) — Contactsheet per clip — `media_preview.Contactsheet per clip` Meerdere frames uit één clip naast elkaar.
- **Posterframe kiezen** (250-boek 142) — Posterframe kiezen — `media_preview.Posterframe kiezen` Automatisch een representatief beeld per clip.
- **Kleurmetagegevens** (250-boek 143) — Kleurmetagegevens — `media_preview.Kleurmetagegevens` Waarschuwen bij clips zonder correcte kleurgegevens.
- **HDR-detectie** (250-boek 144) — HDR-detectie — `media_preview.HDR-detectie` HDR- en SDR-materiaal scheiden in het overzicht.
- **Framerate-controle** (250-boek 145) — Framerate-controle — `media_preview.Framerate-controle` Afwijkende framerates binnen één productie melden.
- **Resolutiemix** (250-boek 146) — Resolutiemix — `media_preview.Resolutiemix` Verschillende resoluties binnen één kaart signaleren.
- **Lengtecontrole** (250-boek 147) — Lengtecontrole — `media_preview.Lengtecontrole` Extreem korte of lange clips markeren.
- **Geluid koppelen** (250-boek 148) — Geluid koppelen — `media_preview.Geluid koppelen` Externe audio aan de juiste clip koppelen.
- **Transcriptie** (250-boek 149) — Transcriptie — `media_preview.Transcriptie` Automatisch een tekstversie van het geluid maken.
- **Watermerk op previews** (250-boek 151) — Watermerk op previews — `media_preview.Watermerk op previews` Een zichtbaar merkteken op reviewmateriaal.
- **Inventarisatie** (250-boek 152) — Inventarisatie — `media_preview.Inventarisatie` Een lijst met alle clips, duur en grootte.
- **Slimme thumbnails** (250-boek 153) — Slimme thumbnails — `media_preview.Slimme thumbnails` Thumbnails per scène in plaats van per clip.
- **Statusbord** (250-boek 158) — Statusbord — `werkproces_planning.Statusbord` Een scherm dat toont wat binnen is en wat nog onderweg is.
- **Terugkoppeling naar de set** (250-boek 159) — Terugkoppeling naar de set — `werkproces_planning.Terugkoppeling naar de set` Een melding zodra een kaart veilig staat.
- **Wachttijd voorspellen** (250-boek 160) — Wachttijd voorspellen — `werkproces_planning.Wachttijd voorspellen` Hoe lang duurt deze kaart nog.
- **Defect melden** (250-boek 165) — Defect melden — `werkproces_planning.Defect melden` Een kapotte kaart of camera melden bij de set.
- **Sjabloon voor terugkerende klant** (250-boek 171) — Sjabloon voor terugkerende klant — `werkproces_planning.Sjabloon voor terugkerende klant` Vaste instellingen per klant.
- **Voorrang per klant** (250-boek 176) — Voorrang per klant — `klant_samenwerking.Voorrang per klant` Spoedopdrachten automatisch vooraan in de rij.
- **Klantgeschiedenis** (250-boek 177) — Klantgeschiedenis — `klant_samenwerking.Klantgeschiedenis` Wat is er eerder geleverd en hoe ging dat.
- **Contactpersonen** (250-boek 178) — Contactpersonen — `klant_samenwerking.Contactpersonen` Wie bellen bij vragen over een productie.
- **Kosten zichtbaar maken** (250-boek 179) — Kosten zichtbaar maken — `klant_samenwerking.Kosten zichtbaar maken` Opslag- en uploadkosten per productie tonen.
- **Klaarzetten voor facturatie** (250-boek 180) — klaarzetten voor facturatie: `--facturatie-csv BESTAND` schrijft de regels per klant per maand weg als CSV (puntkomma, UTF-8 met BOM) zodat de administratie ze direct kan inlezen
- **Kioskmodus zonder uitgang** (250-boek 188) — Kioskmodus zonder uitgang — `kiosk_behuizing.Kioskmodus zonder uitgang` Volledig scherm zonder afsluitknop.
- **Grote aanraakknoppen** (250-boek 189) — Grote aanraakknoppen — `kiosk_behuizing.Grote aanraakknoppen` Bediening met werkhandschoenen aan.
- **Statuslampje op de behuizing** (250-boek 190) — Statuslampje op de behuizing — `kiosk_behuizing.Statuslampje op de behuizing` Kleur tonen zonder naar het scherm te kijken.
- **Voedingscontrole** (250-boek 192) — Voedingscontrole — `kiosk_behuizing.Voedingscontrole` Waarschuwen bij stroomuitval of een noodaccu die bijna leeg is.
- **Nette afsluiting bij stroomuitval** (250-boek 193) — Nette afsluiting bij stroomuitval — `kiosk_behuizing.Nette afsluiting bij stroomuitval` De ingest veilig stoppen in plaats van abrupt.
- **Temperatuur in de behuizing** (250-boek 194) — Temperatuur in de behuizing — `kiosk_behuizing.Temperatuur in de behuizing` Warmte binnen de kast bewaken.
- **Behuizing met slot** (250-boek 195) — Behuizing met slot — `kiosk_behuizing.Behuizing met slot` Fysieke afscherming van de schijven.
- **Kabelcontrole** (250-boek 196) — Kabelcontrole — `kiosk_behuizing.Kabelcontrole` Melden als een schijf of lezer is losgeraakt.
- **Direct opstarten in de app** (250-boek 197) — Direct opstarten in de app — `kiosk_behuizing.Direct opstarten in de app` De machine start meteen in de innamesoftware.
- **Onderhoudsmodus** (250-boek 198) — Onderhoudsmodus — `kiosk_behuizing.Onderhoudsmodus` Tijdelijk beheer toestaan met een beheerderscode.
- **Aanraakkalibratie** (250-boek 200) — Aanraakkalibratie — `kiosk_behuizing.Aanraakkalibratie` Een test voor het touchscreen.
- **Zonder toetsenbord** (250-boek 201) — Zonder toetsenbord — `kiosk_behuizing.Zonder toetsenbord` Alles bedienbaar met alleen aanraking.
- **Nachtmodus** (250-boek 202) — Nachtmodus — `kiosk_behuizing.Nachtmodus` Minder fel scherm in een donkere ruimte.
- **Stroomverbruik meten** (250-boek 203) — Stroomverbruik meten — `kiosk_behuizing.Stroomverbruik meten` Verbruik van de innamemachine bijhouden.
- **Updates met terugroloptie** (250-boek 204) — Updates met terugroloptie — `beheer_support.Updates met terugroloptie` Veilig bijwerken en terug kunnen naar de vorige versie.
- **Updatekanaal** (250-boek 205) — Updatekanaal — `beheer_support.Updatekanaal` Kiezen tussen een stabiele en een testversie.
- **Bijwerken buiten draaidagen** (250-boek 206) — Bijwerken buiten draaidagen — `beheer_support.Bijwerken buiten draaidagen` Updates alleen op rustige momenten.
- **Zelftest bij opstarten** (250-boek 207) — Zelftest bij opstarten — `beheer_support.Zelftest bij opstarten` Controle van kaartlezer, schijven en netwerk.
- **Diagnosebundel** (250-boek 208) — Diagnosebundel — `beheer_support.Diagnosebundel` Logboeken en status in één bestand voor support.
- **Foutcodes met uitleg** (250-boek 209) — Foutcodes met uitleg — `beheer_support.Foutcodes met uitleg` Elke fout met een vaste code en een begrijpelijke tekst.
- **Hulp in de app** (250-boek 210) — Hulp in de app — `beheer_support.Hulp in de app` Uitleg zonder naar een pdf te zoeken.
- **Sneltoetsen** (250-boek 211) — Sneltoetsen — `beheer_support.Sneltoetsen` Bediening zonder muis voor ervaren gebruikers.
- **Onderhoudsherinnering** (250-boek 212) — Onderhoudsherinnering — `beheer_support.Onderhoudsherinnering` Melden wanneer een schijf of lezer vervangen moet worden.
- **Vorige instellingen terugzetten** (250-boek 213) — Vorige instellingen terugzetten — `beheer_support.Vorige instellingen terugzetten` Terug naar de instellingen van gisteren.
- **Proefomgeving** (250-boek 214) — Proefomgeving — `beheer_support.Proefomgeving` Een testmodus waarin niets echt wordt weggeschreven.
- **Fout melden met één klik** (250-boek 215) — Fout melden met één klik — `beheer_support.Fout melden met één klik` Logboeken direct naar support sturen.
- **Herstelmodus** (250-boek 216) — Herstelmodus — `beheer_support.Herstelmodus` De software herstellen bij beschadigde instellingen.
- **Onderhoudslogboek** (250-boek 217) — Onderhoudslogboek — `beheer_support.Onderhoudslogboek` Wat is er aan de machine gebeurd.
- **Reservekaartlezer** (250-boek 218) — Reservekaartlezer — `beheer_support.Reservekaartlezer` Automatisch overschakelen naar een tweede lezer.
- **Testset voor de machine** (250-boek 219) — Testset voor de machine — `beheer_support.Testset voor de machine` Testbestanden waarmee je een werkstation kunt keuren.
- **Tijdcode-overzicht** (250-boek 223) — Tijdcode-overzicht — `koppelingen_software.Tijdcode-overzicht` Uitvoer voor het synchroniseren met losse audio.
- **Boekhouding** (250-boek 228) — boekhouding: `--boekhouding BESTAND` levert één regel per factuurpost met klant, periode, omschrijving, aantal, eenheid, tarief, bedrag, btw-tarief, btw-bedrag, totaal en betaaltermijn, plus een totaalregel per klant en maand
- **Weekrapport per e-mail** (250-boek 229) — Weekrapport per e-mail — `koppelingen_software.Weekrapport per e-mail` Automatisch verstuurd overzicht.
- **Statuskaart op een dashboard** (250-boek 230) — Statuskaart op een dashboard — `koppelingen_software.Statuskaart op een dashboard` De innamestatus op een bestaand intern dashboard.
- **Agenda** (250-boek 232) — Agenda — `koppelingen_software.Agenda` Geplande innames in de agenda zetten.
- **Backupsoftware** (250-boek 233) — Backupsoftware — `koppelingen_software.Backupsoftware` Samenwerken met bestaande backupprogramma's.
- **Prijslijst per dienst** (250-boek 236) — Prijslijst per dienst — `bedrijfsvoering.Prijslijst per dienst` Innemen, archiveren en uploaden als losse posten.
- **Kosten per draaidag** (250-boek 237) — Kosten per draaidag — `bedrijfsvoering.Kosten per draaidag` Vooraf een indicatie van opslag en upload.
- **Pakketten** (250-boek 238) — Pakketten — `bedrijfsvoering.Pakketten` Vaste combinaties voor kleine en grote producties.
- **Abonnement** (250-boek 239) — Abonnement — `bedrijfsvoering.Abonnement` Maandelijkse opslag en dienstverlening.
- **Licentiemodel** (250-boek 240) — Licentiemodel — `bedrijfsvoering.Licentiemodel` Kiezen tussen eenmalig of per jaar.
- **Facturatie-overzicht** (250-boek 246) — facturatie-overzicht: wat er per maand aan wie is geleverd staat in het klantoverzicht en in de CSV; de bedragen komen uit het tarievenbestand, niet uit een aparte lijst
- **Opleiding en instructie** (250-boek 249) — Opleiding en instructie — `bedrijfsvoering.Opleiding en instructie` Korte training voor nieuwe medewerkers.
- **Demonstratiemodus** (250-boek 250) — Demonstratiemodus — `bedrijfsvoering.Demonstratiemodus` Een veilige demo met voorbeeldmateriaal voor klanten.
- **Sony CineAlta en FX** (500-boek 1) — Sony: herkent XAVC S/HS (PRIVATE/M4ROOT/CLIP met de XML per clip, proxy's in SUB), XAVC/XDCAM (XDROOT/Clip met DISCMETA/MEDIAPRO/CUEUP-XML) en XDCAM EX (BPAV/CLPR) aan de mappen en de naamgeving; de XML-bestanden horen bij het beeld en mogen niet weg
- **ARRI Alexa** (500-boek 2) — ARRI Alexa: herkent de reel-map (bijvoorbeeld A016R1K4) met de MXF- of QuickTime-bestanden plus het .ALE-bestand voor Avid en de XML-lijst; bestandsnamen worden nooit gewijzigd
- **RED** (500-boek 3) — RED: herkent de .RDM-kaartmap met .RDC-mappen erin; meldt dat een lange opname uit R3D-segmenten van ongeveer 4 GB bestaat die alleen samen één clip vormen en dat de .RMD de look bevat
- **Blackmagic Design** (500-boek 4) — Blackmagic: herkent .braw-clips met de naamgeving A001_datum_C001 en het .sidecar-bestand dat de Camera RAW-aanpassingen bevat; verhuist dat bestand, dan is de aanpassing weg
- **Canon C-serie** (500-boek 5) — Canon C-serie en EOS: herkent XFVC/REEL_xxxx (.MP4), CRM/REEL_xxxx (.CRM, Cinema RAW Light) en de XML die naast een film kan staan
- **Panasonic** (500-boek 6) — Panasonic: herkent AVCHD (PRIVATE/AVCHD/BDMV/STREAM met .MTS plus CLIPINF en PLAYLIST) en de Lumix-indeling; zonder CLIPINF en PLAYLIST is niet meer te zien welke stukken één opname zijn
- **Nikon** (500-boek 7) — Nikon: herkent DCIM/1xxNCZ_x (en 100NIKON), .NEF voor foto's, .MOV/.MP4 en .NEV voor films, plus NC_FLLST.DAT dat bij het importeren hoort
- **Fujifilm** (500-boek 8) — Fujifilm: herkent DCIM/100_FUJI (of een eigen naam na de drie cijfers) met .RAF en .MOV door elkaar in dezelfde map
- **Leica** (500-boek 9) — Leica: herkent DCIM/1xxLEICA met de DNG-reeksen en de bestandsnaam die met het mapnummer begint (L100/S101/Q102); alle LEICA-mappen horen mee, niet alleen de nieuwste
- **DJI** (500-boek 10) — DJI: herkent DCIM/100MEDIA en DJI_001 met de oude teller-naamgeving en de nieuwe datum-naamgeving; meldt dat de teller per map opnieuw begint en dat je dus in elke map moet kijken in plaats van alleen de laatste
- **GoPro** (500-boek 11) — GoPro: herkent DCIM/100GOPRO met de hoofdstuk-nummering (GH/GX/GOPR/GP) en de .LRV- en .THM-bestanden; zegt dat hoofdstukken bij elkaar horen en dat de kleine bestanden weg mogen als de klant alleen beeld nodig heeft
- **Insta360** (500-boek 12) — Insta360: herkent DCIM/Camera01 met .insv (X5/X4 in één bestand, X3 één per lens) en de .pb-bestanden in MISC/Camera01 met calibratie en sensorgegevens; zonder die .pb-bestanden is stabiliseren niet meer te doen
- **Z CAM** (500-boek 13) — Z CAM: de kaartstructuur wordt herkend aan de merkeigen map MISC/profile (het beeld staat in DCIM/<nummer>MEDIA), met het advies de profielmap mee te nemen omdat daar de look in staat; een gewone DCIM/100MEDIA-kaart wordt juist níet als Z CAM gezien
- **Kinefinity** (500-boek 14) — Kinefinity: KineRAW (.krw) en CinemaDNG (.dng) worden als eigen bestandsvorm herkend, met de ProRes-variant en het advies de clipmap met de LUT erin in zijn geheel mee te geven en niet om te zetten
- **Vision Research** (500-boek 16) — Vision Research: Cine RAW (.cine) van een Phantom wordt aan de eigen bestandsvorm herkend, met het highspeed-advies (CineMag-lezer mee, niets loskoppelen voordat er gekopieerd is, twee keer kopiëren en de hashes vergelijken)
- **Aaton** (500-boek 18) — Aaton: de Cantar wordt aan de bestandsnaam herkend (XXnnnn==SSSSSSSStNN==_TT.wav, met = of _ als scheidingsteken) en de Project/werkdag-map met de WAV-BWF-bestanden eronder, met het advies niets te hernoemen omdat de montage op die namen zoekt
- **Atomos-recorders** (500-boek 19) — Atomos-recorders: herkent de SCENE/SHOT/TAKE-mappen met ProRes-clips (000.mov en verder) en meldt dat de stukken in één TAKE-map bij elkaar horen en dat meerdere SCENE-mappen allemaal mee moeten
- **Sound Devices** (500-boek 20) — Sound Devices: herkent de dagmappen (09Y10M15) met WAV-bestanden, de SOUNDDEV-map met SDINFO.TXT en de .SDA-bestanden van een nog niet afgesloten opname; die .SDA-bestanden blijven staan omdat ze te herstellen zijn
- **ARRIRAW** (500-boek 21) — ARRIRAW: .ari en .arx worden herkend met het advies de hele clipmap mee te nemen en nooit losse beeldjes te kiezen; het formaat staat in `--formaten` en in de herkenning van de kaart
- **R3D** (500-boek 22) — REDCODE: .r3d wordt herkend, met de waarschuwing dat de segmenten en de .RMD bij elkaar horen
- **BRAW** (500-boek 23) — Blackmagic RAW: .braw wordt als één ondeelbaar bestand herkend, met de .sidecar ernaast
- **ProRes 422** (500-boek 24) — ProRes 422: de fourcc's in de kop (apch/apcn/apcs/apco = HQ/422/LT/Proxy) worden gelezen, met het advies het bestand heel te laten en niet om te zetten
- **ProRes 4444** (500-boek 25) — ProRes 4444: ap4h en ap4x worden herkend; het advies noemt het alfakanaal dat je met omzetten weggooit
- **ProRes RAW** (500-boek 26) — ProRes RAW: aprn en aprh worden herkend als RAW in een .mov-container
- **DNxHR** (500-boek 27) — DNxHR: de fourcc 'AVdn' in de kop wordt gelezen, met de specificatie van Avid als bron
- **X-OCN** (500-boek 28) — X-OCN — de software leest het codeclabel van het beeldspoor uit de kop van het .mxf-bestand (`formaten_sony.lees_mxf_codec`), vergelijkt het met 28 nagerekende labels (bron per label: FFmpeg, SMPTE RDD 32/44/54, EBU QC 0063W) en zegt `onbekend` mét het gevonden label in hex als het er niet in staat — nooit een gok. Van de Sony X-OCN-UL is de vaste kern `0E0604010206` met twee bronnen nagerekend; de sluitbytes verschillen per kwaliteit (XT/ST/LT/C1/C2) en daarom matcht de software op die kern. Sony RAW (F65/F55) en H.265 als losse MXF-beeld-UL staan bewust niet in de tabel en melden `onbekend` met de hex. Proef: `--mxf-ul BESTAND`.
- **XAVC** (500-boek 29) — XAVC — de software haalt XAVC uit de Sony-kaartstructuur (XDROOT, M4ROOT) samen met een AVC- of HEVC-sample-entry (`formaten_sony.xavc_uit_structuur`) en zegt met zoveel woorden dat dit op de structuur berust en niet op de codec: XAVC-I en gewone H.264 delen dezelfde profiel-UL. Zonder die structuur luidt de uitkomst letterlijk `container, geen codec-bewijs`. Er is geen merkteken bij verzonnen. Proef: `--mxf-ul BESTAND`.
- **AVCHD** (500-boek 30) — AVCHD: .mts en .m2ts plus de map AVCHD/BDMV/STREAM worden herkend, met het advies de hele BDMV-map mee te nemen en de .CPI en .MPL te laten staan
- **H.264** (500-boek 31) — H.264: de fourcc avc1/avc3 in de container wordt gelezen, met de long-GOP-waarschuwing: niet in stukken knippen
- **H.265 en HEVC** (500-boek 32) — H.265/HEVC: hvc1 en hev1 worden gelezen, met dezelfde waarschuwing plus de opmerking over oudere software
- **AV1** (500-boek 33) — AV1: av01 wordt gelezen, met de opmerking dat niet elk montageprogramma het kan lezen
- **MXF OP1a** (500-boek 34) — MXF OP1a: de magic 0D0D0DFA en 060E2B34 worden gelezen; één bestand is de hele clip, met de XML en .bim ernaast
- **MXF OP-Atom** (500-boek 35) — MXF OP-Atom: meerdere .mxf-bestanden met dezelfde naam in verschillende mappen worden als één opname gezien, met het advies nooit één bestand los te kopiëren
- **MOV en MP4** (500-boek 36) — MOV en MP4: de container wordt herkend en de fourcc in de kop bepaalt welk beeld erin zit; noemt de kop niets, dan zegt de software dat in plaats van te gokken
- **WAV en BWF** (500-boek 37) — WAV en Broadcast Wave: RIFF/WAVE wordt gelezen en het bext-blok wordt apart gemeld, met het advies de tijdcode niet weg te gooien en niet om te zetten
- **AIFF** (500-boek 38) — AIFF: FORM/AIFF en AIFF-C worden herkend
- **DPX en EXR** (500-boek 39) — DPX en OpenEXR: SDPX/XPDS en de OpenEXR-magic worden gelezen, met het advies de reeks aaneengesloten te houden
- **TIFF- en JPEG-reeksen** (500-boek 40) — TIFF- en JPEG-reeksen: II*, MM* en FFD8FF worden gelezen, met hetzelfde advies plus de .xmp- en .dop-zijbestanden
- **Microsoft OneDrive** (500-boek 41) — Microsoft OneDrive: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: De map OneDrive staat in de eigen map van de gebruiker
- **SharePoint** (500-boek 42) — SharePoint: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Synchroniseer alleen de bibliotheek die je nodig hebt: een hele site synchroniseren op een innamemachine loopt vol.
- **Microsoft Teams** (500-boek 43) — Microsoft Teams: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Wat in een kanaal staat, staat in SharePoint: hetzelfde bestand, twee ingangen. Beide synchroniseren verdubbelt het werk.
- **Google Drive** (500-boek 44) — Google Drive: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Gedeelde mappen van iemand anders blijven synchroniseren zolang die persoon de map deelt
- **Dropbox** (500-boek 45) — Dropbox: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Dropbox is streng op namen met vreemde tekens
- **Box** (500-boek 46) — Box: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Box is vaak streng beveiligd (watermerk, geen download)
- **Backblaze B2** (500-boek 47) — Backblaze B2: de software zet bestanden zelf in de opslag met een eigen S3-client die verzoeken ondertekent (AWS Signature v4, zonder extra pakketten); `--cloud s3-upload` verstuurt één bestand en `--cloud-test` schrijft een proefbestand heen en leest het terug. De ondertekening is tegen een nagebouwde server getest met de toetsingswaarde uit de AWS-documentatie. Voor archief: zet de levensregel in de bucket en gooi niets weg via de software.
- **Wasabi** (500-boek 48) — Wasabi: de software zet bestanden zelf in de opslag met een eigen S3-client die verzoeken ondertekent (AWS Signature v4, zonder extra pakketten); `--cloud s3-upload` verstuurt één bestand en `--cloud-test` schrijft een proefbestand heen en leest het terug. De ondertekening is tegen een nagebouwde server getest met de toetsingswaarde uit de AWS-documentatie. Wasabi heeft een minimale bewaartermijn
- **Amazon S3** (500-boek 49) — Amazon S3: de software zet bestanden zelf in de opslag met een eigen S3-client die verzoeken ondertekent (AWS Signature v4, zonder extra pakketten); `--cloud s3-upload` verstuurt één bestand en `--cloud-test` schrijft een proefbestand heen en leest het terug. De ondertekening is tegen een nagebouwde server getest met de toetsingswaarde uit de AWS-documentatie. De software ondertekent elk verzoek zelf
- **Azure Blob** (500-boek 50) — Azure Blob: de software zet bestanden zelf in een Azure-container met de eigen ondertekening van Microsoft (Shared Key, HMAC-SHA256 en base64 uit de standaardbibliotheek); `--cloud azure-upload --cloud-container NAAM` verstuurt een bestand en `--cloud-test` schrijft een proefblob heen en leest hem terug. De sleutel komt uit WERDENS_MEDIA_AZURE_SLEUTEL, nooit van de opdrachtregel. Nagemeten tegen een nagebouwde container, met de handtekening ook nagerekend met openssl; nog niet tegen een echte Azure-container.
- **Google Cloud Storage** (500-boek 51) — Google Cloud Storage: de software zet bestanden zelf in de opslag met een eigen S3-client die verzoeken ondertekent (AWS Signature v4, zonder extra pakketten); `--cloud s3-upload` verstuurt één bestand en `--cloud-test` schrijft een proefbestand heen en leest het terug. De ondertekening is tegen een nagebouwde server getest met de toetsingswaarde uit de AWS-documentatie. Voor het S3-koppelvlak van Google is een eigen toegangssleutel nodig (interoperabiliteit)
- **iCloud Drive** (500-boek 52) — iCloud Drive: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Op Windows is iCloud Drive traag met grote bestanden
- **Synology C2** (500-boek 53) — Synology C2: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Draait het beste naast een Synology-NAS
- **pCloud** (500-boek 54) — pCloud: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: pCloud Drive is geen gewone map maar een schijf
- **MEGA** (500-boek 55) — MEGA: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Versleuteling kost rekenkracht: reken op minder doorvoer dan de specificatie van de schijf.
- **Nextcloud** (500-boek 56) — Nextcloud: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: De eigen server is meestal het lek: gebruik een gedeeld account, niet een persoonlijk account.
- **ownCloud** (500-boek 57) — ownCloud: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Zelfde afweging als Nextcloud: de server en het account zijn de zwakke plek.
- **NAS via SMB** (500-boek 58) — NAS via SMB: als netwerkshare in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Schrijven naar een share is zo snel als het netwerk: doe dit naast de eigen schijf, nooit in plaats van de tweede kopie.
- **Eigen FTP- of SFTP-server** (500-boek 59) — Eigen FTP- of SFTP-server — FTP werkt met de eigen middelen van Python (`overdracht_diensten.verzend_naar_ftp`): verbinden, geneste mappen aanmaken, uploaden en netjes afsluiten, bewezen tegen een echte FTP-server die de proef zelf op 127.0.0.1 opzet. SFTP gaat via het `sftp`-programma van OpenSSH en meldt eerlijk dat het er niet is als het ontbreekt. Het wachtwoord komt uit `WERDENS_MEDIA_FTP_WACHTWOORD`, nooit van de opdrachtregel. Proef: `--verzend BESTAND --verzend-dienst ftp`. Blijft staan: FTP is onversleuteld, dus het advies blijft SFTP.
- **MinIO** (500-boek 60) — MinIO: de software zet bestanden zelf in de opslag met een eigen S3-client die verzoeken ondertekent (AWS Signature v4, zonder extra pakketten); `--cloud s3-upload` verstuurt één bestand en `--cloud-test` schrijft een proefbestand heen en leest het terug. De ondertekening is tegen een nagebouwde server getest met de toetsingswaarde uit de AWS-documentatie. MinIO op locatie is een tweede kopie in hetzelfde gebouw: houd er een kopie buiten het pand bij.
- **Adobe Premiere Pro** (500-boek 61) — Adobe Premiere Pro: montage — `--postproductie-post` zet de indeling (01_Beeld, 02_Geluid, 03_Project, 04_Uitvoer) en het overdrachtsbestand materiaal.otio (OpenTimelineIO (.otio)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.
- **DaVinci Resolve** (500-boek 62) — DaVinci Resolve: montage — `--postproductie-post` zet de indeling (01_Media, 02_Project, 03_Grade, 04_Uitvoer) en het overdrachtsbestand materiaal.otio (OpenTimelineIO (.otio)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.
- **Avid Media Composer** (500-boek 63) — Avid Media Composer: montage — `--postproductie-post` zet de indeling (Avid MediaFiles/MXF/1, Avid MediaFiles/MXF/2, Avid Project) en het overdrachtsbestand materiaal.ale (Avid Log Exchange (.ale)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.
- **Final Cut Pro** (500-boek 64) — Final Cut Pro: montage — `--postproductie-post` zet de indeling (Bibliotheek, Originelen, Opleveren) en het overdrachtsbestand materiaal.otio (OpenTimelineIO (.otio)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.
- **Adobe After Effects** (500-boek 65) — Adobe After Effects: effectwerk — `--postproductie-post` zet de indeling (Beeldreeksen, Projecten, Uitvoer) en het overdrachtsbestand beeldreeksen.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.
- **Baselight** (500-boek 66) — Baselight: gradatie — `--postproductie-post` zet de indeling (Gradatie, Referenties, Scenes) en het overdrachtsbestand gradatie.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.
- **Nuke** (500-boek 67) — Nuke: effectwerk — `--postproductie-post` zet de indeling (plates, renders, scripts, elements) en het overdrachtsbestand plates.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.
- **Silverstack** (500-boek 68) — Silverstack: overdracht — `--postproductie-post` zet de indeling (Rapporten, Bronnen, Referenties) en het overdrachtsbestand controle.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.
- **YoYotta** (500-boek 69) — YoYotta: overdracht — `--postproductie-post` zet de indeling (Rapporten, Bronnen, Logboeken) en het overdrachtsbestand controle.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.
- **Hedge OffShoot** (500-boek 70) — Hedge OffShoot: overdracht — `--postproductie-post` zet de indeling (Hedge, Offload, Rapporten) en het overdrachtsbestand controle.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.
- **ShotPut Pro** (500-boek 71) — ShotPut Pro: overdracht — `--postproductie-post` zet de indeling (Rapporten, Bronnen, Logboeken) en het overdrachtsbestand controle.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.
- **Pomfort Livegrade** (500-boek 72) — Pomfort Livegrade: gradatie — `--postproductie-post` zet de indeling (Kleur, Referenties, Scenes) en het overdrachtsbestand kleur-per-clip.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media. De kleurinformatie per clip komt uit de lookbestanden die naast de clip liggen, niet uit een aanname.
- **Frame.io** (500-boek 73) — Frame.io: beoordeling — `--postproductie-post` zet de indeling (Beoordeling, Previews, Referenties) en het overdrachtsbestand beoordeling.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.
- **Vimeo** (500-boek 74) — Vimeo — de software bouwt het hele uploadverzoek op en verstuurt het werkelijk (`overdracht_diensten.upload_naar_vimeo`): POST naar /me/videos met de bestandsgrootte, het uploadadres uit het antwoord halen en de bytes daar als multipart heen. De sleutel komt uit `VIMEO_ACCESS_TOKEN` of mee als parameter, nooit van de opdrachtregel. Nagerekend tegen een nagebouwde server die de Authorization-kop en de ontvangen bytes controleert; nog niet tegen een echt account, want daarvoor is een sleutel nodig.
- **YouTube** (500-boek 75) — YouTube — hetzelfde, met de hervatbare upload van YouTube (`overdracht_diensten.upload_naar_youtube`): POST met de metagegevens naar de resumable-upload, het adres uit de Location-kop halen en de bytes daarheen sturen. De sleutel komt uit `YOUTUBE_ACCESS_TOKEN` of mee als parameter, nooit van de opdrachtregel. Nagerekend tegen een nagebouwde server; nog niet tegen een echt account.
- **ShotGrid** (500-boek 76) — ShotGrid: productiebeheer — `--postproductie-post` zet de indeling (Project/Sequence/Shot, Verwerken) en het overdrachtsbestand shotgrid.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.
- **ftrack** (500-boek 77) — ftrack: productiebeheer — `--postproductie-post` zet de indeling (Project/Shot, Verwerken) en het overdrachtsbestand ftrack.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.
- **Celtx** (500-boek 78) — Celtx: draaiboek — `--postproductie-post` zet de indeling (Draaiboek, Scenes) en het overdrachtsbestand scenarios.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media. Met `--script` leest hij een draaiboek in Fountain-indeling en zet de scènekoppen naast het materiaal.
- **StudioBinder** (500-boek 79) — StudioBinder: draaiboek — `--postproductie-post` zet de indeling (Shotlist, Planning) en het overdrachtsbestand shotlist.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.
- **Movie Magic Scheduling** (500-boek 80) — Movie Magic Scheduling: draaiboek — `--postproductie-post` zet de indeling (Planning, Breakdown) en het overdrachtsbestand breakdown.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.
- **Producent** (500-boek 81) — Producent: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Kijkt het afleverbewijs na en tekent, maar raakt het materiaal niet aan.")
- **Productieleider** (500-boek 82) — Productieleider: functietitel in de naslag met de rol die er in het dashboard bij hoort (beheerder); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Mag de planning en de kaarten in het systeem zetten; het materiaal alleen laten staan.")
- **Productieassistent** (500-boek 83) — Productieassistent: functietitel in de naslag met de rol die er in het dashboard bij hoort (operator); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Doet de ingest; mag niets weggooien en geen instellingen veranderen.")
- **Digital Imaging Technician** (500-boek 84) — Digital Imaging Technician: functietitel in de naslag met de rol die er in het dashboard bij hoort (operator); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Doet de ingest, controleert de kopie en meldt een afwijking meteen.")
- **Datawranger** (500-boek 85) — Datawranger: functietitel in de naslag met de rol die er in het dashboard bij hoort (operator); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Doet de ingest en de controle; is degene die het afleverbewijs opmaakt.")
- **Editor** (500-boek 86) — Editor: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Haalt de gecontroleerde kopie op; hoeft geen rechten op de kaarten.")
- **Assistent-editor** (500-boek 87) — Assistent-editor: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Werkt in dezelfde mapstructuur; mag niets hernoemen.")
- **Kleurist** (500-boek 88) — Kleurist: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Heeft het oorspronkelijke materiaal nodig, niet de omgezette versie: gebruik de gecontroleerde kopie.")
- **Geluidsman** (500-boek 89) — Geluidsman: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Levert losse geluidsbestanden met dezelfde tijdcode als het beeld.")
- **Mixage** (500-boek 90) — Mixage: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Heeft de geluidssporen en de tijdcode nodig; laat de beelden er niet voor omzetten.")
- **Regisseur** (500-boek 91) — Regisseur: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Kijkt het materiaal na; hoeft niets te kunnen aanpassen.")
- **Director of Photography** (500-boek 92) — Director of Photography: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Wil de opname precies zoals hij uit de camera komt, inclusief de metagegevens.")
- **Camera-assistent** (500-boek 93) — Camera-assistent: functietitel in de naslag met de rol die er in het dashboard bij hoort (operator); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Doet de ingest; krijgt het kaartnummer te zien en meldt een volle kaart.")
- **Script** (500-boek 94) — Script: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Controleert of alle opnamen uit het script er zijn; leest, schrijft niet.")
- **Klant** (500-boek 95) — Klant: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Krijgt het klantportaal en het afleverbewijs in gewone taal.")
- **Eindredacteur** (500-boek 96) — Eindredacteur: functietitel in de naslag met de rol die er in het dashboard bij hoort (controleur); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Controleert de kopie en het afleverbewijs en mag een afkeuring vastleggen.")
- **Omroeptechnicus** (500-boek 97) — Omroeptechnicus: functietitel in de naslag met de rol die er in het dashboard bij hoort (controleur); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Controleert specificaties en tijdcode; mag controle uitvoeren maar niet innemen.")
- **IT-beheerder** (500-boek 98) — IT-beheerder: functietitel in de naslag met de rol die er in het dashboard bij hoort (beheerder); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Beheert gebruikers en instellingen; neemt zelf geen kaarten in.")
- **Stagiair** (500-boek 99) — Stagiair: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Alleen lezen: geen ingest, geen gebruikersbeheer.")
- **Externe leverancier** (500-boek 100) — Externe leverancier: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Mag alleen de eigen map zien; geen toegang tot andere producties.")
- **CFexpress Type A** (500-boek 101) — CFexpress Type A: kaart met een nominale doorvoer van 800 MB/s in de naslag, met het advies "Erg compact: raak de contacten niet aan en bewaar hem in het hoesje" en de bron https://www.compactflash.org/; `--kaartsoort "CFexpress Type A"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **CFexpress Type B** (500-boek 102) — CFexpress Type B: kaart met een nominale doorvoer van 1.5 GB/s in de naslag, met het advies "Deze kaart vraagt een lezer op USB 3.2 of sneller" en de bron https://www.compactflash.org/; `--kaartsoort "CFexpress Type B"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **SD UHS-I** (500-boek 103) — SD UHS-I: kaart met een nominale doorvoer van 104 MB/s in de naslag, met het advies "104 MB/s is de bovengrens van de hele weg: gebruik een UHS-II-lezer en kaart, anders duurt een volle kaart uren." en de bron https://www.sdcard.org/developers/sd-standard-overview/speed-class/; `--kaartsoort "SD UHS-I"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **SD UHS-II** (500-boek 104) — SD UHS-II: kaart met een nominale doorvoer van 312 MB/s in de naslag, met het advies "Alleen sneller met een UHS-II-lezer: kijk naar de tweede rij contacten." en de bron https://www.sdcard.org/developers/sd-standard-overview/speed-class/; `--kaartsoort "SD UHS-II"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **SD Express** (500-boek 105) — SD Express: kaart met een nominale doorvoer van 985 MB/s in de naslag, met het advies "Nieuwe generatie: controleer of de lezer SD Express aankan, anders valt hij terug op UHS-I." en de bron https://www.sdcard.org/developers/sd-standard-overview/; `--kaartsoort "SD Express"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **microSD** (500-boek 106) — microSD: kaart met een nominale doorvoer van 104 MB/s in de naslag, met het advies "Werkt alleen in een adapter" en de bron https://www.sdcard.org/developers/sd-standard-overview/; `--kaartsoort "microSD"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **CFast 2.0** (500-boek 107) — CFast 2.0: kaart met een nominale doorvoer van 600 MB/s in de naslag, met het advies "SATA doorvoer: prima, maar de kaart wordt niet meer overal geleverd — houd hem apart." en de bron https://www.compactflash.org/; `--kaartsoort "CFast 2.0"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **XQD** (500-boek 108) — XQD: kaart met een nominale doorvoer van 1.0 GB/s in de naslag, met het advies "Een XQD-lezer leest geen CFexpress Type B en omgekeerd" en de bron https://en.wikipedia.org/wiki/XQD_(memory_card); `--kaartsoort "XQD"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **SxS** (500-boek 109) — SxS: kaart met een nominale doorvoer van 440 MB/s in de naslag, met het advies "De aanduiding SxS PRO+ gaat tot circa 440 MB/s" en de bron https://en.wikipedia.org/wiki/SxS; `--kaartsoort "SxS"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **RED MINI-MAG** (500-boek 110) — RED MINI-MAG: kaart met een nominale doorvoer van 300 MB/s in de naslag, met het advies "Eigendom van de camera: gebruik de RED-lezer en bewaar de kaart in de houder." en de bron https://en.wikipedia.org/wiki/RED_Digital_Cinema; `--kaartsoort "RED MINI-MAG"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **Codex Compact Drive** (500-boek 111) — Codex Compact Drive: kaart met een nominale doorvoer van 1.0 GB/s in de naslag, met het advies "Dezelfde kaart in verschillende camera's: laat de kaart leeg aan de camera-eigenaar terug." en de bron https://en.wikipedia.org/wiki/Codex_Digital; `--kaartsoort "Codex Compact Drive"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **ARRI Codex** (500-boek 112) — ARRI Codex: kaart met een nominale doorvoer van 1.0 GB/s in de naslag, met het advies "De ARRI-bestandsnamen bevatten de rol en de clip: verander er niets aan, dan blijft de koppeling heel." en de bron https://www.arri.com/; `--kaartsoort "ARRI Codex"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **Atomos SSD** (500-boek 113) — Atomos SSD: ssd met een nominale doorvoer van 550 MB/s in de naslag, met het advies "Let op de houder: de SSD moet hetzelfde bestandssysteem hebben als de opnemer verwacht." en de bron https://en.wikipedia.org/wiki/Atomos_(company); `--kaartsoort "Atomos SSD"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **NVMe SSD** (500-boek 114) — NVMe SSD: ssd met een nominale doorvoer van 3.0 GB/s in de naslag, met het advies "Reken op de helft van de piek zolang de schijf warm is" en de bron https://nvmexpress.org/; `--kaartsoort "NVMe SSD"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **SATA SSD** (500-boek 115) — SATA SSD: ssd met een nominale doorvoer van 550 MB/s in de naslag, met het advies "De 550 MB/s is de bovengrens van de aansluiting" en de bron https://sata-io.org/; `--kaartsoort "SATA SSD"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **Harddisk** (500-boek 116) — Harddisk: schijf met een nominale doorvoer van 150 MB/s in de naslag, met het advies "Een kaart naar een harde schijf kopiëren is traag: gebruik niet meer dan één bestand tegelijk en geen stromen." en de bron https://sata-io.org/; `--kaartsoort "Harddisk"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **LTO-9** (500-boek 117) — LTO-9: tape met een nominale doorvoer van 400 MB/s in de naslag, met het advies "Lint is geen werkschijf: archiveer op volgorde en houd de index bij de hand." en de bron https://www.lto.org/; `--kaartsoort "LTO-9"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **LTO-8** (500-boek 118) — LTO-8: tape met een nominale doorvoer van 360 MB/s in de naslag, met het advies "Een LTO-8-lint is niet in een LTO-7-speler te lezen" en de bron https://www.lto.org/; `--kaartsoort "LTO-8"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **USB-stick** (500-boek 119) — USB-stick: stick met een nominale doorvoer van 100 MB/s in de naslag, met het advies "Niet voor een productieopname die je maar één keer kunt maken" en de bron https://www.usb.org/; `--kaartsoort "USB-stick"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen
- **Losse camerakaart met eigen formattering** (500-boek 120) — Losse camerakaart met eigen formattering: geen nominale doorvoer te noemen zonder te gokken, dus meet de software de snelheid zelf en zegt dat in plaats van te rekenen; het advies ("Formattering zegt niets over de bestanden: neem de hele kaart mee en laat de software de snelheid meten in plaats van gokken.") staat er met de bron bij
- **Windows 11 Pro** (500-boek 121) — Windows 11 Pro: de innamemachine op de set — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; nagegaan in de pijplijn, op een echte Windows-machine.
- **Windows 10** (500-boek 122) — Windows 10: oudere machines die nog meelopen — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; nagegaan in de pijplijn, op een echte Windows-machine.
- **Windows Server** (500-boek 123) — Windows Server: een machine in een beheerd netwerk — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; nagegaan in de pijplijn, op een echte Windows-machine.
- **Ubuntu LTS** (500-boek 126) — Ubuntu LTS: de stabiele Linux-versie — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.
- **Debian** (500-boek 127) — Debian: Linux met lange ondersteuning — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.
- **Rocky Linux** (500-boek 128) — Rocky Linux: RHEL-compatibel voor bedrijven — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.
- **Red Hat Enterprise Linux** (500-boek 129) — Red Hat Enterprise Linux: beheerde zakelijke Linux — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.
- **Proxmox VE** (500-boek 130) — Proxmox VE: draaien als virtuele machine op een server — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.
- **TrueNAS** (500-boek 131) — TrueNAS: opslagsysteem als bestemming — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.
- **Unraid** (500-boek 132) — Unraid: flexibele opslagopstelling — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.
- **Windows Subsystem for Linux** (500-boek 134) — Windows Subsystem for Linux: draaien binnen Windows — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.
- **Windows in een virtuele machine** (500-boek 135) — Windows in een virtuele machine: scheiding van de werkomgeving — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; nagegaan in de pijplijn, op een echte Windows-machine.
- **Linux in een virtuele machine** (500-boek 136) — Linux in een virtuele machine: draaien op een server — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.
- **Intel NUC** (500-boek 138) — Intel NUC: compacte innamemachine — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; nagegaan in de pijplijn, op een echte Windows-machine.
- **Mini-pc** (500-boek 139) — Mini-pc: voordelige compacte machine — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; nagegaan in de pijplijn, op een echte Windows-machine.
- **Laptop op de set** (500-boek 140) — Laptop op de set: mobiele innamemachine — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; nagegaan in de pijplijn, op een echte Windows-machine.
- **1 GbE** (500-boek 141) — 1 GbE (bekabeld netwerk): regel in netwerk.py met de nominale doorvoer (1000 Mbit/s), de praktijkwaarde (940 Mbit/s), het advies en de grens; --netwerk lijst toont de tabel, --netwerk-naam de uitleg en --netwerk tijd rekent de overdrachtstijd uit met de praktijkwaarde in plaats van de folderwaarde. --netwerk toets leest de netwerkkaarten van de machine waarop je draait (/sys/class/net of Get-NetAdapter) en meldt eerlijk wat niet te controleren viel; --netwerk controle meet met een proefbestand en noemt het 'let op' onder 35% van de verwachting.
- **2,5 GbE** (500-boek 142) — 2,5 GbE (bekabeld netwerk): regel in netwerk.py met de nominale doorvoer (2500 Mbit/s), de praktijkwaarde (2350 Mbit/s), het advies en de grens; --netwerk lijst toont de tabel, --netwerk-naam de uitleg en --netwerk tijd rekent de overdrachtstijd uit met de praktijkwaarde in plaats van de folderwaarde. --netwerk toets leest de netwerkkaarten van de machine waarop je draait (/sys/class/net of Get-NetAdapter) en meldt eerlijk wat niet te controleren viel; --netwerk controle meet met een proefbestand en noemt het 'let op' onder 35% van de verwachting.
- **10 GbE** (500-boek 143) — 10 GbE (bekabeld netwerk): regel in netwerk.py met de nominale doorvoer (10000 Mbit/s), de praktijkwaarde (9400 Mbit/s), het advies en de grens; --netwerk lijst toont de tabel, --netwerk-naam de uitleg en --netwerk tijd rekent de overdrachtstijd uit met de praktijkwaarde in plaats van de folderwaarde. --netwerk toets leest de netwerkkaarten van de machine waarop je draait (/sys/class/net of Get-NetAdapter) en meldt eerlijk wat niet te controleren viel; --netwerk controle meet met een proefbestand en noemt het 'let op' onder 35% van de verwachting.
- **25 GbE** (500-boek 144) — 25 GbE (bekabeld netwerk): regel in netwerk.py met de nominale doorvoer (25000 Mbit/s), de praktijkwaarde (23500 Mbit/s), het advies en de grens; --netwerk lijst toont de tabel, --netwerk-naam de uitleg en --netwerk tijd rekent de overdrachtstijd uit met de praktijkwaarde in plaats van de folderwaarde. --netwerk toets leest de netwerkkaarten van de machine waarop je draait (/sys/class/net of Get-NetAdapter) en meldt eerlijk wat niet te controleren viel; --netwerk controle meet met een proefbestand en noemt het 'let op' onder 35% van de verwachting.
- **Wifi 6** (500-boek 145) — Wifi 6 (draadloos netwerk): regel in netwerk.py met de nominale doorvoer (9600 Mbit/s), de praktijkwaarde (600 Mbit/s), het advies en de grens; --netwerk lijst toont de tabel, --netwerk-naam de uitleg en --netwerk tijd rekent de overdrachtstijd uit met de praktijkwaarde in plaats van de folderwaarde. --netwerk toets leest de netwerkkaarten van de machine waarop je draait (/sys/class/net of Get-NetAdapter) en meldt eerlijk wat niet te controleren viel; --netwerk controle meet met een proefbestand en noemt het 'let op' onder 35% van de verwachting.
- **Wifi 7** (500-boek 146) — Wifi 7 (draadloos netwerk): regel in netwerk.py met de nominale doorvoer (46000 Mbit/s), de praktijkwaarde (1500 Mbit/s), het advies en de grens; --netwerk lijst toont de tabel, --netwerk-naam de uitleg en --netwerk tijd rekent de overdrachtstijd uit met de praktijkwaarde in plaats van de folderwaarde. --netwerk toets leest de netwerkkaarten van de machine waarop je draait (/sys/class/net of Get-NetAdapter) en meldt eerlijk wat niet te controleren viel; --netwerk controle meet met een proefbestand en noemt het 'let op' onder 35% van de verwachting.
- **USB 3.2** (500-boek 147) — USB 3.2 (bus of kabel naar buiten): regel in netwerk.py met de nominale doorvoer (10000 Mbit/s), de praktijkwaarde (9000 Mbit/s), het advies en de grens; --netwerk lijst toont de tabel, --netwerk-naam de uitleg en --netwerk tijd rekent de overdrachtstijd uit met de praktijkwaarde in plaats van de folderwaarde. --netwerk toets leest de netwerkkaarten van de machine waarop je draait (/sys/class/net of Get-NetAdapter) en meldt eerlijk wat niet te controleren viel; --netwerk controle meet met een proefbestand en noemt het 'let op' onder 35% van de verwachting.
- **USB4 en Thunderbolt 4** (500-boek 148) — USB4 en Thunderbolt 4 (bus of kabel naar buiten): regel in netwerk.py met de nominale doorvoer (40000 Mbit/s), de praktijkwaarde (36000 Mbit/s), het advies en de grens; --netwerk lijst toont de tabel, --netwerk-naam de uitleg en --netwerk tijd rekent de overdrachtstijd uit met de praktijkwaarde in plaats van de folderwaarde. --netwerk toets leest de netwerkkaarten van de machine waarop je draait (/sys/class/net of Get-NetAdapter) en meldt eerlijk wat niet te controleren viel; --netwerk controle meet met een proefbestand en noemt het 'let op' onder 35% van de verwachting.
- **eSATA** (500-boek 149) — eSATA (bus of kabel naar buiten): regel in netwerk.py met de nominale doorvoer (6000 Mbit/s), de praktijkwaarde (5500 Mbit/s), het advies en de grens; --netwerk lijst toont de tabel, --netwerk-naam de uitleg en --netwerk tijd rekent de overdrachtstijd uit met de praktijkwaarde in plaats van de folderwaarde. --netwerk toets leest de netwerkkaarten van de machine waarop je draait (/sys/class/net of Get-NetAdapter) en meldt eerlijk wat niet te controleren viel; --netwerk controle meet met een proefbestand en noemt het 'let op' onder 35% van de verwachting.
- **SMB** (500-boek 150) — SMB (protocol): regel in netwerk.py met de versleuteling (versleuteld), de productiefactor 0.90 van de verbinding eronder, het advies en de grens; --netwerk-naam toont de uitleg en --netwerk tijd rekent de overdrachtstijd uit (daarvoor is --netwerk-link de verbinding eronder nodig; zonder link weigert de software te rekenen in plaats van te gokken). --netwerk controle meet met een proefbestand wat er werkelijk naar een bestemming gaat.
- **NFS** (500-boek 151) — NFS (protocol): regel in netwerk.py met de versleuteling (versleuteling hangt van de instelling af), de productiefactor 0.90 van de verbinding eronder, het advies en de grens; --netwerk-naam toont de uitleg en --netwerk tijd rekent de overdrachtstijd uit (daarvoor is --netwerk-link de verbinding eronder nodig; zonder link weigert de software te rekenen in plaats van te gokken). --netwerk controle meet met een proefbestand wat er werkelijk naar een bestemming gaat.
- **AFP** (500-boek 152) — AFP (protocol): regel in netwerk.py met de versleuteling (niet versleuteld), de productiefactor 0.85 van de verbinding eronder, het advies en de grens; --netwerk-naam toont de uitleg en --netwerk tijd rekent de overdrachtstijd uit (daarvoor is --netwerk-link de verbinding eronder nodig; zonder link weigert de software te rekenen in plaats van te gokken). --netwerk controle meet met een proefbestand wat er werkelijk naar een bestemming gaat.
- **FTP** (500-boek 153) — FTP (protocol): regel in netwerk.py met de versleuteling (niet versleuteld), de productiefactor 0.95 van de verbinding eronder, het advies en de grens; --netwerk-naam toont de uitleg en --netwerk tijd rekent de overdrachtstijd uit (daarvoor is --netwerk-link de verbinding eronder nodig; zonder link weigert de software te rekenen in plaats van te gokken). --netwerk controle meet met een proefbestand wat er werkelijk naar een bestemming gaat.
- **FTPS** (500-boek 154) — FTPS (protocol): regel in netwerk.py met de versleuteling (versleuteld), de productiefactor 0.90 van de verbinding eronder, het advies en de grens; --netwerk-naam toont de uitleg en --netwerk tijd rekent de overdrachtstijd uit (daarvoor is --netwerk-link de verbinding eronder nodig; zonder link weigert de software te rekenen in plaats van te gokken). --netwerk controle meet met een proefbestand wat er werkelijk naar een bestemming gaat.
- **SFTP** (500-boek 155) — SFTP (protocol): regel in netwerk.py met de versleuteling (versleuteld), de productiefactor 0.65 van de verbinding eronder, het advies en de grens; --netwerk-naam toont de uitleg en --netwerk tijd rekent de overdrachtstijd uit (daarvoor is --netwerk-link de verbinding eronder nodig; zonder link weigert de software te rekenen in plaats van te gokken). --netwerk controle meet met een proefbestand wat er werkelijk naar een bestemming gaat.
- **WebDAV** (500-boek 156) — WebDAV (protocol): regel in netwerk.py met de versleuteling (versleuteld), de productiefactor 0.50 van de verbinding eronder, het advies en de grens; --netwerk-naam toont de uitleg en --netwerk tijd rekent de overdrachtstijd uit (daarvoor is --netwerk-link de verbinding eronder nodig; zonder link weigert de software te rekenen in plaats van te gokken). --netwerk controle meet met een proefbestand wat er werkelijk naar een bestemming gaat.
- **S3-API** (500-boek 157) — S3-API (protocol): regel in netwerk.py met de versleuteling (versleuteld), de productiefactor 0.80 van de verbinding eronder, het advies en de grens; --netwerk-naam toont de uitleg en --netwerk tijd rekent de overdrachtstijd uit (daarvoor is --netwerk-link de verbinding eronder nodig; zonder link weigert de software te rekenen in plaats van te gokken). --netwerk controle meet met een proefbestand wat er werkelijk naar een bestemming gaat.
- **iSCSI** (500-boek 158) — iSCSI (protocol): regel in netwerk.py met de versleuteling (versleuteling hangt van de instelling af), de productiefactor 0.90 van de verbinding eronder, het advies en de grens; --netwerk-naam toont de uitleg en --netwerk tijd rekent de overdrachtstijd uit (daarvoor is --netwerk-link de verbinding eronder nodig; zonder link weigert de software te rekenen in plaats van te gokken). --netwerk controle meet met een proefbestand wat er werkelijk naar een bestemming gaat.
- **VPN** (500-boek 159) — VPN (protocol): regel in netwerk.py met de versleuteling (versleuteld), de productiefactor 0.60 van de verbinding eronder, het advies en de grens; --netwerk-naam toont de uitleg en --netwerk tijd rekent de overdrachtstijd uit (daarvoor is --netwerk-link de verbinding eronder nodig; zonder link weigert de software te rekenen in plaats van te gokken). --netwerk controle meet met een proefbestand wat er werkelijk naar een bestemming gaat.
- **Directe kabel tussen twee machines** (500-boek 160) — Directe kabel tussen twee machines (protocol): regel in netwerk.py met de versleuteling (versleuteling hangt van de instelling af), de productiefactor 0.95 van de verbinding eronder, het advies en de grens; --netwerk-naam toont de uitleg en --netwerk tijd rekent de overdrachtstijd uit (daarvoor is --netwerk-link de verbinding eronder nodig; zonder link weigert de software te rekenen in plaats van te gokken). --netwerk controle meet met een proefbestand wat er werkelijk naar een bestemming gaat.
- **E-mail via SMTP** (500-boek 162) — E-mail via SMTP (kanaal): server, poort, gebruikersnaam en wachtwoord (of een app-wachtwoord). Het kanaal wordt echt verstuurd of legt het vast (webhook, RSS-bestand, logboekregel, geluidssignaal, sms via CheapConnect, SMTP via de standaardbibliotheek, Telegram-bot) en meldt eerlijk wanneer een sleutel ontbreekt. De keuze is per gebeurtenis in te stellen (notify_kanalen) en --melding test stuurt een proefbericht.
- **Slack** (500-boek 163) — Slack (kanaal): een inkomende webhook-URL van het kanaal. Het kanaal wordt echt verstuurd of legt het vast (webhook, RSS-bestand, logboekregel, geluidssignaal, sms via CheapConnect, SMTP via de standaardbibliotheek, Telegram-bot) en meldt eerlijk wanneer een sleutel ontbreekt. De keuze is per gebeurtenis in te stellen (notify_kanalen) en --melding test stuurt een proefbericht.
- **Pushmelding** (500-boek 168) — Pushmelding — de software stuurt een echt bericht zonder bureaublad (`signalering.stuur_pushmelding`): de ntfy-vorm (POST met de tekst als inhoud en de titel in een kop) of een algemene webhook met JSON. Adres en titel zijn parameters, nergens hardgecodeerd. In de proef gaat het verzoek werkelijk naar een eigen server op 127.0.0.1 die controleert wat er aankomt; een onbereikbaar adres geeft het eerlijke antwoord dat er geen verbinding is. Proef: `--proefmelding TEKST --melding-adres ADRES`. Niet nagegaan: dat het adres van een echte meldingsdienst is — dat kiest de aanroeper.
- **Statuslampje op de kast** (500-boek 170) — Statuslampje op de kast — de software stuurt de kleur als echte bytes over een socket (`signalering.stuur_lamp`, opdrachtformaat `{"wm_lamp":1,"kleur":"groen"}`), met `toestand_naar_kleur` die bezig, klaar, storing en wachten naar blauw, groen, rood en geel vertaalt en de zwaarste toestand laat winnen. Bewezen tegen een eigen socket-server die de ontvangen bytes controleert; er hangt hier geen echte lamp, dus dat een lamp ook werkelijk kleurt is niet nagegaan. Proef: `--lamp KLEUR --lamp-adres ADRES`.
- **Webhook** (500-boek 171) — Webhook (kanaal): alleen een URL (van eigen software of een koppelingsdienst). Het kanaal wordt echt verstuurd of legt het vast (webhook, RSS-bestand, logboekregel, geluidssignaal, sms via CheapConnect, SMTP via de standaardbibliotheek, Telegram-bot) en meldt eerlijk wanneer een sleutel ontbreekt. De keuze is per gebeurtenis in te stellen (notify_kanalen) en --melding test stuurt een proefbericht.
- **Logboekregel** (500-boek 174) — Logboekregel (kanaal): het verzegelde logboek van deze app. Het kanaal wordt echt verstuurd of legt het vast (webhook, RSS-bestand, logboekregel, geluidssignaal, sms via CheapConnect, SMTP via de standaardbibliotheek, Telegram-bot) en meldt eerlijk wanneer een sleutel ontbreekt. De keuze is per gebeurtenis in te stellen (notify_kanalen) en --melding test stuurt een proefbericht.
- **Dagelijkse samenvatting** (500-boek 175) — Dagelijkse samenvatting (gebeurtenis 'dagelijks'): meldt één keer per dag, aan het eind van de dag. De gebeurtenis hangt aan een echt pad — de foutmelding bij een mislukte controle en bij een ingest met leesfouten, 'gereed' na een ingest zonder fouten, de volle schijf bij het vollopen van een bestemming (drempel low_space_percent), de inactiviteitswacht die één keer meldt als er tijdens een ingest niets gebeurt (inactivity_minutes) en de dag- en weeksamenvatting uit de geschiedenis. Het kanaal per gebeurtenis staat in notify_kanalen.
- **Wekelijkse samenvatting** (500-boek 176) — Wekelijkse samenvatting (gebeurtenis 'wekelijks'): meldt één keer per week, aan het eind van de week. De gebeurtenis hangt aan een echt pad — de foutmelding bij een mislukte controle en bij een ingest met leesfouten, 'gereed' na een ingest zonder fouten, de volle schijf bij het vollopen van een bestemming (drempel low_space_percent), de inactiviteitswacht die één keer meldt als er tijdens een ingest niets gebeurt (inactivity_minutes) en de dag- en weeksamenvatting uit de geschiedenis. Het kanaal per gebeurtenis staat in notify_kanalen.
- **Melding bij een fout** (500-boek 177) — Melding bij een fout (gebeurtenis 'fout'): meldt zodra een controle of ingest mislukt. De gebeurtenis hangt aan een echt pad — de foutmelding bij een mislukte controle en bij een ingest met leesfouten, 'gereed' na een ingest zonder fouten, de volle schijf bij het vollopen van een bestemming (drempel low_space_percent), de inactiviteitswacht die één keer meldt als er tijdens een ingest niets gebeurt (inactivity_minutes) en de dag- en weeksamenvatting uit de geschiedenis. Het kanaal per gebeurtenis staat in notify_kanalen.
- **Melding bij gereed** (500-boek 178) — Melding bij gereed (gebeurtenis 'gereed'): meldt zodra een ingest klaar is. De gebeurtenis hangt aan een echt pad — de foutmelding bij een mislukte controle en bij een ingest met leesfouten, 'gereed' na een ingest zonder fouten, de volle schijf bij het vollopen van een bestemming (drempel low_space_percent), de inactiviteitswacht die één keer meldt als er tijdens een ingest niets gebeurt (inactivity_minutes) en de dag- en weeksamenvatting uit de geschiedenis. Het kanaal per gebeurtenis staat in notify_kanalen.
- **Melding bij een volle schijf** (500-boek 179) — Melding bij een volle schijf (gebeurtenis 'volle_schijf'): meldt zodra de vrije ruimte onder de drempel komt. De gebeurtenis hangt aan een echt pad — de foutmelding bij een mislukte controle en bij een ingest met leesfouten, 'gereed' na een ingest zonder fouten, de volle schijf bij het vollopen van een bestemming (drempel low_space_percent), de inactiviteitswacht die één keer meldt als er tijdens een ingest niets gebeurt (inactivity_minutes) en de dag- en weeksamenvatting uit de geschiedenis. Het kanaal per gebeurtenis staat in notify_kanalen.
- **Melding bij inactiviteit** (500-boek 180) — Melding bij inactiviteit (gebeurtenis 'inactiviteit'): meldt als er lang niets gebeurt tijdens een ingest. De gebeurtenis hangt aan een echt pad — de foutmelding bij een mislukte controle en bij een ingest met leesfouten, 'gereed' na een ingest zonder fouten, de volle schijf bij het vollopen van een bestemming (drempel low_space_percent), de inactiviteitswacht die één keer meldt als er tijdens een ingest niets gebeurt (inactivity_minutes) en de dag- en weeksamenvatting uit de geschiedenis. Het kanaal per gebeurtenis staat in notify_kanalen.
- **Afleverbewijs per draaidag** (500-boek 181) — Afleverbewijs per draaidag — `bewijsstukken.afleverbewijs_per_draaidag` zet per dag op een rij wat er is afgeleverd, met een ondertekeningveld.
- **Hashlijst als spreadsheet** (500-boek 182) — Hashlijst als spreadsheet — `bewijsstukken.hashlijst_spreadsheet` schrijft de controlesommen als CSV met puntkomma's en UTF-8-BOM, zodat Excel het in één keer goed opent.
- **Hashlijst als PDF** (500-boek 183) — Hashlijst als PDF — `bewijsstukken.hashlijst_pdf` maakt dezelfde lijst als PDF via `simple_pdf`.
- **Leveringsnota** (500-boek 184) — Leveringsnota — `bewijsstukken.leveringsnota` zet de levering op met de partijen en de aantallen.
- **Weekrapport** (500-boek 185) — Weekrapport — `bewijsstukken.weekrapport` telt de week bij elkaar op en schrijft het rapport weg.
- **Maandrapport** (500-boek 186) — maandrapport: `--rapport maand --rapport-map MAP --maand jjjj-mm` telt per maand de opleveringen, bestanden, omvang, kaarten en klanten uit de manifesteren en zet ze in een tabel; naar het scherm of naar een bestand
- **Jaarrapport** (500-boek 187) — jaarrapport: `--rapport jaar` groepeert per jaar en telt per jaar de opleveringen en de omvang
- **Klantrapport** (500-boek 188) — klantrapport: `--rapport klant --rapport-waarde "Naam"` laat alleen de opleveringen van die klant zien, met de totalen van die klant; de klantnaam komt sinds deze versie uit het manifest (`--opdrachtgever`), en een manifest zonder klant blijft eerlijk onder "zonder klant" staan
- **Productierapport** (500-boek 189) — productierapport: `--rapport productie` zet alles van één productie bij elkaar met de kaarten en de omvang
- **Kaartrapport** (500-boek 190) — kaartrapport: `--rapport kaart` laat per kaartnummer zien wat erop stond, wanneer het is ingenomen en waar het nu staat (het pad naar de gecontroleerde kopie)
- **Uploadbewijs** (500-boek 191) — uploadbewijs: `--uploadbewijs WACHTRIJ` bevestigt per afgeronde upload waar de kopie in de cloud staat, hoeveel mediabestanden er zijn en of die kopie nu nog gelijk is aan het manifest; een ontbrekende of gewijzigde kopie wordt met zoveel woorden gemeld in plaats van stil goedgekeurd
- **Verzendrapport** (500-boek 192) — verzendrapport: `--verzendrapport WACHTRIJ` zet elke upload op een rij met klant, productie, kaart, doelpad, omvang, tijdstip en de uitkomst van de controle, plus de mislukte taken met hun fout en het aantal pogingen
- **Uitzonderingenrapport** (500-boek 193) — Uitzonderingenrapport — `bewijsstukken.uitzonderingenrapport` zet de afwijkingen op een rij met de reden erbij.
- **Fotorapport** (500-boek 194) — Fotorapport — `bewijsstukken.fotorapport` groepeert de beelden per scène met hun kenmerken.
- **Schijflabel** (500-boek 195) — Schijflabel — `bewijsstukken.schijflabel` zet project, klant, datum en bewaartermijn op een label van vaste breedte.
- **QR-label op de schijf** (500-boek 196) — QR-label op de schijf — `bewijsstukken.qr_schijflabel` bouwt een QR-blok op dat naar de schijf verwijst.
- **Inventarislijst** (500-boek 197) — Inventarislijst — `bewijsstukken.inventarislijst` loopt een map door en zet bestanden, groottes en controlesommen op een rij.
- **Archiefindex** (500-boek 198) — Archiefindex — waar staat welke productie. Gebouwd als `opslag_archief.Archiefindex` (250-boek groep C): een echte index met toevoegen, zoeken, tellen en inhoud. Dezelfde functie dient deze optie en 250-boek 44.
- **Onderhoudsrapport** (500-boek 199) — Onderhoudsrapport — `bewijsstukken.onderhoudsrapport` zet de onderhoudsbeurt op met de punten en de uitkomst.
- **Controlebewijs** (500-boek 200) — Controlebewijs — `bewijsstukken.controlebewijs` legt vast wie wat controleerde en wat de uitkomst was.
- **SHA-256** (500-boek 201) — SHA-256 als controlesom — `--verificatie digest --verificatie-algoritme sha256` rekent hem uit over een echt bestand; de opstarttest toetst de uitkomst tegen de bekende waarde van 'abc' (ba7816bf…). Dit is de standaard die elke ingest al gebruikt.
- **SHA-512** (500-boek 202) — SHA-512 — dezelfde opzet met `--verificatie-algoritme sha512`, narekend tegen de bekende waarde uit FIPS 180-4. Trager dan SHA-256 en daarom voor kritieke dagen.
- **BLAKE3** (500-boek 203) — BLAKE3 — de software rekent hem zelf uit, volledig in Python (`controlesommen.blake3` en de klasse `Blake3` met update en digest), dus ook als het pakket blake3 er niet is. De eigen code is byte voor byte gelijk aan het echte pakket over 45 vaste lengtes en 400 willekeurige lengtes tot 60000 byte, inclusief invoer langer dan een chunk van 1024 byte, en de officiele waarden voor leeg en voor abc kloppen. Geen sleutel en geen langere uitvoer dan 32 byte; dat staat in de docstring. Proef: `--controlesom BESTAND`.
- **XXH3** (500-boek 204) — XXH3 — de software rekent hem zelf uit, volledig in Python (`controlesommen.xxh3_64`), met de korte invoer (0 tot 16 byte), de middellange (17 tot 128) en de lange invoer met de accumulator-lus, dus ook zonder het pakket xxhash; met het pakket erbij komt er hetzelfde uit, nagerekend over dezelfde reeks lengtes. Seed 0; een andere seed wordt geweigerd en dat staat in de docstring. Proef: `--controlesom BESTAND --controlesom-soort xxh3`.
- **CRC32** (500-boek 205) — CRC32 — dezelfde controlesomfunctie die `zlib` gebruikt, met de uitkomst tegen `zlib.crc32` getoetst. Snel, maar zwak; de software noemt hem daarom een zeef en geen bewijs.
- **Bestandsgrootte vergelijken** (500-boek 206) — Bestandsgrootte vergelijken — `bestandsgrootte_vergelijking` als goedkoopste zeef vóór het hashen, met een advies zodra de maten verschillen.
- **Tijdcode vergelijken** (500-boek 207) — Tijdcode vergelijken — `metadatacontrole` leest de tijdcode en de camera uit de bestandskop. Staat het er niet in, dan zegt hij dat met zoveel woorden; de software verzint geen tijdcode.
- **Aantal bestanden vergelijken** (500-boek 208) — Aantal bestanden vergelijken — `bestandsaantal_vergelijking` telt per map en noemt elk bestand dat ontbreekt of er juist te veel staat.
- **Mediavergelijking** (500-boek 209) — Mediavergelijking — `mediavergelijking` legt bron en kopie naast elkaar op grootte, aantal en desgewenst een steekproef, en geeft één uitkomst.
- **Bitvergelijk** (500-boek 210) — Bitvergelijk — `bitvergelijk` leest beide bestanden blok voor blok en noemt de byte waarop het misgaat, zonder controlesom.
- **Leesfouten registreren** (500-boek 211) — Leesfouten registreren — `leesfouten_registreren` legt per blok vast wat niet leesbaar was en gaat door in plaats van de ingest te laten vallen.
- **Bestandstype controleren** (500-boek 212) — Bestandstype controleren — `bestandstype_controleren` signaleert elk bestand op de kaart dat geen media, metadata of lookbestand is.
- **Metadatacontrole** (500-boek 213) — Metadatacontrole — zie 207: de velden die de software werkelijk uitleest, met de eerlijke vermelding als een veld niet in het bestand staat.
- **Gaten in de nummering** (500-boek 214) — Gaten in de nummering — `gaten_in_nummering` haalt de clipnummers uit de bestandsnamen en meldt welke nummers in de reeks ontbreken (`--verificatie nummering`).
- **Dubbele hashes** (500-boek 215) — Dubbele hashes — `dubbele_hashes` groepeert op digest en laat zien welk materiaal dubbel op de kaart staat.
- **Volledige mapvergelijking** (500-boek 216) — Volledige mapvergelijking — `volledige_mapvergelijking` vergelijkt structuur én inhoud en benoemt per bestand wat er afwijkt (`--verificatie vergelijk`).
- **Teruglezen na kopiëren** (500-boek 217) — Teruglezen na kopiëren — `teruglezen` leest de kopie opnieuw van schijf in plaats van op de schrijfcache te vertrouwen.
- **Steekproefcontrole** (500-boek 218) — Steekproefcontrole — `steekproefcontrole` rekent de eerste en de laatste bestanden volledig door: het sterkste bewijs per seconde.
- **Oude hashlijsten hergebruiken** (500-boek 219) — Oude hashlijsten hergebruiken — `oude_hashlijsten_hergebruiken` vergelijkt met een eerdere controle en splitst in ongewijzigd, gewijzigd, nieuw en verdwenen.
- **Periodieke hercontrole** (500-boek 220) — Periodieke hercontrole — `periodieke_hercontrole` houdt per kaart de laatste controle en de termijn bij en zegt wat er nu aan de beurt is.
- **Uploadvenster** (500-boek 221) — Uploadvenster — `vensters.Venster` met `in_venster('uploadvenster', moment)`; staat standaard op 19:00 tot 07:00 en loopt over middernacht, met een test die zowel de avond als de vroege ochtend afdekt.
- **Nachtvenster** (500-boek 222) — Nachtvenster — hetzelfde mechanisme met 00:00 tot 06:00, als apart venster in `STANDAARD_VENSTERS` en met een test.
- **Weekendvenster** (500-boek 223) — Weekendvenster — een venster dat alleen op zaterdag en zondag open is (`dagen=(5, 6)`), met een test op een vrijdag en een zaterdag.
- **Draaidagplanning** (500-boek 224) — Draaidagplanning — `draaidagplanning` zet de kaarten van één dag op een rij met een afvinklijst per kaart en een 'klaar'-vlag.
- **Weekplanning** (500-boek 225) — Weekplanning — `weekplanning` toont de hele week van maandag tot zondag met de kaarten per dag; te zien met `--venster week --planning BESTAND`.
- **Maandplanning** (500-boek 226) — Maandplanning — `maandplanning` telt de draaidagen en kaarten van een maand en laat alleen de dagen met werk zien; `--venster maand`.
- **Herinnering** (500-boek 227) — Herinnering — `herinneringen` meldt elke taak die langer dan de drempel op 'bezig' staat, met de minuten erbij.
- **Deadlinebewaking** (500-boek 228) — Deadlinebewaking — `deadline_bewaking` splitst in te laat en op het randje (verwachte klaartijd na de deadline) en zegt wat er aan de hand is.
- **Aftellen** (500-boek 229) — Aftellen — `aftellen` geeft de resterende tijd in dagen, uren en minuten en meldt ook 'te laat'.
- **Verwachte duur** (500-boek 230) — Verwachte duur — `verwachte_duur` rekent uit bytes en gemeten doorvoer; weigert een schatting zonder doorvoer in plaats van nul te melden.
- **Geschatte wachttijd** (500-boek 231) — Geschatte wachttijd — `geschatte_wachttijd` rekent uit wat er al klaar is en zegt tegen de set wanneer de kaart klaar is.
- **Pauzeren** (500-boek 232) — Pauzeren — `pauzeren`/`hervatten` bewaren de tussenstand en het punt waar hervat wordt; de ingest heeft al een pauzepad waarlangs dit werkt.
- **Stille uren** (500-boek 233) — Stille uren — `Stilte.toegestaan` laat meldingen alleen binnen de ingestelde uren toe, zodat er tijdens het draaien niets afgaat.
- **Meldingsstilte** (500-boek 234) — Meldingsstilte — `Stilte.stil_tot` zet de meldingen tijdelijk uit en weigert dat nog eens te doen zonder eerst te hervatten.
- **Automatische herstart** (500-boek 235) — Automatische herstart — het beleid staat in `apparatuur` (`nieuw_beleid`, `volgende_poging`, `moet_doorgaan`, `registreer_poging`, `bewaar_beleid` en `laad_beleid`): de wachttijd verdubbelt vanaf een basis tot een maximum, het aantal pogingen is begrensd, en de toestand is te bewaren en terug te lezen zodat een herstart verdergaat waar hij gebleven was. Alle tijdstippen gaan mee als parameter, zodat het verloop in een tel is na te rekenen; de narekening gaf 5, 10, 20, 40, 60 en dan stoppen. Proef: `--herstart-beleid`.
- **Planning importeren** (500-boek 236) — Planning importeren — `importeer_planning` leest de planning uit een spreadsheet of agenda via `planning.py`, met de reden per overgeslagen regel.
- **Planning exporteren** (500-boek 237) — Planning exporteren — `exporteer_planning` schrijft de planning als CSV met puntkomma's (UTF-8 met BOM, zodat Excel het goed opent) en de ronde export→import is getoetst.
- **Agenda-koppeling** (500-boek 238) — Agenda-koppeling — `naar_ics` maakt een echt agenda-bestand (RFC 5545) met per draaidag een afspraak en de kaarten in de beschrijving.
- **Feestdagen** (500-boek 239) — Feestdagen — `feestdagen` rekent de Nederlandse niet-werkdagen uit, met Pasen volgens het algoritme van Meeus/Jones/Butcher (getoetst op 2024, 2025 en 2026) en Koningsdag die naar de 26e wijkt als de 27e een zondag is.
- **Zomertijd** (500-boek 240) — Zomertijd — `naar_utc` en `is_zomertijd` vragen de overgang aan `zoneinfo` (Europe/Amsterdam) in plaats van hem zelf te berekenen, met een test op de laatste zondag van maart en van oktober.
- **Omroep** (500-boek 241) — Omroep: branche in de naslag met wat er gevraagd wordt (beeldformaat, beeldverhouding en tijdcode volgens de zenderspecificatie; leveringsnota erbij); met `--branche "Omroep"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://www.npo.nl/
- **Nieuws** (500-boek 242) — Nieuws: branche in de naslag met wat er gevraagd wordt (vandaag geleverd, vaak ruw materiaal); met `--branche "Nieuws"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Omroep
- **Sport** (500-boek 243) — Sport: branche in de naslag met wat er gevraagd wordt (meerdere camera's, lange opnamen, tijdcode onderling gelijk); met `--branche "Sport"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Sportjournalistiek
- **Documentaire** (500-boek 244) — Documentaire: branche in de naslag met wat er gevraagd wordt (alles bewaren, ook wat niet gebruikt wordt); met `--branche "Documentaire"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Documentaire
- **Commercieel** (500-boek 245) — Commercieel: branche in de naslag met wat er gevraagd wordt (hoge resolutie en kleurruimte, weinig speelruimte); met `--branche "Commercieel"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Reclame
- **Corporate** (500-boek 246) — Corporate: branche in de naslag met wat er gevraagd wordt (overdraagbaar bestand, afspraken over hergebruik); met `--branche "Corporate"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Corporate_film
- **Bruiloft** (500-boek 247) — Bruiloft: branche in de naslag met wat er gevraagd wordt (nooit een opname kwijtraken, tweede kopie verplicht); met `--branche "Bruiloft"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Bruiloft
- **Muziekvideo** (500-boek 248) — Muziekvideo: branche in de naslag met wat er gevraagd wordt (kleurruimte en framerate volgens afspraak, projectbestanden erbij); met `--branche "Muziekvideo"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Muziekvideo
- **Speelfilm** (500-boek 249) — Speelfilm: branche in de naslag met wat er gevraagd wordt (tijdcode gelijk tussen camera's en geluid, vaste naamgeving); met `--branche "Speelfilm"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Speelfilm
- **Serie** (500-boek 250) — Serie: branche in de naslag met wat er gevraagd wordt (dezelfde mapstructuur per aflevering); met `--branche "Serie"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Televisieserie
- **Animatie** (500-boek 251) — Animatie: branche in de naslag met wat er gevraagd wordt (beeldreeksen aaneengesloten, geen gaten in de nummering); met `--branche "Animatie"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Animatie
- **Fashion** (500-boek 252) — Fashion: branche in de naslag met wat er gevraagd wordt (hoge resolutie, korte oplevertijd); met `--branche "Fashion"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Mode
- **Vastgoed** (500-boek 253) — Vastgoed: branche in de naslag met wat er gevraagd wordt (veel kleine bestanden, vaste mappen per woning); met `--branche "Vastgoed"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Vastgoed
- **Overheid** (500-boek 254) — Overheid: branche in de naslag met wat er gevraagd wordt (geen openbare cloud, aantoonbare herkomst en bewaring); met `--branche "Overheid"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://www.rijksoverheid.nl/
- **Onderwijs** (500-boek 255) — Onderwijs: branche in de naslag met wat er gevraagd wordt (geen persoonsgegevens in bestandsnamen, zorgvuldige bewaring); met `--branche "Onderwijs"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://www.autoriteitpersoonsgegevens.nl/
- **Zorg** (500-boek 256) — Zorg: branche in de naslag met wat er gevraagd wordt (geen persoonsgegevens, geen cloud zonder afspraak); met `--branche "Zorg"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://www.autoriteitpersoonsgegevens.nl/
- **Sportclub** (500-boek 257) — Sportclub: branche in de naslag met wat er gevraagd wordt (eenvoudige bediening, duidelijke knoppen); met `--branche "Sportclub"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Sportclub
- **Kerkgenootschap** (500-boek 258) — Kerkgenootschap: branche in de naslag met wat er gevraagd wordt (opname en uitzending tegelijk, vaste tijden); met `--branche "Kerkgenootschap"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Kerkdienst
- **Evenement** (500-boek 259) — Evenement: branche in de naslag met wat er gevraagd wordt (dezelfde dag veiligstellen, oplevering 's ochtends); met `--branche "Evenement"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Evenement
- **Livestream** (500-boek 260) — Livestream: branche in de naslag met wat er gevraagd wordt (opname lokaal, tijdcode voor het terugzoeken); met `--branche "Livestream"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Livestream
- **Sessietimeout** (500-boek 268) — Sessietimeout — automatisch afmelden bij inactiviteit. Gebouwd als `accounts_sleutels.Sessiebeheer` met `SESSIE_TIMEOUT_MINUTEN` en `vergrendeld` (250-boek 88, 89 en 94). Dezelfde functie dient deze optie en 250-boek 94.
- **Noodtoegang** (500-boek 277) — Noodtoegang — binnenkomen als de beheerder uitvalt. Gebouwd als `accounts_sleutels.genereer_noodtoegang` en `toets_noodtoegang`, met een sleutel van vaste lengte en een vervaltijd (250-boek 98).
- **Aanraakscherm** (500-boek 281) — Aanraakscherm — de eis (capacitief, twee aanraakpunten, geen weerstandsaanraking met handschoenen) staat in de tabel van `hardware.py`, de aansluiting en het aandachtspunt erbij, en `--hardware-controle` telt de invoerapparaten van de machine; het scherm zelf is een aanschaf.
- **Toetsenbord** (500-boek 282) — Toetsenbord — als invoerapparaat in de tabel met de eis van echte functietoetsen; `--hardware-controle` telt de invoerapparaten.
- **Muis** (500-boek 283) — Muis — in de tabel met het advies om in een kast een trackball of aanraakpad te nemen.
- **Barcode-scanner** (500-boek 284) — Barcode-scanner — in de tabel met de werkwijze die geen koppeling vraagt: toetsenbordmodus en afsluiten met Enter.
- **Labelprinter** (500-boek 285) — Labelprinter — de software maakt de echte printeropdrachten voor een schijflabel (`apparatuur.maak_zpl`, `maak_escpos` en `stuur_label`), in ZPL II en in ESC/POS-achtige tekst, met kaart-ID, productie, datum, controlesom en aantal bestanden. Te lange velden en stuurtekens worden netjes afgekapt in plaats van de opdracht te breken, en een proefdruk zet echte bytes op schijf die terug te lezen zijn (224 byte ZPL tegen 101 byte ESC/POS voor hetzelfde label). Er hangt hier geen printer, dus naar echte hardware is niet gestuurd; de laag die een echte poort opent is instelbaar en met een testfunctie getoetst. Proef: `--label BESTAND --kaart ID --productie NAAM`.
- **Statuslamp** (500-boek 286) — Statuslamp — voor een lamp die zijn kleur niet onthoudt zit het hartslagbeleid erin (`signalering.moet_opnieuw` en `kleur_op_tijdstip` met `hartslag_seconden`): binnen de hartslag blijft de kleur staan, daarna valt de lamp terug op uit en moet de kleur opnieuw gestuurd worden; `Statuslamp.bereikbaar` doet een echte verbindingspoging en meldt eerlijk als de lamp niet antwoordt. De narekening gaf: na 29 seconden nog groen, na 31 seconden uit. Of een echte lamp zijn kleur werkelijk vergeet, kan alleen met die lamp blijken.
- **Noodaccu** (500-boek 287) — Noodaccu — in de tabel met het advies de overbrugtijd op het gemeten verbruik te rekenen; de accu zit tussen net en machine en vraagt geen software.
- **Temperatuursensor** (500-boek 288) — Temperatuursensor — in de tabel met de raad de schijven te meten in plaats van de kast; `--hardware-controle` leest de warmtesensoren van de machine echt uit.
- **Kastventilator** (500-boek 289) — Kastventilator — in de tabel met het advies overdruk met filter; `--hardware-controle` leest de ventilatoren via hwmon uit.
- **Montagebeugel** (500-boek 290) — Montagebeugel — in de tabel als mechanische keuze; een beugel is niet uit te lezen en de reden staat erbij.
- **Kabelgoot** (500-boek 291) — Kabelgoot — in de tabel als mechanische keuze, met de reden om de lezerkabel apart van de netkabel te leggen.
- **USB-hub** (500-boek 292) — USB-hub — in de tabel met de eis van een hub met eigen voeding; `--hardware-controle` leest de usb-apparaten.
- **Tweede kaartlezer** (500-boek 293) — Tweede kaartlezer — in de tabel met het advies de lezers over verschillende controllers te spreiden; `--hardware-controle` telt de schijven van de machine.
- **Dockingstation** (500-boek 294) — Dockingstation — in de tabel met het aandachtspunt van de gedeelde controller; de usb-informatie is uit te lezen.
- **Tweede monitor** (500-boek 295) — Tweede monitor — in de tabel met de eerlijke grens dat de software zijn vensters niet zelf over twee schermen verdeelt; `--hardware-controle` leest de beeldschermen via drm uit.
- **Monitorstaander** (500-boek 296) — Monitorstaander — in de tabel als mechanische keuze met de vesa-maat als aandachtspunt.
- **Kastslot** (500-boek 297) — Kastslot — in de tabel als mechanische keuze, met de grens dat een slot de SSD's binnenhoudt maar een kaart niet tegenhoudt.
- **RFID-lezer** (500-boek 298) — RFID-lezer — in de tabel met dezelfde werkwijze als de barcode-scanner: toetsenbordmodus, geen eigen koppeling nodig.
- **Toetsenbordverlichting** (500-boek 299) — Toetsenbordverlichting — in de tabel met het aandachtspunt dat verlichting op de hubvoeding bij een spanningsdip met de kaartlezer mee uitgaat.
- **Noodstop** (500-boek 300) — Noodstop — in de tabel met de eerlijke grens dat een echte noodstop de machine afvalt en niet de software; een schakelaar in het netsnoer heet hier geen noodstop.
- **SMART-controle** (500-boek 301) — SMART-controle — `onderhoud.schijfstand` leest de gezondheid, temperatuur, slijtage, draaiuren en lees- en schrijffouten van de schijf via het bestaande `drive_health.py`; `--onderhoud schijf` toont ze.
- **Temperatuurmeting** (500-boek 302) — Temperatuurmeting — `onderhoud.temperatuur` met de grens van 60 °C uit `drive_health`; bij een te warme schijf staat er 'koeling nakijken' bij.
- **Urenteller** (500-boek 303) — Urenteller — `onderhoud.urenteller` rekent de draaiuren van de schijf om naar de grens van 43.800 uur (vijf jaar continu) en zegt of vervangen aan de orde is.
- **Schrijfvolume per schijf** (500-boek 304) — Schrijfvolume per schijf — `onderhoud.schrijfvolume` telt de geschreven bytes per schijf uit de geschiedenis, met een optie om pas vanaf een datum te tellen, in TB (1000⁴ én 1024⁴, zodat er geen verwarring over blijft).
- **Vervangingsadvies** (500-boek 305) — Vervangingsadvies — doorgegeven uit `drive_health.vervangingsadvies`, zodat er één waarheid is en de ingest en het onderhoud hetzelfde zeggen.
- **Schijftest** (500-boek 306) — Schijftest — `onderhoud.schijftest` schrijft een proefbestand van 64 MB, leest het terug en vergelijkt, en ruimt het daarna op; in een map die niet bestaat weigert hij in plaats van ergens anders te schrijven.
- **Leessnelheidstest** (500-boek 307) — Leessnelheidstest — `onderhoud.leessnelheid` meet met de klok mee hoeveel MB/s een bestaand bestand oplevert.
- **Schrijfsnelheidstest** (500-boek 308) — Schrijfsnelheidstest — `onderhoud.schrijfsnelheid` meet met een echte `fsync` erachteraan, dus inclusief het wachten op de schijf zelf.
- **Firmwareversie** (500-boek 309) — Firmwareversie — `onderhoud.firmwareversie` leest `/sys/block/<schijf>/device/firmware_rev`; is dat er niet, dan zegt hij dat en verzint hij geen versienummer.
- **Updates** (500-boek 310) — Updates — de software haalt een updatemaniest echt op via HTTP (`apparatuur.haal_manifest` en `controleer_update`) en vergelijkt eerlijk: nieuwer, gelijk, ouder of niet te vergelijken, met het adres erbij. Een onbekend kanaal, een kapotte json en geen verbinding geven een eerlijke melding en geen gok. De software installeert nooit stil: hij meldt alleen en bewaart het bestand op zijn hoogst in de map die de aanroeper opgeeft. Proef: `--update-controle ADRES`.
- **Terugroloptie** (500-boek 311) — Terugroloptie — `onderhoud.terugroloptie` bewaart de vorige stand, benoemt precies wat er anders is en levert het plan om terug te gaan; hij draait niets vanzelf terug.
- **Onderhoudslog** (500-boek 312) — Onderhoudslog — `onderhoud.Onderhoudslog` schrijft elke handeling met datum en naam als JSON-regel bij en slaat een half geschreven regel over in plaats van de rest onleesbaar te maken; een ontbrekende regeleinde wordt eerst hersteld, zodat twee records niet aan elkaar plakken.
- **Onderhoudsherinnering** (500-boek 313) — Onderhoudsherinnering — `onderhoud.onderhoudsherinnering` kijkt naar de laatste regel in het log en rekent uit of het onderhoud weer aan de beurt is.
- **Reservelezer** (500-boek 314) — Reservelezer — `onderhoud.reservelezer` houdt de kastlijst bij met de vijf reserveonderdelen, waarvan drie noodzakelijk, en noemt wat er ontbreekt.
- **Reserveschijf** (500-boek 315) — Reserveschijf — een geteste schijf op voorraad. Gebouwd als `opslag_archief.reserveschijf`: kiest de meest recent getestte reserve, meldt versleten of nooit getestte reserves en weigert te adviseren als er geen bruikbare reserve is.
- **Kabeltest** (500-boek 316) — Kabeltest — `onderhoud.kabeltest` rekent de gemiddelde doorvoer per kabel uit de metingen uit en merkt een kabel aan die meer dan dertig procent onder het gemiddelde blijft.
- **Stofvrij houden** (500-boek 317) — Stofvrij houden — de eisen staan in `onderhoud.RESERVE_ONDERDELEN` en in de keuringslijst (filters, ventilatoren, overdruk met filter), met de reden erbij.
- **Reiniging** (500-boek 318) — Reiniging — `onderhoud.stofvrij` houdt de laatste schoonmaakdatum bij en zegt wanneer het weer nodig is (standaard elke zes maanden).
- **Jaarlijkse keuring** (500-boek 319) — Jaarlijkse keuring — `onderhoud.jaarlijkse_keuring` is een afvinklijst van acht punten, van lezers doorblazen tot de afschrijving bijwerken; `--onderhoud keuring` toont wat er nog openstaat.
- **Afschrijving** (500-boek 320) — Afschrijving — `onderhoud.afschrijving` rekent de afschrijving lineair uit over een aantal jaren met een restwaarde; de som van de jaarlijkse bedragen komt precies uit op aanschaf min restwaarde.
- **Stroomuitval** (500-boek 322) — Stroomuitval — `herstel.herstelplan_stroomuitval` leest het voortgangsjournaal, slaat een half geschreven laatste regel over en zegt per bestand of het klaar, bezig of onbetrouwbaar is, met het eerstvolgende werk erbij.
- **Kaart plots weg** (500-boek 323) — Kaart plots weg — `herstel.kaart_weg_herstel` vergelijkt wat er van de kaart verwacht werd met wat er op de bestemming staat en noemt elk bestand dat half of niet overkwam.
- **Schijf vol** (500-boek 324) — Schijf vol — `herstel.past_de_ingest` rekent uit of de ingest past en met hoeveel ruimte er tekort is, in leesbare maten (38,1 MB, niet 0,0 GB), met een advies.
- **Leesfout op de kaart** (500-boek 325) — Leesfout op de kaart — `herstel.leesfout_herstel` leest blok voor blok door, legt elk onleesbaar blok apart vast met zijn positie en gaat door in plaats van de kaart te weigeren.
- **Netwerkstoring** (500-boek 327) — Netwerkstoring — `herstel.netwerkstoring_plan` rekent de oplopende wachttijd uit en noemt een storing hardnekkig zodra het wachten niet meer helpt; de drempels staan als constanten in de module.
- **Cloud uitval** (500-boek 328) — Cloud uitval — `herstel.clouduitval_opvang` bepaalt of de uploads lokaal kunnen wachten op de cloud en meldt het tekort als de ruimte niet toereikend is.
- **Account geblokkeerd** (500-boek 330) — Account geblokkeerd — `herstel.account_geblokkeerd` zegt hoelang de blokkade nog duurt; is de eindtijd niet bekend, dan meldt hij dat met zoveel woorden in plaats van een tijd te verzinnen.
- **Beschadigde administratie** (500-boek 331) — Beschadigde administratie — `herstel.beschadigde_administratie` leest een beschadigd administratiebestand en vertelt welke regels nog te redden zijn en welke verloren.
- **Gedeeltelijke upload** (500-boek 333) — Gedeeltelijke upload — `herstel.gedeeltelijke_upload` bepaalt per deel of het binnen, deels of nog niet binnen is en wat er opnieuw moet.
- **Antivirusblokkade** (500-boek 339) — Antivirusblokkade — `herstel.antivirusblokkade` onderzoekt of een grendelbestand een bestand tegenhoudt en meet desgewenst hoe vaak dat gebeurt voordat hij een advies geeft.
- **Schijf losgeraakt** (500-boek 340) — Schijf losgeraakt — `herstel.schijf_losgeraakt_herstel` leest de tussenstand en noemt welke bestemmingsschijf wegviel, met waar het werk hervat wordt.
- **Sneltoetsen** (500-boek 341) — Sneltoetsen — `bediening.sneltoetsen` houdt de tabel bij en `opdracht_voor` zet een toetsaanslag om in de opdracht; onbekende combinaties worden met zoveel woorden geweigerd.
- **Donkere modus** (500-boek 342) — Donkere modus — `bediening.donkere_modus` levert een volledig thema met kleuren en maten, en `thema_controleren` meet het contrast van elk paar (tekst, accent, waarschuwing).
- **Lichte modus** (500-boek 343) — Lichte modus — `bediening.lichte_modus`, dezelfde opzet met donkere letters op licht; het contrast wordt op dezelfde manier gemeten.
- **Grote letters** (500-boek 344) — Grote letters — `bediening.grote_letters` schaalt een thema op (standaard anderhalf keer) en rekent de regelafstand en de knopphoogte mee, met de leesbaarheid erbij.
- **Kleurenblindvriendelijk** (500-boek 345) — Kleurenblindvriendelijk — `bediening.kleurenblindvriendelijk` vervangt de kleuren door een palet dat ook zonder rood-groenonderscheid werkt, met `contrast` (WCAG-verhouding) als meetlat.
- **Meertalig** (500-boek 346) — meertalig: `--taal nl|en|beide` op rapporten, het uploadbewijs en het verzendrapport; bij beide staan Nederlands en Engels naast elkaar ("Datum / Date"), alle teksten staan in taal.py en een test bewaakt dat geen enkele tekst maar in één taal bestaat
- **Spraakbediening** (500-boek 347) — Spraakbediening — `bediening.spraakopdracht` herkent een uitgesproken opdracht en zet hem om in dezelfde opdrachten als de sneltoetsen; onbekende spraak wordt gemeld.
- **Aanraakbediening** (500-boek 348) — Aanraakbediening — `bediening.aanraakbediening` en `aanraakdoel` controleren of elk bedieningselement groot genoeg is (standaard 44 punten) om met een vinger te raken.
- **Muisbediening** (500-boek 349) — Muisbediening — `bediening.muisbediening` koppelt klik, dubbelklik en rechtermuisklik aan hun handeling.
- **Toetsenbordnavigatie** (500-boek 350) — Toetsenbordnavigatie — `bediening.toetsenbordnavigatie` loopt de bedieningselementen in volgorde af en controleert of alles met het toetsenbord te bereiken is.
- **Voortgangsbalk** (500-boek 351) — Voortgangsbalk — `bediening.voortgangsbalk` tekent de balk en geeft het percentage; bij een totaal van nul weigert hij in plaats van te delen door nul.
- **Voortgang per bestand** (500-boek 352) — Voortgang per bestand — `bediening.voortgang_per_bestand` telt hoeveel bestanden klaar, bezig en nog te doen zijn en welk bestand nu loopt.
- **Pictogrammen** (500-boek 353) — Pictogrammen — `bediening.pictogram` zoekt het pictogram bij een naam en meldt eerlijk wanneer er geen bestaat voor die naam.
- **Uitleg in de app** (500-boek 354) — Uitleg in de app — `bediening.uitleg` geeft per scherm de uitleg, met de tekst erbij; een onbekend scherm wordt niet verzonnen maar gemeld.
- **Eerste-keer-uitleg** (500-boek 355) — Eerste-keer-uitleg — `bediening.eerste_keer_uitleg` houdt bij wat een gebruiker al gezien heeft en toont alleen wat nog nieuw is.
- **Foutmeldingen in gewone taal** (500-boek 356) — Foutmeldingen in gewone taal — `bediening.gewone_taal` herkent bekende fouten (bestand niet gevonden, geen rechten, volle schijf, losgeraakte schijf) en zet ze om in gewone taal met een advies; wat hij niet herkent wordt als onbekend doorgegeven, niet verzonnen.
- **Ongedaan maken** (500-boek 357) — Ongedaan maken — `bediening.OngedaanMaken` houdt een stapel bij van wat er gedaan is en draait dat stap voor stap terug, met `opnieuw` voor de andere richting.
- **Bevestigingsvenster** (500-boek 358) — Bevestigingsvenster — `bediening.bevestigingsvenster` vraagt om bevestiging zodra een handeling onomkeerbaar is of veel bestanden raakt.
- **Schermafdruk maken** (500-boek 359) — Schermafdruk maken — `bediening.schermafdruk_maken` bepaalt de bestandsnaam met tijdstempel en de map, en meldt het als de map niet bestaat.
- **Logboek exporteren** (500-boek 360) — Logboek exporteren — `bediening.logboek_exporteren` schrijft de logboekregels als CSV weg met de gekozen kolommen.
- **Prijslijst per dienst** (500-boek 361) — prijslijst per dienst: innemen, archiveren en uploaden per terabyte, uren op locatie, voorrijkosten en de btw, met een eigen tarievenbestand naast de app
- **Kostenberekening per draaidag** (500-boek 362) — kostenberekening per draaidag: --kosten --tb 2 --uren 4 --voorrijkosten geeft een indicatie met losse posten, korting, btw en totaal, en kan als CSV naar de boekhouding
- **Pakketten** (500-boek 363) — pakketten: een vaste combinatie voor een kleine (tot 2 TB en 4 uur) of grote productie (tot 8 TB en 10 uur), met de inhoud op de regel en een weigering als de draaidag buiten het pakket valt
- **Abonnement** (500-boek 364) — Abonnement — `commercie.abonnement` rekent de maandprijs om naar een totaal per jaar en over de hele looptijd.
- **Licentie per jaar** (500-boek 365) — Licentie per jaar — `commercie.jaarlicentie`, dezelfde opzet per jaar.
- **Eenmalige licentie** (500-boek 366) — Eenmalige licentie — `commercie.eenmalige_licentie` telt de eenmalige aankoop en het jaarlijkse onderhoud bij elkaar op, zodat hij met een abonnement te vergelijken is.
- **Proefperiode** (500-boek 367) — Proefperiode — `commercie.proefperiode` rekent de einddatum uit en vertelt hoeveel dagen er nog zijn of dat de proef voorbij is.
- **Servicecontract** (500-boek 368) — Servicecontract — `commercie.servicecontract` zet een meerjarencontract met jaarlijkse verhoging op een rij.
- **Serviceafspraken** (500-boek 369) — Serviceafspraken — `commercie.serviceafspraken` toetst de afspraken aan een grens in uren en noemt wat erbuiten valt.
- **Meerwerk** (500-boek 370) — Meerwerk — `commercie.meerwerk` rekent de posten die buiten de afspraak vallen door tegen het uurloon, met de inbegrepen uren eraf.
- **Facturatie-overzicht** (500-boek 371) — facturatie-overzicht per maand: het klantoverzicht groepeert per klant en per maand, met de terabytes en de bedragen die daarbij horen
- **Kosten per terabyte** (500-boek 372) — Kosten per terabyte — `commercie.kosten_per_terabyte` rekent vaste kosten en een tarief per TB om naar een prijs per terabyte en een totaal.
- **Tarief per upload** (500-boek 373) — Tarief per upload — `commercie.tarief_per_upload` rekent het tarief maal het aantal, met een korting eraf.
- **Prijs per draaidag** (500-boek 374) — Prijs per draaidag — `commercie.prijs_per_draaidag` rekent het dagtarief met een opslag per dag door over het aantal dagen.
- **Korting bij volume** (500-boek 375) — Korting bij volume — `commercie.volume_korting` loopt een staffel af en rekent de korting per schijf uit, met het effectieve percentage erbij.
- **Offerte-sjabloon** (500-boek 376) — Offerte-sjabloon — `commercie.offerte` maakt de offerte op met regels, korting en btw; het btw-percentage wordt uit `tarieven.py` geleend zodat de prijslijst niet dubbel bestaat.
- **Betalingsvoorwaarden** (500-boek 377) — betalingsvoorwaarden: de betaaltermijn staat in tarieven.json ("betaaltermijn_dagen", standaard 14) en is met `--betaaltermijn DAGEN` te overschrijven; hij staat in het overzicht en als kolom in beide CSV's
- **Winstberekening** (500-boek 378) — Winstberekening — `commercie.winstberekening` trekt de kostenposten van de opbrengst af en rekent de marge uit.
- **Groeiplanning** (500-boek 379) — Groeiplanning — `commercie.groeiplanning` zet een meerjarenreeks met groeipercentage op een rij.
- **Investeringsplan** (500-boek 380) — Investeringsplan — `commercie.investeringsplan` zet investeringen af tegen de jaarlijkse opbrengst en rekent uit in welk jaar ze zijn terugverdiend.
- **Gebruikershandleiding** (500-boek 381) — Gebruikershandleiding — `opleiding.gebruikershandleiding` levert de handleiding op met de schermen en de rollen die echt in het programma zitten.
- **Quickstart** (500-boek 382) — Quickstart — `opleiding.quickstart` geeft de kortste weg van kaart naar twee kopieën.
- **Video-instructie** (500-boek 383) — Video-instructie — `opleiding.video_instructie` levert het draaiboek van de instructiefilm, met per scène wat er te zien is.
- **Spiekbriefje** (500-boek 384) — Spiekbriefje — `opleiding.spiekbriefje` bouwt het overzicht op uit de echte opties van het programma (via `ast` uit `werdens_media_ingest.py`), niet uit een met de hand bijgehouden lijst die kan afwijken.
- **Sticker op de machine** (500-boek 385) — Sticker op de machine — `opleiding.stickertekst` breekt de tekst op een vaste regelbreedte af zodat hij op een sticker past.
- **Training op locatie** (500-boek 386) — Training op locatie — `opleiding.training_op_locatie` zet het dagprogramma op een rij vanaf een begintijd.
- **Online cursus** (500-boek 387) — Online cursus — `opleiding.online_cursus` levert de leerlijn met de onderdelen per les.
- **Oefenomgeving** (500-boek 388) — Oefenomgeving — `opleiding.oefenomgeving` zet een echte oefenmap neer met de mappen die het programma verwacht en meldt wat er al stond.
- **Testset** (500-boek 389) — Testset — `opleiding.testset` controleert of de oefenset compleet is (grote bestanden, kleine bestanden, vreemde tekens, lege bestanden) en wat er ontbreekt.
- **Veelgestelde vragen** (500-boek 390) — Veelgestelde vragen — `opleiding.zoekantwoord` doorzoekt de vragen op trefwoord en geeft het antwoord met de bron erbij; geen treffer wordt als geen treffer gemeld.
- **Foutcode-uitleg** (500-boek 391) — Foutcode-uitleg — `opleiding.foutcode` zoekt een code op en zegt welke codes wel bekend zijn wanneer de opgezochte code er niet bij zit.
- **Onderhoudshandleiding** (500-boek 392) — Onderhoudshandleiding — `opleiding.onderhoudshandleiding` geeft de onderhoudsstappen met de termijnen.
- **Installatiehandleiding** (500-boek 393) — Installatiehandleiding — `opleiding.installatiehandleiding` geeft de installatiestappen op een rij.
- **Netwerkhandleiding** (500-boek 394) — Netwerkhandleiding — `opleiding.netwerkhandleiding` geeft de netwerkstappen, inclusief wat er nodig is voordat de software gaat praten.
- **Checklist voor draaidagen** (500-boek 395) — Checklist voor draaidagen — `opleiding.draaidag_checklist` is een afvinklijst met bijhouden wat er nog openstaat.
- **Checklist voor storingen** (500-boek 396) — Checklist voor storingen — `opleiding.storing_checklist` doet hetzelfde voor een storing, in de volgorde waarin je moet kijken.
- **Rollen-uitleg** (500-boek 397) — Rollen-uitleg — `opleiding.rollen_uitleg` haalt de vier rollen en hun rechten uit `accounts.py`, zodat de uitleg niet afwijkt van wat het programma doet.
- **Overdrachtsdocument** (500-boek 398) — Overdrachtsdocument — `opleiding.overdrachtsdocument` zet de vaste punten van een overdracht op een rij en vult aan met wat je zelf meegeeft.
- **Release notes** (500-boek 399) — Release notes — `opleiding.releasenotes` leest de bovenste secties van het echte CHANGELOG, dus wat er staat is wat er is uitgebracht.
- **Demonstratie voor klanten** (500-boek 400) — Demonstratie voor klanten — `opleiding.demonstratie` levert het draaiboek van een demonstratie met de schermen in een zinvolle volgorde.
- **Unittests** (500-boek 401) — Unittests — `kwaliteit.unittests` draait de unittests van opgegeven modules en telt de uitkomsten.
- **Integratietests** (500-boek 402) — Integratietests — `kwaliteit.integratietests` loopt een reeks stappen af en meldt per stap of hij slaagde.
- **Rooktest** (500-boek 403) — Rooktest — `kwaliteit.rooktest` doet de eerste controle op een map: is hij er, is hij leesbaar, wat staat erin.
- **Acceptatietest** (500-boek 404) — Acceptatietest — `kwaliteit.acceptatietest` toetst een map aan de acceptatiepunten en zegt wat er niet gehaald werd.
- **Testset met echte media** (500-boek 405) — Testset met echte media — `kwaliteit.maak_testset` zet een testset met bestanden van verschillende groottes klaar.
- **Stresstest** (500-boek 406) — Stresstest — `kwaliteit.stresstest` zet veel kleine bestanden neer en meet hoe lang het schrijven en opsommen duurt.
- **Grote kaart** (500-boek 407) — Grote kaart — `kwaliteit.grote_kaart` schrijft en leest een groot bestand, meet de snelheid in MB per seconde en vergelijkt de controlesom.
- **Kleine bestanden** (500-boek 408) — Kleine bestanden — `kwaliteit.kleine_bestanden` zet een groot aantal kleine bestanden neer en meet het gemiddelde.
- **Veel bestanden in één map** (500-boek 409) — Veel bestanden in één map — `kwaliteit.veel_bestanden` meet hoe lang het opsommen van een volle map duurt.
- **Lange bestandsnamen** (500-boek 410) — Lange bestandsnamen — `kwaliteit.lange_namen` maakt namen van de opgegeven lengte en controleert of ze te schrijven en terug te vinden zijn.
- **Vreemde tekens** (500-boek 411) — Vreemde tekens — `kwaliteit.vreemde_tekens` probeert namen met accenten, spaties en leestekens en meldt wat er misging.
- **Lege bestanden** (500-boek 412) — Lege bestanden — `kwaliteit.lege_bestanden` zet lege bestanden neer en controleert dat de software ze als leeg herkent.
- **Beschadigde bestanden** (500-boek 413) — Beschadigde bestanden — `kwaliteit.beschadigde_bestanden` maakt beschadigde bestanden en kijkt of ze als beschadigd worden opgemerkt.
- **Langzame kaart** (500-boek 414) — Langzame kaart — `kwaliteit.langzame_kaart` bootst een trage kaart na met een vertraging per brok en meet het effect.
- **Snelheidsmeting** (500-boek 415) — Snelheidsmeting — `kwaliteit.snelheidsmeting` meet de lees- en schrijfsnelheid van een schijf en zet die naast de eisen.
- **Terugleescontrole** (500-boek 416) — Terugleescontrole — `kwaliteit.terugleescontrole` vergelijkt wat er op de bestemming staat met het manifest van de bron.
- **Foutinjectie** (500-boek 417) — Foutinjectie — `kwaliteit.foutinjectie` breekt een bestand, een controlesom en een half bestand opzettelijk en controleert dat de software ze opmerkt.
- **Herstarttest** (500-boek 418) — Herstarttest — `kwaliteit.herstarttest` onderbreekt een kopie halverwege en controleert dat het werk daarna hervat wordt.
- **Netwerktest** (500-boek 419) — Netwerktest — `kwaliteit.netwerktest` meet de doorvoer naar een netwerkbestemming en meldt of die toereikend is.
- **Regressietest** (500-boek 420) — Regressietest — `kwaliteit.regressietest` houdt een lijst met controles bij die eerder goed gingen en meldt wat er nu afwijkt.
- **Cloudarchief** (500-boek 422) — Cloudarchief — `archief.bouw_archiefopdracht` weigert een opdracht zonder projectnaam en bouwt er anders een die `verwerk_archiefopdracht` bijhoudt in een register.
- **Archieflabel** (500-boek 432) — Archieflabel — `archief.archieflabel` zet de vaste gegevens op een label, met `schrijf_label` om het weg te zetten.
- **Juridische bewaring** (500-boek 433) — Juridische bewaring — `archief.juridische_bewaarplicht` rekent de bewaartermijn door en zegt tot welke datum iets bewaard moet blijven en of het weg mag.
- **Einde-project archivering** (500-boek 434) — Einde-project archivering — `archief.einde_project_archivering` sluit een project af en `einde_project_controle` kijkt vooraf of alles er is.
- **Archiefrapport** (500-boek 437) — Archiefrapport — `archief.archiefrapport` telt het archief bij elkaar op.
- **Archiefmelding** (500-boek 438) — Archiefmelding — `archief.archiefmelding` meldt wat er nieuw in het archief staat.
- **Archiefruimte** (500-boek 439) — Archiefruimte — `archief.archiefruimte` houdt gebruik en capaciteit bij en waarschuwt als het vol raakt.
- **Archiefbeleid** (500-boek 440) — Archiefbeleid — `archief.Archiefbeleid.toets` legt de termijnen per soort materiaal vast en toetst of een partij eraan voldoet.
- **Leveringsafspraken** (500-boek 441) — Leveringsafspraken — `contracten.leveringsafspraken` houdt per afspraak bij wat er geleverd moet zijn en wat er nog openstaat.
- **Geheimhouding** (500-boek 442) — Geheimhouding — `contracten.geheimhouding` rekent uit tot wanneer een geheimhoudingsafspraak loopt en of hij nog geldt.
- **Gebruiksrecht** (500-boek 443) — Gebruiksrecht — `contracten.gebruiksrecht` toetst of een gebruik binnen de licentie valt, met het gebied erbij.
- **Eigendom van materiaal** (500-boek 444) — Eigendom van materiaal — `contracten.eigendom` volgt de eigenaar van materiaal door de overdrachten heen.
- **Bewaarplicht** (500-boek 445) — Bewaarplicht — `contracten.bewaarplicht` toetst welke stukken hun bewaartermijn voorbij zijn en weg mogen.
- **Uitleverplichting** (500-boek 446) — Uitleverplichting — `contracten.uitleverplichting` zet wat uitgeleverd moest worden naast wat er geleverd is.
- **Aansprakelijkheid** (500-boek 447) — Aansprakelijkheid — `contracten.aansprakelijkheid` toetst een schadebedrag aan de aansprakelijkheidsgrens.
- **Verzekering** (500-boek 448) — Verzekering — `contracten.verzekering` zet de verzekerde som naast de vervangingswaarde en meldt een tekort.
- **Garantie** (500-boek 449) — Garantie — `contracten.garantie` rekent de garantietermijn door vanaf de afnamedatum en meldt of iets er nog onder valt.
- **Klachtenprocedure** (500-boek 450) — Klachtenprocedure — `contracten.klachtenprocedure` toetst per klacht of hij binnen de behandeltijd is afgehandeld.
- **Escalatiepad** (500-boek 451) — Escalatiepad — `contracten.escalatiepad` loopt de stappen af en zegt wie er nu aan zet is.
- **Contactpersonen** (500-boek 452) — Contactpersonen — `contracten.contactpersonen` controleert of elke rol een contactpersoon heeft.
- **Responstijden** (500-boek 453) — Responstijden — `contracten.responstijden` toetst of de reactie binnen de afgesproken tijd viel.
- **Onderhoudsvenster** (500-boek 454) — Onderhoudsvenster — `contracten.onderhoudsvenster` toetst of een moment binnen het afgesproken venster valt.
- **Wijzigingsbeheer** (500-boek 455) — Wijzigingsbeheer — `contracten.wijzigingsbeheer` legt een wijziging vast met wie hem aanvroeg en wat de uitkomst was.
- **Releasebeleid** (500-boek 456) — Releasebeleid — `contracten.releasebeleid` houdt de uitgaven bij en toetst ze aan het beleid.
- **Bewaartermijnen per klant** (500-boek 457) — Bewaartermijnen per klant — `contracten.bewaartermijnen_per_klant` rekent per klant uit wat er nu weg mag, met de opgegeven datum als ijkpunt.
- **Verwijderafspraken** (500-boek 458) — Verwijderafspraken — `contracten.verwijderbewijs` legt vast wie wat wanneer verwijderde, met `controleer_verwijderbewijs` om het na te kijken.
- **Meldplicht bij een datalek** (500-boek 459) — Meldplicht bij een datalek — `contracten.meldplicht` rekent uit of er op tijd gemeld is.
- **Jaarlijkse evaluatie** (500-boek 460) — Jaarlijkse evaluatie — `contracten.jaarlijkse_evaluatie` rekent een gemiddelde en een score uit de punten per onderwerp.
- **Noodstroom** (500-boek 464) — Noodstroom — `continuiteit.overbrugtijd` rekent de overbrugtijd uit gemeten verbruik en accucapaciteit, met het rendement erin, en meldt of de nodige tijd gehaald wordt.
- **Back-up van instellingen** (500-boek 476) — Back-up van instellingen — `continuiteit.backup_instellingen` schrijft de instellingen als JSON weg, leest ze meteen terug en meldt of dat lukte; bestaat de map niet, dan weigert hij in plaats van ergens anders te schrijven.
- **Back-up van het logboek** (500-boek 477) — Back-up van het logboek — `continuiteit.backup_logboek` doet hetzelfde voor de logboekregels.
- **Hersteltest** (500-boek 478) — Hersteltest — `continuiteit.hersteltest` zet een back-up terug in een proefmap en vergelijkt wat er terugkwam met wat erin zat.
- **Grotere volumes** (500-boek 485) — Grotere volumes — `continuiteit.toets_groot_volume` toetst of schijf en bestandssysteem een groter volume aankunnen, met de limieten erbij.
- **Snellere netwerken** (500-boek 486) — Snellere netwerken — `continuiteit.toets_sneller_netwerk` toetst het netwerk en noemt de traagste schakel.
- **8K-materiaal** (500-boek 487) — 8K-materiaal — `continuiteit.toets_8k` rekent door wat 8K aan bitdiepte en doorvoer vraagt en waar het misgaat.
- **HDR-workflow** (500-boek 488) — HDR-workflow — `continuiteit.toets_hdr` toetst de keten op bitdiepte en kleurruimte.
- **Automatische transcriptie** (500-boek 489) — Automatische transcriptie — `continuiteit.plan_transcriptie` geeft het plan en de grenzen, met `gebouwd=False` omdat de software het nog niet doet.
- **Beeldherkenning** (500-boek 490) — Beeldherkenning — `continuiteit.plan_beeldherkenning`, dezelfde eerlijke opzet.
- **Scènedetectie** (500-boek 491) — Scènedetectie — `continuiteit.plan_scenedetectie`, idem.
- **Koppeling met facturatie** (500-boek 494) — koppeling met facturatie: het boekhoudbestand is één regel per post met vaste kolommen, dus te importeren zonder op te schonen; wat niet in het manifest staat (uren op locatie, voorrijkosten) wordt met zoveel woorden als handwerk gemeld
- **Eigen koppelvlak** (500-boek 496) — Eigen koppelvlak — `continuiteit.koppelvlak_contract` leest de echte opdrachten van het programma (via `ast`) en levert ze met de vaste velden als contract.
- **Webportaal** (500-boek 497) — webportaal: één zelfstandige pagina per oplevering die de klant zonder software opent — bestanden, groottes, controlewaarden, opnieuw nagekeken of niet, een uitleg om zelf te controleren en een akkoordblok om af te drukken; zonder internet, javascript of externe bestanden en met alle namen veilig overgenomen
- **Mobiele app** (500-boek 498) — Mobiele app — `continuiteit.mobiel_toegang` geeft het plan, de gegevensstroom en de beveiligingseisen, met `gebouwd=False`.
- **Status op afstand** (500-boek 499) — Status op afstand — `continuiteit.status_op_afstand` geeft het plan, en sinds de flightcase is het echt gebouwd voor Toms koffer: `kofferstatus.Hartslag` meldt de stand van elke koffer aan het meldpunt (`koffermeldpunt.ontvang_status`) en het dashboard toont alle koffers met de leeftijd van elk bericht erbij (scherm Koffers).
- **Buitenlandse uitbreiding** (500-boek 500) — buitenlandse uitbreiding: meerdere talen (nl/en/beide) en bedragen in euro én dollar — `--koers` of "usd_koers" in tarieven.json rekent de prijslijst, de kostenberekening en de CSV om; is er geen koers, dan zegt de software dat er geen koers is in plaats van er een te verzinnen
- **Klantnaam in metadata** (1000-boek 530) — Klantnaam in metadata — de opdrachtgever in het manifest. Gebouwd: `ingest_card(..., client=...)` zet `client` in het manifest en de opdrachtregel heeft `--opdrachtgever`. Elk klant-, jaar- en productierapport en het klantportaal lezen die sleutel.
- **Sony-profielen herkennen** (1000-boek 681) — Sony-profielen herkennen — vaste kleurprofielen van Sony-camera's bij de inname herkennen en aan het project koppelen. Gebouwd als `ecosysteem_sony.herken_sony_profielen`: leest de clip-XML op de kaart en noemt per clip wat erin staat, met het pad als bewijs.
- **XAVC-formaten splitsen** (1000-boek 682) — XAVC-formaten splitsen — de XAVC-varianten bij de inname scheiden en labelen. Gebouwd als `ecosysteem_sony.splits_xavc_formaten`: de sample-entry uit de MXF-kop samen met de kaartstructuur (XDROOT/M4ROOT), met het bewijs erbij; onbekend blijft onbekend.
- **Twee kaartslots uitlezen** (1000-boek 683) — Twee kaartslots uitlezen — beide kaartslots van een Sony-camera naast elkaar uitlezen en vergelijken. Gebouwd als `ecosysteem_sony.twee_kaartslots`: legt de bestandslijsten van slot A en B naast elkaar en meldt wat er maar op één van de twee staat.
- **Sony-tijdcode bewaren** (1000-boek 684) — Sony-tijdcode bewaren — tijdcode en datum van Sony-bestanden in de metadata bewaren. Gebouwd als `ecosysteem_sony.bewaar_sony_tijdcode`, met de tijdcode omgerekend naar frames en de drop-frame-vlag apart.
- **Objectiefgegevens uitlezen** (1000-boek 685) — Objectiefgegevens uitlezen — objectiefgegevens uit Sony-bestanden bewaren voor latere correctie. Gebouwd als `ecosysteem_sony.lees_objectiefgegevens`: scherpstelafstand, iris, zoom en brandpuntsafstand uit het clip-XML, met de veldnaam erbij.
- **Log-opnames herkennen** (1000-boek 687) — Log-opnames herkennen — Sony S-log-opnames herkennen en apart markeren voor kleurbehandeling. Gebouwd als `ecosysteem_sony.herken_log_opnames`: S-Log2, S-Log3 en de bijbehorende S-Gamut-varianten uit het gammaveld.
- **Sony-audiosporen koppelen** (1000-boek 688) — Sony-audiosporen koppelen — meerdere audiosporen aan de juiste scène koppelen. Gebouwd als `ecosysteem_sony.koppel_audiosporen` op de spoorbeschrijving van de clip, met het aantal sporen en de bits per sample.
- **Proxy bij inname** (1000-boek 689) — Proxy bij inname — proxybestanden naast de originelen klaarzetten voor snelle montage. Gebouwd als `ecosysteem_sony.proxy_bij_inname`: zoekt de lichte bestanden (onder meer in de SUB-map) en legt ze naast de originele clip met dezelfde stam.
- **Sony-firmware noteren** (1000-boek 690) — Sony-firmware noteren — de firmwareversie van de camera bij de opnames vastleggen. Gebouwd als `ecosysteem_sony.noteer_sony_firmware`; ontbreekt het veld, dan staat dat er met zoveel woorden in plaats van een geraden versie.
- **Sony-beeldstijlen** (1000-boek 692) — Sony-beeldstijlen — vaste beeldstijlen herkennen en aan de kleurbehandeling koppelen. Gebouwd als `ecosysteem_sony.herken_beeldstijlen`.
- **Meerdere Sony-body's** (1000-boek 693) — Meerdere Sony-body's — beelden van meerdere body's op model scheiden. Gebouwd als `ecosysteem_sony.scheid_sony_bodies`, met per model de clips en het serienummer als dat er is.
- **Sony-ruisbeoordeling** (1000-boek 695) — Sony-ruisbeoordeling — bij hoge gevoeligheid de ruis bij inname beoordelen. Gebouwd als `ecosysteem_sony.beoordeel_ruis`: leest ISO/gain en waarschuwt bij hoge waarden. Het werkelijke ruisniveau vraagt een blik op het beeld; dat staat als grens in NOG_NA_TE_GAAN.
- **Sony-glasgegevens** (1000-boek 696) — Sony-glasgegevens — gebruikte objectieven uit de bestanden lezen en vastleggen. Gebouwd als `ecosysteem_sony.lees_glasgegevens`, met per body het objectief en de mount.
- **Canon-profielen herkennen** (1000-boek 701) — Canon-profielen herkennen — vaste Canon-beeldprofielen bij de inname herkennen en aan het project koppelen. Gebouwd als `ecosysteem_canon.canon_profiel`, met de Canon-XML en de kaartmappen als bewijs.
- **Cinema RAW herkennen** (1000-boek 702) — Cinema RAW herkennen — Canon-RAW-opnames herkennen en apart markeren. Gebouwd als `ecosysteem_canon.canon_cinema_raw`: de .crm-bestandskop (het ftyp-merk `crx ` met `CRAW`, en `CanonCRM`) plus de mappen CONTENTS/CLIPS001, CRM/REEL_xxxx en XFVC/REEL_xxxx. Het binnenste van Canon's clipindex (INDEX.MIF, .CIF/.CPF) is niet gepubliceerd en staat in NOG_NA_TE_GAAN.
- **Canon-tijdcode bewaren** (1000-boek 703) — Canon-tijdcode bewaren — tijdcode en datum uit Canon-bestanden in de metadata bewaren. Gebouwd als `ecosysteem_canon.canon_tijdcode`.
- **Dubbele kaarten uitlezen** (1000-boek 704) — Dubbele kaarten uitlezen — beide kaarten van Canon-camera's naast elkaar uitlezen en vergelijken. Gebouwd als `ecosysteem_canon.canon_dubbele_kaarten`, met de verschillen tussen de twee kaarten.
- **Canon-audiosporen** (1000-boek 707) — Canon-audiosporen — de audiosporen van Canon-clips aan de scène koppelen. Gebouwd als `ecosysteem_canon.canon_audiosporen`.
- **Dual Gain herkennen** (1000-boek 711) — Dual Gain herkennen — de gebruikte Dual Gain-stand herkennen. Gebouwd als `ecosysteem_canon.canon_dual_gain` op de ISO/gevoeligheid in de clipinformatie.
- **Meerdere Canon-body's** (1000-boek 713) — Meerdere Canon-body's — beelden van meerdere body's op model scheiden. Gebouwd als `ecosysteem_canon.canon_bodies`.
- **Snelheid herkennen** (1000-boek 714) — Snelheid herkennen — vertraagde opnames herkennen en apart houden. Gebouwd als `ecosysteem_canon.canon_vertraagd`.
- **Updates signaleren** (1000-boek 717) — Updates signaleren — beschikbare updates voor de gebruikte Canon-modellen melden. Gebouwd als `ecosysteem_canon.canon_updates`, met een zelf aan te leveren nieuwste-versietabel.
- **Canon naar montage** (1000-boek 719) — Canon naar montage — Canon-bestanden voor de montage klaarzetten. Gebouwd als `ecosysteem_canon.canon_naar_montage`: de clipselectie en de inlaadstappen; de invoerlijst zelf maakt het montageprogramma.
- **Canon-archief** (1000-boek 720) — Canon-archief — Canon-opnames krijgen een vast archiefprofiel met bewaartermijn. Gebouwd als `ecosysteem_canon.canon_archief`.
- **Panasonic-profielen herkennen** (1000-boek 721) — Panasonic-profielen herkennen — vaste Panasonic-beeldprofielen bij de inname herkennen. Gebouwd als `ecosysteem_panasonic.herken_panasonic_profielen` op de P2-clipmetadata.
- **V-log herkennen** (1000-boek 722) — V-log herkennen — V-Log en V-Log L herkennen voor de kleurbehandeling. Gebouwd als `ecosysteem_panasonic.herken_vlog` op CaptureGamma. De curvegetallen staan in Panasonic's Reference Manual en zijn bewust niet overgenomen; dat staat in NOG_NA_TE_GAAN.
- **Tijdcode bewaren** (1000-boek 723) — Tijdcode bewaren — tijdcode en datum van Panasonic-bestanden bewaren. Gebouwd als `ecosysteem_panasonic.bewaar_tijdcode`.
- **Panasonic kaarten spiegelen** (1000-boek 724) — Panasonic kaarten spiegelen — beide kaarten van een Panasonic-camera naast elkaar uitlezen en vergelijken. Gebouwd als `ecosysteem_panasonic.kaarten_spiegelen`.
- **Menuprofiel bewaren** (1000-boek 725) — Menuprofiel bewaren — de vaste menu-instellingen per camera bewaren. Gebouwd als `ecosysteem_panasonic.menuprofiel_bewaren`, uit de kaart waar dat kan en anders uit een aangeleverd profiel, met de herkomst erbij.
- **Audiosporen koppelen** (1000-boek 726) — Audiosporen koppelen — meerdere audiosporen aan de juiste scène koppelen. Gebouwd als `ecosysteem_panasonic.audiosporen_koppelen`.
- **Panasonic lichte versies** (1000-boek 727) — Panasonic lichte versies — de lichte (proxy)bestanden naast de originelen klaarzetten. Gebouwd als `ecosysteem_panasonic.lichte_versies`.
- **Panasonic lensgegevens** (1000-boek 728) — Panasonic lensgegevens — de gebruikte objectieven uit de bestanden lezen. Gebouwd als `ecosysteem_panasonic.lensgegevens` op LensModel/Lens/LensName; een onbekende veldnaam levert geen resultaat op in plaats van een gok.
- **Panasonic vertraagde beelden** (1000-boek 730) — Panasonic vertraagde beelden — vertraagde opnames herkennen en apart houden. Gebouwd als `ecosysteem_panasonic.vertraagde_beelden`.
- **Meerdere body's** (1000-boek 732) — Meerdere body's — beelden van meerdere Panasonic-body's scheiden. Gebouwd als `ecosysteem_panasonic.meerdere_bodies`.
- **Panasonic ruisbeoordeling** (1000-boek 733) — Panasonic ruisbeoordeling — bij hoge gevoeligheid de ruis beoordelen. Gebouwd als `ecosysteem_panasonic.ruisbeoordeling` op gevoeligheid en gamma, met de grens erbij.
- **Beeldstijlen herkennen** (1000-boek 734) — Beeldstijlen herkennen — de vaste beeldstijlen herkennen en aan de kleurbehandeling koppelen. Gebouwd als `ecosysteem_panasonic.beeldstijlen_herkennen`.
- **Panasonic uitleesprofiel** (1000-boek 736) — Panasonic uitleesprofiel — een vast uitleesprofiel per model dat het innemen versnelt. Gebouwd als `ecosysteem_panasonic.uitleesprofiel`.
- **Naar montage** (1000-boek 737) — Naar montage — Panasonic-materiaal voor de montage klaarzetten. Gebouwd als `ecosysteem_panasonic.naar_montage`.
- **Archiefprofiel** (1000-boek 738) — Archiefprofiel — Panasonic-opnames krijgen een vast archiefprofiel met bewaartermijn. Gebouwd als `ecosysteem_panasonic.archiefprofiel`, met de termijn als invoer.
- **Speciale opnamestanden** (1000-boek 739) — Speciale opnamestanden — bijzondere opnamestanden herkennen en apart houden. Gebouwd als `ecosysteem_panasonic.speciale_opnamestanden`.
- **Wisselwerking met lenzen** (1000-boek 740) — Wisselwerking met lenzen — welke lens op welk toestel zat vastleggen. Gebouwd als `ecosysteem_panasonic.lenzen_wisselwerking`.
- **BRAW herkennen** (1000-boek 742) — BRAW herkennen — BRAW-opnames als zodanig herkennen. Gebouwd als `ecosysteem_blackmagic.herken_braw`: de kop begint met `00 00 00 08 77 69 64 65` en op byte 11 staat `F8 6D 64 61 74`; alleen `mdat` is te gewoon en telt niet.
- **Blackmagic-tijdstip vastleggen** (1000-boek 743) — Blackmagic-tijdstip vastleggen — het opnametijdstip uit de bestandsnaam en de schrijfdatum halen. Gebouwd als `ecosysteem_blackmagic.opname_tijdstip`: de acht cijfers in `A001_08151512_C001.braw` zijn maand, dag, uur en minuut; het jaar komt uit de schrijfdatum, met de kanttekening dat een jaargrens kan verschuiven.
- **Blackmagic kaarten spiegelen** (1000-boek 744) — Blackmagic kaarten spiegelen — beide kaarten naast elkaar uitlezen en vergelijken. Gebouwd als `ecosysteem_blackmagic.kaarten_spiegelen`.
- **Blackmagic lichte versies** (1000-boek 747) — Blackmagic lichte versies — de lichte (proxy)bestanden naast de originelen klaarzetten. Gebouwd als `ecosysteem_blackmagic.lichte_versies`.
- **Blackmagic lensgegevens** (1000-boek 748) — Blackmagic lensgegevens — de lensgegevens uit de sidecar lezen en bewaren. Gebouwd als `ecosysteem_blackmagic.lensgegevens`: iris, scherpstelling, brandpuntsafstand, witbalans en tint uit het leesbare `.sidecar`-bestand.
- **Blackmagic vertraagde beelden** (1000-boek 750) — Blackmagic vertraagde beelden — vertraagde opnames herkennen en apart houden. Gebouwd als `ecosysteem_blackmagic.vertraagde_beelden`.
- **Blackmagic sensorformaat** (1000-boek 751) — Blackmagic sensorformaat — het sensorformaat uit het echte beeld bepalen. Gebouwd als `ecosysteem_blackmagic.sensorformaat`: op byte 0x100 staat de marker `braw`, op 0x10C en 0x10E de breedte en hoogte (16 bits, big-endian); die worden gemeten en niet uit een modeltabel gehaald.
- **Blackmagic body's scheiden** (1000-boek 752) — Blackmagic body's scheiden — beelden van meerdere body's scheiden. Gebouwd als `ecosysteem_blackmagic.body_scheiden`.
- **Blackmagic ruisbeoordeling** (1000-boek 753) — Blackmagic ruisbeoordeling — bij hoge gevoeligheid de ruis beoordelen. Gebouwd als `ecosysteem_blackmagic.ruisbeoordeling` op de gevoeligheid in de metadata, met de ervaringsregel er als zodanig bij.
- **Blackmagic beeldstijlen** (1000-boek 754) — Blackmagic beeldstijlen — de vaste beeldstijlen herkennen. Gebouwd als `ecosysteem_blackmagic.beeldstijlen`.
- **Blackmagic uitleesprofiel** (1000-boek 756) — Blackmagic uitleesprofiel — een vast uitleesprofiel per model. Gebouwd als `ecosysteem_blackmagic.uitleesprofiel`: de kaartindeling en bestandsvormen, bewust zonder bitsnelheden (die verschillen per opname-instelling).
- **Blackmagic naar montage** (1000-boek 757) — Blackmagic naar montage — het materiaal voor de montage klaarzetten. Gebouwd als `ecosysteem_blackmagic.naar_montage`.
- **Blackmagic archiefprofiel** (1000-boek 758) — Blackmagic archiefprofiel — een vast archiefprofiel met bewaartermijn. Gebouwd als `ecosysteem_blackmagic.archiefprofiel`, met de termijn als invoer.
- **RAW naar eindformaat** (1000-boek 759) — RAW naar eindformaat — van RAW naar het eindformaat van de klant. Gebouwd als `ecosysteem_blackmagic.raw_naar_eindformaat`: de keuze en de stappen per eindformaat, zonder zelf te transcoderen.
- **Kleurruimte bewaken** (1000-boek 760) — Kleurruimte bewaken — de kleurruimte van het materiaal bewaken. Gebouwd als `ecosysteem_blackmagic.kleurruimte_bewaken`, met de gebruikte kleurruimtes en hun omvang.
- **Meerdere actiecamera's** (1000-boek 761) — Meerdere actiecamera's — beelden van meerdere actiecamera's uit elkaar houden. Gebouwd als `ecosysteem_gopro.meerdere_actiecamera`: groepeert per toestelnummer uit de bestandsnaam en de dozen in het MP4-bestand.
- **Sterke beweging stabiliseren** (1000-boek 762) — Sterke beweging stabiliseren — sterk bewegende beelden herkennen en markeren. Gebouwd als `ecosysteem_gopro.sterke_beweging`, op de beweging in de GPMF-sensorgegevens.
- **Opnames met hoge snelheid** (1000-boek 766) — Opnames met hoge snelheid — opnames in hoge beeldfrequentie herkennen en apart houden. Gebouwd als `ecosysteem_gopro.hoge_snelheid` op de beeldfrequentie en de tijdlijn in de MP4.
- **Geluid vervangen** (1000-boek 767) — Geluid vervangen — het eigen geluid van actiecamera's herkennen zodat het vervangen kan worden. Gebouwd als `ecosysteem_gopro.geluid_vervangen`.
- **Datum en tijd gelijk** (1000-boek 769) — Datum en tijd gelijk — datum en tijd van de opnames gelijktrekken bij de inname. Gebouwd als `ecosysteem_gopro.datum_en_tijd_gelijk`.
- **Snelle clip voor social media** (1000-boek 770) — Snelle clip voor social media — een korte clip voor sociale media voorbereiden. Gebouwd als `ecosysteem_gopro.snelle_clips`.
- **Kleurcorrectie actie** (1000-boek 771) — Kleurcorrectie actie — actiebeelden op kleur voorbereiden. Gebouwd als `ecosysteem_gopro.kleurcorrectie` op de kleurinformatie uit de colr-doos van het bestand.
- **Meerdere resoluties** (1000-boek 773) — Meerdere resoluties — meerdere resoluties binnen één productie scheiden. Gebouwd als `ecosysteem_gopro.meerdere_resoluties`.
- **Snel knippen** (1000-boek 775) — Snel knippen — snel een ruwe selectie uit actiemateriaal maken. Gebouwd als `ecosysteem_gopro.snel_knippen`.
- **Bestandsgrootte bewaken** (1000-boek 776) — Bestandsgrootte bewaken — de bestandsgrootte in de gaten houden, ook bij opgesplitste opnames. Gebouwd als `ecosysteem_gopro.bestandsgrootte_bewaken`.
- **Waterdicht controleren** (1000-boek 777) — Waterdicht controleren — controleren of de behuizing waterdicht is voordat er gedoken wordt. Gebouwd als `ecosysteem_gopro.waterdicht_controleren`.
- **GoPro uitleesprofiel** (1000-boek 778) — GoPro uitleesprofiel — een vast uitleesprofiel voor GoPro-materiaal. Gebouwd als `ecosysteem_gopro.uitleesprofiel`.
- **Actiebeelden naar montage** (1000-boek 779) — Actiebeelden naar montage — actiebeelden voor de montage klaarzetten. Gebouwd als `ecosysteem_gopro.naar_montage`.
- **Actiearchief** (1000-boek 780) — Actiearchief — actiemateriaal krijgt een vast archiefprofiel. Gebouwd als `ecosysteem_gopro.archiefprofiel`.
- **Vluchtgegevens koppelen** (1000-boek 781) — Vluchtgegevens koppelen — de vluchtgegevens aan de beelden koppelen. Gebouwd als `ecosysteem_drone.vluchtgegevens_koppelen`, op het vluchtlogboek naast de clips.
- **Beweging van de drone** (1000-boek 782) — Beweging van de drone — de beweging van het toestel vastleggen en markeren. Gebouwd als `ecosysteem_drone.beweging_markeren`.
- **Vluchtlogboek bewaren** (1000-boek 783) — Vluchtlogboek bewaren — het vluchtlogboek bij het materiaal bewaren. Gebouwd als `ecosysteem_drone.vluchtlogboek_bewaren`.
- **Meerdere batterijen** (1000-boek 784) — Meerdere batterijen — de opnames per batterij scheiden. Gebouwd als `ecosysteem_drone.per_batterij_scheiden`.
- **Beelden van hoogte** (1000-boek 785) — Beelden van hoogte — beelden naar vlieghoogte groeperen. Gebouwd als `ecosysteem_drone.per_hoogte_groeperen`.
- **Kleurcorrectie lucht** (1000-boek 787) — Kleurcorrectie lucht — luchtbeelden op kleur voorbereiden. Gebouwd als `ecosysteem_drone.kleurcorrectie_lucht`.
- **Vluchtgebieden noteren** (1000-boek 788) — Vluchtgebieden noteren — het vluchtgebied bij de opname vastleggen. Gebouwd als `ecosysteem_drone.vluchtgebied_noteren`.
- **Toestemming vastleggen** (1000-boek 789) — Toestemming vastleggen — de toestemming voor de vlucht bij het materiaal vastleggen. Gebouwd als `ecosysteem_drone.toestemming_vastleggen`.
- **Snel hoogtepunt** (1000-boek 790) — Snel hoogtepunt — snel het hoogtepunt uit een vlucht halen. Gebouwd als `ecosysteem_drone.snel_hoogtepunt`.
- **Stabiele overgangen** (1000-boek 791) — Stabiele overgangen — stabiele overgangen tussen luchtopnames maken. Gebouwd als `ecosysteem_drone.stabiele_overgangen`.
- **Beeldstabilisatie vooraf** (1000-boek 792) — Beeldstabilisatie vooraf — de stabilisatie voor de montage voorbereiden. Gebouwd als `ecosysteem_drone.stabilisatie_markeren`.
- **Hoogte uit bestanden lezen** (1000-boek 793) — Hoogte uit bestanden lezen — hoogte en snelheid uit de bestanden lezen. Gebouwd als `ecosysteem_drone.hoogte_snelheid_lezen`.
- **Resolutie bewaken** (1000-boek 794) — Resolutie bewaken — de resolutie van luchtopnames bewaken. Gebouwd als `ecosysteem_drone.resolutie_bewaken`.
- **Drone lensgegevens** (1000-boek 795) — Drone lensgegevens — de lensgegevens van het luchttuig vastleggen. Gebouwd als `ecosysteem_drone.lensgegevens`.
- **Luchtbeelden naar montage** (1000-boek 798) — Luchtbeelden naar montage — luchtopnames voor de montage klaarzetten. Gebouwd als `ecosysteem_drone.naar_montage`.
- **Luchtarchief** (1000-boek 799) — Luchtarchief — luchtopnames krijgen een vast archiefprofiel. Gebouwd als `ecosysteem_drone.archiefprofiel`.
- **Wisselwerking met de klant** (1000-boek 800) — Wisselwerking met de klant — de klant laten meekijken op wat er binnenkomt. Gebouwd als `ecosysteem_drone.klantafstemming`.
- **Beeldbol samenvoegen** (1000-boek 801) — Beeldbol samenvoegen — het beeld van alle lenzen tot één bol samenvoegen. Gebouwd als `ecosysteem_360.voeg_beeldbol_samen`, op de projectie in het bestand (de sv3d-, proj- en equi-dozen).
- **Beeldstand van kijker** (1000-boek 803) — Beeldstand van kijker — de kijkrichting bewaren. Gebouwd als `ecosysteem_360.bewaar_kijkrichting`.
- **Boven en onder** (1000-boek 804) — Boven en onder — het bovenste en onderste deel van de bol beoordelen. Gebouwd als `ecosysteem_360.beoordeel_boven_onder`.
- **Geluid ruimtelijk** (1000-boek 805) — Geluid ruimtelijk — ruimtelijk geluid aan het beeld koppelen. Gebouwd als `ecosysteem_360.koppel_ruimtelijk_geluid`.
- **Kleine schermversies** (1000-boek 810) — Kleine schermversies — kleine versies voor schermen maken. Gebouwd als `ecosysteem_360.maak_kleine_schermversies`.
- **Overgangen in de bol** (1000-boek 814) — Overgangen in de bol — overgangen in de bol voorbereiden. Gebouwd als `ecosysteem_360.bereid_bolovergangen_voor`.
- **Meerdere standpunten** (1000-boek 815) — Meerdere standpunten — meerdere standpunten in één bol koppelen. Gebouwd als `ecosysteem_360.koppel_standpunten`.
- **Bolcamera uitleesprofiel** (1000-boek 816) — Bolcamera uitleesprofiel — een vast uitleesprofiel voor bolcamera's. Gebouwd als `ecosysteem_360.bolcamera_uitleesprofiel`.
- **Bolbeelden naar montage** (1000-boek 817) — Bolbeelden naar montage — bolbeelden voor de montage klaarzetten. Gebouwd als `ecosysteem_360.bolbeelden_naar_montage`.
- **Kleine bestandsversies** (1000-boek 818) — Kleine bestandsversies — kleine bestandsversies naast de originelen bewaren. Gebouwd als `ecosysteem_360.bewaar_kleine_bestandsversie`.
- **Bolarchief** (1000-boek 819) — Bolarchief — bolbeelden krijgen een vast archiefprofiel. Gebouwd als `ecosysteem_360.bol_archiefprofiel`.
- **Toegankelijkheid** (1000-boek 820) — Toegankelijkheid — een toegankelijke versie van het bolbeeld voorbereiden. Gebouwd als `ecosysteem_360.bereid_toegankelijke_versie_voor`.
- **Snelle kaartuitlezing** (1000-boek 821) — Snelle kaartuitlezing — de kaart zo snel mogelijk uitlezen. Gebouwd als `doorvoer_snelheid.snelle_kaartuitlezing`.
- **Kopieren met controle** (1000-boek 822) — Kopieren met controle — kopiëren met controle van het resultaat. Gebouwd als `doorvoer_snelheid.kopieer_met_controle`.
- **Voorrang aan spoed** (1000-boek 823) — Voorrang aan spoed — spoedmateriaal voorrang geven. Gebouwd als `doorvoer_snelheid.voorrang_aan_spoed`.
- **Achtergrond kopieren** (1000-boek 824) — Achtergrond kopieren — op de achtergrond kopiëren zonder de bediening te blokkeren. Gebouwd als `doorvoer_snelheid.achtergrond_kopieren`.
- **Herstart na onderbreking** (1000-boek 825) — Herstart na onderbreking — na een onderbreking verdergaan waar je gebleven was. Gebouwd als `doorvoer_snelheid.herstart_na_onderbreking`.
- **Snelheid bewaken** (1000-boek 827) — Snelheid bewaken — de doorvoersnelheid bewaken tijdens het innemen. Gebouwd als `doorvoer_snelheid.snelheid_bewaken`.
- **Meerdere doelen** (1000-boek 828) — Meerdere doelen — naar meerdere bestemmingen tegelijk wegschrijven. Gebouwd als `doorvoer_snelheid.meerdere_doelen`.
- **Vooraf scannen** (1000-boek 829) — Vooraf scannen — de kaart vooraf scannen zodat je weet wat er komt. Gebouwd als `doorvoer_snelheid.vooraf_scannen`.
- **Ruimte reserveren** (1000-boek 830) — Ruimte reserveren — ruimte reserveren op de bestemming. Gebouwd als `doorvoer_snelheid.ruimte_reserveren`.
- **Wachtrij** (1000-boek 831) — Wachtrij — een wachtrij van innames op volgorde afwerken. Gebouwd als `doorvoer_snelheid.wachtrij`.
- **Netwerkversnelling** (1000-boek 832) — Netwerkversnelling — het netwerk sneller benutten bij het wegschrijven. Gebouwd als `doorvoer_snelheid.netwerkversnelling`.
- **Tussenopslag** (1000-boek 834) — Tussenopslag — een tussenopslag gebruiken om sneller te werken. Gebouwd als `doorvoer_snelheid.tussenopslag`.
- **Doorvoer met prioriteit** (1000-boek 835) — Doorvoer met prioriteit — doorvoer met prioriteit per productie. Gebouwd als `doorvoer_snelheid.doorvoer_met_prioriteit`.
- **Automatische naamgeving** (1000-boek 836) — Automatische naamgeving — de bestemming automatisch netjes benoemen. Gebouwd als `doorvoer_snelheid.automatische_naamgeving`.
- **Voortgang op afstand** (1000-boek 837) — Voortgang op afstand — de voortgang op afstand kunnen volgen. Gebouwd als `doorvoer_snelheid.voortgang_op_afstand`.
- **Herstel van netwerkval** (1000-boek 838) — Herstel van netwerkval — herstellen als het netwerk wegvalt. Gebouwd als `doorvoer_snelheid.herstel_van_netwerkval`.
- **Voorbereiden voor montage** (1000-boek 839) — Voorbereiden voor montage — het materiaal voor de montage klaarzetten. Gebouwd als `doorvoer_snelheid.voorbereiden_voor_montage`.
- **Rapport van doorvoer** (1000-boek 840) — Rapport van doorvoer — een rapport van de doorvoer maken. Gebouwd als `doorvoer_snelheid.rapport_van_doorvoer`.
- **Verificatierapport na inname** (3000-boek 2001) — Verificatierapport na inname — gebouwd als `verificatierapport_na_inname` in `inname.ingestcontrole`: Een controleverslag per kaart: is elk bestand compleet en leesbaar? Voor elk bestand in ``bron`` wordt in ``doel`` gekeken of het er staat, of de grootte klopt, of het te lezen is en of de controlesom gelijk is.
- **Verwachte mapstructuur toetsen** (3000-boek 2005) — Verwachte mapstructuur toetsen — gebouwd als `verwachte_mapstructuur_toetsen` in `inname.ingestcontrole`: Controleert de mapstructuur van de kaart tegen het cameraprofiel.
- **Volledigheidsmelding bij afronding** (3000-boek 2007) — Volledigheidsmelding bij afronding — gebouwd als `volledigheidsmelding_bij_afronding` in `inname.ingestcontrole`: Een korte melding zodra de inname volledig en geverifieerd is.
- **Steekproeftelling grote kaarten** (3000-boek 2008) — Steekproeftelling grote kaarten — gebouwd als `steekproeftelling_grote_kaarten` in `inname.ingestcontrole`: Bij zeer veel bestanden een instelbare steekproef als aanvulling.
- **Verificatie op bestandsniveau** (3000-boek 2009) — Verificatie op bestandsniveau — gebouwd als `verificatie_op_bestandsniveau` in `inname.ingestcontrole`: Elk bestand wordt na het kopiëren opnieuw geopend en op waarde vergeleken.
- **Dubbele bestandsnamen detecteren** (3000-boek 2010) — Dubbele bestandsnamen detecteren — gebouwd als `dubbele_bestandsnamen_detecteren` in `inname.ingestcontrole`: Signaleert bestanden met dezelfde naam binnen één inname.
- **Controlelijst na elke kaart** (3000-boek 2012) — Controlelijst na elke kaart — gebouwd als `controlelijst_na_elke_kaart` in `inname.ingestcontrole`: Een vaste lijst met controlepunten die na elke kaart wordt afgevinkt.
- **Afwijkingenlijst bij inname** (3000-boek 2013) — Afwijkingenlijst bij inname — gebouwd als `afwijkingenlijst_bij_inname` in `inname.ingestcontrole`: Bundelt alle geconstateerde afwijkingen van een draaidag op één pagina.
- **Verwachte clips vergelijken** (3000-boek 2014) — Verwachte clips vergelijken — gebouwd als `verwachte_clips_vergelijken` in `inname.ingestcontrole`: Vergelijkt de scènelijst uit het draaiboek met de binnengekomen clips.
- **Ingeststatus per bestand** (3000-boek 2015) — Ingeststatus per bestand — gebouwd als `ingeststatus_per_bestand` in `inname.ingestcontrole`: Toont in één lijst per bestand of het gekopieerd, gelezen en goedgekeurd is.
- **Melding bij onvolledige kaart** (3000-boek 2016) — Melding bij onvolledige kaart — gebouwd als `melding_bij_onvolledige_kaart` in `inname.ingestcontrole`: Waarschuwt extra duidelijk als een kaart niet volledig of niet leesbaar bleek.
- **Controle op afgekapte bestanden** (3000-boek 2017) — Controle op afgekapte bestanden — gebouwd als `controle_op_afgekapte_bestanden` in `inname.ingestcontrole`: Detecteert bestanden die korter zijn dan verwacht.
- **Verificatiedrempel instellen** (3000-boek 2020) — Verificatiedrempel instellen — gebouwd als `verificatiedrempel_instellen` in `inname.ingestcontrole`: Bepaalt per productie hoe streng de controle is.
- **Automatisch opnieuw proberen** (3000-boek 2041) — Automatisch opnieuw proberen — gebouwd als `automatisch_opnieuw_proberen` in `inname.foutherstel`: Bij een leesfout het bestand een instelbaar aantal keren opnieuw lezen.
- **Herkansing bij leesfout** (3000-boek 2042) — Herkansing bij leesfout — gebouwd als `herkansing_bij_leesfout` in `inname.foutherstel`: Een mislukte leespoging apart zetten voor herkansing op een rustig moment.
- **Wachtrij mislukte bestanden** (3000-boek 2043) — Wachtrij mislukte bestanden — gebouwd als `wachtrij_mislukte_bestanden` in `inname.foutherstel`: De wachtrij van mislukte bestanden tonen.
- **Handmatige herkansing starten** (3000-boek 2044) — Handmatige herkansing starten — gebouwd als `handmatige_herkansing` in `inname.foutherstel`: Met één handeling een nieuwe poging starten voor de wachtrij.
- **Aantal herkansingen instellen** (3000-boek 2045) — Aantal herkansingen instellen — gebouwd als `aantal_herkansingen_instellen` in `inname.foutherstel`: Per productie instellen hoe vaak een bestand opnieuw mag worden geprobeerd.
- **Overslaan en doorgaan** (3000-boek 2046) — Overslaan en doorgaan — gebouwd als `overslaan_en_doorgaan` in `inname.foutherstel`: Een blijvend probleembestand overslaan zodat de rest doorloopt.
- **Gedeeltelijke inname hervatten** (3000-boek 2048) — Gedeeltelijke inname hervatten — gebouwd als `gedeeltelijke_inname_hervatten` in `inname.foutherstel`: Een halverwege gestopte inname hervatten zonder alles opnieuw te kopiëren.
- **Foutbestand apart zetten** (3000-boek 2049) — Foutbestand apart zetten — gebouwd als `foutbestand_apart_zetten` in `inname.foutherstel`: Een onleesbaar bestand in een aparte map zetten, met een notitie erbij.
- **Herkansingslogboek bekijken** (3000-boek 2050) — Herkansingslogboek bekijken — gebouwd als `herkansingslogboek` in `inname.foutherstel`: Het logboek van herkansingen bekijken.
- **Kaart opnieuw inlezen** (3000-boek 2052) — Kaart opnieuw inlezen — gebouwd als `kaart_opnieuw_inlezen` in `inname.foutherstel`: Een volledige nieuwe leespoging van de kaart.
- **Nieuwe poging vanaf begin** (3000-boek 2053) — Nieuwe poging vanaf begin — gebouwd als `nieuwe_poging_vanaf_begin` in `inname.foutherstel`: Een inname volledig opnieuw starten als de eerste poging onbetrouwbaar bleek.
- **Blijvende fouten markeren** (3000-boek 2054) — Blijvende fouten markeren — gebouwd als `blijvende_fouten_markeren` in `inname.foutherstel`: Bestanden die ook na meerdere pogingen niet lukken definitief markeren.
- **Foutmelding met stappenplan** (3000-boek 2055) — Foutmelding met stappenplan — gebouwd als `foutmelding_met_stappenplan` in `inname.foutherstel`: Bij een hardnekkige fout een kort stappenplan tonen.
- **Terugval naar vorige versie** (3000-boek 2056) — Terugval naar vorige versie — gebouwd als `terugval_naar_vorige_versie` in `inname.foutherstel`: Met één klik terug naar de vorige lezer of instelling.
- **Herstelrapport per draaidag** (3000-boek 2057) — Herstelrapport per draaidag — gebouwd als `herstelrapport_per_draaidag` in `inname.foutherstel`: Een overzicht per draaidag van alle fouten, herkansingen en resultaten.
- **Automatische pauze bij fouten** (3000-boek 2058) — Automatische pauze bij fouten — gebouwd als `automatische_pauze_bij_fouten` in `inname.foutherstel`: Automatisch pauzeren bij veel fouten op rij om schade aan de kaart te voorkomen.
- **Controle na herstel** (3000-boek 2059) — Controle na herstel — gebouwd als `controle_na_herstel` in `inname.foutherstel`: Na een herstelactie het bestand opnieuw volledig verifiëren.
- **Schrijfbeveiliging activeren** (3000-boek 2061) — Schrijfbeveiliging activeren — gebouwd als `activeer_schrijfbeveiliging` in `inname.kaartveiligheid`: Zet de kaart na inname op alleen-lezen en stel vast of dat gelukt is.
- **Beveiligingsschakelaar bewaken** (3000-boek 2062) — Beveiligingsschakelaar bewaken — gebouwd als `bewaak_beveiligingsschakelaar` in `inname.kaartveiligheid`: Controleer of de schrijfbeveiligingsschakelaar goed staat vóór de inname.
- **Schrijven naar kaart blokkeren** (3000-boek 2063) — Schrijven naar kaart blokkeren — gebouwd als `blokkeer_schrijven_naar_bron` in `inname.kaartveiligheid`: Voorkom elke schrijfactie naar de bronkaart tijdens en na de inname.
- **Kaart na inname vergrendelen** (3000-boek 2064) — Kaart na inname vergrendelen — gebouwd als `vergrendel_kaart` in `inname.kaartveiligheid`: Vergrendel de kaart softwarematig tot de operator hem vrijgeeft.
- **Waarschuwen bij schrijfpoging** (3000-boek 2065) — Waarschuwen bij schrijfpoging — gebouwd als `waarschuw_bij_schrijfpoging` in `inname.kaartveiligheid`: Log elke schrijfpoging naar een bronkaart en wijs hem af.
- **Kaart veilig uitwerpen** (3000-boek 2066) — Kaart veilig uitwerpen — gebouwd als `veilig_uitwerpen` in `inname.kaartveiligheid`: Werp de kaart in één handeling veilig uit zonder dataverlies.
- **Schrijfbeveiliging per kaarttype** (3000-boek 2067) — Schrijfbeveiliging per kaarttype — gebouwd als `schrijfbeveiliging_per_type` in `inname.kaartveiligheid`: Stel per kaarttype in of schrijfbeveiliging standaard aan of uit staat.
- **Vergrendeling opheffen met reden** (3000-boek 2068) — Vergrendeling opheffen met reden — gebouwd als `ophef_vergrendeling` in `inname.kaartveiligheid`: Hef de kaartvergrendeling op; dat vraagt een reden en een bevoegde rol.
- **Beschermde bronkaart markeren** (3000-boek 2069) — Beschermde bronkaart markeren — gebouwd als `markeer_beschermde_bronkaart` in `inname.kaartveiligheid`: Geef een bronkaart een duidelijke status zodat hij niet als werkmedium dient.
- **Kaartformattering voorkomen** (3000-boek 2070) — Kaartformattering voorkomen — gebouwd als `voorkom_formattering` in `inname.kaartveiligheid`: Weiger een formatteringsopdracht op een kaart met nog niet eerder ingenomen materiaal.
- **Formatteren pas na bevestiging** (3000-boek 2071) — Formatteren pas na bevestiging — gebouwd als `formatteren_na_bevestiging` in `inname.kaartveiligheid`: Sta formatteren pas toe als inname én controle volledig zijn afgerond.
- **Formatteerbeveiliging per rol** (3000-boek 2072) — Formatteerbeveiliging per rol — gebouwd als `formatteerbeveiliging_per_rol` in `inname.kaartveiligheid`: Alleen beheerders mogen formatteren; operators kunnen het niet per ongeluk.
- **Waarschuwing bij wissen** (3000-boek 2073) — Waarschuwing bij wissen — gebouwd als `waarschuwing_bij_wissen` in `inname.kaartveiligheid`: Extra bevestiging bij wissen met het aantal nog niet veiliggestelde bestanden.
- **Schrijfbeveiliging noteren** (3000-boek 2074) — Schrijfbeveiliging noteren — gebouwd als `noteer_schrijfbeveiliging` in `inname.kaartveiligheid`: Leg de status van de schrijfbeveiliging per kaart in het logboek vast.
- **Kaart terug naar vrijgave** (3000-boek 2075) — Kaart terug naar vrijgave — gebouwd als `kaart_terug_naar_vrijgave` in `inname.kaartveiligheid`: Een vergrendelde kaart gaat pas terug naar de set na goedkeuring.
- **Bron intact verklaren** (3000-boek 2076) — Bron intact verklaren — gebouwd als `verklaar_bron_intact` in `inname.kaartveiligheid`: Verklaar dat de bronkaart ongewijzigd is gebleven, als bewijs bij de levering.
- **Beveiliging bij wisselen** (3000-boek 2077) — Beveiliging bij wisselen — gebouwd als `beveiliging_bij_wisselen` in `inname.kaartveiligheid`: Bij het wisselen van kaarten blijft de schrijfbeveiliging actief tot de nieuwe klaar is.
- **Vergrendeling bij volle kaart** (3000-boek 2078) — Vergrendeling bij volle kaart — gebouwd als `vergrendel_bij_volle_kaart` in `inname.kaartveiligheid`: Vergrendel een volle kaart automatisch om oud materiaal niet te overschrijven.
- **Onbedoeld wissen ongedaan** (3000-boek 2079) — Onbedoeld wissen ongedaan — gebouwd als `onbedoeld_wissen_ongedaan` in `inname.kaartveiligheid`: Een kort venster waarin een onbedoelde wisactie nog teruggedraaid kan worden.
- **Schrijfbeveiliging bij export** (3000-boek 2080) — Schrijfbeveiliging bij export — gebouwd als `schrijfbeveiliging_bij_export` in `inname.kaartveiligheid`: Tijdens het exporteren blijft de bronkaart schrijfbeveiligd.
- **Gebruikersnaam in logboek** (3000-boek 2082) — Gebruikersnaam in logboek — gebouwd als `gebruikersnaam_in_logboek` in `applicatie.audittrail`: Leg vast wie de handeling deed, met rol en machinenaam erbij.
- **Onveranderlijk logboek server** (3000-boek 2083) — Onveranderlijk logboek server — gebouwd als `onveranderlijk_logboek_server` in `applicatie.audittrail`: Schrijf de regel direct naar een externe server, lokaal niet te wijzigen.
- **Logboek per draaidag** (3000-boek 2084) — Logboek per draaidag — gebouwd als `logboek_per_draaidag` in `applicatie.audittrail`: Groepeer het logboek per draaidag en bewaar de dagen apart.
- **Filteren op gebeurtenis** (3000-boek 2085) — Filteren op gebeurtenis — gebouwd als `filteren_op_gebeurtenis` in `applicatie.audittrail`: Filter het logboek op gebeurtenistype, gebruiker, kaart of tijdvak.
- **Logboek doorzoeken** (3000-boek 2086) — Logboek doorzoeken — gebouwd als `logboek_doorzoeken` in `applicatie.audittrail`: Doorzoek het hele logboek op bestandsnaam, kaartnummer of tijdstip.
- **Logboek exporteren CSV** (3000-boek 2087) — Logboek exporteren CSV — gebouwd als `logboek_exporteren_csv` in `applicatie.audittrail`: Exporteer het logboek als CSV voor de eigen administratie.
- **Auditspoor van inname** (3000-boek 2088) — Auditspoor van inname — gebouwd als `auditspoor_van_inname` in `applicatie.audittrail`: Stel het volledige auditspoor van één inname samen voor een controle.
- **Logboek bij de levering** (3000-boek 2089) — Logboek bij de levering — gebouwd als `logboek_bij_levering` in `applicatie.audittrail`: Voeg een logboek als bijlage bij de levering, zodat de klant de herkomst nagaat.
- **Instellingenwijzigingen loggen** (3000-boek 2090) — Instellingenwijzigingen loggen — gebouwd als `instellingenwijziging_loggen` in `applicatie.audittrail`: Leg elke wijziging van een instelling vast met de oude en de nieuwe waarde.
- **Verwijderingen vastleggen** (3000-boek 2091) — Verwijderingen vastleggen — gebouwd als `verwijdering_vastleggen` in `applicatie.audittrail`: Leg het verwijderen van een bestand vast, ook via een andere route.
- **Aanmeldpogingen registreren** (3000-boek 2092) — Aanmeldpogingen registreren — gebouwd als `aanmeldpoging_registreren` in `applicatie.audittrail`: Leg geslaagde en mislukte aanmeldpogingen apart en extra beveiligd vast.
- **Logboek externe server** (3000-boek 2093) — Logboek externe server — gebouwd als `logboek_externe_server` in `applicatie.audittrail`: Stuur een tweede kopie van het logboek naar een externe logserver.
- **Chain of custody in logboek** (3000-boek 2094) — Chain of custody in logboek — gebouwd als `chain_of_custody` in `applicatie.audittrail`: Bouw de keten van bewaring van één kaart stap voor stap op.
- **Grafische tijdlijn van dag** (3000-boek 2096) — Grafische tijdlijn van dag — gebouwd als `tijdlijn_van_dag` in `applicatie.audittrail`: Geef een visuele tijdlijn van een draaidag in chronologische volgorde.
- **Logboekbewaring instellen** (3000-boek 2097) — Logboekbewaring instellen — gebouwd als `logboekbewaring_instellen` in `applicatie.audittrail`: Stel per productie in hoe lang het logboek bewaard blijft.
- **Melding bij logprobleem** (3000-boek 2099) — Melding bij logprobleem — gebouwd als `melding_bij_logprobleem` in `applicatie.audittrail`: Waarschuw direct als het wegschrijven van het logboek hapert.
- **Controlesom van logboek** (3000-boek 2100) — Controlesom van logboek — gebouwd als `controlesom_van_logboek` in `applicatie.audittrail`: Geef het logboek een eigen controlesom om later wijzigingen op te merken.
- **Dagrapport van de ingest** (3000-boek 2581) — Dagrapport van de ingest — gebouwd als `dagrapport_van_de_ingest` in `applicatie.dagrapportage`: Aan het einde van de dag wordt automatisch een rapport gemaakt van alles wat er is ingenomen.
- **Weekoverzicht per klant** (3000-boek 2582) — Weekoverzicht per klant — gebouwd als `weekoverzicht_per_klant` in `applicatie.dagrapportage`: Per klant wordt een weekoverzicht gemaakt met de geleverde draaidagen en de hoeveelheid materiaal.
- **Maandrapport opstellen** (3000-boek 2583) — Maandrapport opstellen — gebouwd als `maandrapport_opstellen` in `applicatie.dagrapportage`: Aan het einde van de maand wordt een overzichtsrapport gemaakt met de belangrijkste cijfers.
- **Rapportuna per draaidag** (3000-boek 2584) — Rapportuna per draaidag — gebouwd als `rapporttijdstip_instellen` in `applicatie.dagrapportage`: Het moment waarop het dagrapport automatisch wordt gemaakt is per productie in te stellen.
- **Export van het dagrapport** (3000-boek 2585) — Export van het dagrapport — gebouwd als `exporteer_dagrapport` in `applicatie.dagrapportage`: Het dagrapport is te exporteren en direct naar de leiding of klant te sturen.
- **Bestandsstatistieken per dag** (3000-boek 2589) — Bestandsstatistieken per dag — gebouwd als `bestandsstatistieken_per_dag` in `applicatie.dagrapportage`: Per dag wordt getoond hoeveel bestanden, van welk formaat en welke omvang er binnenkwamen.
- **Foutstatistieken per week** (3000-boek 2590) — Foutstatistieken per week — gebouwd als `foutstatistieken_per_week` in `applicatie.dagrapportage`: Per week wordt bijgehouden welke fouten en waarschuwingen er waren, zodat patronen opvallen.
- **Rapportage naar de leiding** (3000-boek 2592) — Rapportage naar de leiding — gebouwd als `rapportage_naar_de_leiding` in `applicatie.dagrapportage`: De leiding ontvangt een beknopt overzicht met de belangrijkste gebeurtenissen en cijfers.
- **Grafiek van de week** (3000-boek 2593) — Grafiek van de week — gebouwd als `grafiek_van_de_week` in `applicatie.dagrapportage`: Een eenvoudige grafiek vat de week samen, zodat trends in één oogopslag te zien zijn.
- **Automatisch dagverslag** (3000-boek 2594) — Automatisch dagverslag — gebouwd als `automatisch_dagverslag` in `applicatie.dagrapportage`: Zonder handwerk wordt aan het einde van elke draaidag een kort verslag opgesteld.
- **Klantvriendelijk weekrapport** (3000-boek 2597) — Klantvriendelijk weekrapport — gebouwd als `klantvriendelijk_weekrapport` in `applicatie.dagrapportage`: Het weekrapport voor de klant is begrijpelijk geschreven en bevat alleen wat de klant aangaat.
- **Rapportage op vaste tijden** (3000-boek 2598) — Rapportage op vaste tijden — gebouwd als `rapportage_op_vaste_tijden` in `applicatie.dagrapportage`: Je kunt instellen op welke vaste tijden de rapporten automatisch worden gemaakt en verstuurd.
- **Vergelijk dag met dag** (3000-boek 2599) — Vergelijk dag met dag — gebouwd als `vergelijk_dag_met_dag` in `applicatie.dagrapportage`: De cijfers van twee dagen worden naast elkaar gezet, zodat afwijkingen direct opvallen.
- **Jaaroverzicht van opdrachten** (3000-boek 2600) — Jaaroverzicht van opdrachten — gebouwd als `jaaroverzicht_van_opdrachten` in `applicatie.dagrapportage`: Een jaaroverzicht toont alle opdrachten en hun omvang, handig voor de planning van volgend jaar.
- **Storingsticket per kaart** (3000-boek 2601) — Storingsticket per kaart — gebouwd als `storingsticket_per_kaart` in `applicatie.incidenten`: Bij een leesfout of hapering maakt de software direct een ticket aan met kaart, tijdstip en omschrijving.
- **Foutcode bij inname** (3000-boek 2602) — Foutcode bij inname — gebouwd als `foutcode_bij_inname` in `applicatie.incidenten`: Elke afwijking krijgt een vaste code met uitleg, zodat support of de dienstdoende persoon meteen weet wat er speelt.
- **Escalatieladder bij storing** (3000-boek 2603) — Escalatieladder bij storing — gebouwd als `escalatieladder_bij_storing` in `applicatie.incidenten`: Een storing wordt na een instelbare tijd automatisch doorgeschoven naar de volgende verantwoordelijke persoon.
- **Incidenttijdlijn opbouwen** (3000-boek 2604) — Incidenttijdlijn opbouwen — gebouwd als `incidenttijdlijn_opbouwen` in `applicatie.incidenten`: Alle gebeurtenissen rond een storing worden op een tijdlijn gezet van eerste melding tot oplossing.
- **Schijffout doorgeven** (3000-boek 2606) — Schijffout doorgeven — gebouwd als `schijffout_doorgeven` in `applicatie.incidenten`: Een schrijffout of slechte sector op een SSD wordt als incident gelogd met het betrokken bestand erbij.
- **Stroomuitval herstartlog** (3000-boek 2607) — Stroomuitval herstartlog — gebouwd als `stroomuitval_herstartlog` in `applicatie.incidenten`: Na een stroomonderbreking legt de software vast waar de ingest stond en hoe die is hervat.
- **Netwerkstoring melden** (3000-boek 2608) — Netwerkstoring melden — gebouwd als `netwerkstoring_melden` in `applicatie.incidenten`: Een onbereikbare server of afgebroken verbinding wordt als apart incident geregistreerd met de duur.
- **Storingen ordenen op soort** (3000-boek 2609) — Storingen ordenen op soort — gebouwd als `storingen_ordenen_op_soort` in `applicatie.incidenten`: Incidenten worden ingedeeld in kaartlezer, schijf, netwerk en software, zodat patronen zichtbaar worden.
- **Ernstniveau per incident** (3000-boek 2610) — Ernstniveau per incident — gebouwd als `ernstniveau_per_incident` in `applicatie.incidenten`: Elk incident krijgt een niveau van hinderlijk tot kritiek, zodat de belangrijkste gevallen bovenaan staan.
- **Herstelactie vastleggen** (3000-boek 2611) — Herstelactie vastleggen — gebouwd als `herstelactie_vastleggen` in `applicatie.incidenten`: Wat er is gedaan om een storing op te lossen wordt als notitie aan het incident toegevoegd.
- **Reproduceerstappen bewaren** (3000-boek 2612) — Reproduceerstappen bewaren — gebouwd als `reproduceerstappen_bewaren` in `applicatie.incidenten`: Bij een terugkerend probleem worden de stappen om het te reproduceren bijgehouden voor de volgende keer.
- **Storingsmelding per bericht** (3000-boek 2613) — Storingsmelding per bericht — gebouwd als `storingsmelding_per_bericht` in `applicatie.incidenten`: Een kritieke storing gaat direct als bericht naar de dienstdoende persoon in plaats van alleen op het scherm.
- **Dashboard voor incidenten** (3000-boek 2614) — Dashboard voor incidenten — gebouwd als `dashboard_voor_incidenten` in `applicatie.incidenten`: Eén overzicht met alle openstaande en afgehandelde storingen per machine en per dag.
- **Onderhoudsmelding koppelen** (3000-boek 2616) — Onderhoudsmelding koppelen — gebouwd als `onderhoudsmelding_koppelen` in `applicatie.incidenten`: Een storing die om onderhoud vraagt wordt aan een onderhoudsmelding gekoppeld in plaats van los gelaten.
- **Storingsrapport genereren** (3000-boek 2618) — Storingsrapport genereren — gebouwd als `storingsrapport_genereren` in `applicatie.incidenten`: Alle incidenten van een periode komen in één deelbaar rapport met oorzaak en oplossing.
- **Handmatige storingsnotitie** (3000-boek 2619) — Handmatige storingsnotitie — gebouwd als `handmatige_storingsnotitie` in `applicatie.incidenten`: Een operator kan zelf een incident vastleggen dat de software niet automatisch ziet.
- **Storingshistorie per machine** (3000-boek 2620) — Storingshistorie per machine — gebouwd als `storingshistorie_per_machine` in `applicatie.incidenten`: Per werkstation is te zien welke storingen zich eerder voordeden en hoe vaak.
- **Proxyresolutie kiezen** (3000-boek 2661) — Proxyresolutie kiezen — gebouwd als `proxyresolutie_kiezen` in `inname.preview_proxies`: Per productie is in te stellen op welke resolutie en kwaliteit de proxy's worden gemaakt.
- **Halve resolutie preview** (3000-boek 2662) — Halve resolutie preview — gebouwd als `halve_resolutie_preview` in `inname.preview_proxies`: Een lichte voorvertoning op halve resolutie maakt snel door de opnames bladeren mogelijk.
- **Snelle scrubproxy** (3000-boek 2663) — Snelle scrubproxy — gebouwd als `snelle_scrubproxy` in `inname.preview_proxies`: Een extra lichte proxy zodat vlot spoelen en zoeken in een lange draaidag soepel blijft.
- **Preview zonder omzetten** (3000-boek 2664) — Preview zonder omzetten — gebouwd als `preview_zonder_omzetten` in `inname.preview_proxies`: Waar het kan wordt het origineel direct afgespeeld, zonder eerst een proxy te hoeven maken.
- **Meerdere proxyformaten** (3000-boek 2665) — Meerdere proxyformaten — gebouwd als `meerdere_proxyformaten` in `inname.preview_proxies`: Naast één standaardproxy zijn ook zwaardere en lichtere varianten beschikbaar per gebruik.
- **Proxy naar de cloud zetten** (3000-boek 2666) — Proxy naar de cloud zetten — gebouwd als `proxy_naar_cloud` in `inname.preview_proxies`: De lichte bestanden gaan naar een cloudlocatie terwijl de originelen lokaal blijven.
- **Watermerk op de preview** (3000-boek 2668) — Watermerk op de preview — gebouwd als `watermerk_op_preview` in `inname.preview_proxies`: Het reviewmateriaal krijgt een zichtbaar merkteken om doorsturen tegen te gaan.
- **Preview op een tablet** (3000-boek 2669) — Preview op een tablet — gebouwd als `preview_op_tablet` in `inname.preview_proxies`: De voorvertoning is prettig te bekijken op een tablet of telefoon, ook op de set.
- **Proxies per scène** (3000-boek 2670) — Proxies per scène — gebouwd als `proxies_per_scene` in `inname.preview_proxies`: Proxies worden per scène gegroepeerd zodat je per opnameonderdeel kunt terugkijken.
- **Lichte montageversie** (3000-boek 2671) — Lichte montageversie — gebouwd als `lichte_montageversie` in `inname.preview_proxies`: Een direct te monteren lichte versie van het materiaal voor een eerste ruwe cut.
- **Proxycache beheren** (3000-boek 2672) — Proxycache beheren — gebouwd als `proxycache_beheren` in `inname.preview_proxies`: De software houdt bij hoeveel ruimte de proxy's innemen en ruimt oude exemplaren op.
- **Tijdcode in de preview** (3000-boek 2673) — Tijdcode in de preview — gebouwd als `tijdcode_in_preview` in `inname.preview_proxies`: In de voorvertoning zijn tijdcode en clipnaam zichtbaar voor snelle verwijzing.
- **Voorvertoning op de set** (3000-boek 2674) — Voorvertoning op de set — gebouwd als `voorvertoning_op_de_set` in `inname.preview_proxies`: Het resultaat van de ingest is al op de set te bekijken zonder naar de montagekamer te gaan.
- **Proxy opruimen na montage** (3000-boek 2678) — Proxy opruimen na montage — gebouwd als `proxy_opruimen_na_montage` in `inname.preview_proxies`: Na afronding van de montage kunnen de zware proxy's volgens beleid worden verwijderd.
- **Referentiepreview delen** (3000-boek 2679) — Referentiepreview delen — gebouwd als `referentiepreview_delen` in `inname.preview_proxies`: Een vaste referentieversie van de preview is te delen met de klant of de eindregie.
- **Materiaal van derden innemen** (3000-boek 2861) — Materiaal van derden innemen — gebouwd als `materiaal_van_derden_innemen` in `applicatie.materiaal_derden`: Neem kaarten en schijven van andere bedrijven of freelancers op dezelfde zorgvuldige manier in als het eigen materiaal.
- **Externe levering registreren** (3000-boek 2862) — Externe levering registreren — gebouwd als `externe_levering_registreren` in `applicatie.materiaal_derden`: Leg vast wie welk materiaal heeft geleverd, wanneer het binnenkwam en met welke afspraken, zodat de herkomst altijd terug te vinden is.
- **Kaart van een ander bedrijf** (3000-boek 2863) — Kaart van een ander bedrijf — gebouwd als `kaart_van_ander_bedrijf_lezen` in `applicatie.materiaal_derden`: Lees kaarten van een ander merk of formaat in zonder dat de operator eerst hoeft uit te zoeken hoe ze in elkaar zitten.
- **Droneleverancier-materiaal innemen** (3000-boek 2864) — Droneleverancier-materiaal innemen — gebouwd als `droneleverancier_materiaal_innemen` in `applicatie.materiaal_derden`: Verwerk het materiaal dat een droneleverancier aanlevert, met de afwijkende mapstructuur en bestandsnamen die daarbij horen.
- **Onbekende camera behandelen** (3000-boek 2866) — Onbekende camera behandelen — gebouwd als `onbekende_camera_behandelen` in `applicatie.materiaal_derden`: Herken een camera die de software nog niet kent en leid de mapstructuur zelf af, zodat nieuw materiaal niet blijft liggen.
- **Externe harde schijf innemen** (3000-boek 2867) — Externe harde schijf innemen — gebouwd als `externe_harde_schijf_innemen` in `applicatie.materiaal_derden`: Neem een losse externe schijf van een derde veilig in, met dezelfde controles en hetzelfde bewijs als bij een eigen kaart.
- **USB-stick verwerken** (3000-boek 2868) — USB-stick verwerken — gebouwd als `usb_stick_verwerken` in `applicatie.materiaal_derden`: Verwerk kleine leveringen via een usb-stick, met een aparte controle omdat zulke sticks vaker onvolledig of beschadigd zijn.
- **Materiaal van een tweede unit** (3000-boek 2870) — Materiaal van een tweede unit — gebouwd als `materiaal_van_tweede_unit_samenvoegen` in `applicatie.materiaal_derden`: Voeg het materiaal van een tweede opname-eenheid samen met het eigen werk, zodat de productie weer één geheel wordt.
- **Verplichte leveringscheck** (3000-boek 2872) — Verplichte leveringscheck — gebouwd als `verplichte_leveringscheck` in `applicatie.materiaal_derden`: Controleer een externe levering op volledigheid en leesbaarheid voordat het materiaal de eigen opslag in mag.
- **Bronherkomst vastleggen** (3000-boek 2873) — Bronherkomst vastleggen — gebouwd als `bronherkomst_vastleggen` in `applicatie.materiaal_derden`: Leg per bestand vast van welke bron het komt, zodat later altijd te herleiden is welk materiaal bij wie vandaan kwam.
- **Leveringsbewijs genereren** (3000-boek 2874) — Leveringsbewijs genereren — gebouwd als `leveringsbewijs_genereren` in `applicatie.materiaal_derden`: Maak automatisch een bewijs van ontvangst voor de leverancier, met tijdstip, omvang en een controlesom per bestand.
- **Externe bestanden hernoemen** (3000-boek 2875) — Externe bestanden hernoemen — gebouwd als `externe_bestanden_hernoemen` in `applicatie.materiaal_derden`: Hernoem aangeleverde bestanden volgens de eigen conventie, terwijl de oorspronkelijke naam bewaard blijft voor de herkomst.
- **Materiaal quarantaine plaatsen** (3000-boek 2876) — Materiaal quarantaine plaatsen — gebouwd als `materiaal_in_quarantaine_plaatsen` in `applicatie.materiaal_derden`: Zet verdacht of onvolledig materiaal apart in een quarantainemap, zodat het niet per ongeluk in de productie belandt.
- **Onbekende codec accepteren** (3000-boek 2877) — Onbekende codec accepteren — gebouwd als `onbekende_codec_accepteren` in `applicatie.materiaal_derden`: Toon welk bestandsformaat een levering gebruikt en of de eigen software het kan lezen, voordat er iets wordt weggegooid.
- **Leveringsafwijking melden** (3000-boek 2878) — Leveringsafwijking melden — gebouwd als `leveringsafwijking_melden` in `applicatie.materiaal_derden`: Meld het wanneer een levering afwijkt van wat is afgesproken, zoals een ontbrekende kaart of een ander formaat dan verwacht.
- **Vertrouwde leverancierslijst** (3000-boek 2879) — Vertrouwde leverancierslijst — gebouwd als `vertrouwde_leveranciers` in `applicatie.materiaal_derden`: Houd een lijst bij van leveranciers waarvan materiaal zonder extra controle kan worden aangenomen, met de mogelijkheid die aan te passen.
- **Materiaal van derden archiveren** (3000-boek 2880) — Materiaal van derden archiveren — gebouwd als `materiaal_van_derden_archiveren` in `applicatie.materiaal_derden`: Archiveer extern materiaal samen met het eigen werk, maar met een aparte markering zodat de herkomst bewaard blijft.
- **Diagnosepakket maken** (3000-boek 2941) — Diagnosepakket maken — gebouwd als `diagnosepakket_maken` in `applicatie.diagnose`: Verzamel in één handeling alle relevante logboeken, instellingen en statusgegevens tot een pakket dat naar de support kan worden gestuurd.
- **Logboeken downloaden** (3000-boek 2942) — Logboeken downloaden — gebouwd als `logboeken_downloaden` in `applicatie.diagnose`: Laat de technische logboeken van de software downloaden, zodat een probleem buiten de set kan worden onderzocht.
- **Foutcode opzoeken** (3000-boek 2943) — Foutcode opzoeken — gebouwd als `foutcode_opzoeken` in `applicatie.diagnose`: Zoek een foutcode direct op in een ingebouwde lijst met uitleg en een mogelijke oplossing erbij.
- **Zelfdiagnose bij opstarten** (3000-boek 2948) — Zelfdiagnose bij opstarten — gebouwd als `zelfdiagnose_bij_opstarten` in `applicatie.diagnose`: Controleer bij het opstarten automatisch of schijven, netwerk en rechten in orde zijn en meld wat er ontbreekt.
- **Schijfdiagnose starten** (3000-boek 2950) — Schijfdiagnose starten — gebouwd als `schijfdiagnose_starten` in `applicatie.diagnose`: Lees de gezondheid van de schijven uit en toon bijtijds of een schijf zwak begint te worden.
- **Prestatieprofiel meten** (3000-boek 2951) — Prestatieprofiel meten — gebouwd als `prestatieprofiel_meten` in `applicatie.diagnose`: Meet hoe snel kaarten en schijven werken en leg vast waar de doorvoer wordt beperkt tijdens trage innames.
- **Fout reproduceren** (3000-boek 2952) — Fout reproduceren — gebouwd als `fout_reproduceren` in `applicatie.diagnose`: Herhaal een eerdere handeling stap voor stap met dezelfde invoer om te zien of dezelfde fout terugkomt.
- **Interne statuspagina** (3000-boek 2953) — Interne statuspagina — gebouwd als `interne_statuspagina` in `applicatie.diagnose`: Toon op één pagina de actuele toestand van het systeem, van schijven en netwerk tot de wachtrijen en de laatste fouten.
- **Onderhoudsmodus inschakelen** (3000-boek 2954) — Onderhoudsmodus inschakelen — gebouwd als `onderhoudsmodus_inschakelen` in `applicatie.diagnose`: Zet de software in onderhoudsmodus zodat er veilig reparaties en controles kunnen plaatsvinden zonder dat iemand midden in een ingest belandt.
- **Veilige modus starten** (3000-boek 2955) — Veilige modus starten — gebouwd als `veilige_modus_starten` in `applicatie.diagnose`: Start de software met alleen de basisvoorzieningen, om te bepalen of een probleem door een instelling of een uitbreiding komt.
- **Supportticket aanmaken** (3000-boek 2957) — Supportticket aanmaken — gebouwd als `supportticket_aanmaken` in `applicatie.diagnose`: Maak vanuit de software een supportticket aan, met het diagnosepakket en een korte omschrijving eraan gekoppeld.
- **Terugkerende fout herkennen** (3000-boek 2958) — Terugkerende fout herkennen — gebouwd als `terugkerende_fout_herkennen` in `applicatie.diagnose`: Herken een fout die al eerder is gemeld en toon wat er toen aan de hand was en of de oplossing nog geldt.
- **Ingebouwde uitleg** (3000-boek 2961) — Ingebouwde uitleg — gebouwd als `ingebouwde_uitleg` in `applicatie.documentatie`: Geef bij elk scherm en elke knop een korte uitleg die met één klik op te roepen is, zodat niemand naar een apart boekwerk hoeft te zoeken.
- **Interactieve rondleiding** (3000-boek 2962) — Interactieve rondleiding — gebouwd als `interactieve_rondleiding` in `applicatie.documentatie`: Leid een nieuwe gebruiker stap voor stap door de belangrijkste handelingen heen, met aanwijzingen op het scherm zelf.
- **Video-uitleg per taak** (3000-boek 2963) — Video-uitleg per taak — gebouwd als `video_uitleg` in `applicatie.documentatie`: Koppel aan elke veelvoorkomende taak een korte videouitleg, zodat de uitleg altijd op de juiste plek klaarstaat.
- **Overzicht van sneltoetsen** (3000-boek 2964) — Overzicht van sneltoetsen — gebouwd als `overzicht_sneltoetsen` in `applicatie.documentatie`: Toon een overzicht van alle sneltoetsen, zodat een ervaren operator sneller kan werken zonder in menu's te zoeken.
- **Oefenmodus zonder camera** (3000-boek 2965) — Oefenmodus zonder camera — gebouwd als `oefenmodus` in `applicatie.documentatie`: Laat een nieuwe medewerker de ingest oefenen met voorbeeldmateriaal, zodat fouten tijdens de opleiding geen echte kaarten raken.
- **Cursus voor nieuwe medewerkers** (3000-boek 2966) — Cursus voor nieuwe medewerkers — gebouwd als `cursus_nieuwe_medewerkers` in `applicatie.documentatie`: Bied een vaste cursusreeks aan voor mensen die nieuw in het team beginnen, met een duidelijke volgorde en afronding.
- **Kennisbank in de software** (3000-boek 2967) — Kennisbank in de software — gebouwd als `kennisbank` in `applicatie.documentatie`: Bouw een doorzoekbare kennisbank in de software zelf, met uitleg, tips en oplossingen voor bekende situaties.
- **Vragenbank in de software** (3000-boek 2968) — Vragenbank in de software — gebouwd als `vragenbank` in `applicatie.documentatie`: Verzamel de meest gestelde vragen met antwoorden op één plek, zodat steeds terugkerende vragen niet telkens opnieuw worden gesteld.
- **Handleiding genereren** (3000-boek 2969) — Handleiding genereren — gebouwd als `handleiding_genereren` in `applicatie.documentatie`: Maak automatisch een handleiding op basis van de instellingen en sjablonen van de eigen machine, zodat die precies op de eigen werkwijze past.
- **Documentatie per versie** (3000-boek 2970) — Documentatie per versie — gebouwd als `documentatie_per_versie` in `applicatie.documentatie`: Houd de uitleg per softwareversie bij, zodat een gebruiker altijd de documentatie ziet die bij zijn versie hoort.
- **Kleine tips bij het opstarten** (3000-boek 2971) — Kleine tips bij het opstarten — gebouwd als `starttip` in `applicatie.documentatie`: Toon bij het opstarten af en toe een korte tip over een handigheid, zodat gebruikers gaandeweg meer van de software leren gebruiken.
- **Nieuwe functies uitgelicht** (3000-boek 2972) — Nieuwe functies uitgelicht — gebouwd als `nieuwe_functies` in `applicatie.documentatie`: Zet na een update kort op een rij wat er nieuw is en hoe het gebruikt wordt, zodat nieuwe functies niet ongemerkt blijven liggen.
- **Toets na de opleiding** (3000-boek 2973) — Toets na de opleiding — gebouwd als `toets_na_opleiding` in `applicatie.documentatie`: Laat een nieuwe gebruiker een korte praktijktest afleggen en leg de uitslag vast, zodat duidelijk is of hij zelfstandig verder kan.
- **Oefendraaidag naspelen** (3000-boek 2974) — Oefendraaidag naspelen — gebouwd als `oefendraaidag` in `applicatie.documentatie`: Speel een echte draaidag na in de oefenmodus, inclusief tegenslagen, zodat een nieuwe operator leert hoe hij dan moet handelen.
- **Naslagwerk op de telefoon** (3000-boek 2975) — Naslagwerk op de telefoon — gebouwd als `naslagwerk_telefoon` in `applicatie.documentatie`: Geef een compacte versie van de uitleg mee op de telefoon, zodat de operator op de set altijd iets kan opzoeken.
- **Scenariohulp bij storingen** (3000-boek 2976) — Scenariohulp bij storingen — gebouwd als `scenariohulp` in `applicatie.documentatie`: Bied stap-voor-stap-hulp bij veelvoorkomende storingen, zodat een operator zelf al een oplossing kan proberen voordat hij iemand belt.
- **Nieuwsbericht binnen de software** (3000-boek 2977) — Nieuwsbericht binnen de software — gebouwd als `nieuwsbericht` in `applicatie.documentatie`: Plaats een kort nieuwsbericht in de software met teamafspraken of aandachtspunten, zodat iedereen hetzelfde weet.
- **Helpfunctie doorzoeken** (3000-boek 2978) — Helpfunctie doorzoeken — gebouwd als `help_doorzoeken` in `applicatie.documentatie`: Laat de volledige uitleg en kennisbank in één keer doorzoeken, zodat een antwoord binnen enkele seconden te vinden is.
- **Kortere uitleg bij foutmelding** (3000-boek 2979) — Kortere uitleg bij foutmelding — gebouwd als `foutmelding_kort` in `applicatie.documentatie`: Toon bij een foutmelding een korte, begrijpelijke uitleg met de meest waarschijnlijke oplossing er direct bij.
- **Opleidingsvoortgang bijhouden** (3000-boek 2980) — Opleidingsvoortgang bijhouden — gebouwd als `opleidingsvoortgang` in `applicatie.documentatie`: Houd bij welke onderdelen van de opleiding iemand al heeft gedaan, zodat een teamleider de voortgang kan volgen.

## Gedeeltelijk af

- **Panavision** (500-boek 15) — Panavision: de software weet dat de DXL2 R3D schrijft (de RED-herkenning dekt dat materiaal) en dat de Millennium een filmcamera zonder kaart is, maar er is geen eigen kaartstructuur van Panavision om aan te herkennen; dat staat er ook zo bij
- **Ikegami** (500-boek 17) — Ikegami: de software weet dat de Editcam-camera's op een FieldPak schrijven (een eigen verwijderbare schijf) en niet op een gewone kaart, en zegt dat de houder of de camera zelf nodig is; er is geen standaard kaartstructuur om automatisch te herkennen
- **macOS Intel** (500-boek 124) — macOS Intel: de matrixregel staat er (rol, python, gegevensmap, kaartpad, padregels, scherm, advies en grens) maar deze machine is niet nagegaan. Op een Mac kun je materiaal verkennen, hashen en controleren; de opdrachtregel werkt met dezelfde vlaggen, dus een Mac kan de tweede kopie natrekken. Er is geen kant-en-klare Mac-versie: er moet een eigen Python zijn met tkinter. Het dashboard op een Mac is daarom voor verkennen bedoeld, niet voor het innemen zelf.
- **macOS Apple Silicon** (500-boek 125) — macOS Apple Silicon: de matrixregel staat er (rol, python, gegevensmap, kaartpad, padregels, scherm, advies en grens) maar deze machine is niet nagegaan. Hetzelfde als hierboven, maar met de snelle arm-processor: hashen van grote kaarten gaat op zo'n machine vlotter dan op een oude Intel-laptop. Sommige oudere gereedschappen met een Intel-only bouwsel vragen Rosetta; de opdrachtregel van deze software is zuivere Python en heeft dat niet nodig.
- **Docker-container** (500-boek 133) — Docker-container: de matrixregel staat er (rol, python, gegevensmap, kaartpad, padregels, scherm, advies en grens) maar deze machine is niet nagegaan. De opdrachtregel is één Python-programma zonder eigen systeemafhankelijkheden: dat loopt in een container met de kaart of de map erin gemonteerd. Het dashboard vraagt een scherm en de container is er nu nog niet: er zit geen Dockerfile in het project. Een container zonder de kaart erin is zinloos werk.
- **Raspberry Pi** (500-boek 137) — Raspberry Pi: de matrixregel staat er (rol, python, gegevensmap, kaartpad, padregels, scherm, advies en grens) maar deze machine is niet nagegaan. Op een Pi kun je materiaal laten hashen of een schijf laten leeghalen op een klein stroombudget; de opdrachtregel is zuivere Python. Er is geen arm-bouwsel van deze software: er moet een eigen Python met tkinter op. Het dashboard vraagt bovendien een scherm dat een Pi op een set zelden heeft.
- **Logo en huisstijl koppelen** (1000-boek 523) — Logo en huisstijl koppelen — het beeldmerk van de klant bij het project. Het opleverrapport kent al een rapport in klantstijl mét eigen logo (`klant/opleverrapport.rapport_klantstijl`, 250-boek 122), maar het koppelen van de huisstijl aan het project bij de inname zelf en het gebruik in titels is nog niet gebouwd.
- **Sony-menu instellingen** (1000-boek 686) — Sony-menu instellingen — vaste menu-instellingen per camera als profiel bewaren. Gebouwd als `ecosysteem_sony.bewaar_menuprofiel`, maar de volledige menustand staat niet in de mediabestanden: alleen gamma en beeldstijl komen uit het clip-XML, de rest moet worden aangeleverd.
- **Sony-sensorformaat labelen** (1000-boek 691) — Sony-sensorformaat labelen — volledig beeld en uitsneden op sensorformaat labelen. Gebouwd als `ecosysteem_sony.label_sensorformaat`: meet de opnamebreedte en -hoogte uit de kop, maar kan volledig beeld en uitsnede niet van elkaar onderscheiden zonder de sensorbreedte per model; dat staat in NOG_NA_TE_GAAN en wordt niet gegokt.
- **Sony-snelheid herkennen** (1000-boek 694) — Sony-snelheid herkennen — opnames in vertraging herkennen en als aparte groep houden. Gebouwd als `ecosysteem_sony.herken_vertraging`: leest de beeldfrequentie van de clip, maar of het S&Q-veld aanwezig is verschilt per model en firmware; ontbreekt het, dan wordt de vertraging niet vastgesteld in plaats van aangenomen.
- **Sony-updates signaleren** (1000-boek 697) — Sony-updates signaleren — beschikbare firmware-updates voor de gebruikte modellen melden. Gebouwd als `ecosysteem_sony.signaleer_updates`, maar Sony publiceert geen narekenbare tabel die hier vast te leggen is: zonder een zelf ingebrachte nieuwste-versietabel meldt de functie dat de vergelijking niet te maken is.
- **Sony-sleepprofiel** (1000-boek 698) — Sony-sleepprofiel — een vast uitleesprofiel per Sony-model versnelt het innemen. Gebouwd als `ecosysteem_sony.uitleesprofiel`: leidt het profiel bij voorkeur af uit de kaart zelf en dekt de gangbare reeksen; een onbekend model zonder kaart wordt niet vastgesteld.
- **Sony naar montage** (1000-boek 699) — Sony naar montage — bestanden direct in het montageprogramma van de klant inladen. Gebouwd als `ecosysteem_sony.sony_naar_montage`: levert de inlaadstappen per montageprogramma en de clipselectie, maar maakt geen AAF of EDL — dat doet het montageprogramma zelf.
- **Sony-archief** (1000-boek 700) — Sony-archief — Sony-opnames krijgen een vast archiefprofiel met bewaartermijn. Gebouwd als `ecosysteem_sony.sony_archiefprofiel`: het profiel staat er, maar een bewaartermijn is een afspraak met de klant en niet uit het materiaal te halen; zonder meegegeven termijn wordt dat gezegd.
- **Canon-menu profiel** (1000-boek 705) — Canon-menu profiel — vaste menu-instellingen bewaren. Gebouwd als `ecosysteem_canon.canon_menuprofiel`, maar Canon schrijft de menustand niet als narekenbaar patroon op de kaart: de functie werkt op een aangeleverd profiel en zegt dat.
- **Clog-opnames markeren** (1000-boek 706) — Clog-opnames markeren — Canon Log-opnames markeren voor kleurbehandeling. Gebouwd als `ecosysteem_canon.canon_clog` op het gammaveld (Log, Log 2, Log 3); de logcurve zelf staat niet als los merkteken in de bestandskop, dus zonder dat veld meldt de functie `onbekend`.
- **Canon-lichtmeting uitlezen** (1000-boek 708) — Canon-lichtmeting uitlezen — de lichtmeting uit de bestanden halen. Gebouwd als `ecosysteem_canon.canon_lichtmeting`, maar Canon schrijft die waarden niet als narekenbaar bytepatroon in de kop: de functie leest ze uit aangeleverde metadata en zegt het als ze ontbreken.
- **Objectiefgegevens** (1000-boek 709) — Objectiefgegevens — objectiefgegevens uit Canon-bestanden bewaren. Gebouwd als `ecosysteem_canon.canon_objectiefgegevens` op de aangeleverde clipinformatie; het veld staat niet op een gepubliceerde plek in de .crm/.mp4-kop.
- **Canon-firmware noteren** (1000-boek 710) — Canon-firmware noteren — de firmwareversie vastleggen. Gebouwd als `ecosysteem_canon.canon_firmware`, maar alleen leesbaar uit aangeleverde metadata; een versie wordt nooit geraden.
- **Canon-sensorformaat** (1000-boek 712) — Canon-sensorformaat — het sensorformaat labelen. Gebouwd als `ecosysteem_canon.canon_sensorformaat`: meet het opnameraster, maar volledig beeld tegenover uitsnede is zonder de sensorbreedte per model niet te beslissen; dat staat in NOG_NA_TE_GAAN.
- **Ruisbeoordeling** (1000-boek 715) — Ruisbeoordeling — de ruis bij hoge gevoeligheid beoordelen. Gebouwd als `ecosysteem_canon.canon_ruisbeoordeling`, maar de indeling in banden (gering, matig, merkbaar, sterk) is een ervaringsregel en geen meting: Canon publiceert de ruiscurve niet. Dat staat als zodanig in de return en in NOG_NA_TE_GAAN.
- **Canon-beeldstijlen** (1000-boek 716) — Canon-beeldstijlen — vaste beeldstijlen herkennen. Gebouwd als `ecosysteem_canon.canon_beeldstijlen` op aangeleverde metadata; Canon schrijft de stijlnaam niet als narekenbaar patroon in de bestandskop.
- **Uitleesprofiel** (1000-boek 718) — Uitleesprofiel — een vast uitleesprofiel voor Canon-materiaal. Gebouwd als `ecosysteem_canon.canon_uitleesprofiel`: de map- en bestandsvormen komen uit de kaart, de modelafhankelijke velden uit aangeleverde metadata.
- **Firmware noteren** (1000-boek 729) — Firmware noteren — de firmwareversie vastleggen. Gebouwd als `ecosysteem_panasonic.firmware_noteren`: probeert FirmwareVersion, SoftwareVersion en Version, maar er is geen eenduidige nagerekende veldnaam in de P2-metadata; zonder een van die velden meldt de functie `niet_gevonden`.
- **Sensorformaat labelen** (1000-boek 731) — Sensorformaat labelen — het sensorformaat labelen. Gebouwd als `ecosysteem_panasonic.sensorformaat_labelen`: alleen het actieve raster (ActivePixel bij ActiveLine) is uit de kaart te halen; de fysieke sensorgrootte (MFT of volledig beeld) staat er niet in en wordt niet verzonnen.
- **Panasonic firmware melden** (1000-boek 735) — Panasonic firmware melden — beschikbare updates melden. Gebouwd als `ecosysteem_panasonic.firmware_updates_melden`: Panasonic publiceert geen narekenbare lijst in de kaart, dus de functie vergelijkt met een zelf aangeleverde lijst en meldt `geen_lijst` als die ontbreekt.
- **Blackmagic-profielen herkennen** (1000-boek 741) — Blackmagic-profielen herkennen — vaste Blackmagic-profielen bij de inname herkennen. Gebouwd als `ecosysteem_blackmagic.herken_profiel`: de publieke modelnamen en de verwachte kaartindeling; de exacte kleurwetenschap-generatie per model (Gen 3/4/5) is niet aan de kaart na te rekenen en staat in NOG_NA_TE_GAAN.
- **Blackmagic menuprofiel** (1000-boek 745) — Blackmagic menuprofiel — de vaste menu-instellingen bewaren. Gebouwd als `ecosysteem_blackmagic.menuprofiel`: de camera schrijft die niet als leesbaar bestand op de kaart, dus de functie werkt op een zelf bewaard JSON-profiel en zegt dat.
- **Blackmagic audiosporen** (1000-boek 746) — Blackmagic audiosporen — de audiosporen aan de scène koppelen. Gebouwd als `ecosysteem_blackmagic.audiosporen`: het aantal sporen staat in de BRAW-SDK-metadata en niet op een gepubliceerde plek in de losse kop, dus een kaartmap wordt als `niet uit de kop te halen` gemeld.
- **Blackmagic firmware noteren** (1000-boek 749) — Blackmagic firmware noteren — de firmwareversie vastleggen. Gebouwd als `ecosysteem_blackmagic.firmware_noteren`: er is geen gepubliceerde plek in de .braw-kop voor de firmwarestring, dus de versie komt uit aangeleverde metadata of een sidecar en anders staat er dat het niet vast te stellen is.
- **Blackmagic firmware melden** (1000-boek 755) — Blackmagic firmware melden — beschikbare updates melden. Gebouwd als `ecosysteem_blackmagic.firmware_melding`: er is geen openbare dienst die de module zelf kan bevragen, dus de functie vergelijkt een aangeleverde lijst en meldt geen valse update zonder huidige versie.
- **Onderwateropnames** (1000-boek 763) — Onderwateropnames — onderwateropnames herkennen en apart houden. Gebouwd als `ecosysteem_gopro.onderwateropnames`: een onderwatervlag staat niet op de kaart, dus de functie neemt de markering van de gebruiker over en zegt dat.
- **Groothoek vervorming** (1000-boek 764) — Groothoek vervorming — de groothoekvervorming voorbereiden voor correctie. Gebouwd als `ecosysteem_gopro.groothoek_vervorming`: meet de beeldafmeting, maar de beeldhoek (Wide, Medium, Narrow, SuperView) staat niet als leesbaar veld in de MP4 en wordt niet geraden.
- **Accu en opnamestatus** (1000-boek 765) — Accu en opnamestatus — accu en opnamestatus bij de clip vastleggen. Gebouwd als `ecosysteem_gopro.accu_en_status`: de opnamestatus wordt echt uit het bestand gelezen (is de afsluitende doos compleet), het accupercentage staat niet op de kaart en komt alleen van de gebruiker.
- **Bevestigingsstand** (1000-boek 768) — Bevestigingsstand — de montagestand van de camera vastleggen. Gebouwd als `ecosysteem_gopro.bevestigingsstand`: GoPro schrijft de stand niet in de MP4, dus de functie groepeert op een meegegeven stand per clip.
- **Waterdruppels markeren** (1000-boek 772) — Waterdruppels markeren — natte plekken op het objectief markeren. Gebouwd als `ecosysteem_gopro.waterdruppels`: waterdruppels zijn niet uit het bestand af te leiden, dus de functie verwerkt de markeringen die de gebruiker zet.
- **Meta gegevens lezen** (1000-boek 774) — Meta gegevens lezen — de sensormetadata van actiecamera's lezen. Gebouwd als `ecosysteem_gopro.meta_gegevens`: de GPMF-sleutels (GPS5, GPSU, STMP, ACCL, GYRO) worden gevonden, maar de binaire waarden van snelheid en hoogte volledig ontleden vraagt de GPMF-ontleder; die waarden worden alleen overgenomen als ze worden aangeleverd.
- **Lensvervorming drone** (1000-boek 786) — Lensvervorming drone — de lensvervorming van het luchttuig voorbereiden op correctie. Gebouwd als `ecosysteem_drone.lensvervorming_voorbereiden`: de vervormingscoëfficiënten staan niet op de kaart, dus de functie meldt dat en levert geen getallen.
- **Windinvloed markeren** (1000-boek 796) — Windinvloed markeren — windinvloed op de opname markeren. Gebouwd als `ecosysteem_drone.windinvloed_markeren`: de windsterkte staat niet op de kaart, dus de functie meldt dat en gaat met reden naar NOG_NA_TE_GAAN in plaats van een waarde te verzinnen.
- **Drone uitleesprofiel** (1000-boek 797) — Drone uitleesprofiel — een vast uitleesprofiel per drone-model. Gebouwd als `ecosysteem_drone.uitleesprofiel`: de bestandsvormen per modelreeks zijn aantoonbaar, maar de koppeling van de modelcode op de kaart aan de commerciële modelnaam is niet verifieerbaar en staat in NOG_NA_TE_GAAN.
- **Naden verbergen** (1000-boek 802) — Naden verbergen — de naad tussen de lenzen beoordelen. Gebouwd als `ecosysteem_360.beoordeel_naden`: de functie leest de projectie, maar waar de naad valt en of hij zichtbaar is volgt uit de lensopstelling en staat niet in het bestand; dat wordt gemeld en niet verzonnen.
- **Vertoning op bril** (1000-boek 806) — Vertoning op bril — de vertoning op een bril voorbereiden. Gebouwd als `ecosysteem_360.bereid_bril_export_voor`: de toestelinstellingen voor een bril staan niet in het bolbestand, dus de functie werkt met meegegeven instellingen en meldt het ontbreken daarvan.
- **Nabijheid van objecten** (1000-boek 807) — Nabijheid van objecten — objecten dichtbij de camera markeren. Gebouwd als `ecosysteem_360.markeer_nabije_objecten`: alleen aan de beeldpixels te zien; de functie wijst het aandachtsgebied in de bol aan en meldt dat de objecten zelf niet vast te stellen zijn.
- **Stabilisatie in de bol** (1000-boek 808) — Stabilisatie in de bol — de stabilisatie in de bol voorbereiden. Gebouwd als `ecosysteem_360.stabiliseer_in_bol`: of de opname al in de camera gestabiliseerd is staat niet als vast veld in het bestand; de functie vindt alleen een sensor- of gyrospoor als grond voor latere stabilisatie.
- **Statiefafdruk** (1000-boek 809) — Statiefafdruk — de afdruk van het statief in beeld aanpakken. Gebouwd als `ecosysteem_360.markeer_statiefafdruk`: de functie wijst de onderste strook aan, maar of het statief daar werkelijk staat is visueel en niet uit de metagegevens vast te stellen.
- **Kleurcorrectie rondom** (1000-boek 811) — Kleurcorrectie rondom — de kleur van de lenzen op elkaar afstemmen. Gebouwd als `ecosysteem_360.trek_kleur_gelijk`: het kleur- en helderheidsverschil tussen de lenzen is alleen aan de pixels te meten; de functie meldt welke kleurinformatie er is (onder meer de colr-doos) en niet meer dan dat.
- **Meelezen van kijker** (1000-boek 812) — Meelezen van kijker — het kijkgedrag van kijkers vastleggen. Gebouwd als `ecosysteem_360.registreer_kijkgedrag`: de kijktelemetrie staat niet in het bolbestand, dus de functie werkt met meegegeven metingen en meldt het ontbreken daarvan.
- **Bolresolutie bewaken** (1000-boek 813) — Bolresolutie bewaken — de bolresolutie bewaken. Gebouwd als `ecosysteem_360.bewaak_bolresolutie`: pixels per graad worden wel uitgerekend, maar de vereiste per toestel is niet uit het materiaal af te leiden; zonder meegegeven eis meldt de functie dat de geschiktheid niet vast te stellen is.
- **Snelle proxy maken** (1000-boek 826) — Snelle proxy maken — een snelle lichte versie maken. Gebouwd als `doorvoer_snelheid.snelle_proxy`: een speelbare proxy vraagt een videolengte die pure Python niet heeft, dus de functie legt de opdracht met maten vast (schaal, doelbytes, tijd) en schrijft een opdrachtbestand; er wordt bewust geen nepbestand gemaakt.
- **Snelheid op afstand** (1000-boek 833) — Snelheid op afstand — de snelheid naar een bestemming op afstand bewaken. Gebouwd als `doorvoer_snelheid.snelheid_op_afstand`: de functie vergelijkt naam en grootte van bron en spiegel, maar of de inhoud echt gelijk is kan alleen met een controlesom en een afgesproken protocol; dat is niet aangenomen en staat in NOG_NA_TE_GAAN.
- **Controle op ontbrekende frames** (3000-boek 2002) — Controle op ontbrekende frames — gebouwd als `controle_ontbrekende_frames` in `inname.ingestcontrole`: Vergelijkt het aantal frames in de bron met dat in de kopie per clip. Wat niet uit het materiaal is af te leiden, meldt de functie met de reden.
- **Frametelling per clip** (3000-boek 2003) — Frametelling per clip — gebouwd als `frametelling_per_clip` in `inname.ingestcontrole`: Leest en toont het werkelijke framenummer per clip. Grens: Is de frametelling niet uit de container te lezen, dan staat dat er met de reden (zie :data:`NOG_NA_TE_GAAN`).
- **Bestandsaantal tegen verwachting** (3000-boek 2004) — Bestandsaantal tegen verwachting — gebouwd als `bestandsaantal_tegen_verwachting` in `inname.ingestcontrole`: Vergelijkt het gevonden aantal bestanden met de verwachting. Grens: Zonder die verwachting telt de functie wat er is en zegt met zoveel woorden dat er niets is om tegen te vergelijken (zie :data:`NOG_NA_TE_GAAN`).
- **Ingestgoedkeuring per kaart** (3000-boek 2006) — Ingestgoedkeuring per kaart — gebouwd als `ingestgoedkeuring_per_kaart` in `inname.ingestcontrole`: Een kaart wordt pas afgerond als alle controles zonder fout zijn doorlopen. Grens: De uitslagen van de controles (naam -> status van ``goed``, ``afwijking`` of ``niet vast te stellen``) bepalen samen het oordeel.
- **Innameverklaring genereren** (3000-boek 2011) — Innameverklaring genereren — gebouwd als `innameverklaring_genereren` in `inname.ingestcontrole`: Maakt een verklaring per inname met tijd, operator, kaart en resultaat. Grens: Dat de zegel geen gekwalificeerde ondertekening is, staat er met zoveel woorden bij (zie :data:`NOG_NA_TE_GAAN`).
- **Bestandsheader valideren** (3000-boek 2018) — Bestandsheader valideren — gebouwd als `bestandsheader_valideren` in `inname.ingestcontrole`: Leest de bestandsheader uit om het type en formaat te controleren. Grens: Voor een bestandsvorm die daar niet in staat is geen koptekst bekend; dat wordt per bestand als "niet vast te stellen" gemeld in plaats van als goed.
- **Mediaverkenning na inname** (3000-boek 2019) — Mediaverkenning na inname — gebouwd als `mediaverkenning_na_inname` in `inname.ingestcontrole`: Zet de ingelezen bestanden klaar voor een korte verkenning. Grens: De software leest zelf geen beeld of geluid uit: of de scène scherp is en het geluid klopt, kan ze niet beoordelen en dat staat er met de reden bij (zie :data:`NOG_NA_TE_GAAN`).
- **Hersteladvies bij fout** (3000-boek 2047) — Hersteladvies bij fout — gebouwd als `hersteladvies_bij_fout` in `inname.foutherstel`: Een concrete tip bij een fout, zoals een andere lezer of een kortere kabel. Grens: Een onbekende foutsoort levert geen verzonnen advies op maar een reden met een verwijzing naar de handleiding (zie ``NOG_NA_TE_GAAN``).
- **Beschadigde bestanden opnieuw lezen** (3000-boek 2051) — Beschadigde bestanden opnieuw lezen — gebouwd als `beschadigde_bestanden_opnieuw_lezen` in `inname.foutherstel`: Bij een vermoeden van beschadiging het bestand opnieuw van de kaart lezen. Wat niet uit het materiaal is af te leiden, meldt de functie met de reden.
- **Hersteladvies per kaarttype** (3000-boek 2060) — Hersteladvies per kaarttype — gebouwd als `hersteladvies_per_kaarttype` in `inname.foutherstel`: Onthouden welke lezer eerder goed werkte voor dit kaarttype. Grens: Of een lezer aantoonbaar *beter* is, wordt niet beweerd (zie ``NOG_NA_TE_GAAN``).
- **Tijdstempel bij handeling** (3000-boek 2081) — Tijdstempel bij handeling — gebouwd als `tijdstempel_bij_handeling` in `applicatie.audittrail`: Geef elke handeling een tijdstempel en meld een klok die achteruitgaat. Grens: Dat is een aanwijzing, geen bewijs — de echtheid van de klok staat in ``NOG_NA_TE_GAAN``.
- **Logboek ondertekenen** (3000-boek 2095) — Logboek ondertekenen — gebouwd als `logboek_ondertekenen` in `applicatie.audittrail`: Onderteken het logboek aan het eind van een draaidag. Grens: Zonder sleutel is het een integriteitscontrolesom en geen juridisch verifieerbare handtekening; dat staat in ``NOG_NA_TE_GAAN``.
- **Afdruk van logboek** (3000-boek 2098) — Afdruk van logboek — gebouwd als `afdruk_van_logboek` in `applicatie.audittrail`: Maak een overzichtelijke afdruk van het logboek voor het fysieke dossier. Grens: Er wordt niets in PDF-vorm gemaakt: dat vraagt een opmaakprogramma en staat in ``NOG_NA_TE_GAAN``.
- **Rapportage per operator** (3000-boek 2586) — Rapportage per operator — gebouwd als `rapportage_per_operator` in `applicatie.dagrapportage`: Per operator wordt bijgehouden hoeveel en wat er is ingenomen, voor overzicht en eerlijke verdeling. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Urenoverzicht per productie** (3000-boek 2587) — Urenoverzicht per productie — gebouwd als `urenoverzicht_per_productie` in `applicatie.dagrapportage`: De gewerkte uren per productie worden bijgehouden, zodat de administratie klopt. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Productievoortgang in cijfers** (3000-boek 2588) — Productievoortgang in cijfers — gebouwd als `productievoortgang_in_cijfers` in `applicatie.dagrapportage`: Een grafiek toont hoe ver een productie is, van inname tot levering. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Snelheidsrapport per schijf** (3000-boek 2591) — Snelheidsrapport per schijf — gebouwd als `snelheidsrapport_per_schijf` in `applicatie.dagrapportage`: Het rapport toont per schijf hoe snel er is geschreven, zodat een trage schijf opvalt. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Verslag per team** (3000-boek 2595) — Verslag per team — gebouwd als `verslag_per_team` in `applicatie.dagrapportage`: Elk team krijgt een eigen verslag met de onderdelen die voor dat team van belang zijn. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Verzamelrapport per maand** (3000-boek 2596) — Verzamelrapport per maand — gebouwd als `verzamelrapport_per_maand` in `applicatie.dagrapportage`: Alle dagrapporten worden gebundeld tot één maandoverzicht per afdeling. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Lezerstoring herkennen** (3000-boek 2605) — Lezerstoring herkennen — gebouwd als `lezerstoring_herkennen` in `applicatie.incidenten`: De software merkt dat een kaartlezer wegvalt en meldt dat apart in plaats van alleen een mislukte kopie. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Wekelijks storingsoverzicht** (3000-boek 2615) — Wekelijks storingsoverzicht — gebouwd als `wekelijks_storingsoverzicht` in `applicatie.incidenten`: Een kort weekrapport met het aantal incidenten, de oorzaken en de gemiddelde hersteltijd. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Storing aan de klant melden** (3000-boek 2617) — Storing aan de klant melden — gebouwd als `storing_aan_klant_melden` in `applicatie.incidenten`: Bij vertraging door een storing kan de klant of de set een korte melding met de verwachte extra tijd ontvangen. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Reviewlink genereren** (3000-boek 2667) — Reviewlink genereren — gebouwd als `reviewlink_genereren` in `inname.preview_proxies`: Een beveiligde link naar de preview is met één handeling te maken en te delen. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Directe proxy bij inname** (3000-boek 2675) — Directe proxy bij inname — gebouwd als `directe_proxy_bij_inname` in `inname.preview_proxies`: De proxy wordt al tijdens het innemen gemaakt, zodat er daarna niets meer te wachten is. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Proxykleur behouden** (3000-boek 2676) — Proxykleur behouden — gebouwd als `proxykleur_behouden` in `inname.preview_proxies`: De lichte versie houdt de kleurgetrouwheid van het origineel zo goed als nodig is. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Soepele previewbuffering** (3000-boek 2677) — Soepele previewbuffering — gebouwd als `soepele_previewbuffering` in `inname.preview_proxies`: De voorvertoning speelt vloeiend af ook bij langzaam netwerk of een externe schijf. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Preview op afstand bekijken** (3000-boek 2680) — Preview op afstand bekijken — gebouwd als `preview_op_afstand` in `inname.preview_proxies`: De voorvertoning kan op een andere locatie worden bekeken via een beveiligde verbinding. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Materiaal uit het buitenland** (3000-boek 2865) — Materiaal uit het buitenland — gebouwd als `materiaal_uit_buitenland_verwerken` in `applicatie.materiaal_derden`: Ondersteun leveringen uit het buitenland, met andere tijdzones, naamgeving en soms een ander bestandssysteem. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **WeTransfer-bijlage innemen** (3000-boek 2869) — WeTransfer-bijlage innemen — gebouwd als `wetransfer_bijlage_innemen` in `applicatie.materiaal_derden`: Haal een levering via WeTransfer of een vergelijkbare dienst binnen en registreer die als externe bron in de productie. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Kleurprofiel van derden** (3000-boek 2871) — Kleurprofiel van derden — gebouwd als `kleurprofiel_van_derden_overnemen` in `applicatie.materiaal_derden`: Neem het kleurprofiel of de LUT die een andere partij meelevert over, zodat het beeld consistent blijft in de nabewerking. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Externe hulp op afstand** (3000-boek 2944) — Externe hulp op afstand — gebouwd als `externe_hulp_op_afstand` in `applicatie.diagnose`: Laat een ondersteuner veilig op afstand meekijken op de machine, zonder dat hij het werk op de set verstoort. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Scherm delen met support** (3000-boek 2945) — Scherm delen met support — gebouwd als `scherm_delen_met_support` in `applicatie.diagnose`: Deel het scherm met de support zodat beiden hetzelfde zien terwijl een probleem stap voor stap wordt doorgelopen. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Automatische foutmelding** (3000-boek 2946) — Automatische foutmelding — gebouwd als `automatische_foutmelding` in `applicatie.diagnose`: Meld een fout automatisch aan de support met de context erbij, nog voordat de operator zelf om hulp heeft gevraagd. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Crashrapport versturen** (3000-boek 2947) — Crashrapport versturen — gebouwd als `crashrapport_versturen` in `applicatie.diagnose`: Stuur na een onverwachte afsluiting automatisch een crashrapport, zodat de oorzaak ook zonder getuige te vinden is. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Netwerkdiagnose uitvoeren** (3000-boek 2949) — Netwerkdiagnose uitvoeren — gebouwd als `netwerkdiagnose_uitvoeren` in `applicatie.diagnose`: Test de verbinding naar de server en de cloud en toon waar het misgaat als de ingest daarop vastloopt. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Technische samenvatting sturen** (3000-boek 2956) — Technische samenvatting sturen — gebouwd als `technische_samenvatting_sturen` in `applicatie.diagnose`: Stuur een korte, technische samenvatting van een probleem mee met een supportverzoek, zodat er niet om ontbrekende gegevens hoeft te worden gevraagd. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Verbinding testen met de server** (3000-boek 2959) — Verbinding testen met de server — gebouwd als `verbinding_testen_met_de_server` in `applicatie.diagnose`: Test op verzoek of de server, de cloud en de gedeelde mappen bereikbaar zijn en meld het resultaat in begrijpelijke taal. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.
- **Op afstand meekijken** (3000-boek 2960) — Op afstand meekijken — gebouwd als `op_afstand_meekijken` in `applicatie.diagnose`: Laat een beheerder op afstand het scherm en de logboeken volgen tijdens een live probleem, zonder zelf te hoeven ingrijpen. Wat buiten deze software valt, staat met de reden in :data:`NOG_NA_TE_GAAN`.

## Als eerste aan de beurt

1. De acht groepen die Tom heeft aangewezen zijn gebouwd: de vier camerasystemen (AJ tot en met AM, 681–760) en de actiecamera's, drone, 360 graden en snelle overdracht en doorvoer (AN tot en met AQ, 761–840). Samen 160 van de 220 opties, elk met een echte functie en tests.
2. Daarna de drie groepen die nog overblijven uit de aangewezen reeks: bediening en detailfuncties (AV), opdrachtgevers en brancheprofielen (AW) en remote en mobiele work (AX), samen zestig opties.
3. Twee kaartlezers tegelijk: echt meten op de hardware van Tom voordat dit als af geldt (50-boek 12).

## 50-boek

| Nr | Optie | Status |
| --- | --- | --- |
| 2 | Leesfoutenrapport | af |
| 4 | Bestandsfilters en uitsluitlijsten | af |
| 8 | Voorrang voor kleine bestanden | af |
| 9 | Onderbrekingspunt | af |
| 10 | Rustiger kopiëren | af |
| 11 | SMART-controle vooraf | af |
| 12 | NAS- of serverbestemming | af |
| 13 | Vooraf mappen aanmaken | af |
| 14 | Veilig ontkoppelen | af |
| 15 | Twee kaarten tegelijk | af |
| 17 | Ruimteprognose | af |
| 18 | Extra clouddoelen | af |
| 21 | Duidelijke wachtrijstatus | af |
| 22 | Uploadbewijs per bestand | af |
| 23 | Cloudmap per klant | af |
| 24 | Netwerkshare als bestemming | af |
| 25 | Eigen rollen samenstellen | af |
| 30 | Productietoewijzing per gebruiker | af |
| 31 | Rechten per productie | af |
| 32 | Afleverbewijs als PDF | af |
| 33 | Hashlijst als CSV | af |
| 34 | Schermafdruk in het rapport | af |
| 35 | Doorzoekbaar logboek | af |
| 36 | Melding bij een mislukte controle | af |
| 37 | Wekelijkse samenvatting | af |
| 38 | Proxykeuze | af |
| 39 | Contactsheet per kaart | af |
| 40 | Geluidscontrole | af |
| 41 | Metadatacontrole | af |
| 44 | Werkbon per kaart | af |
| 45 | Draaidagplanning | af |
| 47 | Sjablonen per klant | af |
| 48 | Automatisch bijwerken | af |
| 49 | Instellingen exporteren | af |
| 50 | Diagnosebundel | af |

## 250-boek

| Nr | Optie | Status |
| --- | --- | --- |
| 1 | Cameraprofielen per merk | af |
| 2 | Kaarttype-herkenning | af |
| 3 | Meerdere kaarten per camera | af |
| 4 | Kaartserienummers vastleggen | af |
| 5 | Formaatcontrole | af |
| 7 | Verloren bestanden zoeken | af |
| 10 | Camera-klok afwijking | af |
| 11 | RAW- en proxykaarten scheiden | af |
| 12 | Audio-apparaten | af |
| 13 | Drone- en actioncam-profielen | af |
| 16 | Cameranaam in de structuur | af |
| 18 | Opnamelocatie | af |
| 20 | Parallelle stromen | af |
| 21 | Buffergrootte instellen | af |
| 22 | Netwerkopslag als eerste kopie | af |
| 23 | Snelheidsmeting per schijf | af |
| 24 | Temperatuurbewaking | af |
| 25 | Pauzeren en doorgaan | af |
| 26 | Procesprioriteit | af |
| 27 | Bestandsvolgorde per grootte | af |
| 28 | Vooraf inventariseren | af |
| 29 | Tussenstand bewaren | af |
| 31 | Leespatroon optimaliseren | af |
| 32 | Schrijfcache uitzetten | af |
| 33 | Trage kaart melden | af |
| 34 | Doorvoerplafond | af |
| 35 | Bestandsteller | af |
| 36 | Herstel zonder dataverlies | af |
| 40 | Bewaarbeleid per productie | af |
| 41 | Schijfvervanging voorspellen | af |
| 42 | Opslaglabel genereren | af |
| 43 | Mapstructuur per klant | af |
| 44 | Archiefindex | af |
| 45 | Opslagrapport per maand | af |
| 46 | Schijfvergelijking | af |
| 47 | Behuizingen monitoren | af |
| 48 | Controle na een jaar | af |
| 50 | Quarantainemap | af |
| 51 | Ruimte begroten per draaidag | af |
| 52 | Meerdere archieflagen | af |
| 53 | Vaste stationsletters | af |
| 54 | Netwerkcontrole vooraf | af |
| 55 | SMB, NFS en SFTP | af |
| 56 | Netwerkdoorvoer meten | af |
| 57 | Verbindingsherstel | af |
| 58 | Meerdere netwerkpaden | af |
| 59 | Bandbreedteverdeling | af |
| 60 | VPN-koppeling | af |
| 61 | Netwerklogboek | af |
| 62 | Wifi afraden | af |
| 64 | Wake-on-LAN | af |
| 65 | Netwerkschijf-status | af |
| 66 | Prioriteit op de server | af |
| 67 | Naar meerdere bestemmingen tegelijk | af |
| 68 | Trage netwerklaag | af |
| 69 | Verbindingskwaliteit loggen | af |
| 70 | Dropbox en Box | af |
| 71 | Eigen S3-opslag | af |
| 72 | Cloudstructuur spiegelen | af |
| 73 | Slimme uploadvolgorde | af |
| 75 | Uploadgeschiedenis | af |
| 77 | Opslaglimiet bewaken | af |
| 81 | Uploadrapport per dag | af |
| 82 | Herstart na internetstoring | af |
| 84 | Meerdere cloudaccounts | af |
| 85 | Cloudcontrole | af |
| 86 | Spoedupload | af |
| 87 | Sleutelhanger of pincode | af |
| 88 | Sessieoverzicht | af |
| 89 | Sessie op afstand beëindigen | af |
| 90 | Rechten op tijdvenster | af |
| 91 | Rechten per machine | af |
| 92 | Wachtwoordbeleid | af |
| 93 | Aanmeldmelding | af |
| 94 | Vergrendeling bij inactiviteit | af |
| 95 | Sleutelbeheer | af |
| 96 | Beveiligde gegevensmap | af |
| 97 | Back-up van accounts | af |
| 98 | Noodtoegang | af |
| 99 | Geweigerde handeling melden | af |
| 100 | Rolgeschiedenis | af |
| 101 | Reserve-beheerder | af |
| 102 | Machinegebonden licentie | af |
| 103 | Licentie overdragen | af |
| 104 | Onveranderlijk logboek | af |
| 105 | Logboek ondertekend | af |
| 106 | Naar een centrale logserver | af |
| 107 | Bewaarplicht instellen | af |
| 108 | Verklaring van herkomst | af |
| 109 | Register van persoonsgegevens | af |
| 110 | Toegangsrapport | af |
| 111 | Wijzigingsrapport | af |
| 112 | Bestandshistorie | af |
| 116 | Regels per land | af |
| 117 | Bewijs voor de verzekering | af |
| 118 | Doorzoekbaar logboek | af |
| 119 | Foutmeldingen bundelen | af |
| 120 | Periodieke hercontrole | af |
| 121 | Rapport in eigen huisstijl | af |
| 122 | Rapport in klantstijl | af |
| 123 | Samenvatting van één pagina | af |
| 124 | Meertalig rapport | af |
| 125 | Leveringsnota | af |
| 126 | Schijflabel-generator | af |
| 128 | Maandoverzicht | af |
| 129 | Klantoverzicht | af |
| 130 | Bewijs van upload | af |
| 131 | Verzendrapport | af |
| 132 | Fotorapport | af |
| 133 | PDF en spreadsheet | af |
| 134 | Automatisch versturen | af |
| 135 | Jaaroverzicht | af |
| 136 | Uitzonderingenrapport | af |
| 137 | Voorblad met samenvatting | af |
| 138 | Proxies op specificatie | af |
| 139 | Tijdcode in het beeld | af |
| 140 | Audio-normalisatie | af |
| 141 | Contactsheet per clip | af |
| 142 | Posterframe kiezen | af |
| 143 | Kleurmetagegevens | af |
| 144 | HDR-detectie | af |
| 145 | Framerate-controle | af |
| 146 | Resolutiemix | af |
| 147 | Lengtecontrole | af |
| 148 | Geluid koppelen | af |
| 149 | Transcriptie | af |
| 151 | Watermerk op previews | af |
| 152 | Inventarisatie | af |
| 153 | Slimme thumbnails | af |
| 158 | Statusbord | af |
| 159 | Terugkoppeling naar de set | af |
| 160 | Wachttijd voorspellen | af |
| 165 | Defect melden | af |
| 171 | Sjabloon voor terugkerende klant | af |
| 176 | Voorrang per klant | af |
| 177 | Klantgeschiedenis | af |
| 178 | Contactpersonen | af |
| 179 | Kosten zichtbaar maken | af |
| 180 | Klaarzetten voor facturatie | af |
| 188 | Kioskmodus zonder uitgang | af |
| 189 | Grote aanraakknoppen | af |
| 190 | Statuslampje op de behuizing | af |
| 192 | Voedingscontrole | af |
| 193 | Nette afsluiting bij stroomuitval | af |
| 194 | Temperatuur in de behuizing | af |
| 195 | Behuizing met slot | af |
| 196 | Kabelcontrole | af |
| 197 | Direct opstarten in de app | af |
| 198 | Onderhoudsmodus | af |
| 200 | Aanraakkalibratie | af |
| 201 | Zonder toetsenbord | af |
| 202 | Nachtmodus | af |
| 203 | Stroomverbruik meten | af |
| 204 | Updates met terugroloptie | af |
| 205 | Updatekanaal | af |
| 206 | Bijwerken buiten draaidagen | af |
| 207 | Zelftest bij opstarten | af |
| 208 | Diagnosebundel | af |
| 209 | Foutcodes met uitleg | af |
| 210 | Hulp in de app | af |
| 211 | Sneltoetsen | af |
| 212 | Onderhoudsherinnering | af |
| 213 | Vorige instellingen terugzetten | af |
| 214 | Proefomgeving | af |
| 215 | Fout melden met één klik | af |
| 216 | Herstelmodus | af |
| 217 | Onderhoudslogboek | af |
| 218 | Reservekaartlezer | af |
| 219 | Testset voor de machine | af |
| 223 | Tijdcode-overzicht | af |
| 228 | Boekhouding | af |
| 229 | Weekrapport per e-mail | af |
| 230 | Statuskaart op een dashboard | af |
| 232 | Agenda | af |
| 233 | Backupsoftware | af |
| 236 | Prijslijst per dienst | af |
| 237 | Kosten per draaidag | af |
| 238 | Pakketten | af |
| 239 | Abonnement | af |
| 240 | Licentiemodel | af |
| 246 | Facturatie-overzicht | af |
| 249 | Opleiding en instructie | af |
| 250 | Demonstratiemodus | af |

## 500-boek

| Nr | Optie | Status |
| --- | --- | --- |
| 1 | Sony CineAlta en FX | af |
| 2 | ARRI Alexa | af |
| 3 | RED | af |
| 4 | Blackmagic Design | af |
| 5 | Canon C-serie | af |
| 6 | Panasonic | af |
| 7 | Nikon | af |
| 8 | Fujifilm | af |
| 9 | Leica | af |
| 10 | DJI | af |
| 11 | GoPro | af |
| 12 | Insta360 | af |
| 13 | Z CAM | af |
| 14 | Kinefinity | af |
| 15 | Panavision | gedeeltelijk |
| 16 | Vision Research | af |
| 17 | Ikegami | gedeeltelijk |
| 18 | Aaton | af |
| 19 | Atomos-recorders | af |
| 20 | Sound Devices | af |
| 21 | ARRIRAW | af |
| 22 | R3D | af |
| 23 | BRAW | af |
| 24 | ProRes 422 | af |
| 25 | ProRes 4444 | af |
| 26 | ProRes RAW | af |
| 27 | DNxHR | af |
| 28 | X-OCN | af |
| 29 | XAVC | af |
| 30 | AVCHD | af |
| 31 | H.264 | af |
| 32 | H.265 en HEVC | af |
| 33 | AV1 | af |
| 34 | MXF OP1a | af |
| 35 | MXF OP-Atom | af |
| 36 | MOV en MP4 | af |
| 37 | WAV en BWF | af |
| 38 | AIFF | af |
| 39 | DPX en EXR | af |
| 40 | TIFF- en JPEG-reeksen | af |
| 41 | Microsoft OneDrive | af |
| 42 | SharePoint | af |
| 43 | Microsoft Teams | af |
| 44 | Google Drive | af |
| 45 | Dropbox | af |
| 46 | Box | af |
| 47 | Backblaze B2 | af |
| 48 | Wasabi | af |
| 49 | Amazon S3 | af |
| 50 | Azure Blob | af |
| 51 | Google Cloud Storage | af |
| 52 | iCloud Drive | af |
| 53 | Synology C2 | af |
| 54 | pCloud | af |
| 55 | MEGA | af |
| 56 | Nextcloud | af |
| 57 | ownCloud | af |
| 58 | NAS via SMB | af |
| 59 | Eigen FTP- of SFTP-server | af |
| 60 | MinIO | af |
| 61 | Adobe Premiere Pro | af |
| 62 | DaVinci Resolve | af |
| 63 | Avid Media Composer | af |
| 64 | Final Cut Pro | af |
| 65 | Adobe After Effects | af |
| 66 | Baselight | af |
| 67 | Nuke | af |
| 68 | Silverstack | af |
| 69 | YoYotta | af |
| 70 | Hedge OffShoot | af |
| 71 | ShotPut Pro | af |
| 72 | Pomfort Livegrade | af |
| 73 | Frame.io | af |
| 74 | Vimeo | af |
| 75 | YouTube | af |
| 76 | ShotGrid | af |
| 77 | ftrack | af |
| 78 | Celtx | af |
| 79 | StudioBinder | af |
| 80 | Movie Magic Scheduling | af |
| 81 | Producent | af |
| 82 | Productieleider | af |
| 83 | Productieassistent | af |
| 84 | Digital Imaging Technician | af |
| 85 | Datawranger | af |
| 86 | Editor | af |
| 87 | Assistent-editor | af |
| 88 | Kleurist | af |
| 89 | Geluidsman | af |
| 90 | Mixage | af |
| 91 | Regisseur | af |
| 92 | Director of Photography | af |
| 93 | Camera-assistent | af |
| 94 | Script | af |
| 95 | Klant | af |
| 96 | Eindredacteur | af |
| 97 | Omroeptechnicus | af |
| 98 | IT-beheerder | af |
| 99 | Stagiair | af |
| 100 | Externe leverancier | af |
| 101 | CFexpress Type A | af |
| 102 | CFexpress Type B | af |
| 103 | SD UHS-I | af |
| 104 | SD UHS-II | af |
| 105 | SD Express | af |
| 106 | microSD | af |
| 107 | CFast 2.0 | af |
| 108 | XQD | af |
| 109 | SxS | af |
| 110 | RED MINI-MAG | af |
| 111 | Codex Compact Drive | af |
| 112 | ARRI Codex | af |
| 113 | Atomos SSD | af |
| 114 | NVMe SSD | af |
| 115 | SATA SSD | af |
| 116 | Harddisk | af |
| 117 | LTO-9 | af |
| 118 | LTO-8 | af |
| 119 | USB-stick | af |
| 120 | Losse camerakaart met eigen formattering | af |
| 121 | Windows 11 Pro | af |
| 122 | Windows 10 | af |
| 123 | Windows Server | af |
| 124 | macOS Intel | gedeeltelijk |
| 125 | macOS Apple Silicon | gedeeltelijk |
| 126 | Ubuntu LTS | af |
| 127 | Debian | af |
| 128 | Rocky Linux | af |
| 129 | Red Hat Enterprise Linux | af |
| 130 | Proxmox VE | af |
| 131 | TrueNAS | af |
| 132 | Unraid | af |
| 133 | Docker-container | gedeeltelijk |
| 134 | Windows Subsystem for Linux | af |
| 135 | Windows in een virtuele machine | af |
| 136 | Linux in een virtuele machine | af |
| 137 | Raspberry Pi | gedeeltelijk |
| 138 | Intel NUC | af |
| 139 | Mini-pc | af |
| 140 | Laptop op de set | af |
| 141 | 1 GbE | af |
| 142 | 2,5 GbE | af |
| 143 | 10 GbE | af |
| 144 | 25 GbE | af |
| 145 | Wifi 6 | af |
| 146 | Wifi 7 | af |
| 147 | USB 3.2 | af |
| 148 | USB4 en Thunderbolt 4 | af |
| 149 | eSATA | af |
| 150 | SMB | af |
| 151 | NFS | af |
| 152 | AFP | af |
| 153 | FTP | af |
| 154 | FTPS | af |
| 155 | SFTP | af |
| 156 | WebDAV | af |
| 157 | S3-API | af |
| 158 | iSCSI | af |
| 159 | VPN | af |
| 160 | Directe kabel tussen twee machines | af |
| 162 | E-mail via SMTP | af |
| 163 | Slack | af |
| 168 | Pushmelding | af |
| 170 | Statuslampje op de kast | af |
| 171 | Webhook | af |
| 174 | Logboekregel | af |
| 175 | Dagelijkse samenvatting | af |
| 176 | Wekelijkse samenvatting | af |
| 177 | Melding bij een fout | af |
| 178 | Melding bij gereed | af |
| 179 | Melding bij een volle schijf | af |
| 180 | Melding bij inactiviteit | af |
| 181 | Afleverbewijs per draaidag | af |
| 182 | Hashlijst als spreadsheet | af |
| 183 | Hashlijst als PDF | af |
| 184 | Leveringsnota | af |
| 185 | Weekrapport | af |
| 186 | Maandrapport | af |
| 187 | Jaarrapport | af |
| 188 | Klantrapport | af |
| 189 | Productierapport | af |
| 190 | Kaartrapport | af |
| 191 | Uploadbewijs | af |
| 192 | Verzendrapport | af |
| 193 | Uitzonderingenrapport | af |
| 194 | Fotorapport | af |
| 195 | Schijflabel | af |
| 196 | QR-label op de schijf | af |
| 197 | Inventarislijst | af |
| 198 | Archiefindex | af |
| 199 | Onderhoudsrapport | af |
| 200 | Controlebewijs | af |
| 201 | SHA-256 | af |
| 202 | SHA-512 | af |
| 203 | BLAKE3 | af |
| 204 | XXH3 | af |
| 205 | CRC32 | af |
| 206 | Bestandsgrootte vergelijken | af |
| 207 | Tijdcode vergelijken | af |
| 208 | Aantal bestanden vergelijken | af |
| 209 | Mediavergelijking | af |
| 210 | Bitvergelijk | af |
| 211 | Leesfouten registreren | af |
| 212 | Bestandstype controleren | af |
| 213 | Metadatacontrole | af |
| 214 | Gaten in de nummering | af |
| 215 | Dubbele hashes | af |
| 216 | Volledige mapvergelijking | af |
| 217 | Teruglezen na kopiëren | af |
| 218 | Steekproefcontrole | af |
| 219 | Oude hashlijsten hergebruiken | af |
| 220 | Periodieke hercontrole | af |
| 221 | Uploadvenster | af |
| 222 | Nachtvenster | af |
| 223 | Weekendvenster | af |
| 224 | Draaidagplanning | af |
| 225 | Weekplanning | af |
| 226 | Maandplanning | af |
| 227 | Herinnering | af |
| 228 | Deadlinebewaking | af |
| 229 | Aftellen | af |
| 230 | Verwachte duur | af |
| 231 | Geschatte wachttijd | af |
| 232 | Pauzeren | af |
| 233 | Stille uren | af |
| 234 | Meldingsstilte | af |
| 235 | Automatische herstart | af |
| 236 | Planning importeren | af |
| 237 | Planning exporteren | af |
| 238 | Agenda-koppeling | af |
| 239 | Feestdagen | af |
| 240 | Zomertijd | af |
| 241 | Omroep | af |
| 242 | Nieuws | af |
| 243 | Sport | af |
| 244 | Documentaire | af |
| 245 | Commercieel | af |
| 246 | Corporate | af |
| 247 | Bruiloft | af |
| 248 | Muziekvideo | af |
| 249 | Speelfilm | af |
| 250 | Serie | af |
| 251 | Animatie | af |
| 252 | Fashion | af |
| 253 | Vastgoed | af |
| 254 | Overheid | af |
| 255 | Onderwijs | af |
| 256 | Zorg | af |
| 257 | Sportclub | af |
| 258 | Kerkgenootschap | af |
| 259 | Evenement | af |
| 260 | Livestream | af |
| 268 | Sessietimeout | af |
| 277 | Noodtoegang | af |
| 281 | Aanraakscherm | af |
| 282 | Toetsenbord | af |
| 283 | Muis | af |
| 284 | Barcode-scanner | af |
| 285 | Labelprinter | af |
| 286 | Statuslamp | af |
| 287 | Noodaccu | af |
| 288 | Temperatuursensor | af |
| 289 | Kastventilator | af |
| 290 | Montagebeugel | af |
| 291 | Kabelgoot | af |
| 292 | USB-hub | af |
| 293 | Tweede kaartlezer | af |
| 294 | Dockingstation | af |
| 295 | Tweede monitor | af |
| 296 | Monitorstaander | af |
| 297 | Kastslot | af |
| 298 | RFID-lezer | af |
| 299 | Toetsenbordverlichting | af |
| 300 | Noodstop | af |
| 301 | SMART-controle | af |
| 302 | Temperatuurmeting | af |
| 303 | Urenteller | af |
| 304 | Schrijfvolume per schijf | af |
| 305 | Vervangingsadvies | af |
| 306 | Schijftest | af |
| 307 | Leessnelheidstest | af |
| 308 | Schrijfsnelheidstest | af |
| 309 | Firmwareversie | af |
| 310 | Updates | af |
| 311 | Terugroloptie | af |
| 312 | Onderhoudslog | af |
| 313 | Onderhoudsherinnering | af |
| 314 | Reservelezer | af |
| 315 | Reserveschijf | af |
| 316 | Kabeltest | af |
| 317 | Stofvrij houden | af |
| 318 | Reiniging | af |
| 319 | Jaarlijkse keuring | af |
| 320 | Afschrijving | af |
| 322 | Stroomuitval | af |
| 323 | Kaart plots weg | af |
| 324 | Schijf vol | af |
| 325 | Leesfout op de kaart | af |
| 327 | Netwerkstoring | af |
| 328 | Cloud uitval | af |
| 330 | Account geblokkeerd | af |
| 331 | Beschadigde administratie | af |
| 333 | Gedeeltelijke upload | af |
| 339 | Antivirusblokkade | af |
| 340 | Schijf losgeraakt | af |
| 341 | Sneltoetsen | af |
| 342 | Donkere modus | af |
| 343 | Lichte modus | af |
| 344 | Grote letters | af |
| 345 | Kleurenblindvriendelijk | af |
| 346 | Meertalig | af |
| 347 | Spraakbediening | af |
| 348 | Aanraakbediening | af |
| 349 | Muisbediening | af |
| 350 | Toetsenbordnavigatie | af |
| 351 | Voortgangsbalk | af |
| 352 | Voortgang per bestand | af |
| 353 | Pictogrammen | af |
| 354 | Uitleg in de app | af |
| 355 | Eerste-keer-uitleg | af |
| 356 | Foutmeldingen in gewone taal | af |
| 357 | Ongedaan maken | af |
| 358 | Bevestigingsvenster | af |
| 359 | Schermafdruk maken | af |
| 360 | Logboek exporteren | af |
| 361 | Prijslijst per dienst | af |
| 362 | Kostenberekening per draaidag | af |
| 363 | Pakketten | af |
| 364 | Abonnement | af |
| 365 | Licentie per jaar | af |
| 366 | Eenmalige licentie | af |
| 367 | Proefperiode | af |
| 368 | Servicecontract | af |
| 369 | Serviceafspraken | af |
| 370 | Meerwerk | af |
| 371 | Facturatie-overzicht | af |
| 372 | Kosten per terabyte | af |
| 373 | Tarief per upload | af |
| 374 | Prijs per draaidag | af |
| 375 | Korting bij volume | af |
| 376 | Offerte-sjabloon | af |
| 377 | Betalingsvoorwaarden | af |
| 378 | Winstberekening | af |
| 379 | Groeiplanning | af |
| 380 | Investeringsplan | af |
| 381 | Gebruikershandleiding | af |
| 382 | Quickstart | af |
| 383 | Video-instructie | af |
| 384 | Spiekbriefje | af |
| 385 | Sticker op de machine | af |
| 386 | Training op locatie | af |
| 387 | Online cursus | af |
| 388 | Oefenomgeving | af |
| 389 | Testset | af |
| 390 | Veelgestelde vragen | af |
| 391 | Foutcode-uitleg | af |
| 392 | Onderhoudshandleiding | af |
| 393 | Installatiehandleiding | af |
| 394 | Netwerkhandleiding | af |
| 395 | Checklist voor draaidagen | af |
| 396 | Checklist voor storingen | af |
| 397 | Rollen-uitleg | af |
| 398 | Overdrachtsdocument | af |
| 399 | Release notes | af |
| 400 | Demonstratie voor klanten | af |
| 401 | Unittests | af |
| 402 | Integratietests | af |
| 403 | Rooktest | af |
| 404 | Acceptatietest | af |
| 405 | Testset met echte media | af |
| 406 | Stresstest | af |
| 407 | Grote kaart | af |
| 408 | Kleine bestanden | af |
| 409 | Veel bestanden in één map | af |
| 410 | Lange bestandsnamen | af |
| 411 | Vreemde tekens | af |
| 412 | Lege bestanden | af |
| 413 | Beschadigde bestanden | af |
| 414 | Langzame kaart | af |
| 415 | Snelheidsmeting | af |
| 416 | Terugleescontrole | af |
| 417 | Foutinjectie | af |
| 418 | Herstarttest | af |
| 419 | Netwerktest | af |
| 420 | Regressietest | af |
| 422 | Cloudarchief | af |
| 432 | Archieflabel | af |
| 433 | Juridische bewaring | af |
| 434 | Einde-project archivering | af |
| 437 | Archiefrapport | af |
| 438 | Archiefmelding | af |
| 439 | Archiefruimte | af |
| 440 | Archiefbeleid | af |
| 441 | Leveringsafspraken | af |
| 442 | Geheimhouding | af |
| 443 | Gebruiksrecht | af |
| 444 | Eigendom van materiaal | af |
| 445 | Bewaarplicht | af |
| 446 | Uitleverplichting | af |
| 447 | Aansprakelijkheid | af |
| 448 | Verzekering | af |
| 449 | Garantie | af |
| 450 | Klachtenprocedure | af |
| 451 | Escalatiepad | af |
| 452 | Contactpersonen | af |
| 453 | Responstijden | af |
| 454 | Onderhoudsvenster | af |
| 455 | Wijzigingsbeheer | af |
| 456 | Releasebeleid | af |
| 457 | Bewaartermijnen per klant | af |
| 458 | Verwijderafspraken | af |
| 459 | Meldplicht bij een datalek | af |
| 460 | Jaarlijkse evaluatie | af |
| 464 | Noodstroom | af |
| 476 | Back-up van instellingen | af |
| 477 | Back-up van het logboek | af |
| 478 | Hersteltest | af |
| 485 | Grotere volumes | af |
| 486 | Snellere netwerken | af |
| 487 | 8K-materiaal | af |
| 488 | HDR-workflow | af |
| 489 | Automatische transcriptie | af |
| 490 | Beeldherkenning | af |
| 491 | Scènedetectie | af |
| 494 | Koppeling met facturatie | af |
| 496 | Eigen koppelvlak | af |
| 497 | Webportaal | af |
| 498 | Mobiele app | af |
| 499 | Status op afstand | af |
| 500 | Buitenlandse uitbreiding | af |

## 1000-boek (het vierde boek, 501 tot en met 1000)

| Nr | Optie | Status |
| --- | --- | --- |
| 523 | Logo en huisstijl koppelen | gedeeltelijk |
| 530 | Klantnaam in metadata | af |
| 681 | Sony-profielen herkennen | af |
| 682 | XAVC-formaten splitsen | af |
| 683 | Twee kaartslots uitlezen | af |
| 684 | Sony-tijdcode bewaren | af |
| 685 | Objectiefgegevens uitlezen | af |
| 686 | Sony-menu instellingen | gedeeltelijk |
| 687 | Log-opnames herkennen | af |
| 688 | Sony-audiosporen koppelen | af |
| 689 | Proxy bij inname | af |
| 690 | Sony-firmware noteren | af |
| 691 | Sony-sensorformaat labelen | gedeeltelijk |
| 692 | Sony-beeldstijlen | af |
| 693 | Meerdere Sony-body's | af |
| 694 | Sony-snelheid herkennen | gedeeltelijk |
| 695 | Sony-ruisbeoordeling | af |
| 696 | Sony-glasgegevens | af |
| 697 | Sony-updates signaleren | gedeeltelijk |
| 698 | Sony-sleepprofiel | gedeeltelijk |
| 699 | Sony naar montage | gedeeltelijk |
| 700 | Sony-archief | gedeeltelijk |
| 701 | Canon-profielen herkennen | af |
| 702 | Cinema RAW herkennen | af |
| 703 | Canon-tijdcode bewaren | af |
| 704 | Dubbele kaarten uitlezen | af |
| 705 | Canon-menu profiel | gedeeltelijk |
| 706 | Clog-opnames markeren | gedeeltelijk |
| 707 | Canon-audiosporen | af |
| 708 | Canon-lichtmeting uitlezen | gedeeltelijk |
| 709 | Objectiefgegevens | gedeeltelijk |
| 710 | Canon-firmware noteren | gedeeltelijk |
| 711 | Dual Gain herkennen | af |
| 712 | Canon-sensorformaat | gedeeltelijk |
| 713 | Meerdere Canon-body's | af |
| 714 | Snelheid herkennen | af |
| 715 | Ruisbeoordeling | gedeeltelijk |
| 716 | Canon-beeldstijlen | gedeeltelijk |
| 717 | Updates signaleren | af |
| 718 | Uitleesprofiel | gedeeltelijk |
| 719 | Canon naar montage | af |
| 720 | Canon-archief | af |
| 721 | Panasonic-profielen herkennen | af |
| 722 | V-log herkennen | af |
| 723 | Tijdcode bewaren | af |
| 724 | Panasonic kaarten spiegelen | af |
| 725 | Menuprofiel bewaren | af |
| 726 | Audiosporen koppelen | af |
| 727 | Panasonic lichte versies | af |
| 728 | Panasonic lensgegevens | af |
| 729 | Firmware noteren | gedeeltelijk |
| 730 | Panasonic vertraagde beelden | af |
| 731 | Sensorformaat labelen | gedeeltelijk |
| 732 | Meerdere body's | af |
| 733 | Panasonic ruisbeoordeling | af |
| 734 | Beeldstijlen herkennen | af |
| 735 | Panasonic firmware melden | gedeeltelijk |
| 736 | Panasonic uitleesprofiel | af |
| 737 | Naar montage | af |
| 738 | Archiefprofiel | af |
| 739 | Speciale opnamestanden | af |
| 740 | Wisselwerking met lenzen | af |
| 741 | Blackmagic-profielen herkennen | gedeeltelijk |
| 742 | BRAW herkennen | af |
| 743 | Blackmagic-tijdstip vastleggen | af |
| 744 | Blackmagic kaarten spiegelen | af |
| 745 | Blackmagic menuprofiel | gedeeltelijk |
| 746 | Blackmagic audiosporen | gedeeltelijk |
| 747 | Blackmagic lichte versies | af |
| 748 | Blackmagic lensgegevens | af |
| 749 | Blackmagic firmware noteren | gedeeltelijk |
| 750 | Blackmagic vertraagde beelden | af |
| 751 | Blackmagic sensorformaat | af |
| 752 | Blackmagic body's scheiden | af |
| 753 | Blackmagic ruisbeoordeling | af |
| 754 | Blackmagic beeldstijlen | af |
| 755 | Blackmagic firmware melden | gedeeltelijk |
| 756 | Blackmagic uitleesprofiel | af |
| 757 | Blackmagic naar montage | af |
| 758 | Blackmagic archiefprofiel | af |
| 759 | RAW naar eindformaat | af |
| 760 | Kleurruimte bewaken | af |
| 761 | Meerdere actiecamera's | af |
| 762 | Sterke beweging stabiliseren | af |
| 763 | Onderwateropnames | gedeeltelijk |
| 764 | Groothoek vervorming | gedeeltelijk |
| 765 | Accu en opnamestatus | gedeeltelijk |
| 766 | Opnames met hoge snelheid | af |
| 767 | Geluid vervangen | af |
| 768 | Bevestigingsstand | gedeeltelijk |
| 769 | Datum en tijd gelijk | af |
| 770 | Snelle clip voor social media | af |
| 771 | Kleurcorrectie actie | af |
| 772 | Waterdruppels markeren | gedeeltelijk |
| 773 | Meerdere resoluties | af |
| 774 | Meta gegevens lezen | gedeeltelijk |
| 775 | Snel knippen | af |
| 776 | Bestandsgrootte bewaken | af |
| 777 | Waterdicht controleren | af |
| 778 | GoPro uitleesprofiel | af |
| 779 | Actiebeelden naar montage | af |
| 780 | Actiearchief | af |
| 781 | Vluchtgegevens koppelen | af |
| 782 | Beweging van de drone | af |
| 783 | Vluchtlogboek bewaren | af |
| 784 | Meerdere batterijen | af |
| 785 | Beelden van hoogte | af |
| 786 | Lensvervorming drone | gedeeltelijk |
| 787 | Kleurcorrectie lucht | af |
| 788 | Vluchtgebieden noteren | af |
| 789 | Toestemming vastleggen | af |
| 790 | Snel hoogtepunt | af |
| 791 | Stabiele overgangen | af |
| 792 | Beeldstabilisatie vooraf | af |
| 793 | Hoogte uit bestanden lezen | af |
| 794 | Resolutie bewaken | af |
| 795 | Drone lensgegevens | af |
| 796 | Windinvloed markeren | gedeeltelijk |
| 797 | Drone uitleesprofiel | gedeeltelijk |
| 798 | Luchtbeelden naar montage | af |
| 799 | Luchtarchief | af |
| 800 | Wisselwerking met de klant | af |
| 801 | Beeldbol samenvoegen | af |
| 802 | Naden verbergen | gedeeltelijk |
| 803 | Beeldstand van kijker | af |
| 804 | Boven en onder | af |
| 805 | Geluid ruimtelijk | af |
| 806 | Vertoning op bril | gedeeltelijk |
| 807 | Nabijheid van objecten | gedeeltelijk |
| 808 | Stabilisatie in de bol | gedeeltelijk |
| 809 | Statiefafdruk | gedeeltelijk |
| 810 | Kleine schermversies | af |
| 811 | Kleurcorrectie rondom | gedeeltelijk |
| 812 | Meelezen van kijker | gedeeltelijk |
| 813 | Bolresolutie bewaken | gedeeltelijk |
| 814 | Overgangen in de bol | af |
| 815 | Meerdere standpunten | af |
| 816 | Bolcamera uitleesprofiel | af |
| 817 | Bolbeelden naar montage | af |
| 818 | Kleine bestandsversies | af |
| 819 | Bolarchief | af |
| 820 | Toegankelijkheid | af |
| 821 | Snelle kaartuitlezing | af |
| 822 | Kopieren met controle | af |
| 823 | Voorrang aan spoed | af |
| 824 | Achtergrond kopieren | af |
| 825 | Herstart na onderbreking | af |
| 826 | Snelle proxy maken | gedeeltelijk |
| 827 | Snelheid bewaken | af |
| 828 | Meerdere doelen | af |
| 829 | Vooraf scannen | af |
| 830 | Ruimte reserveren | af |
| 831 | Wachtrij | af |
| 832 | Netwerkversnelling | af |
| 833 | Snelheid op afstand | gedeeltelijk |
| 834 | Tussenopslag | af |
| 835 | Doorvoer met prioriteit | af |
| 836 | Automatische naamgeving | af |
| 837 | Voortgang op afstand | af |
| 838 | Herstel van netwerkval | af |
| 839 | Voorbereiden voor montage | af |
| 840 | Rapport van doorvoer | af |
| 921 | Sneltoetsen | open |
| 922 | Donkere bediening | open |
| 923 | Voortgang in stappen | open |
| 924 | Herstart veilig | open |
| 925 | Vooraf gekozen voorkeuren | open |
| 926 | Werkbalk aanpasbaar | open |
| 927 | Taal instellen | open |
| 928 | Grote letters | open |
| 929 | Waarschuwing bij ruimte | open |
| 930 | Onklaar maken ongedaan | open |
| 931 | Werk in stappen | open |
| 932 | Automatisch opslaan | open |
| 933 | Snel zoeken | open |
| 934 | Overzicht van taken | open |
| 935 | Melding zonder geluid | open |
| 936 | Koppeling met agenda | open |
| 937 | Werkbestanden scheiden | open |
| 938 | Nazorg bij fouten | open |
| 939 | Controle voor afsluiten | open |
| 940 | Vaste beginstaat | open |
| 941 | Vast profiel per klant | open |
| 942 | Brancheprofiel | open |
| 943 | Vaste leveringsafspraken | open |
| 944 | Overleg door werk | open |
| 945 | Branche-eisen bewaken | open |
| 946 | Planning per klant | open |
| 947 | Vaste contactpersonen | open |
| 948 | Koppeling met klantsysteem | open |
| 949 | Afgesproken veiligheid | open |
| 950 | Rapport voor de klant | open |
| 951 | Meerdere projecten per klant | open |
| 952 | Vaste huistijl | open |
| 953 | Vaste mappenstructuur | open |
| 954 | Toegang per rol | open |
| 955 | Overdracht bij wissel | open |
| 956 | Vaste tarieven | open |
| 957 | Overzicht per klant | open |
| 958 | Feedback verwerken | open |
| 959 | Bewaartermijn per klant | open |
| 960 | Snelle herstart | open |
| 961 | Overdracht op afstand | open |
| 962 | Doorvoer met lichte bestanden | open |
| 963 | Hervatten bij storing | open |
| 964 | Werk zonder verbinding | open |
| 965 | Nabijheid van vaste stroom | open |
| 966 | Beveiligde verbinding | open |
| 967 | Voortgang vanaf de set | open |
| 968 | Montage op afstand | open |
| 969 | Meerdere locaties | open |
| 970 | Mobiele controle | open |
| 971 | Lichte voorvertoning | open |
| 972 | Vaste standaardmappen | open |
| 973 | Wisselende verbinding | open |
| 974 | Klank en beeld testen | open |
| 975 | Veilig op afstand | open |
| 976 | Snelle hulp op afstand | open |
| 977 | Terugkoppeling naar basis | open |
| 978 | Vaste overdrachtstijden | open |
| 979 | Voorbereiding van een reis | open |
| 980 | Controle na binnenkomst | open |

## 3000-boek (het zesde boek, 2001 tot en met 3000)

| Nr | Optie | Status |
| --- | --- | --- |
| 2001 | Verificatierapport na inname | af |
| 2002 | Controle op ontbrekende frames | gedeeltelijk |
| 2003 | Frametelling per clip | gedeeltelijk |
| 2004 | Bestandsaantal tegen verwachting | gedeeltelijk |
| 2005 | Verwachte mapstructuur toetsen | af |
| 2006 | Ingestgoedkeuring per kaart | gedeeltelijk |
| 2007 | Volledigheidsmelding bij afronding | af |
| 2008 | Steekproeftelling grote kaarten | af |
| 2009 | Verificatie op bestandsniveau | af |
| 2010 | Dubbele bestandsnamen detecteren | af |
| 2011 | Innameverklaring genereren | gedeeltelijk |
| 2012 | Controlelijst na elke kaart | af |
| 2013 | Afwijkingenlijst bij inname | af |
| 2014 | Verwachte clips vergelijken | af |
| 2015 | Ingeststatus per bestand | af |
| 2016 | Melding bij onvolledige kaart | af |
| 2017 | Controle op afgekapte bestanden | af |
| 2018 | Bestandsheader valideren | gedeeltelijk |
| 2019 | Mediaverkenning na inname | gedeeltelijk |
| 2020 | Verificatiedrempel instellen | af |
| 2041 | Automatisch opnieuw proberen | af |
| 2042 | Herkansing bij leesfout | af |
| 2043 | Wachtrij mislukte bestanden | af |
| 2044 | Handmatige herkansing starten | af |
| 2045 | Aantal herkansingen instellen | af |
| 2046 | Overslaan en doorgaan | af |
| 2047 | Hersteladvies bij fout | gedeeltelijk |
| 2048 | Gedeeltelijke inname hervatten | af |
| 2049 | Foutbestand apart zetten | af |
| 2050 | Herkansingslogboek bekijken | af |
| 2051 | Beschadigde bestanden opnieuw lezen | gedeeltelijk |
| 2052 | Kaart opnieuw inlezen | af |
| 2053 | Nieuwe poging vanaf begin | af |
| 2054 | Blijvende fouten markeren | af |
| 2055 | Foutmelding met stappenplan | af |
| 2056 | Terugval naar vorige versie | af |
| 2057 | Herstelrapport per draaidag | af |
| 2058 | Automatische pauze bij fouten | af |
| 2059 | Controle na herstel | af |
| 2060 | Hersteladvies per kaarttype | gedeeltelijk |
| 2061 | Schrijfbeveiliging activeren | af |
| 2062 | Beveiligingsschakelaar bewaken | af |
| 2063 | Schrijven naar kaart blokkeren | af |
| 2064 | Kaart na inname vergrendelen | af |
| 2065 | Waarschuwen bij schrijfpoging | af |
| 2066 | Kaart veilig uitwerpen | af |
| 2067 | Schrijfbeveiliging per kaarttype | af |
| 2068 | Vergrendeling opheffen met reden | af |
| 2069 | Beschermde bronkaart markeren | af |
| 2070 | Kaartformattering voorkomen | af |
| 2071 | Formatteren pas na bevestiging | af |
| 2072 | Formatteerbeveiliging per rol | af |
| 2073 | Waarschuwing bij wissen | af |
| 2074 | Schrijfbeveiliging noteren | af |
| 2075 | Kaart terug naar vrijgave | af |
| 2076 | Bron intact verklaren | af |
| 2077 | Beveiliging bij wisselen | af |
| 2078 | Vergrendeling bij volle kaart | af |
| 2079 | Onbedoeld wissen ongedaan | af |
| 2080 | Schrijfbeveiliging bij export | af |
| 2081 | Tijdstempel bij handeling | gedeeltelijk |
| 2082 | Gebruikersnaam in logboek | af |
| 2083 | Onveranderlijk logboek server | af |
| 2084 | Logboek per draaidag | af |
| 2085 | Filteren op gebeurtenis | af |
| 2086 | Logboek doorzoeken | af |
| 2087 | Logboek exporteren CSV | af |
| 2088 | Auditspoor van inname | af |
| 2089 | Logboek bij de levering | af |
| 2090 | Instellingenwijzigingen loggen | af |
| 2091 | Verwijderingen vastleggen | af |
| 2092 | Aanmeldpogingen registreren | af |
| 2093 | Logboek externe server | af |
| 2094 | Chain of custody in logboek | af |
| 2095 | Logboek ondertekenen | gedeeltelijk |
| 2096 | Grafische tijdlijn van dag | af |
| 2097 | Logboekbewaring instellen | af |
| 2098 | Afdruk van logboek | gedeeltelijk |
| 2099 | Melding bij logprobleem | af |
| 2100 | Controlesom van logboek | af |
| 2101 | Vergrendeling tijdens inname | open |
| 2102 | Schermslot tijdens kopiëren | open |
| 2103 | Pincode voor kritieke handelingen | open |
| 2104 | Sessie vergrendelen bij inactiviteit | open |
| 2108 | Uitloggen na inactiviteit | open |
| 2109 | Wachtwoord voor het archief | open |
| 2114 | Vergrendeling van instellingen | open |
| 2115 | Beschermde mappen tijdens inname | open |
| 2121 | Scannen van de kaart | open |
| 2122 | Virusscan voor inname | open |
| 2123 | Besmetting melden | open |
| 2124 | Scan externe schijven | open |
| 2125 | USB-poorten beperken | open |
| 2126 | Automatisch scannen na inname | open |
| 2127 | Quarantaine bij besmetting | open |
| 2128 | Verdachte bestanden isoleren | open |
| 2129 | Scanresultaat loggen | open |
| 2130 | Scannen zonder vertraging | open |
| 2131 | Onbekende extensies weren | open |
| 2132 | Autorun uitschakelen | open |
| 2133 | Script in bestand detecteren | open |
| 2134 | Scanvoorkeur per bron | open |
| 2135 | Melding naar beheerder | open |
| 2136 | Scanbewijs in levering | open |
| 2137 | Netwerkbron scannen | open |
| 2138 | Handmatige scan starten | open |
| 2139 | Scangeschiedenis bekijken | open |
| 2140 | Eigen scanregels toevoegen | open |
| 2141 | Stroomloze herstart | open |
| 2147 | Stroomuitval vastleggen | open |
| 2160 | Veilige uitschakelprocedure | open |
| 2161 | Rampenplan in de app | open |
| 2162 | Noodprocedure per productie | open |
| 2163 | Brand bij de opslag | open |
| 2164 | Waterschade protocol | open |
| 2165 | Evacuatie van materiaal | open |
| 2166 | Noodcontacten in app | open |
| 2167 | Uitwijklocatie instellen | open |
| 2168 | Herstelplan na ramp | open |
| 2169 | Back-upcrew inschakelen | open |
| 2170 | Mobiele noodunit | open |
| 2171 | Draaiboek noodscenario | open |
| 2172 | Prioriteiten bij ramp | open |
| 2173 | Offline noodmodus | open |
| 2174 | Samenkomen op noodlocatie | open |
| 2175 | Kerngegevens mee naar buiten | open |
| 2176 | Oefening vastleggen | open |
| 2177 | Noodscenario per klant | open |
| 2178 | Contactboom bij calamiteit | open |
| 2179 | Herstel na brandschade | open |
| 2180 | Evaluatie na incident | open |
| 2181 | Gezondheid van SSD's meten | open |
| 2182 | Schijftemperatuur bewaken | open |
| 2183 | Uren en leesvolume tonen | open |
| 2184 | Geschreven volume per schijf | open |
| 2185 | Slijtage voorspellen | open |
| 2186 | Voorspelde levensduur | open |
| 2187 | Waarschuwing bij einde leven | open |
| 2188 | Schijfvervanging plannen | open |
| 2189 | Beschikbare ruimte per schijf | open |
| 2190 | Groei per draaidag bewaken | open |
| 2191 | Belasting verdelen over schijven | open |
| 2192 | Twee schijven als paar | open |
| 2193 | Schijfstatus in één overzicht | open |
| 2194 | Leessnelheid testen | open |
| 2195 | Schrijfsnelheid testen | open |
| 2196 | Schijf losgeraakt melden | open |
| 2197 | Herstel na schijfverlies | open |
| 2198 | Twee schijven vergelijken | open |
| 2199 | Kabel en poort controleren | open |
| 2200 | Schijfwissel registreren | open |
| 2281 | Budget per productie | open |
| 2282 | Prognose op opnametempo | open |
| 2283 | Groeicurve van de opslag | open |
| 2284 | Drempel per schijf | open |
| 2285 | Prijs per terabyte opslag | open |
| 2286 | Levensduur van een volume | open |
| 2287 | Ruimte voor ruwe bestanden | open |
| 2288 | Bewaartermijn meetellen | open |
| 2289 | Seizoenspieken voorspellen | open |
| 2290 | Kosten van koude opslag | open |
| 2291 | Budgetoverschrijding melden | open |
| 2292 | Ruimte vrijgeven op termijn | open |
| 2293 | Besteld versus aanwezig | open |
| 2294 | Dag van vollopping | open |
| 2295 | Kosten per opname-uur | open |
| 2296 | Noodreserve inbouwen | open |
| 2297 | Dagbudget op de set | open |
| 2298 | Extra ruimte voor proxies | open |
| 2299 | Cloudopslag naast schijf | open |
| 2300 | Meerjarenprognose opslag | open |
| 2322 | Doel per productie | open |
| 2324 | Upload direct na ingest | open |
| 2333 | Cloud als derde exemplaar | open |
| 2341 | Maandkosten per productie | open |
| 2346 | Factuurcontrole per maand | open |
| 2350 | Tarieven actueel houden | open |
| 2354 | Kosten per klant doorrekenen | open |
| 2357 | Kosten van onbeheer | open |
| 2359 | Prijs per levering | open |
| 2363 | Eigen beveiligde tunnel | open |
| 2365 | Zwakke verbinding weigeren | open |
| 2367 | Bewijs van verzending | open |
| 2370 | Aparte uploadkanalen | open |
| 2381 | Beschikbaarheid meten | open |
| 2383 | Storingstijd registreren | open |
| 2543 | Afleverformulier genereren | open |
| 2581 | Dagrapport van de ingest | af |
| 2582 | Weekoverzicht per klant | af |
| 2583 | Maandrapport opstellen | af |
| 2584 | Rapportuna per draaidag | af |
| 2585 | Export van het dagrapport | af |
| 2586 | Rapportage per operator | gedeeltelijk |
| 2587 | Urenoverzicht per productie | gedeeltelijk |
| 2588 | Productievoortgang in cijfers | gedeeltelijk |
| 2589 | Bestandsstatistieken per dag | af |
| 2590 | Foutstatistieken per week | af |
| 2591 | Snelheidsrapport per schijf | gedeeltelijk |
| 2592 | Rapportage naar de leiding | af |
| 2593 | Grafiek van de week | af |
| 2594 | Automatisch dagverslag | af |
| 2595 | Verslag per team | gedeeltelijk |
| 2596 | Verzamelrapport per maand | gedeeltelijk |
| 2597 | Klantvriendelijk weekrapport | af |
| 2598 | Rapportage op vaste tijden | af |
| 2599 | Vergelijk dag met dag | af |
| 2600 | Jaaroverzicht van opdrachten | af |
| 2601 | Storingsticket per kaart | af |
| 2602 | Foutcode bij inname | af |
| 2603 | Escalatieladder bij storing | af |
| 2604 | Incidenttijdlijn opbouwen | af |
| 2605 | Lezerstoring herkennen | gedeeltelijk |
| 2606 | Schijffout doorgeven | af |
| 2607 | Stroomuitval herstartlog | af |
| 2608 | Netwerkstoring melden | af |
| 2609 | Storingen ordenen op soort | af |
| 2610 | Ernstniveau per incident | af |
| 2611 | Herstelactie vastleggen | af |
| 2612 | Reproduceerstappen bewaren | af |
| 2613 | Storingsmelding per bericht | af |
| 2614 | Dashboard voor incidenten | af |
| 2615 | Wekelijks storingsoverzicht | gedeeltelijk |
| 2616 | Onderhoudsmelding koppelen | af |
| 2617 | Storing aan de klant melden | gedeeltelijk |
| 2618 | Storingsrapport genereren | af |
| 2619 | Handmatige storingsnotitie | af |
| 2620 | Storingshistorie per machine | af |
| 2622 | Eigen huisstijl in het rapport | open |
| 2630 | Automatische rapportverzending | open |
| 2633 | Rapport als PDF en spreadsheet | open |
| 2641 | Bewijskluis per productie | open |
| 2661 | Proxyresolutie kiezen | af |
| 2662 | Halve resolutie preview | af |
| 2663 | Snelle scrubproxy | af |
| 2664 | Preview zonder omzetten | af |
| 2665 | Meerdere proxyformaten | af |
| 2666 | Proxy naar de cloud zetten | af |
| 2667 | Reviewlink genereren | gedeeltelijk |
| 2668 | Watermerk op de preview | af |
| 2669 | Preview op een tablet | af |
| 2670 | Proxies per scène | af |
| 2671 | Lichte montageversie | af |
| 2672 | Proxycache beheren | af |
| 2673 | Tijdcode in de preview | af |
| 2674 | Voorvertoning op de set | af |
| 2675 | Directe proxy bij inname | gedeeltelijk |
| 2676 | Proxykleur behouden | gedeeltelijk |
| 2677 | Soepele previewbuffering | gedeeltelijk |
| 2678 | Proxy opruimen na montage | af |
| 2679 | Referentiepreview delen | af |
| 2680 | Preview op afstand bekijken | gedeeltelijk |
| 2861 | Materiaal van derden innemen | af |
| 2862 | Externe levering registreren | af |
| 2863 | Kaart van een ander bedrijf | af |
| 2864 | Droneleverancier-materiaal innemen | af |
| 2865 | Materiaal uit het buitenland | gedeeltelijk |
| 2866 | Onbekende camera behandelen | af |
| 2867 | Externe harde schijf innemen | af |
| 2868 | USB-stick verwerken | af |
| 2869 | WeTransfer-bijlage innemen | gedeeltelijk |
| 2870 | Materiaal van een tweede unit | af |
| 2871 | Kleurprofiel van derden | gedeeltelijk |
| 2872 | Verplichte leveringscheck | af |
| 2873 | Bronherkomst vastleggen | af |
| 2874 | Leveringsbewijs genereren | af |
| 2875 | Externe bestanden hernoemen | af |
| 2876 | Materiaal quarantaine plaatsen | af |
| 2877 | Onbekende codec accepteren | af |
| 2878 | Leveringsafwijking melden | af |
| 2879 | Vertrouwde leverancierslijst | af |
| 2880 | Materiaal van derden archiveren | af |
| 2902 | Handmatige update starten | open |
| 2941 | Diagnosepakket maken | af |
| 2942 | Logboeken downloaden | af |
| 2943 | Foutcode opzoeken | af |
| 2944 | Externe hulp op afstand | gedeeltelijk |
| 2945 | Scherm delen met support | gedeeltelijk |
| 2946 | Automatische foutmelding | gedeeltelijk |
| 2947 | Crashrapport versturen | gedeeltelijk |
| 2948 | Zelfdiagnose bij opstarten | af |
| 2949 | Netwerkdiagnose uitvoeren | gedeeltelijk |
| 2950 | Schijfdiagnose starten | af |
| 2951 | Prestatieprofiel meten | af |
| 2952 | Fout reproduceren | af |
| 2953 | Interne statuspagina | af |
| 2954 | Onderhoudsmodus inschakelen | af |
| 2955 | Veilige modus starten | af |
| 2956 | Technische samenvatting sturen | gedeeltelijk |
| 2957 | Supportticket aanmaken | af |
| 2958 | Terugkerende fout herkennen | af |
| 2959 | Verbinding testen met de server | gedeeltelijk |
| 2960 | Op afstand meekijken | gedeeltelijk |
| 2961 | Ingebouwde uitleg | af |
| 2962 | Interactieve rondleiding | af |
| 2963 | Video-uitleg per taak | af |
| 2964 | Overzicht van sneltoetsen | af |
| 2965 | Oefenmodus zonder camera | af |
| 2966 | Cursus voor nieuwe medewerkers | af |
| 2967 | Kennisbank in de software | af |
| 2968 | Vragenbank in de software | af |
| 2969 | Handleiding genereren | af |
| 2970 | Documentatie per versie | af |
| 2971 | Kleine tips bij het opstarten | af |
| 2972 | Nieuwe functies uitgelicht | af |
| 2973 | Toets na de opleiding | af |
| 2974 | Oefendraaidag naspelen | af |
| 2975 | Naslagwerk op de telefoon | af |
| 2976 | Scenariohulp bij storingen | af |
| 2977 | Nieuwsbericht binnen de software | af |
| 2978 | Helpfunctie doorzoeken | af |
| 2979 | Kortere uitleg bij foutmelding | af |
| 2980 | Opleidingsvoortgang bijhouden | af |

---

Deze lijst wordt met `tools/maak_voortgang.py` opnieuw opgebouwd zodra er werk is
afgerond; de status staat in dat script, niet in dit bestand.
