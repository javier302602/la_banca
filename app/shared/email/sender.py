"""Implementaciones de IEmailSender (código de activación CU-01/CU-17 y enlace de recuperación CU-18).

- `ConsoleEmailSender`: guarda los correos en memoria y los escribe en el registro (desarrollo y pruebas).
- `SmtpEmailSender`: SMTP con STARTTLS (por omisión), TLS implícito (SMTP_TLS=ssl, puerto 465) o sin cifrar
  (SMTP_TLS=ninguno: solo para Mailpit en desarrollo; no se permite con ENTORNO=produccion).
Se elige con EMAIL_SENDER=consola|smtp.
"""
import asyncio
import html
import logging
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage

from app.shared.config.provider import variable
from app.shared.domain.contracts import IEmailSender

log = logging.getLogger("la_banca.email")


@dataclass
class CorreoEnviado:
    destinatario: str
    asunto: str
    cuerpo: str
    enlace: str = ""
    codigo: str = ""


def _cuerpo_activacion(nickname: str, codigo: str) -> str:
    return (f"Hola {nickname}:\n\nTu código para activar tu cuenta de La Banca es:\n\n    {codigo}\n\n"
            "Vence en 10 minutos y tienes 5 intentos para escribirlo.\n\n"
            "Si no creaste esta cuenta, ignora este mensaje.")


ASUNTO_ACTIVACION = "Tu código para activar La Banca"
ASUNTO_RECUPERACION = "Cambia tu contraseña de La Banca"


def _html_activacion(nickname: str, codigo: str) -> str:
    """Versión HTML: el código en grande y espaciado para copiarlo sin errores (el texto plano va como alternativa)."""
    nickname = html.escape(nickname)
    return (f'<div style="font-family:Arial,sans-serif;color:#1a1730;max-width:480px">'
            f"<p>Hola {nickname}:</p><p>Tu código para activar tu cuenta de La Banca es:</p>"
            f'<p style="font-size:36px;font-weight:bold;letter-spacing:8px;color:#4f3cc9;margin:16px 0">{codigo}</p>'
            "<p>Vence en 10 minutos y tienes 5 intentos para escribirlo.</p>"
            '<p style="color:#524d6b">Si no creaste esta cuenta, ignora este mensaje.</p></div>')


def _cuerpo_recuperacion(enlace: str) -> str:
    return ("Recibimos una solicitud para cambiar la contraseña de tu cuenta de La Banca.\n\n"
            f"Abre este enlace (vigente 30 minutos, de un solo uso):\n\n{enlace}\n\n"
            "Si no lo solicitaste, ignora este mensaje.")


class ConsoleEmailSender(IEmailSender):
    def __init__(self) -> None:
        self.enviados: list[CorreoEnviado] = []

    async def enviar_activacion(self, correo: str, nickname: str, codigo: str) -> None:
        self._registrar(CorreoEnviado(correo, ASUNTO_ACTIVACION, _cuerpo_activacion(nickname, codigo),
                                      codigo=codigo))

    async def enviar_recuperacion(self, correo: str, enlace: str) -> None:
        self._registrar(CorreoEnviado(correo, ASUNTO_RECUPERACION,
                                      _cuerpo_recuperacion(enlace), enlace))

    async def enviar_aviso(self, correo: str, asunto: str, cuerpo: str) -> None:
        self._registrar(CorreoEnviado(correo, asunto, cuerpo))

    def _registrar(self, correo: CorreoEnviado) -> None:
        self.enviados.append(correo)
        log.info("[correo de desarrollo] %s -> %s", correo.asunto, correo.enlace or correo.codigo or correo.destinatario)


MODOS_TLS = ("starttls", "ssl", "ninguno")


class SmtpEmailSender(IEmailSender):
    def __init__(self, host: str, puerto: int, usuario: str | None, clave: str | None, remitente: str,
                 tls: str = "starttls") -> None:
        if tls not in MODOS_TLS:
            raise RuntimeError(f"SMTP_TLS={tls} no es válido: usa {', '.join(MODOS_TLS)}")
        self._host, self._puerto, self._tls = host, puerto, tls
        self._usuario, self._clave, self._remitente = usuario, clave, remitente

    async def enviar_activacion(self, correo: str, nickname: str, codigo: str) -> None:
        await self._enviar(correo, ASUNTO_ACTIVACION, _cuerpo_activacion(nickname, codigo),
                          _html_activacion(nickname, codigo))

    async def enviar_recuperacion(self, correo: str, enlace: str) -> None:
        await self._enviar(correo, ASUNTO_RECUPERACION, _cuerpo_recuperacion(enlace))

    async def enviar_aviso(self, correo: str, asunto: str, cuerpo: str) -> None:
        await self._enviar(correo, asunto, cuerpo)

    async def _enviar(self, destinatario: str, asunto: str, cuerpo: str, cuerpo_html: str | None = None) -> None:
        mensaje = EmailMessage()
        mensaje["From"], mensaje["To"], mensaje["Subject"] = self._remitente, destinatario, asunto
        mensaje.set_content(cuerpo)
        if cuerpo_html:
            mensaje.add_alternative(cuerpo_html, subtype="html")
        mensaje["Content-Language"] = "es-PE"   # después: add_alternative mueve los Content-* a la primera parte
        await asyncio.to_thread(self._enviar_sincrono, mensaje)

    def _enviar_sincrono(self, mensaje: EmailMessage) -> None:
        clase = smtplib.SMTP_SSL if self._tls == "ssl" else smtplib.SMTP
        with clase(self._host, self._puerto, timeout=15) as smtp:
            if self._tls == "starttls":
                smtp.starttls()
            if self._usuario:
                smtp.login(self._usuario, self._clave or "")
            smtp.send_message(mensaje)


_emisor: IEmailSender | None = None


def get_email_sender() -> IEmailSender:
    global _emisor
    if _emisor is None:
        if variable("EMAIL_SENDER", "consola") == "smtp":
            host, remitente = variable("SMTP_HOST"), variable("SMTP_FROM")
            if not host or not remitente:
                raise RuntimeError("Faltan SMTP_HOST o SMTP_FROM")
            _emisor = SmtpEmailSender(host, int(variable("SMTP_PORT", "587")), variable("SMTP_USER"),
                                      variable("SMTP_PASSWORD"), remitente,
                                      (variable("SMTP_TLS", "starttls") or "starttls").strip().lower())
        else:
            _emisor = ConsoleEmailSender()
    return _emisor


def url_base() -> str:
    """URL pública de la app para construir los enlaces de los correos."""
    return (variable("APP_BASE_URL", "http://localhost:8000") or "").rstrip("/")
