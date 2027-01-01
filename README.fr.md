[English](README.md) | [Español](README.es.md) | **Français** | [Deutsch](README.de.md)

# Trusteed Agentic Commerce pour Odoo

Vérifiez d'abord votre boutique : <https://trusteed.xyz/en/audit> · Agences et intégrateurs : <https://trusteed.xyz/en/partners> (en anglais)

Les agents IA peuvent désormais acheter pour les gens. Ce module vous permet de décider ce qu'un agent peut faire dans votre boutique Odoo, et conserve une trace signée de ce qu'il a fait lorsqu'un reçu est émis.

Trusteed ne détient jamais votre argent et ne voit jamais de numéros de carte : le module ne traite aucun paiement en argent réel, et vos propres moyens de paiement Odoo restent inchangés. Le module est gratuit.

## Ce que vous obtenez

- **Vos règles, vérifiées à la confirmation d'une commande.** Fixez des limites comme un montant maximal de commande, des pays bloqués, des catégories bloquées et des horaires d'ouverture, et décidez quels agents peuvent acheter. À la confirmation d'une commande, le module demande à Trusteed de vérifier vos règles ; une commande bloquée est refusée.
- **Des reçus signés, lorsqu'un reçu est émis.** Trusteed signe le reçu de confiance et toute modification ultérieure est détectée. L'émission d'un reçu dépend de la manière dont l'achat a été fait. Les reçus émis sont listés sous **My Sales → AI Sales**. Quand vous comptabilisez une facture ou un avoir client, le module demande à Trusteed le reçu de cette commande et, s'il existe, le joint à la facture. Un reçu est une trace vérifiable de ce qui a été fait et de ce que vos règles ont décidé. Ce n'est ni une signature électronique qualifiée ni un horodatage qualifié ; seul, il ne constitue donc pas une preuve prête à l'emploi pour une banque ou un tribunal.
- **Une vue de l'activité des agents.** Voyez quels agents sont venus, ce qu'ils ont acheté et à quelle fréquence, et bloquez ou autorisez un agent précis. Certains chiffres n'apparaissent que lorsque Trusteed dispose des données ; quand un chiffre ne peut pas être mesuré, le panneau indique « non mesuré ».
- **Une vérification de ce que les agents voient réellement.** **Agent Readiness** confronte ce que votre boutique annonce à ce qu'elle répond vraiment, et indique ce qui n'a pas pu être vérifié et pourquoi. Elle propose trois vues indépendantes (ce que disent les autres, ce que vous promettez face à ce que vous faites, ce que nous avons observé) et ne les fusionne jamais en un seul score.

### Où en est chaque élément

| État                       | Quoi                                                                                                                                                                                                                                 |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Disponible                 | **Agent Readiness**                                                                                                                                                                                                                  |
| Avec accompagnement        | Règles à la confirmation de la commande (dernière version pas encore vérifiée sur un Odoo réel), reçus signés (liste et pièce jointe aux factures), événements de livraison et d'avoir, synchronisation facultative du compte PayPal |
| En test                    | Vérification de signature des requêtes d'agents (`verify-agent-signature` ; sur Odoo 18, accessible uniquement depuis le code)                                                                                                       |
| En test (sans argent réel) | Paiements qu'un agent règle lui-même via Trusteed (x402)                                                                                                                                                                             |
| Prévu                      | Lancer des paiements ACP et AP2 depuis ce module (`dispatch-payment-acp`, `dispatch-payment-ap2`) ; l'outil `sign-trust-receipt`                                                                                                     |

## Captures d'écran

| Trust Center                                     | My Sales → Mes commandes                             | My Sales → AI Sales                               |
| ------------------------------------------------ | ---------------------------------------------------- | ------------------------------------------------- |
| ![Trust Center](screenshots/01-trust-center.png) | ![Mes commandes](screenshots/02-my-sales-orders.png) | ![AI Sales](screenshots/03-my-sales-ai-sales.png) |

| My Sales → Clés                           | My Sales → Audit                            | Paramètres                                 |
| ----------------------------------------- | ------------------------------------------- | ------------------------------------------ |
| ![Clés](screenshots/04-my-sales-keys.png) | ![Audit](screenshots/05-my-sales-audit.png) | ![Paramètres](screenshots/06-settings.png) |

| Assistant de configuration rapide                   | Agent Readiness                                        |
| --------------------------------------------------- | ------------------------------------------------------ |
| ![Assistant](screenshots/07-quick-setup-wizard.png) | ![Agent Readiness](screenshots/08-agent-readiness.png) |

Lorsqu'un achat passe par le checkout MCP de Trusteed et que le reçu est émis, il s'agit d'une trace signée dans laquelle toute modification ultérieure est détectée (JWS Ed25519, sans horodatage qualifié). Elle est listée sous **My Sales → AI Sales**. Les clés de signature et un journal d'audit se trouvent dans le même menu **My Sales**, et l'écran **Trust Center** affiche le score de confiance global de votre boutique. Un reçu n'indique ni qui est l'agent ni qui est l'acheteur. Les achats effectués par d'autres voies sont mesurés séparément.

## Fonctionnalités

Trusteed réunit un Trust Center, un registre de reçus signés et 5 outils agentiques natifs dans un seul module Odoo.

- Trust Center : score de confiance de la boutique, reçus de confiance signés, clés de signature, journal d'audit.
- My Sales : commandes, ventes aux agents IA, clés de signature et journal d'audit, le tout dans un seul menu.
- Agent Readiness : entrée de menu dédiée, décrite dans [Le tableau de bord de préparation agentique](#le-tableau-de-bord-de-préparation-agentique).
- 5 outils IA natifs exposés via `ir.actions.server` (`usage='ai_tool'`) : `sign-trust-receipt`, `verify-agent-signature`, `dispatch-payment-acp`, `dispatch-payment-x402`, `dispatch-payment-ap2`. Seuls certains sont utilisables aujourd'hui, voir [État des outils IA natifs](#état-des-outils-ia-natifs).
- Badge de confiance sur les commandes : réservé ; il n'est pas affiché dans cette version (il n'est pas encore calculé).
- Jonction automatique du reçu : quand vous comptabilisez une facture ou un avoir client, le module demande à Trusteed le reçu signé de cette commande et, s'il existe, le joint à la facture.
- Prise en charge multi-société : reconnexion silencieuse et notification (toast) quand la société active change.
- Assistant de configuration rapide : un parcours d'intégration en 4 étapes qui connecte votre instance Odoo à Trusteed.
- Comportements par défaut fail-closed : appels sortants protégés contre le SSRF et HTTPS uniquement.

### État des outils IA natifs

Les cinq outils sont enregistrés à l'installation. Les bascules se trouvent sous **Paramètres → Trusteed** ; les trois outils de paiement restent désactivés tant que vous ne les activez pas.

