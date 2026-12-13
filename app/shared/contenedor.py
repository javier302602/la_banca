"""Contenedor de composición de dependencias compartidas (S25, S28).

Reemplaza los singletons globales mutables dispersos en los módulos compartidos por una fábrica y contenedor
gestionado por el ciclo de vida de FastAPI (`app.state.contenedor`) e intercambiable en pruebas sin contaminar
estado global entre ejecuciones.
"""
from collections.abc import Mapping

from app.shared.domain.contracts import IClock, IConfigurationProvider, IEmailSender, ImageStorage


class ContenedorDependencias:
    """Agrupa las instancias compartidas de configuración, reloj, almacenamiento y correo."""

    def __init__(
        self,
        config: IConfigurationProvider | None = None,
        clock: IClock | None = None,
        imagenes: ImageStorage | None = None,
        correo: IEmailSender | None = None,
        entorno: Mapping[str, str] | None = None,
    ) -> None:
        self._config = config
        self._clock = clock
        self._imagenes = imagenes
        self._correo = correo
        self._entorno = entorno

    def obtener_config(self) -> IConfigurationProvider:
        if self._config is None:
            from app.shared.config.provider import EnvConfigurationProvider

            self._config = EnvConfigurationProvider(entorno=self._entorno, clock=self.obtener_reloj())
        return self._config

    def obtener_reloj(self) -> IClock:
        if self._clock is not None:
            return self._clock
        from app.shared.clock import SystemClock, en_entorno_de_pruebas, reloj_de_pruebas

        if en_entorno_de_pruebas():
            return reloj_de_pruebas()
        self._clock = SystemClock()
        return self._clock

    def obtener_imagenes(self) -> ImageStorage:
        if self._imagenes is None:
            from app.shared.storage.image_storage import crear_image_storage

            self._imagenes = crear_image_storage(self._entorno)
        return self._imagenes

    def obtener_correo(self) -> IEmailSender:
        if self._correo is None:
            from app.shared.email.sender import crear_email_sender

            self._correo = crear_email_sender(self._entorno)
        return self._correo

    def reiniciar(self) -> None:
        """Descarta las instancias creadas perezosamente (útil al cambiar variables de entorno en pruebas)."""
        self._config = None
        self._clock = None
        self._imagenes = None
        self._correo = None


_contenedor = ContenedorDependencias()


def crear_contenedor(
    config: IConfigurationProvider | None = None,
    clock: IClock | None = None,
    imagenes: ImageStorage | None = None,
    correo: IEmailSender | None = None,
    entorno: Mapping[str, str] | None = None,
) -> ContenedorDependencias:
    """Fábrica explícita de un contenedor aislado (S28)."""
    return ContenedorDependencias(config=config, clock=clock, imagenes=imagenes, correo=correo, entorno=entorno)


def obtener_contenedor() -> ContenedorDependencias:
    """Devuelve el contenedor vigente de la aplicación."""
    return _contenedor


def reiniciar_contenedor() -> ContenedorDependencias:
    """Reinicia el contenedor vigente y lo devuelve."""
    _contenedor.reiniciar()
    return _contenedor
