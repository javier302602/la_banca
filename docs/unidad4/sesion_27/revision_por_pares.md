# Revisión por pares · Sesión 27

**Fecha:** 13 de diciembre de 2026  
**Equipo:** Grupo 6 — La Banca  
**Revisor:** Checya Rosas (revisión cruzada sobre refactorizaciones de Estrada Irazabal y Mamani Salas)

| Criterio | Cumple (S/N) | Evidencia observable | Archivo / verificación |
| --- | :---: | --- | --- |
| Diagnóstico basado en evidencia | S | Se identificaron líneas exactas de `mongo.py`, `contracts.py` y `cu28/handler.py` antes de editar. | [01_diagnostico_mantenibilidad.csv](01_diagnostico_mantenibilidad.csv) |
| Preservación de comportamiento | S | Todos los 629 tests previos siguieron pasando sin modificar aserciones de negocio. | `pytest` completo en verde |
| Cohesión y tamaño de funciones | S | `crear_indices()` pasó de 75 líneas a 5 líneas verificadas automáticamente por `inspect.getsourcelines`. | `tests/shared/test_arquitectura.py` |
| Cumplimiento ISP con `Protocol` | S | `isinstance(..., I...)` validado sobre repositorios Mongo y fakes sin romper mocks existentes. | `tests/shared/test_unidad4_s25_s30.py` |
