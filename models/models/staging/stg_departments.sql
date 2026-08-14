{{
  config(
    materialized='view'
  )
}}

with source_data as (
    select
        department_id,
        department_name,
        department_code,
        parent_department_id,
        cost_center_id,
        head_count,
        budget_amount,
        fiscal_year,
        created_at,
        updated_at,
        is_deleted
    from {{ source('raw', 'departments') }}
),

cleaned as (
    select
        department_id,
        trim(department_name) as department_name,
        upper(trim(department_code)) as department_code,
        parent_department_id,
        cost_center_id,
        coalesce(head_count, 0) as head_count,
        budget_amount,
        fiscal_year,
        created_at,
        updated_at,
        coalesce(is_deleted, false) as is_deleted
    from source_data
)

select * from cleaned
