{#
  Standard dbt override: use the custom schema name exactly as given
  (e.g. "staging", "silver", "gold"), not prefixed with the target schema
  (dbt's default would produce "main_staging" etc.). See docs/decisions.md
  D7/D12 — we committed to real schema separation per medallion layer.
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
