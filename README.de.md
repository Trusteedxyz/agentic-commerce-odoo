[English](README.md) | [Español](README.es.md) | [Français](README.fr.md) | **Deutsch**

# Trusteed Agentic Commerce für Odoo

Prüfen Sie zuerst Ihren Shop: <https://trusteed.xyz/en/audit> · Agenturen und Integratoren: <https://trusteed.xyz/en/partners> (auf Englisch)

KI-Agenten können jetzt für Menschen einkaufen. Mit diesem Addon legen Sie fest, was ein Agent in Ihrem Odoo-Shop tun darf, und es hält fest, was er getan hat, sofern ein Beleg ausgestellt wird.

Trusteed hält nie Ihr Geld und sieht nie Kartennummern: Das Addon wickelt keine Zahlungen mit echtem Geld ab, und Ihre eigenen Odoo-Zahlungsarten bleiben unverändert. Das Addon ist kostenlos.

## Was Sie bekommen

- **Ihre Regeln, geprüft bei der Bestellbestätigung.** Setzen Sie Grenzen wie einen maximalen Bestellbetrag, gesperrte Länder, gesperrte Kategorien und Geschäftszeiten, und entscheiden Sie, welche Agenten kaufen dürfen. Bei der Bestätigung einer Bestellung bittet das Addon Trusteed, Ihre Regeln zu prüfen; eine blockierte Bestellung wird abgelehnt.
- **Signierte Belege, wo einer ausgestellt wird.** Trusteed signiert den Trust Receipt, und jede spätere Änderung wird erkannt. Ob ein Beleg ausgestellt wird, hängt davon ab, wie der Kauf zustande kam. Die ausgestellten Belege stehen unter **My Sales → AI Sales**. Wenn Sie eine Kundenrechnung oder Gutschrift buchen, fragt das Addon bei Trusteed den Beleg zu dieser Bestellung an und hängt ihn, falls vorhanden, an die Rechnung an. Ein Beleg ist ein überprüfbarer Nachweis dessen, was geschah und was Ihre Regeln entschieden haben. Er ist keine qualifizierte elektronische Signatur und kein qualifizierter Zeitstempel und daher allein kein fertiger Nachweis für eine Bank oder ein Gericht.
- **Ein Überblick über die Agentenaktivität.** Sehen Sie, welche Agenten kamen, was sie kauften und wie oft, und sperren oder erlauben Sie einen bestimmten Agenten. Manche Zahlen erscheinen nur, wenn Trusteed die Daten hat; lässt sich eine Zahl nicht messen, steht im Panel „nicht gemessen“.
- **Eine Prüfung dessen, was Agenten tatsächlich sehen.** **Agent Readiness** vergleicht, was Ihr Shop ankündigt, mit dem, was er tatsächlich antwortet, und sagt, was nicht geprüft werden konnte und warum. Sie hat drei unabhängige Ansichten (was andere sagen, was Sie versprechen gegenüber dem, was Sie tun, was wir beobachtet haben) und führt sie nie zu einer einzigen Bewertung zusammen.

### Wo jeder Teil steht

| Status                          | Was                                                                                                                                                                                                                                     |
| ------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Verfügbar                       | **Agent Readiness**                                                                                                                                                                                                                     |
| Mit Begleitung                  | Regeln bei der Bestellbestätigung (die neueste Version ist noch nicht in einem echten Odoo geprüft), signierte Belege (Liste und Anhang an Rechnungen), Liefer- und Gutschriftsereignisse, optionale Synchronisierung des PayPal-Kontos |
| In Erprobung                    | Signaturprüfung von Agentenanfragen (`verify-agent-signature`; in Odoo 18 nur aus Code erreichbar)                                                                                                                                      |
| In Erprobung (ohne echtes Geld) | Zahlungen, die ein Agent selbst über Trusteed abwickelt (x402)                                                                                                                                                                          |
| Geplant                         | ACP- und AP2-Zahlungen aus diesem Addon starten (`dispatch-payment-acp`, `dispatch-payment-ap2`); das Tool `sign-trust-receipt`                                                                                                         |

## Screenshots

| Trust Center                                     | My Sales → Meine Bestellungen                             | My Sales → AI Sales                               |
| ------------------------------------------------ | --------------------------------------------------------- | ------------------------------------------------- |
| ![Trust Center](screenshots/01-trust-center.png) | ![Meine Bestellungen](screenshots/02-my-sales-orders.png) | ![AI Sales](screenshots/03-my-sales-ai-sales.png) |

| My Sales → Schlüssel                           | My Sales → Audit                            | Einstellungen                                 |
| ---------------------------------------------- | ------------------------------------------- | --------------------------------------------- |
| ![Schlüssel](screenshots/04-my-sales-keys.png) | ![Audit](screenshots/05-my-sales-audit.png) | ![Einstellungen](screenshots/06-settings.png) |

| Schnelleinrichtungs-Assistent                       | Agent Readiness                                        |
| --------------------------------------------------- | ------------------------------------------------------ |
| ![Assistent](screenshots/07-quick-setup-wizard.png) | ![Agent Readiness](screenshots/08-agent-readiness.png) |

Wenn ein Kauf über den MCP-Checkout von Trusteed läuft und der Beleg ausgestellt wird, ist er ein signierter Nachweis, in dem jede spätere Änderung erkannt wird (JWS Ed25519, ohne qualifizierten Zeitstempel). Er steht unter **My Sales → AI Sales**. Signierschlüssel und ein Audit-Protokoll finden Sie im selben Menü **My Sales**, und der Bildschirm **Trust Center** zeigt den Gesamt-Vertrauenswert Ihres Shops. Ein Beleg zeigt nicht, wer der Agent oder der Käufer ist. Käufe über andere Wege werden getrennt gemessen.

## Funktionen

Trusteed vereint ein Trust Center, ein Hauptbuch signierter Belege und 5 native agentische Tools in einem einzigen Odoo-Addon.

