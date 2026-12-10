"""Manda un correo de prueba con la configuración SMTP de la app (sin mostrar la clave).

Uso (dentro del contenedor, que ya tiene las variables de .env.docker o .env.produccion):
    docker compose exec app python scripts/probar_correo.py tu.correo@unas.edu.pe

Sale con código 0 si el servidor SMTP aceptó el correo y 1 si no. Gmail permite unos 500 correos al día por
cuenta (más allá responde «Daily user sending limit exceeded»); este script cuenta como uno.
"""
import asyncio
import socket
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, ".")

from app.shared.config.provider import variable  # noqa: E402
from app.shared.email.sender import SmtpEmailSender, get_email_sender  # noqa: E402


def main() -> int:
    if len(sys.argv) != 2 or "@" not in sys.argv[1]:
        print("Uso: python scripts/probar_correo.py destino@unas.edu.pe")
        return 1
    destino = sys.argv[1].strip()
    emisor = get_email_sender()
    if not isinstance(emisor, SmtpEmailSender):
        print("EMAIL_SENDER no es «smtp»: el correo solo se escribiría en el log. Revisa el .env.")
        return 1
    print(f"Servidor: {variable('SMTP_HOST')}:{variable('SMTP_PORT', '587')} ({variable('SMTP_TLS', 'starttls')}) "
          f"· usuario: {variable('SMTP_USER') or '(sin usuario)'} · clave: {'definida' if variable('SMTP_PASSWORD') else 'FALTA'}")
    hora = datetime.now(ZoneInfo("America/Lima")).strftime("%d/%m/%Y %H:%M")
    try:
        asyncio.run(emisor.enviar_aviso(destino, "Prueba de correo de La Banca",
                                        f"Hola:\n\nEste es un correo de prueba de La Banca, enviado el {hora} (hora de Lima).\n"
                                        "Si lo recibiste, el envío de códigos y enlaces funciona.\n\nNo respondas este mensaje."))
    except (OSError, socket.error) as error:  # smtplib.SMTPException hereda de OSError
        print(f"ERROR: no se pudo enviar ({type(error).__name__}: {error})")
        return 1
    print(f"OK: el servidor aceptó el correo para {destino}. Revisa la bandeja de entrada y la de spam.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
