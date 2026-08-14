{{
  config(
    materialized='table',
    unique_key='employee_id'
  )
}}

with employees as (
    select * from {{ ref('stg_employees') }}
    where not is_deleted
),

departments as (
    select * from {{ ref('stg_departments') }}
),

final as (
    select
        e.employee_id,
        e.first_name,
        e.last_name,
        e.first_name || ' ' || e.last_name as full_name,
        e.email,
        e.phone,
        e.hire_date,
        e.termination_date,
        case
            when e.termination_date is not null then 'TERMINATED'
            else e.employment_status
        end as employment_status,
        case
            when e.termination_date is null then current_date - e.hire_date
            else e.termination_date - e.hire_date
        end as tenure_days,
        e.job_title,
        e.department_id,
        d.department_name,
        d.department_code,
        e.manager_id,
        e.location_id,
        e.salary,
        e.currency_code,
        e.employment_type,
        e.work_schedule,
        e.created_at,
        e.updated_at
    from employees e
    left join departments d on e.department_id = d.department_id
)

select * from final