- Trust Center: Vertrauenswert des Shops, signierte Trust Receipts, Signierschlüssel, Audit-Protokoll.
- My Sales: Bestellungen, Verkäufe an KI-Agenten, Signierschlüssel und Audit-Protokoll, alles in einem Menü.
- Agent Readiness: eigener Menüeintrag, beschrieben unter [Das Dashboard zur Agenten-Bereitschaft](#das-dashboard-zur-agenten-bereitschaft).
- 5 native KI-Tools, bereitgestellt über `ir.actions.server` (`usage='ai_tool'`): `sign-trust-receipt`, `verify-agent-signature`, `dispatch-payment-acp`, `dispatch-payment-x402`, `dispatch-payment-ap2`. Heute sind nur einige nutzbar, siehe [Status der nativen KI-Tools](#status-der-nativen-ki-tools).
- Vertrauensabzeichen an Bestellungen: reserviert; in dieser Version wird es nicht angezeigt (es wird noch nicht berechnet).
- Automatisches Anhängen des Belegs: Beim Buchen einer Kundenrechnung oder Gutschrift fragt das Addon bei Trusteed den signierten Beleg zu dieser Bestellung an und hängt ihn, falls vorhanden, an die Rechnung an.
- Multi-Company-Unterstützung: stille Neuverbindung und ein Hinweis (Toast), wenn die aktive Firma wechselt.
- Assistent für die Schnelleinrichtung: ein Onboarding-Ablauf in 4 Schritten, der Ihre Odoo-Instanz mit Trusteed verbindet.
- Fail-Closed-Standardeinstellungen: SSRF-geschützte ausgehende Aufrufe und nur HTTPS.

### Status der nativen KI-Tools

Alle fünf Tools werden bei der Installation registriert. Die Schalter finden Sie unter **Einstellungen → Trusteed**; die drei Zahlungs-Tools bleiben aus, bis Sie sie einschalten.

| Tool                     | Standard        | Status heute                                                                                                                                                                                                                              |
| ------------------------ | --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `verify-agent-signature` | aktiviert       | **In Erprobung**: Das Backend von Trusteed prüft die RFC-9421-Signatur; noch nicht in einer produktiven Odoo-Installation geprüft; in Odoo 18 ist das Tool nur aus Code erreichbar                                                        |
| `dispatch-payment-x402`  | **deaktiviert** | **In Erprobung (ohne echtes Geld)**; Opt-in, Sie aktivieren es selbst                                                                                                                                                                     |
| `dispatch-payment-acp`   | **deaktiviert** | **Geplant**: Das Addon kann heute keine ACP-Zahlung starten. Der Aufruf des Tools endet immer in einer Fehlermeldung, die das erklärt, auch wenn der Schalter an ist. Die ACP-Zahlungen selbst sind in Erprobung (ohne echtes Geld)       |
| `dispatch-payment-ap2`   | **deaktiviert** | **Geplant**: Noch kein Backend bereitgestellt, das Tool meldet sich daher immer als nicht verfügbar, egal, was der Schalter sagt                                                                                                          |
| `sign-trust-receipt`     | aktiviert       | **Geplant**: Noch kein Backend bereitgestellt, das Tool meldet sich daher immer als nicht verfügbar, egal, was der Schalter sagt. Belege stellt weiterhin der Checkout-Ablauf aus, und Sie können sie unter **My Sales → AI Sales** lesen |

Wenn Sie einen Schalter einschalten, wird ein Tool ohne bereitgestelltes Backend dadurch nie nutzbar. Der Schalter merkt sich nur Ihre Einstellung für den Zeitpunkt, an dem dieses Backend erscheint.

**Tool-Erkennung.** `usage='ai_tool'` wird von Odoos AI App in **Odoo 19.0** vollständig unterstützt. In der Serie Odoo 18.x, auf die dieses Addon zielt, existiert das Feld, aber die Erkennungsoberfläche der AI App zeigt diese Aktionen womöglich nicht an. Programmatisch bleiben sie aufrufbar (`env.ref(...).run()`). Aufrufen können sie nur Mitglieder der Gruppe Trusteed Administrator.

## Kompatibilität

| Komponente     | Unterstützt                                                                                                                             |
| -------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| Odoo           | 18.0                                                                                                                                    |
| Bereitstellung | Odoo.sh oder On-Premise-Installation; **nicht** verfügbar bei Odoo Online (SaaS), das benutzerdefinierte Drittanbieter-Module blockiert |

## Voraussetzungen

- Odoo 18.0, auf Odoo.sh oder einer On-Premise-Installation
- Ein Trusteed-Konto ([kostenlos registrieren auf trusteed.xyz](https://trusteed.xyz))
- Odoo-Apps (werden automatisch als Abhängigkeiten installiert): `base`, `web`, `mail`, `sale`, `account`, `stock`, `sale_stock`
- Python-Paket `cryptography`: Es steht im Manifest unter `external_dependencies`, und Odoo verweigert die Installation des Addons ohne dieses Paket. Es dient der Ed25519-Signaturprüfung des Regel-Snapshots, der Prüfung der Agenten-Tokens und der JCS-Kanonisierung nach RFC 8785. Installieren Sie es mit `pip install cryptography` auf dem Odoo-Server (bei Odoo.sh: in Ihre `requirements.txt` aufnehmen).

## Installation

### Manuelle Installation

1. **Laden Sie die installierbare `.zip`** aus dem neuesten GitHub-Release herunter:
   [**⬇ Neueste Version herunterladen**](https://github.com/Trusteedxyz/agentic-commerce-odoo/releases/latest).
   Die `.zip` hängt an diesem Release. Ältere Versionen finden Sie auf der
   [Releases-Seite](https://github.com/Trusteedxyz/agentic-commerce-odoo/releases).
2. Entpacken Sie sie in Ihren Odoo-`addons_path`. Der entpackte Ordner muss `trusteed` heißen, der technische Name des Addons.
3. Starten Sie Odoo neu: `systemctl restart odoo` (oder das Äquivalent für Ihre Bereitstellung).
4. Im Odoo-Back-Office: **Einstellungen → Entwicklermodus aktivieren**.
5. **Einstellungen → Apps → App-Liste aktualisieren**, dann nach „Trusteed“ suchen und auf **Installieren** klicken.
6. Öffnen Sie das neue Menü **Trusteed**. Der Schnelleinrichtungs-Assistent öffnet sich automatisch.

**Bestehende Installation aktualisieren:** Ersetzen Sie den Ordner durch die neue Version, starten Sie Odoo neu und aktualisieren Sie das Modul (**Apps → Trusteed → Aktualisieren**, oder `-u trusteed`). Ohne diesen Schritt zeigt Odoo weiter das vorherige Panel an.

### Aus dem Quellcode (Zip selbst erstellen)

```bash
git clone https://github.com/Trusteedxyz/agentic-commerce-odoo.git
cd agentic-commerce-odoo
bash bin/build-zip.sh   # erzeugt dist/trusteed-agentic-commerce-odoo-<version>.zip
```

### Docker / lokale Entwicklung

Um das Addon in Docker auszuprobieren, starten Sie einen beliebigen Standard-Container für Odoo 18 (siehe das [offizielle Odoo-Image](https://hub.docker.com/_/odoo)) und mounten Sie den entpackten Ordner `trusteed` in einen Pfad, der im `addons_path` dieses Containers steht.

Dann in Odoo: **Einstellungen → Apps → Trusteed → Installieren**.

## Konfiguration

Der Schnelleinrichtungs-Assistent (**Trusteed → Quick Setup**) führt durch den ganzen Ablauf:

1. **Willkommen**: bestätigt die Voraussetzungen (ein Trusteed-Konto und ausgehendes HTTPS vom Odoo-Server).
2. **Verbinden**: öffnet das Trusteed-Portal unter [trusteed.xyz/dashboard](https://trusteed.xyz/dashboard), wo Sie zu **Store verbinden → Odoo** gehen.
3. **Zugangsdaten**: Fügen Sie Ihre **Merchant ID** und Ihr **Bootstrap Secret** ein (64 Hex-Zeichen).
4. **Test**: prüft die Verbindung vor dem Abschluss.

Zugangsdaten können Sie auch direkt unter **Einstellungen → Trusteed** eingeben, ohne den Assistenten zu durchlaufen.

### Systemparameter

| `ir.config_parameter`-Schlüssel | Standard                   | Zweck                                                                              |
| ------------------------------- | -------------------------- | ---------------------------------------------------------------------------------- |
| `trusteed.merchant_id`          | _(leer)_                   | Von Trusteed ausgestellte Merchant ID                                              |
| `trusteed.bootstrap_secret`     | _(leer)_                   | Bootstrap-Secret mit 64 Hex-Zeichen, `password=True`, beschränkt auf `group_admin` |
| `trusteed.api_base`             | `https://api.trusteed.xyz` | Endpunkt des Trusteed-Backends                                                     |

## Admin-Menüs

Nach der Installation erscheint im Odoo-Back-Office für Mitglieder der Gruppe Trusteed Administrator ein Menü **Trusteed** auf oberster Ebene:

| Menü            | Beschreibung                                                                                                                     |
| --------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| Quick Setup     | Onboarding-Assistent in 4 Schritten                                                                                              |
| Trust Center    | Überblick über den Vertrauenswert des Shops                                                                                      |
| My Sales        | Meine Bestellungen, AI Sales, Schlüssel und Audit an einem Ort                                                                   |
| Agent Readiness | Seite „Können KI-Agenten hier kaufen?“, siehe unten                                                                              |
| Einstellungen   | Merchant ID, Bootstrap Secret, API-Basis-URL, Adresse der Rückgabeseite, Synchronisierung des PayPal-Kontos und Schalter je Tool |

Das Admin-Panel ist ein Bundle, das mit den Konnektoren für WooCommerce und PrestaShop geteilt wird. Die Tabelle oben ist die vollständige Liste dessen, was Sie im Odoo-Back-Office öffnen können.

## Regeldurchsetzung beim Checkout

Über das Trust Center hinaus installiert das Addon eine Durchsetzungsschicht, die auf den eigenen Verkaufsaufträgen des Shops läuft (`models/sale_order_enforcement.py` und die Dateien drumherum). Im Überblick:

- Sie fängt die Bestätigung des Verkaufsauftrags über alle drei Eintrittspfade ab (das `action_confirm` aus Oberfläche und RPC, das Anlegen eines Auftrags direkt mit `state='sale'` und das Schreiben von `state='sale'` auf einen bestehenden Auftrag), sodass ein Headless-Client per XML-RPC oder JSON-RPC die Prüfung nicht umgehen kann.
- Bei jeder Bestätigung holt sie Ihren Regel-Snapshot von Trusteed, prüft dessen Ed25519-JWS-Signatur und hält ihn 5 Minuten im Prozess-Cache.
- Liegt ein Agenten-Token vor, wird es offline geprüft. Eine BLOCK-Entscheidung verweigert die Bestätigung mit einem Fehler `trusteed:R0xx`, der die auslösende Regel nennt.
- Ist Trusteed oder sind Ihre Regeln nicht erreichbar, geht die Bestellung einer Person durch; nur Ihre eigenen Regeln, die für alle gelten (zum Beispiel eine Obergrenze für den Bestellbetrag), lokal angewendet anhand der letzten signierten Kopie, können sie noch stoppen. Die Bestellung eines Agenten folgt dem Fallback-Modus: `strict` blockiert sie; `balanced` und `permissive` lassen sie durch. Selbst dann wird eine Agentenbestellung mit Token zurückgehalten, wenn die signierten Regeln nicht geladen werden können oder die Signaturprüfung nicht bestehen. Der Kill-Switch stoppt nur Agentenbestellungen. Ein Fehler in unserem eigenen Code lässt nie eine Agentenbestellung durch.
- Eine geplante Aktion, „Trusteed CEL: Refresh Rule Snapshot“ (`data/cron.xml`), wärmt diesen Snapshot-Cache alle 5 Minuten vor, damit der erste Auftrag jedes Intervalls nicht die Latenz des Kaltabrufs zahlt. Sie finden und deaktivieren sie unter **Einstellungen → Technisch → Automatisierung → Geplante Aktionen**.

## Was Ihren Shop verlässt

Alle Anfragen nutzen HTTPS und gehen an die API von Trusteed (`api.trusteed.xyz`, sofern Sie keine andere trusteed.xyz-Adresse festlegen). Kurz gefasst:

- **Bei der Bestätigung einer Bestellung, auch bei normalen Kunden ohne jeden KI-Agenten** (die Prüfung setzt Regeln voraus, die Trusteed auswertet): Bestellsumme, Währung, Anzahl der Positionen, Rechnungs- und Lieferland, Kennung der Zahlungsart, Gutscheincodes, Produkt-ID, Menge und Stückpreis jeder Position sowie aus der Bestellung abgeleitete Signale (Produktkategorien, niedrigster Lagerbestand, Abonnement, Betrag gespeicherten Werts, ob der Kunde ein Unternehmen ist, Preisabweichung gegenüber dem Listenpreis und ein Ja/Nein, wenn die Lieferstraße wie ein Postfach aussieht). Nicht der Name, die E-Mail, die Telefonnummer oder die Anschrift des Kunden.
- **Regel-Download**: Das Addon lädt Ihre signierten Regeln von Trusteed. Eine geplante Aktion aktualisiert sie alle 5 Minuten. In dieser Anfrage reisen nur Ihre Händler- und Installationskennungen mit.
- **Wenn ein Trusteed-Administrator eines der KI-Tools des Addons ausführt**: die Argumente dieses Tools.
- **Wenn die Bestellung ein Agenten-Token trägt**: die Agentenkennung, der Einmalcode des Tokens und sein Ablauf, um ein wiederverwendetes Token zu erkennen.
- **Bei der Validierung einer Lieferung** (eine ausgehende Bewegung, die mit einem Verkaufsauftrag verknüpft ist), für jede Bestellung und nicht nur für Agentenbestellungen: Bestell-ID und -nummer, ID und Name der Bewegung, Firmen-ID, Bestell- und Lieferdatum, die Stunden dazwischen, Summe und Währung sowie die Agentenkennung, falls vorhanden.
- **Beim Buchen einer Kundengutschrift**: Bestellreferenz, ID und Nummer der Gutschrift, ID der stornierten Rechnung, Betrag, Währung, Firmen-ID, ob der Käufer oder jemand anderes storniert hat, und die Agentenkennung, falls vorhanden. Gutschriften zu unbezahlten oder mehr als 90 Tage alten Rechnungen werden nicht gesendet.
- **Beim Buchen einer Kundenrechnung oder Gutschrift**: eine Anfrage nach dem Beleg dieser Bestellung. Sie enthält die Bestellreferenz (das Ursprungsdokument der Rechnung oder ihre Nummer) und ein kurzlebiges signiertes Token mit Ihrer Merchant-ID, dem Datenbanknamen und der Firmen-ID. Der Systemparameter `trusteed.jws_agent_orders_only` mit dem Wert `1` beschränkt sie auf Rechnungen von Agentenbestellungen.
- **Bei der Installation des Addons oder wenn sich seine Version ändert**: seine Version und welche Warenkorb-Signale es liefern kann.
- **Wenn Sie die Rückgabeseite festlegen**: die Adresse dieser Seite und das Datum, an dem Sie sie festgelegt haben. Leer wird nichts gesendet.
- **Wenn Sie Sync PayPal account einschalten** (standardmäßig aus): die PayPal-REST-Client-ID und das Secret des PayPal-Providers von Odoo, von Ihrem Server an Trusteed gesendet beim Einschalten und erneut, wenn sie sich ändern.
- **Wenn Sie das Panel öffnen**: Ihr Bootstrap Secret wird gegen ein kurzlebiges Token getauscht, um die Panel-Daten zu lesen.
- **Wenn Sie das Addon deinstallieren**: Trusteed wird benachrichtigt, Ihren Shop zu deaktivieren. Ist Trusteed nicht erreichbar, läuft die Deinstallation weiter.

## FAQ

**Welche Daten werden übermittelt?** Siehe [Was Ihren Shop verlässt](#was-ihren-shop-verlässt). Das Addon sendet keine Namen, E-Mail-Adressen, Telefonnummern oder Anschriften von Kunden, und Kartenzahlungsdaten laufen nie über Trusteed. Es sendet bei der Bestellbestätigung den Warenkorb, auch bei normalen Kunden.

**Welche Agenten werden unterstützt?** Agenten, die über den MCP-Checkout von Trusteed kaufen, zum Beispiel Claude oder ChatGPT. Die KI-Tools des Addons kann jeder Client aufrufen, der sie unterstützt, darunter Claude Desktop, aber heute ist nur `verify-agent-signature` nutzbar, und in Odoo 18 nur aus Code (siehe [Status der nativen KI-Tools](#status-der-nativen-ki-tools)), und Odoos AI App zeigt diese Tools nur in Odoo 19.0 zuverlässig an.

**Verlangsamt es meinen Shop?** Die Regeln werden bei der Bestellbestätigung synchron geprüft. Das Addon wartet höchstens 5 Sekunden auf die Prüfung, und die Regeln werden 5 Minuten zwischengespeichert. Beim Buchen einer Rechnung wartet es zudem höchstens einige Sekunden auf die Belegabfrage.

**Was, wenn Trusteed nicht erreichbar ist?** Die Bestellung einer Person wird deshalb nie blockiert. Nur Ihre eigenen Regeln, die für alle gelten, etwa eine Obergrenze für den Bestellbetrag, werden lokal anhand der letzten signierten Kopie Ihrer Regeln angewendet. Was mit der Bestellung eines Agenten geschieht, hängt vom Fallback-Modus ab: siehe [Regeldurchsetzung beim Checkout](#regeldurchsetzung-beim-checkout).

**Kann ich es auf Odoo Online (SaaS) installieren?** Nein. Odoo Online erlaubt keine benutzerdefinierten Drittanbieter-Module, und das Installationsprogramm verweigert dort die Ausführung. Nutzen Sie Odoo.sh oder eine On-Premise-Installation.

## Das Dashboard zur Agenten-Bereitschaft

**Können KI-Agenten hier kaufen?** ist eine Seite in Ihrem Verwaltungsbereich, die eine
einzige Frage beantwortet: Wenn ein KI-Einkaufsagent Ihren Shop besucht, bekommt
er dann das, was Sie glauben, dass er bekommt?

Es wird nie eine einzelne Note angezeigt. Drei Spalten, nie gemittelt, weil sie
unterschiedliche Fragen beantworten und sich zu Recht widersprechen können:

| Spalte                                                   | Was sie bedeutet                                                                                                                                                           |
| -------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Was ein Dritter sagt**                                 | Das Urteil eines externen Scanners, wörtlich zitiert. Nie in eine eigene Skala umgedeutet: Sobald wir die Note eines anderen umrechnen, bewerten wir unsere eigene Prüfung |
| **Stimmt überein, was Sie sagen, mit dem, was Sie tun?** | 16 Prüfungen, die vergleichen, was Ihr Shop _ankündigt_, mit dem, was er _tatsächlich antwortet_. Das kann kein externer Scanner leisten: Es braucht Ihre Zugangsdaten     |
| **Was wir gesehen haben**                                | Echter Agentenverkehr im gewählten Zeitraum: welche Agenten kamen, welche Tools sie nutzten, wie weit sie kamen und wo sie scheiterten                                     |

Eine Prüfung, die nicht laufen konnte, wird als „nicht geprüft“ ausgewiesen,
mit Begründung. Sie wird nie stillschweigend verworfen und nie als bestanden
gezählt. „Wir konnten nicht nachsehen“ und „wir haben nachgesehen und es war in
Ordnung“ sind verschiedene Antworten, und die Seite sagt, welche gilt.

### Was jede Prüfung betrachtet

| Prüfung | Was sie erkennt                                                         |
| ------- | ----------------------------------------------------------------------- |
| C1      | Sie kündigen Tools an, die Ihr Shop nicht bereitstellt                  |
| C2      | Sie kündigen ein Checkout-Protokoll an, dessen Endpunkt nicht antwortet |
| C3      | Der Katalogpreis ist nicht der berechnete Preis                         |
| C4      | Als verfügbar angekündigt, obwohl nicht verfügbar                       |
| C5      | Ihre Rückgaberichtlinie sagt je nach Fundstelle etwas anderes           |
| C6      | Sie kündigen etwas als verfügbar an, das abgeschaltet ist               |
| C7      | Aktivierte Regeln, die mangels Daten nicht greifen können               |
| C8      | Ihre Regeln beobachten, blockieren aber nicht                           |
| C9      | Die angekündigte Identifizierungsmethode funktioniert nicht             |
| C10     | Ein Agent kann jeden Betrag ohne Ihre Bestätigung kaufen                |
| C11     | Die Verkaufsstelle verwendet abgelaufene Regeln                         |
| C12     | Vorgänge ohne signierten Beleg                                          |
| C13     | Angekündigte Adressen, die nicht funktionieren                          |
| C14     | Agenten sehen veraltete Daten Ihres Shops                               |
| C15     | Identitätsnachweise kurz vor dem Ablauf                                 |
| C16     | Die zugesagte Lieferzeit ist nicht die, die Sie einhalten               |

Einige Prüfungen brauchen mehr als Ihre Einstellungen, und die Seite sagt das,
statt eine Lücke zu lassen:

- Erfordert einen verbundenen Shop (C3, C4, C5, C14): Diese Prüfungen
  vergleichen mit Ihrem echten Katalog, und ohne Zugangsdaten gibt es nichts zu
  vergleichen.
- Erfordert ausgelieferte Bestellungen (C16): Diese Prüfung vergleicht, was Sie
  zusagen, mit dem, was Sie tatsächlich eingehalten haben, und das geht ohne
  Historie nicht.
- Diesmal gab es nichts zu vergleichen: C12 zum Beispiel hat nichts zu prüfen,
  bevor ein Agent tatsächlich einen Kauf abgeschlossen hat. Das ist keine
  schlechte Note.

Die Prüfungen laufen einmal täglich, und die Seite zeigt das Ergebnis mit seinem
Datum, damit ein Urteil von gestern auch wie eines von gestern aussieht. Ein
zwischengespeichertes „alles in Ordnung“, das als aktuell dargestellt wird,
wäre genau die Selbsttäuschung, die diese Seite aufdecken soll.

## Sicherheitsdanksagungen

Wir danken **MD Rabbi Hossain** ([LinkedIn](https://www.linkedin.com/in/csrrabbi/) · [X](https://x.com/csrrabbi)) für einen Responsible-Disclosure-Bericht zu unserem Identity Provider `auth.trusteed.xyz`.

Die zentrale Aussage des Berichts trifft zu: Unser Endpunkt für die dynamische OAuth-Client-Registrierung (`/oidc/register`, RFC 7591) akzeptiert Anfragen ohne Credential. Das ist beabsichtigt — unsere MCP-Konnektoren, einschließlich des Konnektors von Claude, registrieren sich über diesen Endpunkt selbst, bevor sie überhaupt autorisieren können, und ein dort verlangtes Credential würde sie funktionsunfähig machen. Der dadurch ermöglichte Zugriff ist Consent Phishing, eine Eigenschaft jedes offenen Flows zur dynamischen Registrierung und kein unauthentifizierter Zugriff, und er reicht nicht bis zum Checkout: Unser Zahlungspfad erfordert einen verifizierten Agent-Identity-Claim, den ein auf diese Weise erhaltenes Token nicht enthält.

Bei der Untersuchung des Berichts kam etwas zum Vorschein, das er nicht beanstandet hatte: Ein OAuth-Scope (`mcp:admin`) wurde in unseren Discovery-Dokumenten veröffentlicht und auf dem Zustimmungsbildschirm angeboten, aber kein Code setzte ihn durch — ein Token mit diesem Scope besaß exakt dieselben Berechtigungen wie `mcp:read`. Dieser Scope wurde plattformweit eingestellt. Die Korrektur befindet sich in unserer privaten API und unserem Dashboard, nicht in diesem Modul, aber wir halten die Danksagung hier fest, wie mit dem Meldenden vereinbart.

## Änderungsprotokoll

### 18.0.1.2.14

- Das Modul-Panel legt in der Administrationsseite keine globalen JavaScript-Variablen mehr an; diese konnten mit anderen Skripten kollidieren und das Panel leer lassen.
- Behoben: das Modul-Panel, das frühere Versionen in veraltetem Stand ausgeliefert haben: Die Zähler sagen, dass Käufe eine Freigabe brauchten, statt anzudeuten, dass sie noch warten.
- Neu: Spalte „Angegebener Name“ für Agenten in den Verkäufen und bei eingeladenen Agenten (Angabe des Agenten, von Trusteed nicht geprüft).
- Das Modul wie gewohnt aktualisieren (`-u trusteed`) und die Seite im Browser neu laden. Keine Datenbankänderung.

### 18.0.1.2.13

- Behoben: Bei Online-Zahlung konnte eine von einer Regel abgelehnte Bestellung belastet und unbestätigt bleiben. Die Regeln werden jetzt vor der Belastung geprüft.

- Behoben: Verstößt eine bereits bezahlte Bestellung gegen eine Regel, wird sie bestätigt und es wird eine Aufgabe zur Prüfung angelegt; sie wartet nur dann auf deine Entscheidung, wenn ein Agent mit verifizierter Berechtigung sie bezahlt hat.
- Behoben: Die Meldung, die der Käufer bei einer Ablehnung liest, ist ein einfacher Satz in seiner Sprache ohne interne Codes; Shop-Mitarbeiter sehen zusätzlich, welche Regel gegriffen hat.
- Behoben: Die Regeln für Produkte, Kategorien, Bestand, Mengen, Gutscheine, Geschenkkarten, Postfächer und Unternehmen ohne Bestellnummer gelten jetzt für die gesamte Bestellung.
- Behoben: Der strenge Modus lehnt Agenten, die deine Regeln einhalten, nicht mehr ab.
- Geändert: In den Zahlungsarten des Panels heißt die Schaltfläche «Trennen» jetzt «Gespeicherte Zugangsdaten löschen» und fragt vorher nach («Ja, löschen» / «Abbrechen»).
- Geändert: Die Auswirkungsansicht von «Meine Regeln» weist darauf hin, dass Regeln im Beobachtungsmodus nur zählen, wenn keine frühere Regel den Kauf blockiert hat.
- Geändert: Die Werkzeugliste bezeichnet `await_checkout_approval` als «Auf die Freigabe des Käufers warten».
- Verbessert: Die Regeln deines Shops gelten jetzt für mehr Bestellungen. Prüfe vor dem Update, welche aktiv sind.
- Prüfe diese Regeln vor dem Update, falls du sie aktiv hast: Rückgaberichtlinie (lehnt von einem Agenten gekaufte Dienstleistungen ab), Mindestbestand (lehnt Agenten ab, die ausverkaufte Produkte kaufen, auch wenn du sie weiterverkaufst), Unternehmen ohne Bestellnummer (gilt für jedes Unternehmen, das über einen Agenten kauft) und maximale Stückzahl (auch bei Angeboten, die dein Team bestätigt).
- Aktualisiere mit `-u trusteed`. Bis dahin kann weiter eingekauft werden; Log und eine Aufgabe nennen den genauen Befehl. Die Prüfung vor der Zahlung beginnt mit dem Update. Vor mehr als einer Stunde bezahlte, nie bestätigte Bestellungen werden nicht automatisch bestätigt: Das Update legt für jede eine Aufgabe an, damit du entscheidest.

### 18.0.1.2.12

- Geändert: Die Texte des Panels zu Belegen sagen jetzt, dass ein signierter Beleg ausgestellt wird, wenn ein Kauf mit aktiviertem Schutz über den Trusteed-Checkout läuft, statt einen für jeden Verkauf zu versprechen.
- Geändert: Die Zahlungswege x402 und ACP sind als „im Test“ (kein echtes Geld) gekennzeichnet.
- Geändert: Einige Regelbeschreibungen verwenden keinen technischen Jargon mehr.
- Geändert: Die Werkzeuge `get_site_map` und `get_page_content` sind jetzt als Trusteed-Dokumentation bezeichnet („Trusteed-Sitemap nachschlagen“ / „Eine Trusteed-Seite lesen“), nicht als Seiten Ihres Shops.
- Behoben: Barrierefreiheits-Attribute (role) im Einrichtungsassistenten.
- Keine Änderungen an Datenbank oder Einstellungen: Nach dem Update ist nichts auszuführen.

### 18.0.1.2.11

- Hinzugefügt: neuer Tab „Agenturen mit Zugriff“ in den Einstellungen des Panels: Sie sehen, welche Agenturen die Daten Ihres Shops einsehen können, wann jede zuletzt zugegriffen hat und deren Zugriffsprotokoll. Einen ausstehenden Zugriff können Sie bestätigen oder jederzeit entziehen.
- Hinzugefügt: „Verkäufe nach Agent“: die Verkäufe, die Agenten in den letzten 30 Tagen getätigt haben, nach Agent und Kanal. Erscheint, sobald Trusteed die Daten hat.
- Hinzugefügt: eine Auswahl der Vertrauensstufe Ihrer Regeln für Agenten sowie die Möglichkeit, einen bestimmten Agenten zu sperren oder zuzulassen.
- Geändert: Beträge der Regeln werden in der Shop-Währung statt in Cent angezeigt; der Pflichtfeld-Hinweis erscheint nur, wenn das Feld fehlt.
- Geändert: Lässt sich eine Zahl nicht messen, zeigt das Panel „nicht gemessen“ statt 0.
- Geändert: verständlichere Texte zu Agenten-Aktionen in den Belegen und in den Bildschirmen für Vertrauensstufen und Agenten.
- Keine Änderungen an Datenbank oder Einstellungen: Nach dem Update ist nichts auszuführen.

### 18.0.1.2.8 — Spanisches Panel ohne englische Reste

- Fixed: Das spanische Panel zeigt keinen von der Übersetzung übrig gebliebenen englischen Text mehr an: Der Titel der Receipt-Detailansicht lautete „Detalle de Receipt" und lautet jetzt „Detalle del recibo"; die Spalte der Bestell-ID und der Bildschirm der Operator-Agenten sind übersetzt.

### 18.0.1.2.7 — Formulierungen im spanischen Panel

- Added: Das Agent-Readiness-Panel benennt das neue Probe-Ergebnis „merchant decision" („Your choice" / „Decisión tuya"), statt es als nicht erkannten Zustand anzuzeigen.
- Fixed: Die Beschriftungen „Client types" im spanischen Panel lauteten „Tipos de Client" (ein Überbleibsel aus gemischten Sprachen); sie lauten jetzt „Tipos de cliente".
- Fixed: Die Beschreibung des Client-Typs „ChatGPT / OpenAI" im spanischen Panel las sich, als fehle ein Wort; sie lautet jetzt „los GPT creados con ChatGPT y Codex".

### 18.0.1.2.6 — PayPal rechnet in Ihrem eigenen PayPal-Konto ab

- Added: Optionale Synchronisierung (Settings → Trusteed → „Sync PayPal account", standardmäßig deaktiviert), die die PayPal-REST-Client-ID und das Secret des PayPal-Providers von Odoo (`payment_paypal`, Odoo 18) einmalig nach dem Commit der Transaktion an Trusteed sendet, und erneut, sobald sich diese oder der Provider-Status ändern. Der Provider-Status `test` wird als Sandbox gesendet, `enabled` als Produktion; `disabled` oder geleerte Credentials trennen PayPal in Trusteed. Das Secret wird weder protokolliert noch kopiert: Es wird nur ein sha256-Fingerprint gespeichert. Einzelner Versuch, Timeout von 2 s + 4 s, ausschließlich an Trusteed-API-Hosts. Nicht auf einem echten Odoo verifiziert (`cr.postcommit` und die Feldnamen von `payment_paypal` wurden nicht gegen den Odoo-18-Quellcode geprüft).

### 18.0.1.2.5 — Menschen werden niemals durch unsere Ausfälle oder durch den kill-switch blockiert

- Fixed: Der Ausstellungszeitpunkt des Agent-Tokens wurde nicht geprüft. Ein Token, dessen `iat` in der Zukunft lag (jenseits von 30 s Uhrentoleranz) oder älter als 120 s war, wurde akzeptiert, solange sein Fenster `exp - iat` innerhalb von 330 s lag; ein Token mit vorverlegtem `iat` lebte also weit über seine tatsächliche Lebensdauer hinaus. Beides macht das Token jetzt ungültig, genau wie beim WooCommerce-Verifier. Nicht auf einem echten Odoo verifiziert.
- Fixed: Der kill-switch für Agenten stoppte jede Bestellung, auch die von Menschen aufgegebenen. Er stoppt jetzt nur noch Agent-Bestellungen (Bestellungen, die ein Agent-Token tragen, gültig oder nicht).
- Changed: Der fallback mode (`strict` / `balanced` / `permissive`) gilt jetzt nur noch für Agent-Bestellungen. Die Bestellung eines Menschen wird in keinem Modus blockiert, weil unser Regeldienst oder der Regel-snapshot nicht verfügbar ist; bei einem Ausfall können nur Ihre eigenen Regeln, die für alle gelten (zum Beispiel die Obergrenze des Bestellbetrags), sie noch blockieren. Zuvor blockierte `strict` bei einem Ausfall jede Bestellung, und eine Regel, die nur für Agenten gedacht war (etwa das Preset „estricto"), blockierte auch Menschen.
- Changed: Schlägt unser eigener Code bei der Prüfung einer Bestellung fehl, geht die Bestellung eines Menschen in jedem Modus durch und die Bestellung eines Agenten wird zurückgehalten. Zuvor ließ ein Fehler bei der Verifizierung eines Agent-Tokens den Agenten in `balanced` und `permissive` durch, und in `strict` wurde er als Regel R001 gemeldet.
- Changed: Ein vom Addon nicht erkannter Wert für den fallback mode hält Agent-Bestellungen bei einem Ausfall jetzt zurück, statt sie durchzulassen.
- Fixed: Regeln, die im Panel mit ihrem vollständigen Code gespeichert wurden (wie `R030.simple-controls`), sowie jede Regel ab R031 erreichen jetzt den Regeldienst; zuvor wurden sie in einem über das Panel konfigurierten Shop nie ausgewertet.
- An den Regeldienst gesendete Agent-Bestellungen sind jetzt als Agent-Traffic gekennzeichnet; von Menschen aufgegebene Bestellungen werden exakt wie zuvor gesendet.
- Fixed (security): Ein Regel-snapshot, der die Signaturprüfung nicht bestand, wurde wie ein nicht verfügbarer behandelt, und mit dem Standardmodus `balanced` ging eine Agent-Bestellung ohne jede Prüfung ihres Tokens durch. Ein solcher snapshot hält Agent-Bestellungen jetzt in jedem Modus zurück; dasselbe gilt für einen snapshot, der nicht geladen werden kann, wenn die Bestellung ein Agent-Token trägt. Bevor eine Signatur für ungültig erklärt wird, lädt das Addon die Schlüsselliste noch einmal herunter, falls der Schlüssel rotiert wurde. Bestellungen von Menschen werden deswegen nie zurückgehalten.
- Fixed: Kein Agent-Token konnte verifiziert werden. Trusteed sendet die Liste der Agent-Schlüssel als Liste, und das Addon las nur ein älteres Format, sodass jede Agent-Bestellung mit Token mit R001 abgelehnt wurde. Beide Formate werden jetzt akzeptiert.
- Fixed: Der Aufruf des Regeldienstes und die Prüfung der Einmalverwendung von Agent-Tokens wurden mit einer Installations-ID und einem Secret signiert, die aus dem Regel-snapshot gelesen wurden, der sie nie enthält; daher wurde keiner der beiden Aufrufe jemals ausgeführt: Jede Bestellung mit vom Dienst ausgewerteten Regeln wurde behandelt, als wäre der Dienst ausgefallen. Beide Aufrufe verwenden jetzt die Installations-ID und das Secret aus Ihren Einstellungen (dieselben, die den snapshot herunterladen). Dadurch gelten die vom Dienst ausgewerteten Regeln erstmals für Bestellungen.
- Fixed: Die Bestätigung einer Agent-Bestellung prüfte sie doppelt (die Bestätigung selbst speichert den neuen Status), und die zweite Prüfung sah das eigene Token der Bestellung als wiederverwendet. Jede Bestätigung wird jetzt einmal geprüft.
- Changed: Die Agent-Identität wird nur dann in der Bestellung gespeichert, wenn ihr Token verifiziert und erstmals als verwendet erfasst wurde; ein wiederverwendetes Token oder eines, das nicht erfasst werden konnte, lässt die Bestellung durch, wo Ihr Modus es erlaubt, speichert aber die Identität nicht. Das Feld kann von außerhalb des Addons (zum Beispiel über XML-RPC) nicht mehr gesetzt werden.
- Changed: Ist Trusteed CEL für das Unternehmen deaktiviert oder das Addon nicht konfiguriert, wird nichts geprüft und keine Bestellung zurückgehalten (das war bereits das tatsächliche Verhalten; es wird jetzt ausdrücklich festgehalten).
- Fixed: Große Regelsätze werden jetzt gelesen. Überschreiten die signierten Regeln des Shops etwa 50 KB (zum Beispiel bei vielen registrierten Agenten), sendet Trusteed sie komprimiert, und das Addon hielt sie für Regeln, deren Signatur nicht verifiziert werden kann: Mit der obigen Änderung wäre jede Agent-Bestellung zurückgehalten worden. Sie werden jetzt erst nach erfolgreicher Signaturprüfung dekomprimiert und nie über 2 MB hinaus; Regeln, die weiterhin nicht gelesen werden können oder eine unbekannte Kompression angeben, werden als nicht verfügbar behandelt, nicht als manipuliert.
- Fixed (security): Ein RPC-Aufrufer konnte eigene Werte in die an den Regeldienst gesendeten Signale einschleusen, indem er sie beim Bestätigen einer Bestellung im `context` der Anfrage übergab (zum Beispiel einen Stored-Value-Betrag von null oder ein Flag „nicht widerrufen"), und so Regeln umgehen, die diese Werte lesen. Die Signale stammen jetzt ausschließlich aus der eigenen Berechnung des Addons; nichts im `context` des Aufrufers ändert, was geprüft wird.
- Fixed (security): Die Agent-Identität konnte weiterhin von außerhalb des Addons gesetzt werden, indem eine Bestellung mit einem Eintrag `default_x_trusteed_agent_did` im `context` angelegt wurde. Dieser Eintrag wird jetzt verworfen. Ebenso werden ein `default_state` von `sale` oder ein `default_x_trusteed_agent_token` im `context` jetzt berücksichtigt, wenn entschieden wird, ob eine direkt in `sale` angelegte Bestellung geprüft wird (zuvor wurden sie angewendet, nachdem die Prüfung die Werte bereits betrachtet hatte).
- Changed: Eine Bestellung mit einem Agent-Token kann nicht mehr direkt im Status `sale` angelegt werden; das Anlegen wird mit `CEL-HEADLESS-CONFIRM-REQUIRED` abgelehnt, bevor das Token geprüft oder verbraucht wird. Legen Sie das Angebot an und bestätigen Sie es mit `action_confirm` unter Übergabe des Tokens: Nur dort existieren die echte Bestell-ID und der echte Betrag, an die das Token gebunden werden kann, und der Regeldienst, das Offline-Sicherheitsventil und die Betragsobergrenze werden ausgewertet. Zuvor ließ dieser Pfad ein legitimes Token ohne diese Prüfungen durch, und mit einem Token, das nicht an den Bestellbetrag gebunden war. Von Menschen in `sale` angelegte Bestellungen werden aus diesem Grund nicht zurückgehalten; ein späterer Eintrag unten beschreibt die Prüfung, die sie jetzt erhalten.
- Fixed (security): Ein wiederverwendetes Agent-Token (ein Replay) wird nicht mehr mit der Identität des Agenten an den Regeldienst gesendet. In `balanced` und `permissive` geht die Bestellung als anonyme Agent-Bestellung durch: ohne Agent-DID und ohne Trust Score, sodass weder der Allowlist-Eintrag noch die Historie des Agenten sie durchlassen können; das Replay-Flag wird weiterhin gesendet. In `strict` wird ein wiederverwendetes Token weiterhin abgelehnt (R002). Ist die Replay-Prüfung selbst nicht verfügbar, wird die Identität weiterhin gesendet (die Signatur des Tokens wurde verifiziert), aber nie in der Bestellung gespeichert.
- Fixed: Wenn die Schlüsselliste (JWKS) die Signatur eines Regel-snapshots nicht bestätigen kann, lud das Addon ihn bei jedem Checkout ein zweites Mal herunter. Es merkt sich den fehlgeschlagenen Wiederholungsversuch jetzt 60 Sekunden lang pro Schlüssel-ID, sodass ein dauerhafter Fehler oder ein Man-in-the-Middle nicht jeden Checkout erneut unsere Server aufrufen lassen kann; innerhalb dieses Fensters wird der snapshot mit der bereits bekannten Schlüsselliste klassifiziert (manipuliert, oder nicht verfügbar, wenn es keine gibt). Eine Schlüsselrotation, die sich beim erneuten Versuch auflöst, ist nicht betroffen.
- Fixed (security): Ein Regel-snapshot jenseits seines signierten `validUntil` wird jetzt als nicht verfügbar behandelt, wie auf den anderen Plattformen (ein alter, gültig signierter snapshot könnte sonst wiedereingespielt werden). Ein snapshot ohne `validUntil` oder mit einem nicht lesbaren Wert wird jetzt genauso behandelt: Trusteed signiert es immer, sein Fehlen ist also ein fehlerhaftes Dokument (nicht verfügbar, nicht manipuliert); das gilt auch für die eigene zwischengespeicherte Kopie des Addons. Der Download des snapshots erfolgt jetzt als Stream und ist auf 4 MiB begrenzt (über der Grenze wird er verworfen: Es wird die letzte bekannte gute Kopie verwendet, sofern sie noch gültig ist, andernfalls ist der snapshot nicht verfügbar), und ein JWS-Header mit einem Feld `crit` wird abgelehnt, wie es RFC 7515 von einem Empfänger verlangt, der die Erweiterung nicht versteht.
- Fixed (security): Das Anlegen einer Bestellung für einen Menschen (ohne Agent-Token) direkt in `sale` wurde überhaupt nicht geprüft, nicht einmal von den Regeln, die für alle gelten (zum Beispiel die Obergrenze des Bestellbetrags R030), die das `action_confirm` derselben Person bereits durchsetzt. Sie erhält jetzt dasselbe Offline-Sicherheitsventil: Nach dem Anlegen der Bestellung werden die Regeln des signierten snapshots des Shops, die für Menschen gelten, gegen sie ausgewertet (mit dem Unternehmen der Bestellung selbst); blockiert eine davon, wird das Anlegen abgelehnt und zurückgerollt. Es ruft nie den Regeldienst auf und blockiert nie wegen eines Ausfalls: Bei fehlendem, manipuliertem, abgelaufenem oder nicht erreichbarem snapshot, nicht bestimmbarem Unternehmen oder einem Fehler unsererseits geht die Bestellung des Menschen durch. Agent-Bestellungen bleiben unverändert. Hier nicht gegen ein echtes Odoo verifiziert: dass Gesamtsumme und Status der Bestellung am angelegten Datensatz verfügbar sind und dass ein Raise nach dem Anlegen die Transaktion zurückrollt.
- Fixed (security): Ein JWS-Header mit einem Feld `crit` (auch eine leere Liste) macht ein Agent-Token jetzt ungültig, wie es RFC 7515 von einem Empfänger verlangt, der die Erweiterung nicht versteht; zuvor lehnte nur der Verifier für Regel-snapshots ihn ab.
- Fixed: Datenbankfehler bei der Prüfung einer Bestellung (`psycopg2`-Fehler wie ein Serialisierungsfehler oder Deadlock sowie das `ConcurrencyError` von Odoo) werden nicht mehr in eine Entscheidung umgewandelt (Mensch geht durch / Agent zurückgehalten). Sie werden unverändert erneut ausgelöst, damit Odoo die Transaktion wiederholen kann. Jeder andere unerwartete Fehler behält das obige Verhalten.
- Fixed (security): Welche Einstellungen welches Unternehmens eine Bestellung steuern, hängt nicht mehr vom Aufrufer ab. Über RPC wählte ein Benutzer mit mehreren Unternehmen mittels `allowed_company_ids` im `context`, dessen fallback mode, Credentials und Regel-snapshot für eine Bestellung galten, die zu einem anderen Unternehmen gehört (eine Bestellung eines `strict`-Unternehmens B konnte mit den `balanced`-Einstellungen von Unternehmen A geprüft werden). Das Bestätigen oder Speichern einer Bestellung verwendet jetzt das eigene Unternehmen der Bestellung (`order.company_id`); das direkte Anlegen einer Bestellung verwendet das `company_id` in den gesendeten Werten, und der `context` (`allowed_company_ids`, `default_company_id`, `force_company`) ändert es nicht mehr. Lässt sich das Unternehmen nicht sicher bestimmen (ein Anlegen ohne `company_id` in den Werten), wird eine Agent-Bestellung mit `R000-COMPANY-UNRESOLVED` zurückgehalten, was einen Ausfall bezeichnet und keine Regel; die Bestellung eines Menschen wird nicht blockiert. Odoo selbst lehnt weiterhin ein `company_id` außerhalb der Unternehmen des Benutzers ab. Datenbanken mit einem einzigen Unternehmen verhalten sich wie zuvor. Hier nicht gegen ein echtes Odoo verifiziert (kein Odoo verfügbar): die eigene Behandlung von `allowed_company_ids` durch das ORM, das Standardunternehmen einer neuen Bestellung und `with_company`.
- Fixed: Ein Agent-Token in der kanonischen Form wurde abgelehnt. Das Addon verlangte zusätzlich zum `nonce`, den das Token-Schema definiert und den der eigene Token-Generator von Trusteed ausstellt, einen Claim `jti`, sodass ein gültiges Token ohne `jti` nie verifiziert werden konnte. Der Bezeichner für die Einmalverwendung ist jetzt der `nonce` (16 bis 64 Zeichen aus `A-Z a-z 0-9 _ -`, aus dem signierten Token gelesen); `jti` wird nur als Legacy-Alias akzeptiert, wenn das Token keinen `nonce` hat, mit denselben Grenzen. Ein Token mit fehlerhaftem `nonce` wird nicht durch sein `jti` gerettet, und wenn beide vorhanden und verschieden sind, wird der `nonce` als verwendet erfasst.

### 18.0.1.2.4: Sicherheitshärtung

- Gehärtet: Die Verifizierung des Agenten-Tokens weist jetzt jede unerwartet geformte Eingabe sauber zurück, statt einen internen Fehler zu riskieren. Hier ist das kein ausnutzbarer Fehler: Anders als bei anderen Plattformen dieser Familie lässt hier kein Pfad wegen dieses Fehlers eine Bestellung durch. Aus Konsistenzgründen gehärtet, nach einer Sicherheitsmeldung zum PrestaShop-Modul. Siehe [GHSA-2j2x-5q52-g48m](https://github.com/Trusteedxyz/agentic-commerce-prestashop/security/advisories/GHSA-2j2x-5q52-g48m).

### 18.0.1.2.3

- Neu: Eine Prüfung, die nicht laufen konnte, nennt jetzt den Grund in einer von vier Gruppen (nichts zu tun, Konfiguration nötig, wartet auf Daten oder eine unserer eigenen Prüfungen ist fehlgeschlagen), statt einer einzigen Liste unerklärter Grauwerte.
- Neu: Das Panel zeigt jetzt, welcher unserer Server Ihre Anfrage beantwortet hat, als kurzes, undurchsichtiges Kürzel. Das hilft beim Vergleich mit dem, was der Support sieht. Es verrät nie einen Hostnamen oder Dienstnamen.

### 18.0.1.2.2

- Neu: Unter Einstellungen wählen Sie jetzt, welche Tools Ihr Shop an Agenten ausliefert. Wenn Sie nie eine Liste gespeichert haben, sagt Ihnen das Panel, dass das, was Sie ausliefern, der Grundumfang der Plattform ist und nicht Ihre Wahl.
- Neu: eine Schaltfläche, um die Prüfung ohne Warten auf den täglichen Durchlauf zu wiederholen, und das Panel merkt sich, was sich seit dem vorherigen Lauf geändert hat.
- Geändert: Unsere eigenen Ausfälle zählen nicht mehr als Abweichungen Ihres Shops. Das Panel trennt sie, weil Sie daran nichts ändern können.

### 18.0.1.2.1

- Behoben: Die Seite zur Agenten-Bereitschaft wurde ohne ihr Stylesheet ausgeliefert, sodass das Panel unformatiert dargestellt wurde.
- Behoben: Das Panel konnte seine Oberfläche in einer Sprache und die Diagnose in einer anderen anzeigen. Die ermittelte Sprache wird jetzt zusammen mit den Texten weitergereicht, statt zweimal erkannt zu werden.
- Behoben: Das Panel gab die Sprache des Odoo-Benutzers nicht weiter, sodass die Diagnose in der Sprache des Browsers statt in der des Benutzers zurückkam.
- Neu: Jeder Befund enthält einen Link dorthin, wo er behoben wird, und die eigenen Aussagen des Händlers (die Lieferzusage und die übrigen) erscheinen mit dem Beleg, den jede einzelne hat.
- Geändert: Ein Shop ohne bisherigen Lauf wird als „wird geprüft“ angezeigt statt als „einmal täglich geprüft“: Das Öffnen des Panels startet den ersten Lauf bereits im Hintergrund.

### 18.0.1.2.0

- Neu: Dashboard zur Agenten-Bereitschaft. _Finden mich Agenten?_ gibt es jetzt im Verwaltungsbereich. Es vergleicht in 16 Prüfungen, was Ihr Shop ankündigt, mit dem, was er tatsächlich antwortet, und zeigt alle sechzehn, nicht nur die fehlgeschlagenen. Eine Prüfung, die nicht laufen konnte, nennt den Grund (Shop nicht verbunden, noch keine ausgelieferten Bestellungen, diesmal nichts zu vergleichen), statt eine Lücke zu lassen, die wie ein Fehler aussieht. Siehe „Das Dashboard zur Agenten-Bereitschaft“ oben.
- Behoben: Die Diagnose wurde in der API auf Spanisch verfasst und unverändert angezeigt, sodass ein Händler mit dem Panel auf Englisch englische Überschriften über spanischen Befunden las. Die Prüfungen liefern jetzt sprachneutrale Codes, und der Text wird beim Ausliefern in der Sprache zusammengesetzt, die Sie verwenden.
- Behoben: Prüfung C1 („Sie kündigen Tools an, die Ihr Shop nicht bereitstellt“) zählte den gesamten öffentlichen Katalog als bereitgestellt, wenn keine Tool-Liste konfiguriert war, und meldete 46 von 48 als antwortend, obwohl der Server tatsächlich 12 ausliefert. Der Fehler ging in die schmeichelhafte Richtung, genau die, die dieses Panel aufdecken soll.
- Behoben: Prüfung C6 („Sie kündigen etwas als verfügbar an, das abgeschaltet ist“) meldete eine Funktion als abgeschaltet, sobald ihr Schalter nicht gesetzt war, auch bei Schaltern, die standardmäßig aktiv sind. Das war in jedem Shop ein Fehlalarm.

### 18.0.1.1.2

- Behoben: Das Bundle des Admin-Panels (`static/src/js/admin-spa.js`) wurde nicht minifiziert ausgeliefert: 869 KB / 25.064 Zeilen statt der 490 KB / 41 Zeilen, die der dokumentierte Build-Befehl (`pnpm run build:odoo`) tatsächlich erzeugt. Es funktionierte trotzdem, aber seine Herkunft ließ sich nicht überprüfen, weil kein Diff gegen die Quelle bestätigen konnte, was es enthielt. Neu aus der Quelle gebaut. Das kompilierte Bundle stimmt jetzt zeichengenau mit dem überein, was der Build-Befehl erzeugt.
- Behoben: `R047.customer-confirmation` (die Regel, die den Käufer bittet, eine Agentenbestellung über einen separaten Kanal, per E-Mail oder SMS, zu bestätigen) hatte kein Formularfeld im Admin-Panel: Die zugehörige Betragsschwelle gab es im Schema, sie ließ sich aber nur über die API setzen. Ebenfalls behoben: Beim Anzeigen eines vom Händler gelieferten Kategorienamens wurden die rohen Prompt-Injection-Trennzeichen (`<<<MERCHANT_CONTENT_START>>> … <<<MERCHANT_CONTENT_END>>>`) darum herum ausgegeben, statt sie für die Anzeige zu entfernen.

### 18.0.1.1.1

- Behoben: `_DOCS_URL` schickte Händler zu `https://docs.trusteed.xyz/embed/odoo-onprem`, einem Host, der NXDOMAIN zurückgibt. Jeder Händler, der dem Dokumentationslink in der App folgte, bekam einen Browserfehler statt der Integrationsanleitung. Der Link zeigt jetzt auf `https://trusteed.xyz/en/integrations/odoo`.

### 18.0.1.1.0

- Sicherheitsfix: Die Replay-Erkennung des Agenten-Token-Verifizierers hing an einem `if nonce:`, sodass ein Token, das den Claim `nonce` einfach wegließ, die Offline-Replay-Erkennung komplett übersprang. Der Claim ist jetzt Pflicht (16–64 Zeichen, wie es das kanonische Token-Schema verlangt), und ein Token ohne ihn wird abgelehnt. Das ist Fail-Closed, wie bei den Konnektoren für WooCommerce, PrestaShop und Magento.
- Neu: Das Addon meldet jetzt, welche Warenkorb-Signale diese Installation projizieren kann (`POST /api/v1/enforcement/capabilities`, HMAC-signiert, gesendet aus dem Post-Init-Hook, also genau dann, wenn sich die Addon-Version ändert). Ohne diese Meldung liefert eine Regel, deren Signal nie eintrifft, bei jedem Checkout `NO_SIGNAL`: Sie lässt stillschweigend durch, und der Händler sieht eine Regel in ENFORCE, die nichts blockiert. Die Meldung reicht nie einen Fehler weiter, sodass ein Netzwerkfehler dort keine Installation und kein Upgrade abbrechen kann.

### 18.0.1.0.0

- Erste öffentliche Version: Trust Center, Mis ventas (Bestellungen, KI-Verkäufe, Schlüssel, Audit), Schnelleinrichtungs-Assistent, Integration in die Einstellungen, 5 native KI-Tools, Vertrauens-Badge an der Bestellung, automatischer JWS-Beleganhang, Unterstützung für mehrere Unternehmen.

## Support

- Support-E-Mail: support@trusteed.xyz
- GitHub Issues: [github.com/Trusteedxyz/agentic-commerce-odoo/issues](https://github.com/Trusteedxyz/agentic-commerce-odoo/issues)

## Lizenz

LGPL-3.0. Den vollständigen Text finden Sie in [LICENSE](LICENSE). Sie entspricht der in `__manifest__.py` deklarierten Lizenz.