| Outil                    | Par défaut    | État aujourd'hui                                                                                                                                                                                                                     |
| ------------------------ | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `verify-agent-signature` | activé        | **En test** : le backend de Trusteed vérifie la signature RFC 9421 ; pas encore vérifié sur une installation Odoo en production ; sur Odoo 18, l'outil n'est accessible que depuis le code                                           |
| `dispatch-payment-x402`  | **désactivé** | **En test (sans argent réel)** ; opt-in, c'est vous qui l'activez                                                                                                                                                                    |
| `dispatch-payment-acp`   | **désactivé** | **Prévu** : le module ne peut pas lancer de paiement ACP aujourd'hui. Appeler l'outil se termine toujours par une erreur qui l'explique, même si la bascule est activée. Les paiements ACP eux-mêmes sont en test (sans argent réel) |
| `dispatch-payment-ap2`   | **désactivé** | **Prévu** : aucun backend n'est encore déployé, l'outil se déclare donc toujours indisponible, quoi que dise la bascule                                                                                                              |
| `sign-trust-receipt`     | activé        | **Prévu** : aucun backend n'est encore déployé, l'outil se déclare donc toujours indisponible, quoi que dise la bascule. Les reçus sont toujours émis par le parcours de paiement et se lisent sous **My Sales → AI Sales**          |

Activer une bascule ne rend jamais utilisable un outil dépourvu de backend déployé. La bascule ne fait que mémoriser votre préférence pour le jour où ce backend arrivera.

**Découverte des outils.** `usage='ai_tool'` est pleinement pris en charge par l'AI App d'Odoo sur **Odoo 19.0**. Sur la série Odoo 18.x que vise ce module, le champ existe mais l'interface de découverte de l'AI App peut ne pas faire apparaître ces actions. Elles restent appelables par programmation (`env.ref(...).run()`). Seuls les membres du groupe Trusteed Administrator peuvent les appeler.

## Compatibilité

| Composant   | Compatible                                                                                                                |
| ----------- | ------------------------------------------------------------------------------------------------------------------------- |
| Odoo        | 18.0                                                                                                                      |
| Déploiement | Odoo.sh ou installation on-premise; **non** disponible sur Odoo Online (SaaS), qui bloque les modules tiers personnalisés |

## Prérequis

