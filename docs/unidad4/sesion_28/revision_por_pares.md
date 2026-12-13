# Revisión cruzada · Sesión 28

**Fecha:** 13 de diciembre de 2026  
**Equipo:** Grupo 6 — La Banca  
**Revisor:** Mamani Salas (revisión cruzada sobre catálogo de patrones y contenedor de Estrada Irazabal y Javier Orneta)

| Criterio | Cumple (S/N) | Observación reproducible | Archivo / evidencia |
| --- | :---: | --- | --- |
| El problema precede al patrón | S | No se forzaron patrones en lógica simple (`reglas.py`); solo donde existe variación real (almacenamiento, correo, moderación, middlewares). | [01_comparacion_alternativas.csv](01_comparacion_alternativas.csv) |
| Eliminación de Singletons globales mutables | S | Se retiraron `_almacen`, `_emisor` y `_proveedor` sueltos y se centralizaron en `ContenedorDependencias` vinculado a `app.state.contenedor`. | `app/shared/contenedor.py`, `app/main.py` |
| UML consistente con código | S | Los nombres `IEmailSender`, `ImageStorage`, `IFiltroModeracion`, `ContenedorDependencias` y adaptadores coinciden exactamente con el código Python. | [diagrama_patrones.mmd](diagrama_patrones.mmd) |
| Alternativa simple comparada y costos declarados | S | Documentados los costos de clases extra e indirección frente a condicionales simples. | [ADR-028.md](ADR-028.md) |
