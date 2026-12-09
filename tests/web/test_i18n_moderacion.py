"""v2.4: los mensajes de moderación (con norma, campo, fecha y apelación) se traducen en en-US."""
from app.features.m09_admin.cu26_moderar_reporte.handler import AVISO_POR_OMISION, con_norma
from app.shared.config.moderacion import NORMAS, Veredicto, mensaje_bloqueo
from app.shared.web.i18n import traducir_api


def test_bloqueo_al_publicar_y_en_la_videollamada():
    texto = mensaje_bloqueo(Veredicto("BLOQUEAR", (), "N-02"))
    assert traducir_api(texto, "en-US") == ("Not published: the text breaks rule N-02 No threats or violence. "
                                            "Please check the Community Guidelines.")
    assert traducir_api(texto.replace("No se publicó", "No se envió"), "en-US").startswith("Not sent: the text breaks rule N-02")
    assert traducir_api(texto, "es-PE") == texto


def test_todas_las_normas_y_campos_publicos():
    for codigo, regla in NORMAS.items():
        traducido = traducir_api(f"El campo «Biografía» no cumple la norma {codigo} {regla}", "en-US")
        assert traducido.startswith(f"The field «Bio» breaks rule {codigo} ") and regla not in traducido


def test_sanciones_con_norma_y_apelacion():
    aviso = traducir_api(con_norma(AVISO_POR_OMISION, "N-01"), "en-US")
    assert aviso.startswith("An administrator reviewed a report") and "Rule broken: N-01 Respect" in aviso
    assert "appeal within 7 days" in aviso
    sesion = ("Tu cuenta fue bloqueada por incumplir las Normas de la Comunidad. Norma infringida: N-05 "
              f"{NORMAS['N-05']}. Para apelar escribe a apelaciones@unas.edu.pe")
    assert traducir_api(sesion, "en-US") == ("Your account was blocked for breaking the Community Guidelines. Rule broken: "
                                             "N-05 Honesty: no fraud or impersonation. To appeal, write to apelaciones@unas.edu.pe")


def test_texto_libre_sin_traduccion_queda_igual():
    assert traducir_api("Mensaje escrito por un administrador", "en-US") == "Mensaje escrito por un administrador"
