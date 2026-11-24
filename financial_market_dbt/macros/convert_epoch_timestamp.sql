
{% macro convert_epoch_timestamp(epoch, unit='milliseconds') %}

    {% if unit == 'milliseconds' %}

        TIMESTAMP '1970-01-01 00:00:00'
            + ({{ epoch }}) * INTERVAL '0.001 SECOND'

    {% elif unit == 'seconds' %}

        TIMESTAMP '1970-01-01 00:00:00'
            + ({{ epoch }}) * INTERVAL '1 SECOND'

    {% else %}

        {{ exceptions.raise_compiler_error(
            "Unsupported timestamp unit: " ~ unit
        ) }}

    {% endif %}

{% endmacro %}