- Odoo 18.0, sur Odoo.sh ou une installation on-premise
- Un compte Trusteed ([inscrivez-vous gratuitement sur trusteed.xyz](https://trusteed.xyz))
- Applications Odoo (installées automatiquement comme dépendances) : `base`, `web`, `mail`, `sale`, `account`, `stock`, `sale_stock`
- Paquet Python `cryptography` : il est déclaré dans les `external_dependencies` du manifeste, et Odoo refuse d'installer le module sans lui. Il sert à vérifier la signature Ed25519 de l'instantané de règles et des jetons d'agent, et la canonicalisation JCS selon la RFC 8785. Installez-le avec `pip install cryptography` sur le serveur Odoo (sur Odoo.sh : ajoutez-le à votre `requirements.txt`).

## Installation

### Installation manuelle

1. **Téléchargez le `.zip` installable** depuis la dernière Release GitHub :
   [**⬇ Télécharger la dernière version**](https://github.com/Trusteedxyz/agentic-commerce-odoo/releases/latest).
   Le `.zip` est joint à cette release. Les versions antérieures se trouvent sur la
   [page des Releases](https://github.com/Trusteedxyz/agentic-commerce-odoo/releases).
2. Extrayez-le dans votre `addons_path` Odoo. Le dossier extrait doit s'appeler `trusteed`, le nom technique du module.
3. Redémarrez Odoo : `systemctl restart odoo` (ou l'équivalent pour votre déploiement).
4. Dans le Back Office Odoo : **Paramètres → Activer le mode développeur**.
5. **Paramètres → Applications → Mettre à jour la liste des applications**, puis recherchez « Trusteed » et cliquez sur **Installer**.
6. Ouvrez le nouveau menu **Trusteed**. L'assistant de configuration rapide s'ouvre automatiquement.

**Mettre à jour une installation existante :** après avoir remplacé le dossier par la nouvelle version, redémarrez Odoo et mettez à jour le module (**Applications → Trusteed → Mettre à jour**, ou `-u trusteed`). Sans cette étape, Odoo continue d'afficher l'ancien panneau.

### Depuis les sources (compiler le zip vous-même)

```bash
git clone https://github.com/Trusteedxyz/agentic-commerce-odoo.git
cd agentic-commerce-odoo
bash bin/build-zip.sh   # génère dist/trusteed-agentic-commerce-odoo-<version>.zip
```

### Docker / développement local

Pour essayer le module dans Docker, lancez n'importe quel conteneur Odoo 18 standard (voir l'[image Odoo officielle](https://hub.docker.com/_/odoo)) et montez le dossier `trusteed` extrait dans un chemin qui figure dans l'`addons_path` de ce conteneur.

Puis dans Odoo : **Paramètres → Applications → Trusteed → Installer**.

## Configuration

L'assistant de configuration rapide (**Trusteed → Quick Setup**) vous guide tout au long du parcours :

1. **Bienvenue** : confirme les prérequis (un compte Trusteed et un accès HTTPS sortant depuis le serveur Odoo).
2. **Connexion** : ouvre le portail Trusteed sur [trusteed.xyz/dashboard](https://trusteed.xyz/dashboard), où vous allez sur **Connecter une boutique → Odoo**.
3. **Identifiants** : collez votre **Merchant ID** et votre **Bootstrap Secret** (64 caractères hexadécimaux).
4. **Test** : vérifie la connexion avant de terminer.

Vous pouvez aussi saisir les identifiants directement sous **Paramètres → Trusteed**, sans passer par l'assistant.

### Paramètres système

| Clé `ir.config_parameter`   | Valeur par défaut          | Rôle                                                                                      |
| --------------------------- | -------------------------- | ----------------------------------------------------------------------------------------- |
| `trusteed.merchant_id`      | _(vide)_                   | Merchant ID délivré par Trusteed                                                          |
| `trusteed.bootstrap_secret` | _(vide)_                   | Secret d'amorçage de 64 caractères hexadécimaux, `password=True`, réservé à `group_admin` |
| `trusteed.api_base`         | `https://api.trusteed.xyz` | Point de terminaison du backend Trusteed                                                  |

## Menus d'administration

Après l'installation, un menu de premier niveau **Trusteed** apparaît dans le Back Office d'Odoo pour les membres du groupe Trusteed Administrator :

| Menu            | Description                                                                                                                                |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| Quick Setup     | Assistant d'intégration en 4 étapes                                                                                                        |
| Trust Center    | Aperçu du score de confiance de la boutique                                                                                                |
| My Sales        | Mes commandes, AI Sales, Clés et Audit au même endroit                                                                                     |
| Agent Readiness | Page « Les agents IA peuvent-ils acheter ici ? », voir plus bas                                                                            |
| Paramètres      | Merchant ID, Bootstrap Secret, URL de base de l'API, adresse de la page de retours, synchronisation du compte PayPal et bascules par outil |

Le panneau d'administration est un bundle partagé avec les connecteurs WooCommerce et PrestaShop. Le tableau ci-dessus est la liste complète de ce que vous pouvez ouvrir depuis le Back Office d'Odoo.

## Application des règles au paiement

Au-delà du Trust Center, le module installe une couche d'application des règles qui s'exécute sur les commandes de vente de la boutique elle-même (`models/sale_order_enforcement.py` et les fichiers qui l'entourent). Dans les grandes lignes :

- Elle intercepte la confirmation de la commande de vente par les trois voies d'entrée (l'`action_confirm` de l'interface et du RPC, la création d'une commande directement avec `state='sale'`, et l'écriture de `state='sale'` sur une commande existante), si bien qu'un client XML-RPC ou JSON-RPC sans interface ne peut pas contourner le contrôle.
- À chaque confirmation, elle récupère votre instantané de règles auprès de Trusteed, vérifie sa signature JWS Ed25519 et le garde en cache dans le processus pendant 5 minutes.
- Si un token d'agent est présent, il est vérifié hors ligne. Une décision BLOCK refuse la confirmation avec une erreur `trusteed:R0xx` qui nomme la règle déclenchée.
- Si Trusteed ou vos règles sont injoignables, la commande d'une personne passe ; seules vos propres règles valables pour tous (par exemple un plafond de montant de commande), appliquées en local à partir de la dernière copie signée, peuvent encore l'arrêter. La commande d'un agent suit le mode de repli : `strict` la bloque ; `balanced` et `permissive` la laissent passer. Même ainsi, une commande d'agent portant un jeton est retenue quand les règles signées ne peuvent pas être chargées ou échouent à la vérification de signature. Le kill-switch n'arrête que les commandes d'agents. Une défaillance de notre propre code ne laisse jamais passer une commande d'agent.
- Une action planifiée, « Trusteed CEL: Refresh Rule Snapshot » (`data/cron.xml`), préchauffe ce cache d'instantané toutes les 5 minutes, pour que la première commande de chaque intervalle ne paie pas la latence d'une récupération à froid. Vous la trouverez, et pourrez la désactiver, sous **Paramètres → Technique → Automatisation → Actions planifiées**.

## Ce qui quitte votre boutique

Toutes les requêtes utilisent HTTPS et vont vers l'API de Trusteed (`api.trusteed.xyz`, sauf si vous indiquez une autre adresse trusteed.xyz). En résumé :

- **À la confirmation d'une commande, y compris celles de clients ordinaires sans aucun agent IA** (la vérification suppose des règles que Trusteed évalue) : le total de la commande, la devise, le nombre de lignes, le pays de facturation et de livraison, l'identifiant du moyen de paiement, les codes promo, l'identifiant de produit, la quantité et le prix unitaire de chaque ligne, et des signaux dérivés de la commande (catégories de produits, stock le plus bas, abonnement, montant de valeur stockée, client société ou non, écart de prix par rapport au tarif, et un oui/non lorsque la rue de livraison ressemble à une boîte postale). Ni le nom, ni l'e-mail, ni le téléphone, ni l'adresse postale du client.
- **Téléchargement des règles** : le module télécharge vos règles signées depuis Trusteed. Une action planifiée les actualise toutes les 5 minutes. Seuls vos identifiants de marchand et d'installation voyagent dans cette requête.
- **Quand un administrateur Trusteed exécute l'un des outils IA du module** : les arguments de cet outil.
- **Si la commande porte un jeton d'agent** : l'identifiant de l'agent, le code à usage unique du jeton et son expiration, pour détecter un jeton réutilisé.
- **À la validation d'une livraison** (un transfert sortant lié à une commande de vente), pour toutes les commandes et pas seulement celles des agents : l'id et le numéro de la commande, l'id et le nom du transfert, l'id de la société, les dates de commande et de livraison, les heures qui les séparent, le total et la devise, et l'identifiant de l'agent s'il y en a un.
- **À la comptabilisation d'un avoir client** : la référence de la commande, l'id et le numéro de l'avoir, l'id de la facture inversée, le montant, la devise, l'id de la société, si c'est l'acheteur ou un autre qui a annulé, et l'identifiant de l'agent s'il y en a un. Les avoirs de factures impayées ou de plus de 90 jours ne sont pas envoyés.
- **À la comptabilisation d'une facture ou d'un avoir client** : une demande du reçu de cette commande. Elle porte la référence de la commande (le document d'origine de la facture ou son numéro) et un jeton signé de courte durée avec votre merchant id, le nom de la base de données et l'id de la société. Le paramètre système `trusteed.jws_agent_orders_only` à `1` la limite aux factures de commandes d'agents.
- **À l'installation du module ou quand sa version change** : sa version et les signaux de panier qu'il peut fournir.
- **Si vous renseignez la page de retours** : l'adresse de cette page et la date à laquelle vous l'avez fixée. Vide, rien n'est envoyé.
- **Si vous activez Sync PayPal account** (désactivé par défaut) : le client id et le secret REST PayPal du fournisseur PayPal d'Odoo, envoyés de votre serveur à Trusteed à l'activation puis à nouveau s'ils changent.
- **À l'ouverture du panneau** : votre Bootstrap Secret est échangé contre un jeton de courte durée pour lire les données du panneau.
- **À la désinstallation du module** : Trusteed est prévenu pour désactiver votre boutique. Si Trusteed est injoignable, la désinstallation se poursuit.

## FAQ

**Quelles données sont envoyées ?** Voir [Ce qui quitte votre boutique](#ce-qui-quitte-votre-boutique). Le module n'envoie ni noms, ni e-mails, ni téléphones, ni adresses postales de clients, et aucune donnée de carte de paiement ne transite par Trusteed. Il envoie en revanche le panier à la confirmation de la commande, y compris pour les clients ordinaires.

**Quels agents sont pris en charge ?** Les agents qui achètent via le checkout MCP de Trusteed, par exemple Claude ou ChatGPT. Les outils IA du module peuvent être appelés par tout client qui les prend en charge, y compris Claude Desktop, mais seul `verify-agent-signature` est utilisable aujourd'hui, et sur Odoo 18 uniquement depuis le code (voir [État des outils IA natifs](#état-des-outils-ia-natifs)), et l'AI App d'Odoo ne les fait apparaître de façon fiable que sur Odoo 19.0.

**Cela ralentit-il ma boutique ?** Les règles sont vérifiées de façon synchrone à la confirmation d'une commande. Le module attend au plus 5 secondes la vérification, et les règles sont mises en cache 5 minutes. À la comptabilisation d'une facture, il attend aussi au plus quelques secondes la recherche du reçu.

**Et si Trusteed est injoignable ?** La commande d'une personne n'est jamais bloquée pour cette raison. Seules vos propres règles valables pour tous, comme un plafond de montant de commande, s'appliquent en local à partir de la dernière copie signée de vos règles. Le sort de la commande d'un agent dépend du mode de repli : voir [Application des règles au paiement](#application-des-règles-au-paiement).

**Puis-je l'installer sur Odoo Online (SaaS) ?** Non. Odoo Online n'autorise pas les modules tiers personnalisés et l'installateur refuse de s'y exécuter. Utilisez Odoo.sh ou une installation on-premise.

## Le tableau de bord de préparation agentique

**Les agents IA peuvent-ils acheter ici ?** est une page de votre panneau d'administration
qui répond à une seule question : lorsqu'un agent d'achat IA visite votre
boutique, obtient-il ce que vous croyez qu'il obtient ?

Elle n'affiche jamais de note unique. Trois colonnes, jamais moyennées, car elles
répondent à des questions différentes et peuvent légitimement se contredire :

| Colonne                                                    | Ce que c'est                                                                                                                                                                                 |
| ---------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Ce que dit un tiers**                                    | Le verdict d'un scanner externe, cité tel quel. Jamais réinterprété dans une échelle qui serait la nôtre : dès que nous convertissons la note d'un autre, nous corrigeons notre propre copie |
| **Ce que vous dites correspond-il à ce que vous faites ?** | 16 vérifications qui confrontent ce que votre boutique _annonce_ à ce qu'elle _répond réellement_. C'est ce qu'aucun scanner externe ne peut faire : il faut vos identifiants                |
| **Ce que nous avons vu**                                   | Le trafic réel des agents sur la période choisie : quels agents sont venus, quels outils ils ont utilisés, jusqu'où ils sont allés et où ils ont échoué                                      |

Une vérification qui n'a pas pu s'exécuter est signalée comme « non vérifiée »,
avec son motif. Elle n'est jamais écartée en silence ni comptée comme réussie.
« Nous n'avons pas pu regarder » et « nous avons regardé et tout allait bien »
sont deux réponses différentes, et la page indique laquelle s'applique.

### Ce que vérifie chaque contrôle

| Contrôle | Ce qu'il détecte                                                                  |
| -------- | --------------------------------------------------------------------------------- |
| C1       | Vous annoncez des outils que votre boutique ne sert pas                           |
| C2       | Vous annoncez un protocole de paiement dont le point de terminaison ne répond pas |
| C3       | Le prix du catalogue n'est pas le prix facturé                                    |
| C4       | Annoncé comme disponible alors qu'il ne l'est pas                                 |
| C5       | Votre politique de retour dit des choses différentes selon l'endroit où on la lit |
| C6       | Vous annoncez comme disponible quelque chose qui est désactivé                    |
| C7       | Des règles activées qui ne peuvent pas agir faute de données                      |
| C8       | Vos règles observent mais ne bloquent pas                                         |
| C9       | La méthode d'identification que vous annoncez ne fonctionne pas                   |
| C10      | Un agent peut acheter n'importe quel montant sans votre confirmation              |
| C11      | Le point de vente utilise des règles expirées                                     |
| C12      | Des opérations sans reçu signé                                                    |
| C13      | Des adresses annoncées qui ne fonctionnent pas                                    |
| C14      | Les agents voient des données périmées de votre boutique                          |
| C15      | Des justificatifs d'identité sur le point d'expirer                               |
| C16      | Le délai de livraison que vous promettez n'est pas celui que vous tenez           |

Certains contrôles ont besoin de plus que vos réglages, et la page le dit au lieu
de laisser un vide :

- Nécessite une boutique connectée (C3, C4, C5, C14) : ces contrôles comparent
  avec votre catalogue réel, et sans identifiants il n'y a rien à comparer.
- Nécessite des commandes livrées (C16) : ce contrôle compare ce que vous
  promettez à ce que vous avez réellement tenu, ce qui est impossible sans
  historique.
- Rien à comparer cette fois : C12, par exemple, n'a rien à vérifier tant qu'un
  agent n'a pas réellement finalisé un achat. Ce n'est pas une mauvaise note.

Les contrôles s'exécutent une fois par jour et la page affiche le résultat avec
sa date, pour qu'un verdict d'hier ressemble à un verdict d'hier. Un « tout va
bien » mis en cache et présenté comme actuel serait exactement l'auto-illusion
que cette page existe pour débusquer.

## Remerciements en matière de sécurité

Nous remercions **MD Rabbi Hossain** ([LinkedIn](https://www.linkedin.com/in/csrrabbi/) · [X](https://x.com/csrrabbi)) pour un rapport de divulgation responsable visant notre fournisseur d'identité, `auth.trusteed.xyz`.

L'affirmation centrale du rapport est exacte : notre endpoint d'enregistrement dynamique de clients OAuth (`/oidc/register`, RFC 7591) accepte des requêtes sans identifiant. C'est délibéré : nos connecteurs MCP, y compris celui de Claude, s'auto-enregistrent via cet endpoint avant de pouvoir autoriser quoi que ce soit, et exiger un identifiant à cet endroit les ferait cesser de fonctionner. L'accès qu'il permet est le consent phishing, une propriété de tout flux d'enregistrement dynamique ouvert plutôt qu'un accès non authentifié, et il n'atteint pas le checkout : notre chemin de paiement exige une déclaration d'identité d'agent vérifiée que ne porte pas un jeton obtenu de cette manière.

L'examen du rapport a fait apparaître un point qu'il n'avait pas signalé : un scope OAuth (`mcp:admin`) était publié dans nos documents de découverte et proposé sur l'écran de consentement, mais aucun code ne le faisait respecter : un jeton qui le détenait portait exactement les mêmes privilèges que `mcp:read`. Ce scope a été retiré sur l'ensemble de la plateforme. Le correctif se trouve dans notre API et notre tableau de bord privés, pas dans ce module, mais nous consignons ici ce crédit comme convenu avec le rapporteur.

## Journal des modifications

### 18.0.1.2.14

- Le panneau du module ne crée plus de variables JavaScript globales dans la page d’administration, où elles pouvaient entrer en conflit avec d’autres scripts et laisser le panneau vide.
- Corrigé : le panneau du module, que les versions précédentes ont publié dans un état ancien : les compteurs indiquent que des achats ont nécessité une approbation, au lieu de laisser croire qu’ils attendent encore.
- Ajouté : colonne « Nom déclaré » des agents dans les ventes et les agents invités (déclaré par l’agent, non vérifié par Trusteed).
- Mettez à jour le module comme d’habitude (`-u trusteed`) et rechargez la page du navigateur. Aucun changement de base de données.

### 18.0.1.2.13

- Corrigé : avec un paiement en ligne, une commande refusée par une règle pouvait être débitée et rester non confirmée. Les règles sont maintenant vérifiées avant le débit.

- Corrigé : si une commande déjà payée enfreint une règle, elle est confirmée et une tâche est créée pour la revoir ; elle n'attend votre décision que si un agent avec une accréditation vérifiée l'a payée.
- Corrigé : le message lu par l'acheteur lors d'un refus est une phrase simple dans sa langue, sans code interne ; le personnel de la boutique voit en plus la règle appliquée.
- Corrigé : les règles de produits, catégories, stocks, quantités, coupons, cartes cadeaux, boîtes postales et entreprises sans bon de commande s'appliquent désormais à la commande entière.
- Corrigé : le mode strict ne refuse plus les agents qui respectent vos règles.
- Modifié : dans les moyens de paiement du panneau, le bouton « Déconnecter » devient « Supprimer les identifiants enregistrés » et demande d'abord une confirmation (« Oui, les supprimer » / « Annuler »).
- Modifié : la vue d'impact de Mes règles précise que les règles en mode observation ne comptent que si aucune règle précédente n'a bloqué l'achat.
- Modifié : la liste des outils nomme `await_checkout_approval` « Attendre l'approbation de l'acheteur ».
- Amélioré : les règles de votre boutique s'appliquent à davantage de commandes. Vérifiez lesquelles sont actives avant de mettre à jour.
- Vérifiez ces règles avant de mettre à jour, si vous les avez activées : politique de retour (refuse les services achetés par un agent), stock minimum (refuse aux agents les produits épuisés, même si vous continuez à les vendre), entreprise sans bon de commande (s'applique à toute entreprise qui achète via un agent) et unités maximales (aussi pour les devis que votre équipe confirme).
- Mettez à jour avec `-u trusteed`. D'ici là, les achats restent possibles ; le journal et une tâche indiquent la commande exacte. La vérification avant paiement commence après la mise à jour. Les commandes payées depuis plus d'une heure et jamais confirmées ne le sont pas automatiquement : la mise à jour crée une tâche pour chacune afin que vous décidiez.

### 18.0.1.2.12

- Modifié : les textes du panneau sur les reçus indiquent désormais qu'un reçu signé est émis lorsqu'un achat passe par le checkout Trusteed avec la protection activée, au lieu d'en promettre un pour chaque vente.
- Modifié : les voies de paiement x402 et ACP sont indiquées comme « en test » (sans argent réel).
- Modifié : quelques descriptions de règles n'emploient plus de jargon technique.
- Modifié : les outils `get_site_map` et `get_page_content` sont désormais présentés comme de la documentation Trusteed (« Consulter le plan du site Trusteed » / « Lire une page Trusteed »), et non comme des pages de votre boutique.
- Corrigé : attributs d'accessibilité (role) dans l'assistant de configuration.
- Aucun changement de base de données ni de réglages : il n'y a rien à exécuter après la mise à jour.

### 18.0.1.2.11

- Ajouté : onglet « Agences avec accès » dans les Réglages du panneau : vous voyez quelles agences peuvent consulter les données de votre boutique, quand chacune y a accédé pour la dernière fois et son journal d'accès. Vous pouvez confirmer un accès en attente ou le retirer à tout moment.
- Ajouté : « Ventes par agent » : les ventes réalisées par des agents ces 30 derniers jours, par agent et par canal. Affiché lorsque Trusteed dispose des données.
- Ajouté : un sélecteur du niveau de confiance de vos règles pour les agents, et la possibilité de bloquer ou d'autoriser un agent précis.
- Modifié : les montants des règles s'affichent dans la devise de la boutique et non en centimes ; l'avertissement de champ obligatoire n'apparaît que si le champ manque.
- Modifié : lorsqu'un chiffre ne peut pas être mesuré, le panneau affiche « non mesuré » au lieu de 0.
- Modifié : textes plus clairs pour les actions des agents dans les reçus et dans les écrans de niveaux de confiance et d'agents.
- Aucun changement de base de données ni de réglages : rien à exécuter après la mise à jour.

### 18.0.1.2.8 — Panneau en espagnol sans restes d'anglais

- Corrigé : le panneau en espagnol n'affiche plus de texte anglais resté après la traduction : le titre du détail du reçu indiquait « Detalle de Receipt » et indique désormais « Detalle del recibo », la colonne de l'ID de commande et l'écran des agents opérateurs sont traduits.

### 18.0.1.2.7 — Libellés du panneau en espagnol

- Ajouté : le panneau de préparation des agents nomme le nouveau résultat de sonde « décision du commerçant » (« Your choice » / « Decisión tuya ») au lieu de l'afficher comme un état non reconnu.
- Corrigé : les libellés « Client types » du panneau en espagnol indiquaient « Tipos de Client » (un reste de mélange de langues) ; ils indiquent désormais « Tipos de cliente ».
- Corrigé : la description du type de client « ChatGPT / OpenAI » dans le panneau en espagnol se lisait comme s'il manquait un mot ; elle indique désormais « los GPT creados con ChatGPT y Codex ».

### 18.0.1.2.6 — PayPal règle sur votre propre compte PayPal

- Ajouté : synchronisation optionnelle (Paramètres → Trusteed → « Sync PayPal account », désactivée par défaut) qui envoie à Trusteed, une seule fois après le commit de la transaction, puis à nouveau chaque fois qu'ils ou l'état du fournisseur changent, l'identifiant client et le secret REST PayPal du fournisseur PayPal d'Odoo (`payment_paypal`, Odoo 18). Le fournisseur `test` est envoyé comme sandbox, `enabled` comme production ; `disabled`, ou des identifiants vidés, déconnectent PayPal dans Trusteed. Le secret n'est jamais journalisé ni copié : seule une empreinte sha256 est conservée. Tentative unique, délai d'attente de 2 s + 4 s, uniquement vers les hôtes de l'API Trusteed. Non vérifié sur un Odoo réel (`cr.postcommit` et les noms de champs de `payment_paypal` n'ont pas été vérifiés dans le code source d'Odoo 18).

### 18.0.1.2.5 — Les personnes ne sont jamais bloquées par nos pannes ni par le kill-switch

- Corrigé : l'heure d'émission du jeton d'agent n'était pas vérifiée. Un jeton dont l'`iat` était dans le futur (au-delà de 30 s de tolérance d'horloge) ou antérieur de plus de 120 s était accepté tant que sa fenêtre `exp - iat` restait dans les 330 s, de sorte qu'un jeton à `iat` avancé vivait bien au-delà de sa durée de vie réelle. Les deux cas rendent désormais le jeton invalide, comme dans le vérificateur de WooCommerce. Non vérifié sur un Odoo réel.
- Corrigé : le kill-switch des agents arrêtait toutes les commandes, y compris celles passées par des personnes. Il n'arrête désormais que les commandes d'agents (celles qui portent un jeton d'agent, valide ou non).
- Modifié : le fallback mode (`strict` / `balanced` / `permissive`) ne s'applique désormais qu'aux commandes d'agents. La commande d'une personne n'est jamais bloquée parce que notre service de règles ou le snapshot de règles est indisponible, quel que soit le mode ; pendant une panne, seules vos propres règles qui s'appliquent à tous (par exemple le plafond du montant de la commande) peuvent encore la bloquer. Auparavant, `strict` bloquait toutes les commandes pendant une panne, et une règle destinée uniquement aux agents (comme le préréglage « estricto ») bloquait aussi les personnes.
- Modifié : si notre propre code échoue lors de la vérification d'une commande, la commande d'une personne passe et celle d'un agent est retenue, dans tous les modes. Auparavant, un échec lors de la vérification d'un jeton d'agent laissait passer l'agent en `balanced` et `permissive`, et en `strict` il était signalé comme la règle R001.
- Modifié : une valeur de fallback mode que l'addon ne reconnaît pas retient désormais les commandes d'agents pendant une panne au lieu de les laisser passer.
- Corrigé : les règles enregistrées depuis le panneau avec leur code complet (comme `R030.simple-controls`), et toutes les règles à partir de R031, parviennent désormais au service de règles ; auparavant, une boutique configurée depuis le panneau ne les voyait jamais évaluées.
- Les commandes d'agents envoyées au service de règles sont désormais marquées comme trafic d'agent ; les commandes passées par des personnes sont envoyées exactement comme avant.
- Corrigé (sécurité) : un snapshot de règles dont la vérification de signature échouait était traité comme un snapshot indisponible, et avec le mode `balanced` par défaut une commande d'agent passait sans aucune vérification de son jeton. Un tel snapshot retient désormais les commandes d'agents dans tous les modes ; il en va de même pour un snapshot qui ne peut pas être chargé lorsque la commande porte un jeton d'agent. Avant de déclarer une signature invalide, l'addon télécharge une fois de plus la liste des clés, au cas où la clé aurait été renouvelée. Les commandes de personnes ne sont jamais retenues pour cette raison.
- Corrigé : aucun jeton d'agent ne pouvait être vérifié. Trusteed envoie la liste des clés d'agent sous forme de liste et l'addon ne lisait qu'un format plus ancien, de sorte que toute commande d'agent avec un jeton était refusée avec R001. Les deux formats sont désormais acceptés.
- Corrigé : l'appel au service de règles et la vérification d'usage unique des jetons d'agent étaient signés avec un ID d'installation et un secret lus dans le snapshot de règles, qui ne les contient jamais, si bien qu'aucun des deux appels n'était jamais effectué : toute commande dont les règles étaient évaluées par le service était traitée comme si le service était hors service. Les deux appels utilisent désormais l'ID d'installation et le secret de vos paramètres (les mêmes que ceux qui téléchargent le snapshot). En conséquence, les règles évaluées par le service s'appliquent aux commandes pour la première fois.
- Corrigé : la confirmation d'une commande d'agent la vérifiait deux fois (la confirmation elle-même enregistre le nouvel état), et la seconde vérification voyait le propre jeton de la commande comme réutilisé. Chaque confirmation n'est désormais vérifiée qu'une fois.
- Modifié : l'identité de l'agent n'est stockée sur la commande que si son jeton a été vérifié et enregistré comme utilisé pour la première fois ; un jeton réutilisé, ou qui n'a pas pu être enregistré, laisse passer la commande là où votre mode le permet mais ne stocke pas l'identité. Le champ ne peut plus être défini depuis l'extérieur de l'addon (par exemple via XML-RPC).
- Modifié : lorsque Trusteed CEL est désactivé pour la société, ou que l'addon n'est pas configuré, rien n'est vérifié et aucune commande n'est retenue (c'était déjà le comportement effectif ; il est désormais énoncé).
- Corrigé : les grands ensembles de règles sont désormais lus. Lorsque les règles signées de la boutique dépassent environ 50 Ko (par exemple avec de nombreux agents enregistrés), Trusteed les envoie compressées, et l'addon les prenait pour des règles dont la signature ne se vérifie pas : avec le changement ci-dessus, toute commande d'agent aurait été retenue. Elles ne sont désormais décompressées qu'après la vérification de leur signature, et jamais au-delà de 2 Mo ; les règles qui ne peuvent toujours pas être lues, ou qui déclarent une compression inconnue, sont traitées comme indisponibles, et non comme altérées.
- Corrigé (sécurité) : un appelant RPC pouvait injecter ses propres valeurs dans les signaux envoyés au service de règles en les passant dans le `context` de la requête lors de la confirmation d'une commande (par exemple un montant de valeur stockée nul ou un indicateur « non révoqué »), et ainsi contourner les règles qui les lisent. Les signaux proviennent désormais uniquement du calcul propre de l'addon ; rien dans le `context` de l'appelant ne modifie ce qui est vérifié.
- Corrigé (sécurité) : l'identité de l'agent pouvait encore être définie depuis l'extérieur de l'addon en créant une commande avec une entrée `default_x_trusteed_agent_did` dans le `context`. Cette entrée est désormais écartée. De la même manière, un `default_state` valant `sale` ou un `default_x_trusteed_agent_token` dans le `context` sont désormais pris en compte pour décider si une commande créée directement en `sale` est vérifiée (auparavant, ils étaient appliqués après que la vérification avait examiné les valeurs).
- Modifié : une commande portant un jeton d'agent ne peut plus être créée directement à l'état `sale` ; la création est refusée avec `CEL-HEADLESS-CONFIRM-REQUIRED` avant que le jeton ne soit vérifié ou consommé. Créez le devis et confirmez-le avec `action_confirm`, en passant le jeton : c'est seulement là que l'ID et le montant réels de la commande existent pour que le jeton y soit lié, et que le service de règles, la soupape de sécurité hors ligne et le plafond de montant sont évalués. Auparavant, ce chemin laissait passer un jeton légitime sans ces vérifications et avec un jeton qui n'était pas lié au montant de la commande. Les commandes créées par des personnes en `sale` ne sont pas retenues pour cette raison ; une entrée ultérieure ci-dessous décrit la vérification qu'elles subissent désormais.
- Corrigé (sécurité) : un jeton d'agent réutilisé (un replay) ne voyage plus vers le service de règles avec l'identité de l'agent. En `balanced` et `permissive`, la commande part comme une commande d'agent anonyme : sans DID d'agent ni trust score, de sorte que l'entrée de la liste d'autorisation de l'agent ou son historique ne peuvent la laisser passer ; l'indicateur de replay est toujours envoyé. En `strict`, un jeton réutilisé est toujours refusé (R002). Si la vérification de replay elle-même est indisponible, l'identité est tout de même envoyée (la signature du jeton a bien été vérifiée) mais n'est jamais stockée sur la commande.
- Corrigé : lorsque la liste de clés (JWKS) ne peut pas confirmer la signature d'un snapshot de règles, l'addon le téléchargeait une seconde fois à chaque checkout. Il mémorise désormais l'échec de la nouvelle tentative pendant 60 secondes par ID de clé, de sorte qu'un échec persistant ou un homme du milieu ne puisse pas faire appeler nos serveurs à chaque checkout ; dans cette fenêtre, le snapshot est classé avec la liste de clés déjà connue (altéré, ou indisponible s'il n'y en a pas). Un renouvellement de clé qui se résout à la nouvelle tentative n'est pas affecté.
- Corrigé (sécurité) : un snapshot de règles dépassant son `validUntil` signé est désormais traité comme indisponible, comme sur les autres plateformes (un ancien snapshot, validement signé, pouvait sinon être rejoué). Un snapshot sans `validUntil`, ou avec un `validUntil` illisible, est désormais traité de la même manière : Trusteed le signe toujours, donc son absence est un document malformé (indisponible, non altéré) ; cela s'applique aussi à la copie en cache de l'addon lui-même. Le téléchargement du snapshot est désormais diffusé en flux et plafonné à 4 Mio (au-delà du plafond il est écarté : la dernière bonne copie connue est utilisée si elle est encore valide, sinon le snapshot est indisponible), et un en-tête JWS avec un champ `crit` est rejeté, comme l'exige la RFC 7515 d'un récepteur qui ne comprend pas l'extension.
- Corrigé (sécurité) : la création d'une commande pour une personne (sans jeton d'agent) directement en `sale` n'était pas vérifiée du tout, pas même par les règles qui s'appliquent à tous (par exemple le plafond de montant de commande R030) que l'`action_confirm` de la même personne applique déjà. Elle bénéficie désormais de la même soupape de sécurité hors ligne : après la création de la commande, les règles du snapshot signé de la boutique qui s'appliquent aux personnes sont évaluées sur elle (avec la société de la commande elle-même) ; si l'une bloque, la création est refusée et annulée. Elle n'appelle jamais le service de règles et ne bloque jamais à cause d'une panne : si le snapshot est absent, altéré, expiré ou inaccessible, si la société est indéterminable, ou en cas d'erreur de notre part, la commande de la personne passe. Les commandes d'agents sont inchangées. Non vérifié ici sur un Odoo réel : que le total et l'état de la commande soient disponibles sur l'enregistrement créé, et que lever une exception après la création annule la transaction.
- Corrigé (sécurité) : un en-tête JWS avec un champ `crit` (même une liste vide) rend désormais invalide un jeton d'agent, comme l'exige la RFC 7515 d'un récepteur qui ne comprend pas l'extension ; auparavant, seul le vérificateur de snapshot de règles le rejetait.
- Corrigé : les erreurs de base de données lors de la vérification d'une commande (erreurs `psycopg2` telles qu'un échec de sérialisation ou un deadlock, et le `ConcurrencyError` d'Odoo) ne sont plus transformées en décision (la personne passe / l'agent est retenu). Elles sont relancées telles quelles afin qu'Odoo puisse réessayer la transaction. Toute autre erreur inattendue conserve le comportement ci-dessus.
- Corrigé (sécurité) : la société dont les paramètres régissent une commande ne dépend plus de l'appelant. Via RPC, un utilisateur de plusieurs sociétés choisissait, au moyen de `allowed_company_ids` dans le `context`, dont le fallback mode, les identifiants et le snapshot de règles s'appliquaient à une commande appartenant à une autre société (une commande d'une société B en `strict` pouvait être vérifiée avec les paramètres `balanced` de la société A). Confirmer ou enregistrer une commande utilise désormais la société propre de la commande (`order.company_id`) ; créer directement une commande utilise le `company_id` des valeurs que vous envoyez, et le `context` (`allowed_company_ids`, `default_company_id`, `force_company`) ne le modifie plus. Si la société ne peut pas être déterminée avec certitude (une création sans `company_id` dans ses valeurs), une commande d'agent est retenue avec `R000-COMPANY-UNRESOLVED`, qui désigne une panne et non une règle ; la commande d'une personne n'est pas bloquée. Odoo lui-même rejette toujours un `company_id` extérieur aux sociétés de l'utilisateur. Les bases de données mono-société se comportent comme avant. Non vérifié ici sur un Odoo réel (aucun Odoo disponible) : la gestion propre de l'ORM pour `allowed_company_ids`, la société par défaut d'une nouvelle commande et `with_company`.
- Corrigé : un jeton d'agent de forme canonique était rejeté. L'addon exigeait une revendication `jti` en plus du `nonce` que définit le schéma du jeton et qu'émet le propre générateur de jetons de Trusteed, de sorte qu'un jeton valide sans `jti` ne pouvait jamais être vérifié. L'identifiant à usage unique est désormais le `nonce` (16 à 64 caractères parmi `A-Z a-z 0-9 _ -`, lu dans le jeton signé) ; `jti` n'est accepté que comme alias hérité lorsque le jeton n'a pas de `nonce`, avec les mêmes limites. Un jeton dont le `nonce` est malformé n'est pas sauvé par son `jti`, et lorsque les deux sont présents et différents, c'est le `nonce` qui est enregistré comme utilisé.

### 18.0.1.2.4: Renforcement de sécurité

- Renforcé : la vérification du token d'agent rejette désormais proprement toute entrée à la forme inattendue, au lieu de risquer une erreur interne. Ce n'est pas un bug exploitable ici : contrairement à d'autres plateformes de cette famille, aucun chemin ne laisse passer une commande à cause de cette erreur. Renforcé par cohérence après un signalement de sécurité sur le module PrestaShop. Voir [GHSA-2j2x-5q52-g48m](https://github.com/Trusteedxyz/agentic-commerce-prestashop/security/advisories/GHSA-2j2x-5q52-g48m).

### 18.0.1.2.3

- Nouveau : une vérification qui n'a pas pu s'exécuter indique maintenant pourquoi, dans l'un de quatre groupes (rien à faire, configuration nécessaire, en attente de données, ou l'une de nos propres vérifications a échoué), au lieu d'une liste unique de gris inexpliqués.
- Nouveau : le panneau affiche désormais lequel de nos serveurs a répondu à votre requête, sous la forme d'une courte étiquette opaque. C'est utile pour comparer ce que vous voyez ici avec ce que voit le support. Elle ne révèle jamais un nom d'hôte ni un nom de service.

### 18.0.1.2.2

- Nouveau : les Paramètres vous permettent maintenant de choisir les outils que votre boutique sert aux agents. Si vous n'avez jamais enregistré de liste, le panneau vous indique que ce que vous servez est l'ensemble de base livré avec la plateforme, et non un choix de votre part.
- Nouveau : un bouton pour relancer la vérification sans attendre le balayage quotidien, et le panneau mémorise ce qui a changé depuis l'exécution précédente.
- Modifié : nos propres pannes ne comptent plus comme des écarts de votre boutique. Le panneau les met à part, car vous ne pouvez rien y faire.

### 18.0.1.2.1

- Corrigé : la page de préparation agentique était livrée sans sa feuille de style, si bien que le panneau s'affichait sans mise en forme.
- Corrigé : le panneau pouvait afficher son interface dans une langue et le diagnostic dans une autre. La langue retenue accompagne désormais les textes au lieu d'être détectée deux fois.
- Corrigé : le panneau ne transmettait pas la langue de l'utilisateur Odoo, si bien que le diagnostic revenait dans la langue du navigateur et non dans la sienne.
- Nouveau : chaque constat comporte un lien vers l'endroit où le corriger, et les affirmations du marchand (la promesse de livraison et les autres) apparaissent avec les éléments qui étayent chacune.
- Modifié : une boutique sans aucune exécution s'affiche comme « en cours de vérification » au lieu de « vérifiée une fois par jour » : ouvrir le panneau lance déjà la première exécution en arrière-plan.

### 18.0.1.2.0

- Nouveau : tableau de bord de préparation agentique. _Les agents me trouvent-ils ?_ arrive dans le panneau d'administration. Il confronte, en 16 vérifications, ce que votre boutique annonce à ce qu'elle répond réellement, et il affiche les seize, pas seulement celles qui échouent. Une vérification qui n'a pas pu s'exécuter indique pourquoi (boutique non connectée, aucune commande livrée pour l'instant, rien à comparer cette fois) au lieu de laisser un vide qui ressemble à une panne. Voir « Le tableau de bord de préparation agentique » ci-dessus.
- Corrigé : le diagnostic était rédigé en espagnol dans l'API et affiché tel quel, si bien qu'un marchand qui utilisait le panneau en anglais lisait des titres anglais au-dessus de constats en espagnol. Les vérifications émettent maintenant des codes neutres sur le plan de la langue, et le texte est composé au moment de servir, dans la langue que vous utilisez.
- Corrigé : la vérification C1 (« vous annoncez des outils que votre boutique ne sert pas ») comptait tout le catalogue public comme servi lorsqu'aucune liste d'outils n'était configurée, et signalait 46 sur 48 qui répondent alors que le serveur en sert 12. L'erreur allait dans le sens flatteur, celui-là même que ce panneau existe pour débusquer.
- Corrigé : la vérification C6 (« vous annoncez comme disponible quelque chose qui est désactivé ») signalait une capacité comme désactivée dès que son indicateur n'était pas défini, y compris pour les indicateurs activés par défaut. C'était une fausse alerte dans toutes les boutiques.

### 18.0.1.1.2

- Corrigé : le bundle du panneau d'administration (`static/src/js/admin-spa.js`) était livré non minifié : 869 Ko / 25 064 lignes au lieu des 490 Ko / 41 lignes que produit réellement la commande de build documentée (`pnpm run build:odoo`). Il fonctionnait quand même, mais sa provenance ne pouvait pas être vérifiée, faute de diff avec la source pour confirmer ce qu'il contenait. Reconstruit depuis la source. Le bundle compilé correspond maintenant caractère pour caractère à ce que produit la commande de build.
- Corrigé : `R047.customer-confirmation` (la règle qui demande à l'acheteur de confirmer une commande d'agent par un autre canal, e-mail ou SMS) n'avait pas de champ de formulaire dans le panneau d'administration : son seuil de montant existait dans le schéma mais ne pouvait être défini que par l'API. Corrigé aussi : l'affichage d'un nom de catégorie fourni par le marchand imprimait autour les délimiteurs bruts anti-injection de prompt (`<<<MERCHANT_CONTENT_START>>> … <<<MERCHANT_CONTENT_END>>>`) au lieu de les retirer pour l'affichage.

### 18.0.1.1.1

- Corrigé : `_DOCS_URL` envoyait les marchands vers `https://docs.trusteed.xyz/embed/odoo-onprem`, un hôte qui renvoie NXDOMAIN. Tout marchand qui suivait le lien de documentation dans l'application obtenait une erreur de navigateur au lieu du guide d'intégration. Le lien pointe maintenant vers `https://trusteed.xyz/en/integrations/odoo`.

### 18.0.1.1.0

- Correctif de sécurité : la détection de rejeu du vérificateur de tokens d'agent reposait sur un `if nonce:`, si bien qu'un token qui omettait simplement le claim `nonce` échappait entièrement à la détection de rejeu hors ligne. Le claim est désormais obligatoire (16 à 64 caractères, comme l'exige le schéma canonique du token) et un token qui en est dépourvu est rejeté. C'est du fail-closed, comme dans les connecteurs WooCommerce, PrestaShop et Magento.
- Ajout : le module signale désormais quels signaux de panier cette installation sait projeter (`POST /api/v1/enforcement/capabilities`, signé en HMAC, envoyé depuis le hook post-init, c'est-à-dire précisément au moment où la version du module change). Sans ce signalement, une règle dont le signal n'arrive jamais renvoie `NO_SIGNAL` à chaque paiement : elle laisse passer en silence, et le marchand voit une règle en ENFORCE qui ne bloque rien. Le signalement ne propage jamais d'erreur, si bien qu'une erreur réseau à cet endroit ne peut pas faire échouer une installation ni une mise à jour.

### 18.0.1.0.0

- Première version publique : Trust Center, Mis ventas (commandes, ventes IA, clés, audit), assistant de configuration rapide, intégration dans les Paramètres, 5 outils IA natifs, badge de confiance sur la commande, pièce jointe automatique du reçu JWS, prise en charge multi-société.

## Support

- E-mail support : support@trusteed.xyz
- Issues GitHub : [github.com/Trusteedxyz/agentic-commerce-odoo/issues](https://github.com/Trusteedxyz/agentic-commerce-odoo/issues)

## Licence

LGPL-3.0. Voir [LICENSE](LICENSE) pour le texte complet. Elle correspond à la licence déclarée dans `__manifest__.py`.
