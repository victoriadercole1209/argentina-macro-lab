# Argentina Macro Lab

> **¿El dólar (oficial, blue, MEP y CCL) le ganó a la inflación en Argentina en los últimos años, y cuánto poder adquisitivo se ganó o perdió ahorrando en cada alternativa?**

Pipeline de datos económicos de Argentina que combina **Data Engineering** (ingesta, modelado, calidad y automatización), **Analytics** (KPIs y visualización) y **Data Science / Business Analytics** (simulador de poder adquisitivo) para responder una pregunta concreta de negocio.

---

## 1. La pregunta que responde este proyecto

En una economía con inflación alta y múltiples tipos de cambio, la decisión "¿en qué ahorro?" tiene impacto real sobre el patrimonio de las personas. Este proyecto busca responder con datos:

- ¿Qué tipo de dólar le ganó a la inflación en cada período?
- ¿Cuánto poder adquisitivo se ganó o se perdió ahorrando en pesos vs. en cada dólar?
- ¿Cómo evolucionó la brecha cambiaria y qué relación tiene con el rendimiento real?

El objetivo no es solo construir un pipeline: es **habilitar una decisión** con datos auditables.

---

## 2. Arquitectura

```mermaid
flowchart LR
    A[APIs públicas<br/>ArgentinaDatos · BCRA] --> B[Ingesta<br/>Python + requests]
    B --> C[Bronze<br/>Parquet crudo]
    C --> D[Silver<br/>dbt + DuckDB<br/>limpieza y validación]
    D --> E[Gold<br/>Esquema estrella<br/>hechos y dimensiones]
    E --> F[Streamlit<br/>Dashboard + simulador]
    F --> G[Usuario final]

    H[GitHub Actions<br/>cron diario] --> B
    H --> D
