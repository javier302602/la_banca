# Sesión 29 · Organización de paquetes, plantillas Clean Code, contratos, DTOs y trazabilidad

**Sistema:** La Banca (`v2.7.0`) · **Unidad IV** · **Decisión:** [ADR-029](ADR-029.md)

## Arquitectura híbrida: *Vertical Slices* + Capas limpias compartidas

**La Banca** combina organización por funcionalidad (*Vertical Slice Architecture* en `app/features/m01_acceso` .. `m09_admin`) con separación interna en 4 responsabilidades estandarizadas por caso de uso (`endpoint.py` → `request.py` → `handler.py` → `repository.py`), apoyadas en un núcleo limpio (`app/shared/domain/`).

```text
app/
├── main.py                      # Composition Root, lifespan, middlewares AOP y manejadores de error
├── features/m01..m09/cuXX/
│   ├── endpoint.py              # Presentación HTTP / FastAPI APIRouter + Depends(get_handler)
│   ├── request.py               # DTOs Pydantic de entrada/salida (validación nivel 2)
│   ├── handler.py               # Aplicación: orquestación del caso de uso (depende solo de domain)
│   └── repository.py            # Infraestructura MongoDB (implementa contratos de domain/contracts)
└── shared/
    ├── domain/                  # Entidades puras, reglas de negocio y contratos ABC/Protocol (0 imports de BD/HTTP)
    ├── config/                  # Proveedor de configuración externa y reglas de moderación
    ├── db/                      # Cliente PyMongo async, mapeo BSON↔Entidad y 19 $jsonSchema
    ├── email/ · storage/ · security/ · web/
    └── contenedor.py            # Fábrica de dependencias compartidas
```

### Cuándo preferimos funcionalidad (*vertical slices*) frente a carpetas por capa

En sistemas medianos con 31 casos de uso agrupados por dominio funcional, organizar por `mXX_modulo/cuYY_caso/` reduce el salto entre archivos al modificar un requisito (`RF-*`) y evita carpetas gigantescas con decenas de controladores y repositorios desconectados, mientras `test_arquitectura.py` garantiza 0 ciclos entre módulos y 0 fugas de infraestructura al dominio/handlers.

## Artefactos

- [01_diagnostico_responsabilidades.csv](01_diagnostico_responsabilidades.csv)
- [estructura_paquetes.mmd](estructura_paquetes.mmd) ([imagen PNG](estructura_paquetes.png))
- [02_contratos_y_validacion_3_niveles.csv](02_contratos_y_validacion_3_niveles.csv)
- [03_pruebas_s29.csv](03_pruebas_s29.csv)
- [trazabilidad.csv](trazabilidad.csv)
- [revision_por_pares.md](revision_por_pares.md)
- [ADR-029.md](ADR-029.md)
