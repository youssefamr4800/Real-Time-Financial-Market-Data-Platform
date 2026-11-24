
{% macro deduplication_window_functions(partition_columns, order_columns) %}

    ROW_NUMBER() OVER (
        PARTITION BY
            {% for column in partition_columns %}
                {{ column }}{% if not loop.last %}, {% endif %}
            {% endfor %}
        ORDER BY
            {% for column in order_columns %}
                {{ column }}{% if not loop.last %}, {% endif %}
            {% endfor %}
    ) AS duplicate_rank,

    COUNT(*) OVER (
        PARTITION BY
            {% for column in partition_columns %}
                {{ column }}{% if not loop.last %}, {% endif %}
            {% endfor %}
    ) AS signature_occurrences

{% endmacro %}
