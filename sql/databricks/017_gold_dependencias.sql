-- Dependências textuais por nome qualificado nas definições de views visíveis.
WITH alvos AS (
    SELECT concat_ws('.', table_catalog, table_schema, table_name) AS objeto
    FROM gold.information_schema.views
    WHERE table_schema IN ('cadastro', 'contas', 'credito', 'mercado')
), definicoes AS (
    SELECT split(replace(lower(view_definition), '`', ''), '[^a-z0-9_.]+') AS identificadores
    FROM system.information_schema.views
    WHERE table_catalog IN ('workspace', 'raw', 'bronze', 'silver', 'gold')
      AND table_schema <> 'information_schema'
), cobertura AS (
    SELECT count(*) AS qt_views_visiveis, count(identificadores) AS qt_definicoes_legiveis
    FROM definicoes
)
SELECT a.objeto, count(d.identificadores) AS qt_referencias_textuais,
       c.qt_views_visiveis, c.qt_definicoes_legiveis
FROM alvos AS a
LEFT JOIN definicoes AS d ON array_contains(d.identificadores, a.objeto)
CROSS JOIN cobertura AS c
GROUP BY a.objeto, c.qt_views_visiveis, c.qt_definicoes_legiveis
ORDER BY a.objeto;

-- Eventos de linhagem registrados no intervalo, incluindo execuções de validação.
WITH alvos AS (
    SELECT concat_ws('.', table_catalog, table_schema, table_name) AS objeto
    FROM gold.information_schema.views
    WHERE table_schema IN ('cadastro', 'contas', 'credito', 'mercado')
), linhagem AS (
    SELECT source_table_full_name AS objeto, count(*) AS qt_registros,
           count(DISTINCT target_table_full_name) AS qt_destinos,
           max(event_date) AS dt_ultimo_evento
    FROM system.access.table_lineage
    WHERE event_date >= date_sub(current_date(), 29) AND source_table_catalog = 'gold'
    GROUP BY source_table_full_name
)
SELECT a.objeto, coalesce(l.qt_registros, 0) AS qt_registros,
       coalesce(l.qt_destinos, 0) AS qt_destinos, l.dt_ultimo_evento
FROM alvos AS a
LEFT JOIN linhagem AS l ON l.objeto = a.objeto
ORDER BY a.objeto;
