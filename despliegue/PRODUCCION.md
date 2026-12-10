# La Banca en producción (servidor Linux)

Guía paso a paso para levantar La Banca (la versión del **tag más reciente**) en un servidor Linux con Docker. Todo corre en contenedores:
la app, MongoDB, MinIO (archivos), Caddy (HTTPS automático con Let's Encrypt), las tareas programadas y,
opcionalmente, coturn (TURN para la videollamada). Para más detalle técnico: [docs/DESPLIEGUE.md](../docs/DESPLIEGUE.md)
y [docs/OPERACION.md](../docs/OPERACION.md).

> Los comandos se ejecutan **en el servidor**, dentro de la carpeta `la_banca`, salvo que se diga otra cosa.

## 1. Requisitos

1. Un servidor Linux (Ubuntu 22.04/24.04 o Debian 12) con **2 núcleos, 4 GB de RAM y 40 GB de disco** como mínimo.
2. **Docker Engine 24 o superior con el plugin Compose v2** (`docker compose version` debe responder). Instalación
   oficial: <https://docs.docker.com/engine/install/>.
3. **Git** y **Python 3.10 o superior** (`sudo apt install git python3`). Python solo se usa para el verificador del
   paso 4; no hay que instalar paquetes.
4. **Solo para la forma A** (ver el paso 5): un **dominio** (por ejemplo `banca.unas.edu.pe`) con un registro
   **DNS tipo A** que apunte a la IP pública del servidor. Comprueba con `dig +short banca.unas.edu.pe` que devuelve
   esa IP antes de seguir. La forma B no necesita dominio.
5. Una **cuenta de correo para enviar** los códigos de activación y los enlaces de recuperación: el SMTP de la
   universidad o una cuenta de Gmail con **contraseña de aplicación** (Cuenta de Google → Seguridad → Verificación
   en 2 pasos → Contraseñas de aplicaciones). **Gmail permite unos 500 correos al día**: si se pasa, rechaza los
   envíos hasta por 24 horas y la app muestra «No se pudo enviar el correo, intenta de nuevo» (queda en el log).
6. Los correos institucionales (@unas.edu.pe) de los **administradores** (de 1 a 5).

## 2. Firewall

Abre solo estos puertos de entrada (por ejemplo con `ufw`):

| Puerto | Protocolo | Para qué | Obligatorio |
| --- | --- | --- | --- |
| 22 | TCP | SSH (administración) | Sí |
| 80 | TCP | Let's Encrypt y redirección a HTTPS | Solo en la forma A |
| 443 | TCP y UDP | La Banca por HTTPS (UDP: HTTP/3) | Solo en la forma A |
| 3478 | TCP y UDP | TURN (coturn) | Solo con el perfil `turn` |
| 49160–49200 | UDP | Retransmisión del video por TURN (`WEBRTC_TURN_PUERTO_MIN`–`MAX`) | Solo con el perfil `turn` |

```bash
sudo ufw allow 22/tcp
# solo en la forma A (dominio propio):
sudo ufw allow 80/tcp
sudo ufw allow 443
# solo si usas el perfil turn:
sudo ufw allow 3478
sudo ufw allow 49160:49200/udp
sudo ufw enable
```

**No abras** 27017 (MongoDB), 9000/9001 (MinIO) ni 8025 (Mailpit): solo se usan dentro de Docker o desde el propio
servidor. Si el servidor está en la nube (AWS, Azure, GCP, etc.), abre los mismos puertos también en el *security
group* o firewall del proveedor.

## 3. Clonar el repositorio en el tag más reciente

```bash
git clone https://github.com/javier302602/la_banca.git
cd la_banca
ULTIMO=$(git tag --sort=-v:refname | head -n 1)   # p. ej. v2.5.0
git checkout "$ULTIMO"
cat VERSION   # debe coincidir con el tag, sin la «v»
```

## 4. Crear y verificar `.env.produccion`

1. Copia el ejemplo:

   ```bash
   cp .env.example .env.produccion
   chmod 600 .env.produccion
   ```

2. Edita `.env.produccion` (`nano .env.produccion`) y cambia como mínimo:

   | Variable | Valor en producción |
   | --- | --- |
   | `COMPOSE_PROFILES` | forma A: `prod`; forma B: `prod,tunel` (agrega `,turn` con el TURN propio) |
   | `ENTORNO` | `produccion` |
   | `SITIO` | forma A: el dominio, p. ej. `banca.unas.edu.pe` (forma B: déjalo en `localhost`) |
   | `APP_BASE_URL` | forma A: `https://` + el dominio; forma B: la dirección `https://….trycloudflare.com` (paso 5) |
   | `PUERTO_HTTP` / `PUERTO_HTTPS` | forma A: `80` / `443`; forma B: `8080` / `8443` |
   | `ACME_EMAIL` | forma A: correo para avisos de Let's Encrypt |
   | `COOKIE_SECURE` | `true` |
   | `SMTP_HOST`, `SMTP_PORT`, `SMTP_TLS`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | los datos del SMTP real (`SMTP_TLS=starttls` con 587 o `ssl` con 465). Gmail: `smtp.gmail.com`, `587`, `starttls`, la cuenta, la contraseña de aplicación y `La Banca <cuenta@gmail.com>` |
   | `STORAGE_ACCESS_KEY` / `STORAGE_SECRET_KEY` | claves nuevas de MinIO (solo letras y dígitos; la secreta de 16 o más) |
   | `CRON_SECRET` | secreto largo nuevo |
   | `TERMINOS_VERSION`, `TERMINOS_FECHA`, `CANAL_ARCO` | versión y fecha publicadas de la política y canal ARCO |
   | `ADMIN_EMAILS` | correos de los administradores, separados por comas |
   | `WEBRTC_TURN_*` | solo con el perfil `turn` (ver el paso 6) |

   Para generar claves y secretos:

   ```bash
   python3 -c "import secrets; print(secrets.token_hex(16))"      # STORAGE_SECRET_KEY, WEBRTC_TURN_CLAVE
   python3 -c "import secrets; print(secrets.token_urlsafe(32))"  # CRON_SECRET
   ```

3. Verifica el archivo (no muestra ninguna clave; corrige cada `ERROR` y vuelve a correrlo):

   ```bash
   python3 scripts/verificar_produccion.py .env.produccion
   ```

   Debe terminar con «Todo listo para producción.». `.env.produccion` está en `.gitignore`: **nunca lo subas** al
   repositorio ni lo envíes por chat.

## 5. Elegir cómo publicar y levantar

Compose debe leer `.env.produccion` en dos sitios (variables del compose y del contenedor de la app). Define estas
dos variables en cada sesión de terminal (o agrégalas a `~/.bashrc`):

```bash
export ARCHIVO_ENV=.env.produccion
alias dc='docker compose --env-file .env.produccion'
```

| | Forma A: dominio propio con Caddy | Forma B: sin dominio, túnel de Cloudflare |
| --- | --- | --- |
| Cuándo usarla | El servidor tiene IP pública, puedes abrir 80/443 y tienes un dominio. Para uso real y estable. | No hay dominio o no se pueden abrir puertos (router de casa, red de la universidad). Para pruebas y demostraciones. |
| Dirección | `https://banca.tu-dominio` (fija) | `https://<palabras>.trycloudflare.com` (cambia si se reinicia `cloudflared`) |
| HTTPS | Caddy con Let's Encrypt | Cloudflare |
| Perfiles | `prod` | `prod,tunel` |
| Puertos a abrir | 80 y 443 | Ninguno |

### Forma A: dominio propio con Caddy y HTTPS

```bash
python3 scripts/verificar_produccion.py .env.produccion
dc up -d --build
dc ps                                           # todos «healthy» o «running» (minio-init termina con «exited (0)»)
curl -s https://banca.tu-dominio/api/salud      # {"estado":"ok","version":"…","base_de_datos":"ok"}
```

La primera vez Caddy pide el certificado a Let's Encrypt (puede tardar un minuto).

### Forma B: sin dominio, con el perfil «tunel»

1. En `.env.produccion`: `COMPOSE_PROFILES=prod,tunel`, `PUERTO_HTTP=8080`, `PUERTO_HTTPS=8443` y deja
   `CLOUDFLARED_COMANDO` y `CLOUDFLARE_TUNNEL_TOKEN` vacíos (Quick Tunnel: no hace falta cuenta de Cloudflare).
2. Levanta y copia la dirección del túnel:

   ```bash
   dc up -d --build
   dc logs cloudflared | grep -o 'https://[a-z0-9-]*\.trycloudflare\.com'
   ```

3. Pon esa dirección en `APP_BASE_URL` (los enlaces de recuperación de los correos la usan), verifica y reinicia
   solo la app (si reinicias `cloudflared`, la dirección cambia y hay que repetir este paso):

   ```bash
   python3 scripts/verificar_produccion.py .env.produccion
   dc up -d app
   ```

Si más adelante consiguen un dominio en Cloudflare, se puede usar un túnel con nombre (dirección fija):
`CLOUDFLARED_COMANDO=tunnel --no-autoupdate run` y `CLOUDFLARE_TUNNEL_TOKEN` (docs/DESPLIEGUE.md §8).

### Después de levantar (las dos formas)

1. Prueba el correo: `dc exec app python scripts/probar_correo.py tu.correo@unas.edu.pe` debe decir «OK».
2. Entra a la dirección pública, crea una cuenta con un correo de `ADMIN_EMAILS`, actívala con el código que llega
   al correo y comprueba que en el menú aparece **Admin**.

> El script de cuentas de prueba (`scripts/crear_cuentas_prueba.py`) **no funciona en producción**: con
> `ENTORNO=produccion` termina con error sin tocar la base. Las cuentas reales se crean registrándose en la web.

## 6. TURN para la videollamada (perfil opcional «turn»)

Sin TURN, la videollamada solo usa STUN y puede fallar cuando las dos personas están en datos móviles o en redes
institucionales. Para usar el coturn incluido:

1. En `.env.produccion`:

   ```ini
   COMPOSE_PROFILES=prod,turn
   WEBRTC_TURN_URL=turn:banca.unas.edu.pe:3478,turn:banca.unas.edu.pe:3478?transport=tcp   # forma B: turn:<IP pública>:3478
   WEBRTC_TURN_USUARIO=banca
   WEBRTC_TURN_CLAVE=<clave de 16 o más letras y dígitos>
   WEBRTC_TURN_IP_EXTERNA=<IP pública del servidor>
   WEBRTC_TURN_PUERTO_MIN=49160
   WEBRTC_TURN_PUERTO_MAX=49200
   ```

   `WEBRTC_TURN_IP_EXTERNA` es necesaria si el servidor está detrás de NAT (casi siempre en la nube). El rango de
   puertos alcanza para unas 20 llamadas a la vez; amplíalo si hace falta (y ábrelo en el firewall).

2. Abre los puertos **3478 TCP y UDP** y el rango **UDP 49160–49200** (paso 2) en el servidor y en el firewall
   del proveedor. El TURN necesita IP pública con esos puertos abiertos también en la forma B. Verifica y aplica:

   ```bash
   python3 scripts/verificar_produccion.py .env.produccion
   dc up -d
   dc logs coturn --tail 20      # debe decir que escucha en 3478
   ```

## 7. Actualizar a una versión nueva

```bash
scripts/backup.sh                       # 1. respaldo antes de actualizar (ver el paso 8)
git fetch --tags
git checkout "$(git tag --sort=-v:refname | head -n 1)"   # 2. el tag más reciente
python3 scripts/verificar_produccion.py .env.produccion   # 3. por si hay variables nuevas en .env.example
dc up -d --build                        # 4. reconstruye y reinicia; las migraciones se aplican solas
curl -s https://banca.tu-dominio/api/salud                # 5. comprueba la versión
```

Si algo sale mal: vuelve al tag anterior (`git checkout vA.B.C && dc up -d --build`) y, si hiciera falta, restaura el respaldo.

## 8. Respaldos de MongoDB y MinIO

`scripts/backup.sh` crea **un solo paquete** `respaldos/la-banca-AAAAMMDD-HHMMSSZ.tar.gz` con la base de datos
(mongodump) y todos los archivos de MinIO, y borra los paquetes de más de 7 días (límite de privacidad del SRS).

```bash
export ARCHIVO_ENV=.env.produccion
COMPOSE="docker compose --env-file .env.produccion" scripts/backup.sh
ls -lh respaldos/
```

Respaldo automático diario a las 3:00 (con `crontab -e`, cambiando la ruta):

```cron
0 3 * * * cd /home/USUARIO/la_banca && ARCHIVO_ENV=.env.produccion COMPOSE="docker compose --env-file .env.produccion" scripts/backup.sh >> respaldos/backup.log 2>&1
```

Copia los paquetes **fuera del servidor** (otro equipo o almacenamiento), por ejemplo con
`scp usuario@servidor:la_banca/respaldos/*.tar.gz .`.

Restaurar (reemplaza los datos actuales; pide confirmación):

```bash
COMPOSE="docker compose --env-file .env.produccion" scripts/restore.sh respaldos/la-banca-AAAAMMDD-HHMMSSZ.tar.gz
```

## 9. Ver logs

```bash
dc logs -f app                 # la app (errores, inicios de sesión fallidos, etc.)
dc logs -f caddy               # HTTPS y certificados
dc logs --tail 100 tareas      # tareas programadas (chats expirados, depuración)
dc logs --tail 100 mongo minio
dc logs -f coturn              # solo con el perfil turn
dc logs cloudflared            # solo con el perfil tunel (dirección del túnel)
dc ps                          # estado de cada servicio
```

Los logs de Docker rotan solos si en `/etc/docker/daemon.json` pones
`{"log-driver": "json-file", "log-opts": {"max-size": "10m", "max-file": "5"}}` y reinicias Docker.

## 10. Problemas frecuentes

- **El certificado no se emite:** el DNS no apunta al servidor o los puertos 80/443 están cerrados
  (`dc logs caddy`).
- **La app no arranca y dice «Configuración inválida para ENTORNO=produccion»:** falta SMTP con cifrado o los datos
  de la política; vuelve al paso 4.
- **No llegan los correos o la app dice «No se pudo enviar el correo, intenta de nuevo»:** corre
  `dc exec app python scripts/probar_correo.py tu.correo@unas.edu.pe` y mira `dc logs app | grep -i correo`. Con
  Gmail: usa una contraseña de aplicación y revisa si se pasó el límite de unos 500 correos al día. Revisa también
  la carpeta de spam.
- **Forma B: los enlaces de los correos no abren:** `APP_BASE_URL` no coincide con la dirección actual del túnel
  (paso 5, forma B).
- **No aparece «Admin»:** el correo no está en `ADMIN_EMAILS` (exacto, sin espacios); tras cambiarlo,
  `dc up -d app`.
- **La videollamada conecta pero no hay video entre redes distintas:** activa el perfil `turn` (paso 6) y revisa
  que los puertos UDP estén abiertos también en el firewall del proveedor.
