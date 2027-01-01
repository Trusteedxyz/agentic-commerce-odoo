[English](README.md) | **Español** | [Français](README.fr.md) | [Deutsch](README.de.md)

# Trusteed Agentic Commerce para Odoo

Comprueba primero tu tienda: <https://trusteed.xyz/es/audit> · Agencias e integradores: <https://trusteed.xyz/es/partners>

Los agentes de IA ya pueden comprar por las personas. Este addon te permite decidir qué puede hacer un agente en tu tienda Odoo y guarda un registro firmado de lo que hizo cuando se emite un recibo.

Trusteed nunca toca tu dinero ni ve números de tarjeta: el addon no procesa pagos con dinero real y tus métodos de pago de Odoo siguen igual. El addon es gratuito.

## Qué obtienes

- **Tus reglas, comprobadas al confirmar un pedido.** Fija límites como un importe máximo de pedido, países bloqueados, categorías bloqueadas y horario comercial, y decide qué agentes pueden comprar. Al confirmar un pedido, el addon pide a Trusteed que compruebe tus reglas; un pedido bloqueado se rechaza.
- **Recibos firmados, cuando se emite uno.** Trusteed firma el recibo de confianza y cualquier cambio posterior se detecta. Que se emita un recibo depende de cómo se hizo la compra. Los recibos emitidos se listan en **Mis ventas → AI Sales**. Cuando contabilizas una factura o un abono de cliente, el addon pide a Trusteed el recibo de ese pedido y, si existe, lo adjunta a la factura. Un recibo es un registro verificable de lo que se hizo y de lo que decidieron tus reglas. No es una firma ni un sello de tiempo electrónicos cualificados, así que por sí solo no sirve como prueba lista para un banco o un tribunal.
- **Una vista de la actividad de los agentes.** Mira qué agentes llegaron, qué compraron y con qué frecuencia, y bloquea o permite a un agente concreto. Algunas cifras solo aparecen cuando Trusteed tiene los datos; cuando una cifra no se puede medir, el panel dice «sin medir».
- **Una comprobación de lo que los agentes ven de verdad.** **Agent Readiness** contrasta lo que tu tienda anuncia con lo que realmente responde, y dice qué no se pudo comprobar y por qué. Tiene tres vistas independientes (lo que dicen otros, lo que prometes frente a lo que haces, lo que hemos observado) y nunca las fusiona en una sola puntuación.

### Dónde está cada parte

| Estado                       | Qué                                                                                                                                                                                                                     |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Disponible                   | **Agent Readiness**                                                                                                                                                                                                     |
| Con acompañamiento           | Reglas al confirmar el pedido (la última versión aún sin verificar en un Odoo real), recibos firmados (listado y adjunto a las facturas), eventos de entrega y de abono, sincronización opcional de la cuenta de PayPal |
| En pruebas                   | Verificación de firma de las peticiones de agentes (`verify-agent-signature`; en Odoo 18 solo se alcanza desde código)                                                                                                  |
| En pruebas (sin dinero real) | Pagos que un agente liquida él mismo a través de Trusteed (x402)                                                                                                                                                        |
| Previsto                     | Iniciar pagos ACP y AP2 desde este addon (`dispatch-payment-acp`, `dispatch-payment-ap2`); la herramienta `sign-trust-receipt`                                                                                          |

## Capturas de pantalla

| Trust Center                                     | Mis ventas → Mis pedidos                           | Mis ventas → AI Sales                             |
| ------------------------------------------------ | -------------------------------------------------- | ------------------------------------------------- |
| ![Trust Center](screenshots/01-trust-center.png) | ![Mis pedidos](screenshots/02-my-sales-orders.png) | ![AI Sales](screenshots/03-my-sales-ai-sales.png) |

| Mis ventas → Claves                         | Mis ventas → Auditoría                          | Ajustes                                 |
| ------------------------------------------- | ----------------------------------------------- | --------------------------------------- |
| ![Claves](screenshots/04-my-sales-keys.png) | ![Auditoría](screenshots/05-my-sales-audit.png) | ![Ajustes](screenshots/06-settings.png) |

| Asistente de configuración rápida                   | Agent Readiness                                        |
| --------------------------------------------------- | ------------------------------------------------------ |
| ![Asistente](screenshots/07-quick-setup-wizard.png) | ![Agent Readiness](screenshots/08-agent-readiness.png) |

Cuando una compra pasa por el checkout MCP de Trusteed y el recibo se emite, es un registro firmado en el que cualquier cambio posterior se detecta (JWS Ed25519, sin sello de tiempo cualificado). Se lista en **Mis ventas → AI Sales**. Las claves de firma y un registro de auditoría están en el mismo menú **Mis ventas**, y la pantalla **Trust Center** muestra la puntuación de confianza global de tu tienda. Un recibo no indica quién es el agente ni el comprador. Las compras hechas por otras vías se miden aparte.

## Funcionalidades

Trusteed reúne un Trust Center, un libro de recibos firmados y 5 herramientas agénticas nativas en un único addon de Odoo.

