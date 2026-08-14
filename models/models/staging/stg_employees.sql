{{
  config(
    materialized='view'
  )
}}

with source_data as (
    select
        employee_id,
        first_name,
        last_name,
        email,
        phone,
        hire_date,
        termination_date,
        employment_status,
        job_title,
        department_id,
        manager_id,
        location_id,
        salary,
        currency_code,
        employment_type,
        work_schedule,
        created_at,
        updated_at,
        is_deleted
    from {{ source('raw', 'employees') }}
),

cleaned as (
    select
        employee_id,
        trim(first_name) as first_name,
        trim(last_name) as last_name,
        lower(trim(email)) as email,
        phone,
        hire_date,
        termination_date,
        employment_status,
        trim(job_title) as job_title,
        department_id,
        manager_id,
        location_id,
        salary,
        upper(currency_code) as currency_code,
        employment_type,
        work_schedule,
        created_at,
        updated_at,
        coalesce(is_deleted, false) as is_deleted
    from source_data
)

select * from cleaned
