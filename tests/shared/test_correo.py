"""Correo real (v2.5): asunto claro, texto en español y el código en grande en la parte HTML. Sin red: smtplib simulado."""
import asyncio

import pytest

from app.shared.email import sender as modulo
from app.shared.email.sender import ASUNTO_ACTIVACION, SmtpEmailSender


class _SmtpFalso:
    enviados = []

    def __init__(self, host, puerto, timeout):
        self.pasos = []

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def starttls(self):
        self.pasos.append("starttls")

    def login(self, usuario, clave):
        self.pasos.append("login")

    def send_message(self, mensaje):
        _SmtpFalso.enviados.append((self.pasos, mensaje))


def test_activacion_con_asunto_claro_texto_en_espanol_y_codigo_grande(monkeypatch):
    monkeypatch.setattr(modulo.smtplib, "SMTP", _SmtpFalso)
    _SmtpFalso.enviados.clear()
    emisor = SmtpEmailSender("smtp.gmail.com", 587, "labanca@gmail.com", "x", "La Banca <labanca@gmail.com>")
    asyncio.run(emisor.enviar_activacion("ana@unas.edu.pe", "ana_07", "482913"))
    pasos, mensaje = _SmtpFalso.enviados[0]
    assert pasos == ["starttls", "login"]
    assert mensaje["Subject"] == ASUNTO_ACTIVACION and mensaje["Content-Language"] == "es-PE"
    texto = mensaje.get_body(("plain",)).get_content()
    html = mensaje.get_body(("html",)).get_content()
    assert "Tu código para activar tu cuenta" in texto and "482913" in texto
    assert "font-size:36px" in html and "482913" in html


def test_un_fallo_smtp_llega_al_handler(monkeypatch):
    """El emisor no oculta el error: el handler lo registra y responde «No se pudo enviar el correo…»."""
    class _Caido(_SmtpFalso):
        def send_message(self, mensaje):
            raise modulo.smtplib.SMTPDataError(550, b"Daily user sending limit exceeded")

    monkeypatch.setattr(modulo.smtplib, "SMTP", _Caido)
    emisor = SmtpEmailSender("smtp.gmail.com", 587, "u", "x", "La Banca <u@gmail.com>")
    with pytest.raises(modulo.smtplib.SMTPDataError):
        asyncio.run(emisor.enviar_recuperacion("ana@unas.edu.pe", "https://banca.test/restablecer?token=t"))