- Trust Center: puntuación de confianza de la tienda, recibos de confianza firmados, claves de firma, registro de auditoría.
- Mis ventas: pedidos, ventas a agentes de IA, claves de firma y registro de auditoría, todo en un mismo menú.
- Agent Readiness: entrada propia en el menú, descrita en [El panel de preparación agéntica](#el-panel-de-preparación-agéntica).
- 5 herramientas de IA nativas expuestas vía `ir.actions.server` (`usage='ai_tool'`): `sign-trust-receipt`, `verify-agent-signature`, `dispatch-payment-acp`, `dispatch-payment-x402`, `dispatch-payment-ap2`. Hoy solo se pueden usar algunas, ver [Estado de las herramientas de IA nativas](#estado-de-las-herramientas-de-ia-nativas).
- Insignia de confianza en pedidos: reservada; no se muestra en esta versión (aún no se calcula).
- Adjuntado automático del recibo: al contabilizar una factura o un abono de cliente, el addon pide a Trusteed el recibo firmado de ese pedido y, si existe, lo adjunta a la factura.
- Soporte multiempresa: se reconecta en silencio y muestra un aviso (toast) cuando cambia la empresa activa.
- Asistente de configuración rápida: un flujo de incorporación de 4 pasos que conecta tu instancia de Odoo con Trusteed.
- Valores por defecto fail-closed: llamadas salientes protegidas contra SSRF y solo HTTPS.

### Estado de las herramientas de IA nativas

Las cinco herramientas se registran al instalar. Los interruptores están en **Ajustes → Trusteed**; las tres herramientas de pago están desactivadas hasta que las actives.

| Herramienta              | Por defecto     | Estado hoy                                                                                                                                                                                                                            |
| ------------------------ | --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `verify-agent-signature` | activada        | **En pruebas**: el backend de Trusteed comprueba la firma RFC 9421; aún no verificado en una instalación de Odoo en producción; en Odoo 18 la herramienta solo se alcanza desde código                                                |
| `dispatch-payment-x402`  | **desactivada** | **En pruebas (sin dinero real)**; opt-in, la activas tú                                                                                                                                                                               |
| `dispatch-payment-acp`   | **desactivada** | **Previsto**: hoy el addon no puede iniciar un pago ACP. Llamar a la herramienta acaba siempre en un error que lo explica, aunque el interruptor esté activado. Los pagos ACP en sí están en pruebas (sin dinero real)                |
| `dispatch-payment-ap2`   | **desactivada** | **Previsto**: aún no hay backend desplegado, así que la herramienta se reporta siempre como no disponible, diga lo que diga el interruptor                                                                                            |
| `sign-trust-receipt`     | activada        | **Previsto**: aún no hay backend desplegado, así que la herramienta se reporta siempre como no disponible, diga lo que diga el interruptor. Los recibos los sigue emitiendo el flujo de compra y se leen en **Mis ventas → AI Sales** |

Activar un interruptor nunca hace utilizable una herramienta sin backend desplegado. El interruptor solo guarda tu preferencia para cuando ese backend exista.

**Descubrimiento de herramientas.** `usage='ai_tool'` está plenamente soportado por la AI App de Odoo en **Odoo 19.0**. En la serie Odoo 18.x a la que apunta este addon el campo existe, pero la interfaz de descubrimiento de la AI App puede no mostrar estas acciones. Siguen siendo invocables por código (`env.ref(...).run()`). Solo pueden llamarlas los miembros del grupo Trusteed Administrator.

## Compatibilidad

| Componente | Compatible                                                                                                                |
| ---------- | ------------------------------------------------------------------------------------------------------------------------- |
| Odoo       | 18.0                                                                                                                      |
| Despliegue | Odoo.sh o instalación on-premise; **no** disponible en Odoo Online (SaaS), que bloquea módulos de terceros personalizados |

## Requisitos

- Odoo 18.0, en Odoo.sh o una instalación on-premise
- Una cuenta Trusteed ([regístrate gratis en trusteed.xyz](https://trusteed.xyz))
- Aplicaciones de Odoo (se instalan automáticamente como dependencias): `base`, `web`, `mail`, `sale`, `account`, `stock`, `sale_stock`
- Paquete Python `cryptography`: declarado en `external_dependencies` del manifiesto, y sin él Odoo se niega a instalar el addon. Se usa para verificar la firma Ed25519 del snapshot de reglas y de los tokens de agente, y la canonicalización JCS (RFC 8785). Instálalo con `pip install cryptography` en el servidor de Odoo (en Odoo.sh: añádelo a tu `requirements.txt`).

## Instalación

### Instalación manual

1. **Descarga el `.zip` instalable** desde la última Release de GitHub:
   [**⬇ Descargar la última versión**](https://github.com/Trusteedxyz/agentic-commerce-odoo/releases/latest).
   El `.zip` va adjunto a esa release. Las versiones anteriores están en la
   [página de Releases](https://github.com/Trusteedxyz/agentic-commerce-odoo/releases).
2. Extráelo en tu `addons_path` de Odoo. La carpeta extraída debe llamarse `trusteed`, que es el nombre técnico del addon.
3. Reinicia Odoo: `systemctl restart odoo` (o el equivalente en tu despliegue).
4. En el Back Office de Odoo: **Ajustes → Activar el modo desarrollador**.
5. **Ajustes → Aplicaciones → Actualizar lista de aplicaciones**, luego busca «Trusteed» y pulsa **Instalar**.
6. Abre el nuevo menú **Trusteed**. El asistente de configuración rápida se abre automáticamente.

**Actualizar una instalación existente:** tras sustituir la carpeta por la versión nueva, reinicia Odoo y actualiza el módulo (**Aplicaciones → Trusteed → Actualizar**, o `-u trusteed`). Sin este paso Odoo sigue mostrando el panel anterior.

### Desde el código fuente (compilar el zip tú mismo)

```bash
git clone https://github.com/Trusteedxyz/agentic-commerce-odoo.git
cd agentic-commerce-odoo
bash bin/build-zip.sh   # genera dist/trusteed-agentic-commerce-odoo-<version>.zip
```

### Docker / desarrollo local

Para probar el addon en Docker, arranca cualquier contenedor estándar de Odoo 18 (mira la [imagen oficial de Odoo](https://hub.docker.com/_/odoo)) y monta la carpeta `trusteed` extraída en una ruta incluida en el `addons_path` de ese contenedor.

Luego en Odoo: **Ajustes → Aplicaciones → Trusteed → Instalar**.

## Configuración

El asistente de configuración rápida (**Trusteed → Quick Setup**) guía todo el flujo:

1. **Bienvenida**: confirma los requisitos previos (una cuenta Trusteed y salida HTTPS desde el servidor de Odoo).
2. **Conectar**: abre el Portal de Trusteed en [trusteed.xyz/dashboard](https://trusteed.xyz/dashboard), donde vas a **Conectar una tienda → Odoo**.
3. **Credenciales**: pega tu **Merchant ID** y tu **Bootstrap Secret** (64 caracteres hexadecimales).
4. **Prueba**: verifica la conectividad antes de finalizar.

Las credenciales también se pueden introducir directamente en **Ajustes → Trusteed**, sin pasar por el asistente.

### Parámetros del sistema

| Clave `ir.config_parameter` | Valor por defecto          | Propósito                                                                            |
| --------------------------- | -------------------------- | ------------------------------------------------------------------------------------ |
| `trusteed.merchant_id`      | _(vacío)_                  | Merchant ID emitido por Trusteed                                                     |
| `trusteed.bootstrap_secret` | _(vacío)_                  | Secreto de 64 caracteres hexadecimales, `password=True`, restringido a `group_admin` |
| `trusteed.api_base`         | `https://api.trusteed.xyz` | Endpoint del backend de Trusteed                                                     |

## Menús de administración

Tras la instalación, aparece un menú de nivel superior **Trusteed** en el Back Office de Odoo para los miembros del grupo Trusteed Administrator:

| Menú            | Descripción                                                                                                                                                |
| --------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Quick Setup     | Asistente de incorporación de 4 pasos                                                                                                                      |
| Trust Center    | Resumen de la puntuación de confianza de la tienda                                                                                                         |
| Mis ventas      | Mis pedidos, AI Sales, Claves y Auditoría en un mismo lugar                                                                                                |
| Agent Readiness | Página «¿Pueden comprar aquí los agentes de IA?», ver más abajo                                                                                            |
| Ajustes         | Merchant ID, Bootstrap Secret, URL base de la API, dirección de la página de devoluciones, sincronización de la cuenta de PayPal y toggles por herramienta |

El panel de administración es un bundle compartido con los conectores de WooCommerce y PrestaShop. La tabla anterior es la lista completa de lo que puedes abrir desde el Back Office de Odoo.

## Aplicación de reglas en la compra

Además del Trust Center, el addon instala una capa de aplicación de reglas que actúa sobre los propios pedidos de venta de la tienda (`models/sale_order_enforcement.py` y los ficheros a su alrededor). A grandes rasgos:

- Intercepta la confirmación del pedido de venta por las tres vías de entrada (el `action_confirm` de la interfaz y de RPC, crear un pedido directamente con `state='sale'`, y escribir `state='sale'` sobre uno existente), para que un cliente XML-RPC o JSON-RPC sin interfaz no pueda saltarse la comprobación.
- En cada confirmación descarga tu snapshot de reglas desde Trusteed, verifica su firma JWS Ed25519 y lo cachea en el proceso durante 5 minutos.
- Si hay un token de agente, se verifica sin salir a la red. Una decisión BLOCK rechaza la confirmación con un error `trusteed:R0xx` que nombra la regla que ha saltado.
- Si no se puede contactar con Trusteed o con tus reglas, el pedido de una persona sigue adelante; solo pueden frenarlo tus propias reglas que valen para todos (por ejemplo un tope de importe de pedido), aplicadas en local desde la última copia firmada. El pedido de un agente sigue el modo de contingencia: `strict` lo bloquea; `balanced` y `permissive` lo dejan pasar. Aun así, un pedido de agente con token se retiene cuando las reglas firmadas no se pueden cargar o no superan la comprobación de firma. El kill-switch detiene solo los pedidos de agentes. Un fallo de nuestro propio código nunca deja pasar un pedido de agente.
- Una acción planificada, «Trusteed CEL: Refresh Rule Snapshot» (`data/cron.xml`), calienta esa caché cada 5 minutos para que el primer pedido de cada intervalo no pague la latencia de la descarga en frío. Puedes encontrarla y desactivarla en **Ajustes → Técnico → Automatización → Acciones planificadas**.

## Qué sale de tu tienda

Todas las peticiones usan HTTPS y van a la API de Trusteed (`api.trusteed.xyz`, salvo que fijes otra dirección de trusteed.xyz). En resumen:

- **Al confirmar un pedido, también los de clientes corrientes sin ningún agente de IA** (la comprobación necesita reglas que evalúa Trusteed): el total del pedido, la moneda, el número de líneas, el país de facturación y de envío, el identificador del método de pago, los códigos de cupón, el id de producto, la cantidad y el precio unitario de cada línea, y señales derivadas del pedido (categorías de producto, stock más bajo, suscripción, importe de valor almacenado, si el cliente es una empresa, diferencia de precio con la tarifa y un sí/no cuando la calle de envío parece un apartado de correos). No el nombre, el correo, el teléfono ni la dirección postal del cliente.
- **Descarga de reglas**: el addon descarga tus reglas firmadas desde Trusteed. Una acción programada las refresca cada 5 minutos. En esa petición solo viajan tus identificadores de comercio e instalación.
- **Cuando un administrador de Trusteed ejecuta una de las herramientas de IA del addon**: los argumentos de esa herramienta.
- **Si el pedido lleva un token de agente**: el identificador del agente, el código de un solo uso del token y su caducidad, para detectar un token reutilizado.
- **Al validar una entrega** (una transferencia de salida ligada a un pedido de venta), en todos los pedidos y no solo en los de agentes: el id y el número del pedido, el id y el nombre de la transferencia, el id de la empresa, las fechas del pedido y de la entrega, las horas entre ambas, el total y la moneda, y el identificador del agente si lo hay.
- **Al contabilizar un abono de cliente**: la referencia del pedido, el id y el número del abono, el id de la factura rectificada, el importe, la moneda, el id de la empresa, si canceló el comprador u otra persona, y el identificador del agente si lo hay. No se envían los abonos de facturas sin pagar ni de más de 90 días.
- **Al contabilizar una factura o un abono de cliente**: una petición del recibo de ese pedido. Lleva la referencia del pedido (el documento origen de la factura o su número) y un token firmado de corta vida con tu merchant id, el nombre de la base de datos y el id de la empresa. El parámetro del sistema `trusteed.jws_agent_orders_only` con valor `1` la limita a las facturas de pedidos de agentes.
- **Al instalar el addon o cuando cambia su versión**: su versión y qué señales de carrito puede aportar.
- **Si fijas la página de devoluciones**: la dirección de esa página y la fecha en que la fijaste. Vacía, no se envía nada.
- **Si activas Sync PayPal account** (desactivado por defecto): el client id y el secret REST de PayPal del proveedor de PayPal de Odoo, enviados desde tu servidor a Trusteed al activarlo y de nuevo si cambian.
- **Al abrir el panel**: tu Bootstrap Secret se intercambia por un token de corta vida para leer los datos del panel.
- **Al desinstalar el addon**: se avisa a Trusteed para que dé de baja tu tienda. Si no se puede contactar con Trusteed, la desinstalación sigue adelante.

## Preguntas frecuentes

**¿Qué datos se envían?** Ver [Qué sale de tu tienda](#qué-sale-de-tu-tienda). El addon no envía nombres, correos, teléfonos ni direcciones postales de clientes, y ningún dato de tarjeta de pago pasa nunca por Trusteed. Sí envía el carrito al confirmar el pedido, también el de clientes corrientes.

**¿Qué agentes son compatibles?** Los agentes que compran a través del checkout MCP de Trusteed, por ejemplo Claude o ChatGPT. Las herramientas de IA del propio addon pueden llamarlas los clientes que las soporten, incluido Claude Desktop, pero hoy solo `verify-agent-signature` se puede usar, y en Odoo 18 solo desde código (ver [Estado de las herramientas de IA nativas](#estado-de-las-herramientas-de-ia-nativas)), y la AI App de Odoo solo las muestra de forma fiable en Odoo 19.0.

**¿Ralentiza mi tienda?** Las reglas se comprueban de forma síncrona al confirmar un pedido. El addon espera como máximo 5 segundos por la comprobación y las reglas se guardan en caché 5 minutos. Al contabilizar una factura también espera, como mucho, unos segundos por la consulta del recibo.

**¿Y si no se puede contactar con Trusteed?** El pedido de una persona nunca se bloquea por eso. Solo se aplican en local, desde la última copia firmada de tus reglas, las tuyas que valen para todos, como un tope de importe de pedido. Lo que pasa con el pedido de un agente depende del modo de contingencia: ver [Aplicación de reglas en la compra](#aplicación-de-reglas-en-la-compra).

**¿Puedo instalarlo en Odoo Online (SaaS)?** No. Odoo Online no permite módulos de terceros personalizados y el instalador se niega a ejecutarse ahí. Usa Odoo.sh o una instalación on-premise.

## El panel de preparación agéntica

**¿Pueden comprar aquí los agentes de IA?** es una página dentro de tu panel de
administración que responde a una sola pregunta: cuando un agente de compra con
IA visita tu tienda, ¿se encuentra lo que tú crees que se encuentra?

Nunca enseña una nota única. Tres columnas, sin promediar, porque responden a
preguntas distintas y pueden contradecirse con toda legitimidad:

| Columna                                      | Qué es                                                                                                                                                                              |
| -------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Lo que dice un tercero**                   | El veredicto de un escáner externo, citado tal cual. Nunca reinterpretado a una escala nuestra: en cuanto reescalas la nota de otro, estás corrigiendo tu propio examen             |
| **¿Coincide lo que dices con lo que haces?** | 16 comprobaciones que contrastan lo que tu tienda **anuncia** con lo que **responde de verdad**. Esta es la parte que ningún escáner externo puede hacer: necesita tus credenciales |
| **Lo que hemos visto pasar**                 | Tráfico agéntico real en la ventana elegida: qué agentes llegaron, qué herramientas usaron, hasta dónde llegaron y dónde fallaron                                                   |

Una comprobación que no se ha podido hacer se informa como «sin comprobar»,
con el motivo. Nunca se descarta en silencio ni se cuenta como aprobado. «No
hemos podido mirar» y «hemos mirado y está bien» son respuestas distintas, y la
página dice cuál de las dos es.

### Qué mira cada comprobación

| Comprobación | Qué detecta                                                          |
| ------------ | -------------------------------------------------------------------- |
| C1           | Anuncias herramientas que tu tienda no sirve                         |
| C2           | Anuncias un protocolo de compra cuyo endpoint no responde            |
| C3           | El precio del catálogo no es el que se cobra                         |
| C4           | Se anuncia disponible lo que no lo está                              |
| C5           | Tu política de devoluciones dice cosas distintas según dónde se mire |
| C6           | Anuncias como disponible algo que está apagado                       |
| C7           | Reglas activadas que no pueden actuar por falta de datos             |
| C8           | Tus reglas observan pero no bloquean                                 |
| C9           | La forma de identificarse que anuncias no funciona                   |
| C10          | Un agente puede comprar cualquier importe sin tu confirmación        |
| C11          | El punto de venta usa reglas caducadas                               |
| C12          | Operaciones sin comprobante firmado                                  |
| C13          | Direcciones anunciadas que no funcionan                              |
| C14          | Los agentes ven datos desfasados de tu tienda                        |
| C15          | Credenciales de identidad a punto de caducar                         |
| C16          | El plazo de entrega que prometes no es el que cumples                |

Algunas comprobaciones necesitan algo más que tu configuración para ejecutarse, y
la página lo dice en vez de dejar un hueco:

- Necesita tu tienda conectada (C3, C4, C5, C14): comparan contra tu catálogo
  real, y sin credenciales no hay con qué comparar.
- Necesita pedidos entregados (C16): compara lo que prometes con lo que has
  cumplido de verdad, y eso no se puede sin historial.
- Esta vez no había nada que comparar: por ejemplo, C12 no tiene nada que
  mirar hasta que un agente haya completado una compra. Eso no es un suspenso.

Las comprobaciones se ejecutan una vez al día y la página enseña el resultado
con su fecha, para que un veredicto de ayer se vea como un veredicto de ayer.
Un «todo bien» guardado y presentado como actual sería justo el autoengaño que
esta página existe para cazar.

## Agradecimientos de seguridad

Damos las gracias a **MD Rabbi Hossain** ([LinkedIn](https://www.linkedin.com/in/csrrabbi/) · [X](https://x.com/csrrabbi)) por un informe de divulgación responsable sobre nuestro proveedor de identidad, `auth.trusteed.xyz`.

La afirmación central del informe es exacta: nuestro endpoint de registro dinámico de clientes OAuth (`/oidc/register`, RFC 7591) acepta peticiones sin credencial. Es deliberado: nuestros conectores MCP, incluido el de Claude, se registran por sí mismos a través de este endpoint antes de poder autorizar siquiera, y exigir una credencial ahí los rompería. El acceso que permite es el de consent phishing, una propiedad de cualquier flujo de registro dinámico abierto y no un acceso sin autenticar, y no llega al checkout: nuestra ruta de pago exige una afirmación de identidad de agente verificada que un token obtenido de este modo no lleva.

Al investigar el informe salió a la luz algo que este no señalaba: un scope de OAuth (`mcp:admin`) se publicaba en nuestros documentos de descubrimiento y se ofrecía en la pantalla de consentimiento, pero ningún código lo aplicaba: un token que lo tuviera llevaba exactamente los mismos privilegios que `mcp:read`. Ese scope se ha retirado en toda la plataforma. La corrección reside en nuestra API y nuestro panel privados, no en este módulo, pero dejamos aquí constancia del reconocimiento tal como se acordó con quien informó.

## Historial de cambios

### 18.0.1.2.14

- El panel del módulo ya no crea variables globales de JavaScript en la página de administración, donde podían chocar con otros scripts y dejar el panel en blanco.
- Corregido: el panel del módulo, que las versiones anteriores publicaron atrasado: los contadores dicen que las compras «necesitaron aprobación» en vez de dar a entender que siguen esperando.
- Añadido: columna «Nombre declarado» de los agentes en «Mis ventas» y en agentes invitados (lo dice el propio agente; Trusteed no lo ha verificado).
- Actualiza el módulo como siempre (`-u trusteed`) y recarga la página del navegador. Sin cambios de base de datos.

### 18.0.1.2.13

- Corregido: con pago en línea, un pedido que una regla rechazaba podía quedar cobrado y sin confirmar. Ahora las reglas se comprueban antes de cobrar.

- Corregido: si un pedido ya pagado incumple una regla, se confirma y se crea una tarea para revisarlo; solo espera tu decisión si lo pagó un agente con credencial verificada.
- Corregido: el mensaje que lee el comprador cuando se rechaza un pedido es una frase sencilla en su idioma, sin códigos internos; el personal de la tienda ve además qué regla se aplicó.
- Corregido: las reglas de productos, categorías, existencias, unidades, cupones, tarjetas regalo, apartados postales y empresas sin orden de compra se aplican al pedido completo.
- Corregido: el modo estricto ya no rechaza a agentes que cumplen tus reglas.
- Cambiado: en los métodos de pago del panel, el botón «Desconectar» pasa a «Borrar credenciales guardadas» y pide confirmación antes («Sí, borrarlas» / «Cancelar»).
- Cambiado: la vista de impacto de Mis reglas avisa de que las reglas en observación solo cuentan si ninguna regla anterior ha bloqueado la compra.
- Cambiado: la lista de herramientas etiqueta `await_checkout_approval` como «Esperar la aprobación del comprador».
- Mejorado: las reglas de tu tienda se aplican en más pedidos. Revisa cuáles tienes activas antes de actualizar.
- Revisa estas reglas antes de actualizar, si las tienes activas: política de devoluciones (rechaza servicios comprados por un agente), existencias mínimas (rechaza a agentes productos agotados, aunque los sigas vendiendo), empresa sin orden de compra (se aplica a toda empresa que compre mediante un agente) y unidades máximas (también en presupuestos que confirma tu equipo).
- Actualiza con `-u trusteed`. Hasta entonces se puede seguir comprando, y el registro y una tarea te dan el comando exacto; la comprobación previa al cobro empieza al actualizar. Los pedidos pagados hace más de una hora y sin confirmar no se confirman solos: la actualización crea una tarea por cada uno para que decidas.

### 18.0.1.2.12

- Cambiado: los textos del panel sobre los recibos ahora dicen que se emite un recibo firmado cuando una compra pasa por el checkout de Trusteed con la protección activada, en lugar de prometer uno por cada venta.
- Cambiado: las vías de pago x402 y ACP se muestran como «en pruebas» (sin dinero real).
- Cambiado: algunas descripciones de reglas ya no usan jerga técnica.
- Cambiado: las herramientas `get_site_map` y `get_page_content` ahora se presentan como documentación de Trusteed («Consultar el mapa del sitio de Trusteed» / «Leer una página de Trusteed»), no como páginas de tu tienda.
- Corregido: atributos de accesibilidad (role) en el asistente de configuración.
- Sin cambios en la base de datos ni en los ajustes: no hay nada que ejecutar tras actualizar.

### 18.0.1.2.11

- Añadido: nueva pestaña «Agencias con acceso» en Ajustes del panel: ves qué agencias pueden consultar los datos de tu tienda, cuándo accedió cada una por última vez y su registro de accesos. Puedes confirmar un acceso pendiente o retirarlo cuando quieras.
- Añadido: «Ventas por agente»: las ventas que hicieron agentes en los últimos 30 días, por agente y por canal. Aparece cuando Trusteed tiene los datos.
- Añadido: un selector del peldaño de confianza de tus reglas para agentes y la opción de bloquear o permitir un agente concreto.
- Cambiado: los importes de las reglas se muestran en la moneda de la tienda y no en céntimos, y el aviso de campo obligatorio sale solo si el campo falta.
- Cambiado: cuando una cifra no se puede medir, el panel dice «no medido» en lugar de mostrar un 0.
- Cambiado: textos más claros de las acciones de agentes en los recibos y en las pantallas de peldaños y de agentes.
- Sin cambios en la base de datos ni en los ajustes: no hay nada que ejecutar tras actualizar.

### 18.0.1.2.8 — Panel en español sin restos en inglés

- Corregido: el panel en español ya no muestra texto en inglés que quedaba de la traducción: el título del detalle del recibo decía "Detalle de Receipt" y ahora dice "Detalle del recibo", y la columna del ID de pedido y la pantalla de agentes del operador están traducidas.

### 18.0.1.2.7 — Redacción del panel en español

- Añadido: el panel de agent-readiness nombra el nuevo resultado de sonda "decisión del comerciante" ("Your choice" / "Decisión tuya") en lugar de mostrarlo como un estado no reconocido.
- Corregido: las etiquetas "Client types" del panel en español decían "Tipos de Client" (un resto de mezcla de idiomas); ahora dicen "Tipos de cliente".
- Corregido: la descripción del tipo de cliente "ChatGPT / OpenAI" en el panel en español se leía como si faltara una palabra; ahora dice "los GPT creados con ChatGPT y Codex".

### 18.0.1.2.6 — PayPal liquida en tu propia cuenta de PayPal

- Añadido: sincronización opcional (Ajustes → Trusteed → "Sync PayPal account", desactivada por defecto) que envía a Trusteed una sola vez, después de que la transacción haga commit, el client id y el secreto REST de PayPal del proveedor de PayPal de Odoo (`payment_paypal`, Odoo 18), y de nuevo cada vez que cambian ellos o el estado del proveedor. El proveedor en `test` se envía como sandbox y en `enabled` como producción; `disabled`, o credenciales vaciadas, desconectan PayPal en Trusteed. El secreto nunca se registra ni se copia: solo se conserva una huella sha256. Un único intento, con timeout de 2 s + 4 s, y solo hacia hosts de la API de Trusteed. No verificado en un Odoo real (`cr.postcommit` y los nombres de campo de `payment_paypal` no se comprobaron contra el código fuente de Odoo 18).

### 18.0.1.2.5 — Las personas nunca quedan bloqueadas por nuestras caídas ni por el kill-switch

- Corregido: no se comprobaba la hora de emisión del token de agente. Un token cuyo `iat` estaba en el futuro (más allá de 30 s de tolerancia de reloj) o tenía más de 120 s se aceptaba siempre que su ventana `exp - iat` estuviera dentro de 330 s, de modo que un token con un `iat` adelantado vivía mucho más allá de su vida real. Ahora ambos casos invalidan el token, igual que en el verificador de WooCommerce. No verificado en un Odoo real.
- Corregido: el kill-switch de agentes detenía todos los pedidos, incluidos los hechos por personas. Ahora detiene solo los pedidos de agentes (los que llevan un token de agente, válido o no).
- Cambiado: el fallback mode (`strict` / `balanced` / `permissive`) se aplica ahora solo a pedidos de agentes. El pedido de una persona nunca se bloquea porque nuestro servicio de reglas o el snapshot de reglas no estén disponibles, en ningún modo; durante una caída solo pueden seguir bloqueándolo tus propias reglas que se aplican a todo el mundo (por ejemplo el tope de importe del pedido). Antes, `strict` bloqueaba todos los pedidos durante una caída, y una regla pensada solo para agentes (como el preset "estricto") bloqueaba también a las personas.
- Cambiado: si nuestro propio código falla al comprobar un pedido, el pedido de una persona pasa y el de un agente queda retenido, en todos los modos. Antes, un fallo al verificar un token de agente dejaba pasar al agente en `balanced` y `permissive`, y en `strict` se notificaba como la regla R001.
- Cambiado: un valor de fallback mode que el addon no reconoce ahora retiene los pedidos de agentes durante una caída en lugar de dejarlos pasar.
- Corregido: las reglas guardadas desde el panel con su código completo (como `R030.simple-controls`), y todas las reglas desde R031 en adelante, ahora llegan al servicio de reglas; antes, una tienda configurada desde el panel nunca las tenía evaluadas.
- Los pedidos de agentes enviados al servicio de reglas ahora se marcan como tráfico de agente; los pedidos hechos por personas se envían exactamente como antes.
- Corregido (seguridad): un snapshot de reglas que no superaba la comprobación de firma se trataba como uno no disponible, y con el modo `balanced` por defecto un pedido de agente pasaba sin ninguna comprobación de su token. Ahora un snapshot así retiene los pedidos de agentes en todos los modos; también lo hace un snapshot que no puede cargarse cuando el pedido lleva un token de agente. Antes de declarar inválida una firma, el addon descarga una vez más la lista de claves, por si la clave se rotó. Los pedidos de personas nunca se retienen por esto.
- Corregido: no se podía verificar ningún token de agente. Trusteed envía la lista de claves de agente como una lista y el addon solo leía un formato anterior, de modo que todo pedido de agente con token se rechazaba con R001. Ahora se aceptan ambos formatos.
- Corregido: la llamada al servicio de reglas y la comprobación de uso único de los tokens de agente se firmaban con un ID de instalación y un secreto leídos del snapshot de reglas, que nunca los incluye, así que ninguna de las dos llamadas se hacía nunca: todo pedido con reglas evaluadas por el servicio se trataba como si el servicio estuviera caído. Ahora ambas llamadas usan el ID de instalación y el secreto de tus ajustes (los mismos que descargan el snapshot). Como consecuencia, las reglas evaluadas por el servicio se aplican ahora a los pedidos por primera vez.
- Corregido: confirmar un pedido de agente lo comprobaba dos veces (la propia confirmación guarda el nuevo estado), y la segunda comprobación veía el token del propio pedido como reutilizado. Ahora cada confirmación se comprueba una sola vez.
- Cambiado: la identidad del agente se guarda en el pedido solo cuando su token se verificó y se registró como usado por primera vez; un token reutilizado, o uno que no pudo registrarse, deja pasar el pedido donde tu modo lo permite pero no guarda la identidad. El campo ya no puede establecerse desde fuera del addon (por ejemplo por XML-RPC).
- Cambiado: con Trusteed CEL desactivado para la compañía, o con el addon sin configurar, no se comprueba nada y no se retiene ningún pedido (ya era el comportamiento efectivo; ahora se deja dicho).
- Corregido: ahora se leen los conjuntos de reglas grandes. Cuando las reglas firmadas de la tienda superan unos 50 KB (por ejemplo, con muchos agentes registrados), Trusteed las envía comprimidas, y el addon las tomaba por reglas cuya firma no se verifica: con el cambio anterior, todo pedido de agente habría quedado retenido. Ahora se descomprimen solo después de que su firma se verifique, y nunca más allá de 2 MB; las reglas que aun así no pueden leerse, o que declaran una compresión desconocida, se tratan como no disponibles, no como manipuladas.
- Corregido (seguridad): quien llamaba por RPC podía introducir sus propios valores en las señales enviadas al servicio de reglas pasándolos en el `context` de la petición al confirmar un pedido (por ejemplo un importe de valor almacenado igual a cero o un indicador de "no revocado"), y así esquivar las reglas que los leen. Ahora las señales proceden únicamente del cálculo propio del addon; nada del `context` de quien llama cambia lo que se comprueba.
- Corregido (seguridad): la identidad del agente aún podía establecerse desde fuera del addon creando un pedido con una entrada `default_x_trusteed_agent_did` en el `context`. Esa entrada ahora se descarta. Del mismo modo, un `default_state` de `sale` o un `default_x_trusteed_agent_token` en el `context` ahora se tienen en cuenta al decidir si se comprueba un pedido creado directamente en `sale` (antes se aplicaban después de que la comprobación hubiera mirado los valores).
- Cambiado: un pedido que lleve un token de agente ya no puede crearse directamente en el estado `sale`; la creación se rechaza con `CEL-HEADLESS-CONFIRM-REQUIRED` antes de que el token se compruebe o se consuma. Crea el presupuesto y confírmalo con `action_confirm`, pasando el token: solo ahí existen el ID y el importe reales del pedido a los que atar el token, y se evalúan el servicio de reglas, la válvula de seguridad offline y el tope de importe. Antes, esa vía dejaba pasar un token legítimo sin esas comprobaciones y con un token que no estaba atado al importe del pedido. Los pedidos creados por personas en `sale` no se retienen por este motivo; una entrada posterior describe la comprobación que ahora reciben.
- Corregido (seguridad): un token de agente reutilizado (un replay) ya no viaja al servicio de reglas con la identidad del agente. En `balanced` y `permissive` el pedido va como pedido de agente anónimo: sin DID de agente ni trust score, de modo que ni la entrada del agente en la allowlist ni su historial pueden dejarlo pasar; el indicador de replay se sigue enviando. En `strict` un token reutilizado se sigue rechazando (R002). Si la propia comprobación de replay no está disponible, la identidad se sigue enviando (la firma del token sí se verificó) pero nunca se guarda en el pedido.
- Corregido: cuando la lista de claves (JWKS) no puede confirmar la firma de un snapshot de reglas, el addon lo descargaba una segunda vez en cada checkout. Ahora recuerda el reintento fallido durante 60 segundos por ID de clave, de modo que un fallo persistente o un man in the middle no puedan hacer que cada checkout llame de nuevo a nuestros servidores; dentro de esa ventana el snapshot se clasifica con la lista de claves ya conocida (manipulado, o no disponible si no hay ninguna). Una rotación de clave que se resuelve en el reintento no se ve afectada.
- Corregido (seguridad): un snapshot de reglas pasado de su `validUntil` firmado ahora se trata como no disponible, como en las demás plataformas (de lo contrario podría reproducirse un snapshot antiguo con firma válida). Un snapshot sin `validUntil`, o con uno que no puede leerse, se trata ahora del mismo modo: Trusteed siempre lo firma, así que su ausencia es un documento mal formado (no disponible, no manipulado); esto se aplica también a la copia en caché del propio addon. La descarga del snapshot ahora se hace en streaming y con un tope de 4 MiB (si lo supera se descarta: se usa la última copia buena conocida si aún es válida y, si no, el snapshot no está disponible), y se rechaza una cabecera JWS con un campo `crit`, como exige RFC 7515 a un receptor que no entiende la extensión.
- Corregido (seguridad): crear directamente en `sale` un pedido de una persona (sin token de agente) no se comprobaba en absoluto, ni siquiera con las reglas que se aplican a todo el mundo (por ejemplo el tope de importe del pedido R030) que el `action_confirm` de esa misma persona ya hacía cumplir. Ahora recibe la misma válvula de seguridad offline: después de crear el pedido, se evalúan contra él las reglas del snapshot firmado de la tienda que se aplican a personas (con la compañía del propio pedido); si alguna bloquea, la creación se rechaza y se revierte. Nunca llama al servicio de reglas y nunca bloquea por una caída: con el snapshot ausente, manipulado, caducado o inalcanzable, con la compañía indeterminable, o ante un error nuestro, el pedido de la persona pasa. Los pedidos de agentes no cambian. No verificado aquí contra un Odoo real: que el total y el estado del pedido estén disponibles en el registro creado, y que lanzar una excepción tras la creación revierta la transacción.
- Corregido (seguridad): una cabecera JWS con un campo `crit` (incluso una lista vacía) ahora invalida un token de agente, como exige RFC 7515 a un receptor que no entiende la extensión; antes, solo lo rechazaba el verificador del snapshot de reglas.
- Corregido: los errores de base de datos al comprobar un pedido (errores de `psycopg2` como un fallo de serialización o un deadlock, y el `ConcurrencyError` de Odoo) ya no se convierten en una decisión (la persona pasa / el agente queda retenido). Se vuelven a lanzar tal cual para que Odoo pueda reintentar la transacción. Cualquier otro error inesperado conserva el comportamiento anterior.
- Corregido (seguridad): la compañía cuyos ajustes rigen un pedido ya no depende de quien llama. Por RPC, un usuario con varias compañías elegía, mediante `allowed_company_ids` en el `context`, qué fallback mode, credenciales y snapshot de reglas se aplicaban a un pedido que pertenece a otra compañía (un pedido de una compañía B en `strict` podía comprobarse con los ajustes `balanced` de la compañía A). Confirmar o guardar un pedido usa ahora la compañía del propio pedido (`order.company_id`); crear un pedido directamente usa el `company_id` de los valores que envías, y el `context` (`allowed_company_ids`, `default_company_id`, `force_company`) ya no lo cambia. Si la compañía no puede determinarse con certeza (una creación sin `company_id` en sus valores), un pedido de agente queda retenido con `R000-COMPANY-UNRESOLVED`, que nombra una caída y no una regla; el pedido de una persona no se bloquea. El propio Odoo sigue rechazando un `company_id` fuera de las compañías del usuario. Las bases de datos de una sola compañía se comportan como antes. No verificado aquí contra un Odoo real (no había ninguno disponible): el manejo propio del ORM de `allowed_company_ids`, la compañía por defecto de un pedido nuevo y `with_company`.
- Corregido: se rechazaba un token de agente con la forma canónica. El addon exigía una claim `jti` además del `nonce` que define el esquema del token y que emite el propio generador de tokens de Trusteed, de modo que un token válido sin `jti` nunca podía verificarse. El identificador de uso único es ahora el `nonce` (de 16 a 64 caracteres de `A-Z a-z 0-9 _ -`, leído del token firmado); `jti` se acepta solo como alias heredado cuando el token no tiene `nonce`, con los mismos límites. Un token que tiene un `nonce` mal formado no se salva por su `jti`, y cuando ambos están presentes y son distintos, el `nonce` es el que se registra como usado.

### 18.0.1.2.4: Refuerzo de seguridad

- Endurecido: la verificación del token del agente ahora rechaza de forma limpia cualquier entrada con forma inesperada, en vez de arriesgarse a un error interno. No es un fallo explotable aquí: a diferencia de otras plataformas de esta familia, ningún camino deja pasar un pedido por ese error. Endurecido por consistencia tras un aviso de seguridad contra el módulo de PrestaShop. Ver [GHSA-2j2x-5q52-g48m](https://github.com/Trusteedxyz/agentic-commerce-prestashop/security/advisories/GHSA-2j2x-5q52-g48m).

### 18.0.1.2.3

- Nuevo: cuando una comprobación no se pudo ejecutar, el panel ahora explica qué la desbloquearía (nada que hacer, hay que configurar algo, falta esperar datos, o ha fallado una comprobación nuestra) en vez de una lista plana de grises sin explicar.
- Nuevo: el panel ahora muestra qué servidor nuestro respondió a tu petición, con una etiqueta corta y opaca. Útil para comparar lo que ves aquí con lo que ve soporte. Nunca revela un nombre de host o de servicio.

### 18.0.1.2.2

- Nuevo: en Ajustes puedes elegir qué herramientas sirve tu tienda a los agentes. Si nunca has guardado una lista, el panel te dice que lo que sirve es el conjunto básico que trae la plataforma, y no una elección tuya.
- Nuevo: un botón para volver a comprobar sin esperar al barrido diario, y el panel recuerda qué ha cambiado desde la comprobación anterior.
- Cambiado: nuestras propias averías dejan de contarse como incoherencias de tu tienda. El panel las separa, porque no puedes hacer nada con ellas.

### 18.0.1.2.1

- Corregido: la página de disponibilidad para agentes se publicaba sin su hoja de estilos, así que el panel salía sin formato.
- Corregido: el panel podía mostrar la carcasa en un idioma y el diagnóstico en otro. El idioma resuelto viaja ahora junto a los textos, en vez de detectarse dos veces por separado.
- Corregido: el panel no pasaba el idioma del usuario de Odoo, así que el diagnóstico salía en el idioma del navegador y no en el suyo.
- Nuevo: cada hallazgo lleva un enlace a donde se corrige, y las afirmaciones del comercio (el plazo de entrega y las demás) aparecen con el respaldo que tiene cada una.
- Cambiado: una tienda sin ninguna comprobación todavía se lee como «comprobando» en lugar de «se comprueba una vez al día»: abrir el panel ya lanza la primera comprobación en segundo plano.

### 18.0.1.2.0

- Nuevo: panel de preparación agéntica. _¿Me encuentran los agentes?_ llega al panel de administración. Contrasta lo que tu tienda anuncia con lo que responde de verdad, en 16 comprobaciones, y las enseña las dieciséis, no solo las que fallan. Una comprobación que no se ha podido hacer dice por qué (tienda sin conectar, todavía sin pedidos entregados, nada que comparar esta vez) en vez de dejar un hueco que se lee como avería. Ver «El panel de preparación agéntica» más arriba.
- Corregido: el diagnóstico se escribía en castellano dentro de la API y se mostraba tal cual, así que un comerciante con el panel en inglés leía encabezados en inglés y hallazgos en castellano. Las comprobaciones emiten ahora códigos neutros de idioma y el texto se compone al servirlo, en el idioma que estés usando.
- Corregido: la comprobación C1 («anuncias herramientas que tu tienda no sirve») daba por servido el catálogo público entero cuando no había lista de herramientas configurada: informaba de 46 de 48 respondiendo cuando el servidor sirve 12. Fallaba en la dirección aduladora, que es justo la que este panel existe para cazar.
- Corregido: la comprobación C6 («anuncias como disponible algo que está apagado») daba una capacidad por apagada siempre que su bandera no estuviera puesta, incluso en banderas que están encendidas por defecto. Era una falsa alarma en todas las tiendas.

### 18.0.1.1.2

- Corregido: el bundle del panel de administración (`static/src/js/admin-spa.js`) se distribuía sin minificar: 869 KB / 25.064 líneas en vez de los 490 KB / 41 líneas que produce el comando de build documentado (`pnpm run build:odoo`). Funcionaba igual, pero su procedencia no se podía verificar. Reconstruido desde la fuente, ahora coincide carácter a carácter con lo que produce el comando.
- Corregido: `R047.customer-confirmation` (la regla que pide al comprador confirmar un pedido de agente por un canal aparte, correo o SMS) no tenía campo en el panel de administración: su umbral de importe existía en el esquema pero solo se podía configurar por API. Corregido también: al mostrar una categoría del comercio, se imprimían los delimitadores anti-inyección (`<<<MERCHANT_CONTENT_START>>> … <<<MERCHANT_CONTENT_END>>>`) alrededor en vez de quitarlos para la visualización.

### 18.0.1.1.1

- Corregido: `_DOCS_URL` enviaba al comercio a `https://docs.trusteed.xyz/embed/odoo-onprem`, un host que devuelve NXDOMAIN. Cualquier comercio que siguiera el enlace de documentación desde el módulo recibía un error del navegador en vez de la guía de integración. Ahora apunta a `https://trusteed.xyz/en/integrations/odoo`.

### 18.0.1.1.0

- Corrección de seguridad: la detección de repetición del verificador de tokens de agente colgaba de un `if nonce:`, así que un token que simplemente OMITÍA el claim `nonce` se saltaba entera la detección offline. El claim es ahora obligatorio (de 16 a 64 caracteres, como exige el esquema canónico del token) y un token sin él se rechaza. Es fail-closed, igual que en los conectores de WooCommerce, PrestaShop y Magento.
- Novedad: el addon informa ahora de qué señales de carrito sabe proyectar esta instalación (`POST /api/v1/enforcement/capabilities`, firmado con HMAC, enviado desde el hook post-init, que es justo cuando cambia la versión del addon). Sin eso, una regla cuya señal no llega devuelve `NO_SIGNAL` en cada pedido: pasa en silencio, y el comerciante ve una regla en ENFORCE que no bloquea nada. El reporte nunca propaga un fallo, así que un error de red ahí no puede tumbar una instalación ni una actualización.

### 18.0.1.0.0

- Primera versión pública: Trust Center, Mis ventas (pedidos, ventas a agentes de IA, claves, auditoría), asistente de configuración rápida, integración en Ajustes, 5 herramientas de IA nativas, insignia de confianza en el pedido, adjuntado automático de recibo JWS, soporte multiempresa.

## Soporte

- Correo de soporte: support@trusteed.xyz
- Issues de GitHub: [github.com/Trusteedxyz/agentic-commerce-odoo/issues](https://github.com/Trusteedxyz/agentic-commerce-odoo/issues)

## Licencia

LGPL-3.0. Ver [LICENSE](LICENSE) para el texto completo. Coincide con la licencia declarada en `__manifest__.py`.
