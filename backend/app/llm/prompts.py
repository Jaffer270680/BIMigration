CLASSIFICATION_PROMPT = """
Classify the following BI asset into exactly one of the taxonomy categories.

Asset Name: {asset_name}
Asset Type: {asset_type}
Visualisation Types: {visualisation_types}
Calculated Field Count: {calculated_fields_count}
Data Sources: {data_sources}

Taxonomy:
{taxonomy}

Return JSON: {{"category": "<CategoryName>", "confidence": 0.0-1.0, "reason": "<brief reason>"}}
"""

EXPRESSION_RESOLUTION_PROMPT = """
Translate the following {platform} expression to plain English intent.

Expression: {expression}
Context (schema excerpt): {context}

Return JSON: {{"natural_language": "<intent>", "complexity": "low|medium|high"}}
"""

DAX_TRANSLATION_PROMPT = """
Translate the following {source_platform} calculated field to Power BI DAX.

Field Name: {field_name}
Original Expression: {original_expression}
Natural Language Intent: {natural_language_intent}

Available Schema:
{schema}

Return JSON: {{
  "dax": "<complete DAX expression>",
  "table": "<table to place this measure>",
  "format_string": "<Power BI format string or empty>"
}}
"""

M_QUERY_PROMPT = """
Generate a Power Query M transformation script for the following source table.

Source Platform: {source_platform}
Table Name: {table_name}
Columns: {columns}
Joins: {joins}
Custom SQL: {custom_sql}

Return JSON: {{
  "m_script": "<complete M query>",
  "connection_type": "Import|DirectQuery|Composite"
}}
"""

DAX_FIX_PROMPT = """
The following DAX expression failed validation. Fix it.

Failed DAX: {failed_dax}
Error Message: {error_message}

Schema context:
{schema}

Return JSON: {{"corrected_dax": "<fixed DAX expression>", "explanation": "<what was wrong>"}}
"""

SCHEMA_FIX_PROMPT = """
The following source schema columns were not found in the generated Power BI model.
Use semantic matching to suggest column mappings.

Source Schema: {source_schema}
Generated Model: {model_artifact}

Return JSON: {{
  "remapped_columns": [
    {{"source_column": "...", "pbi_column": "...", "confidence": 0.0-1.0}}
  ]
}}
"""
