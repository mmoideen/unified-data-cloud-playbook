{{
  config(
    materialized='table'
  )
}}

-- Unified view connecting employee data with their financial impact

with employee_data as (
    select * from {{ ref('employees') }}
),

employee_insights as (
    select * from {{ ref('employee_insights') }}
),

department_variance as (
    select * from {{ ref('budget_variance') }}
    where fiscal_year = extract(year from current_date)
),

unified as (
    select
        e.employee_id,
        e.full_name,
        e.email,
        e.job_title,
        e.employment_status,
        e.tenure_days,
        e.department_id,
        e.department_name,
        e.department_code,
        e.manager_id,
        e.salary,
        e.currency_code,
        ei.skill_count,
        ei.avg_skill_proficiency,
        ei.compensation_band,
        ei.tenure_category,
        ei.skill_assessment,
        dv.budget_amount as dept_budget,
        dv.actual_amount as dept_actual_spend,
        dv.variance_amount as dept_variance,
        dv.variance_percent as dept_variance_pct,
        dv.budget_status as dept_budget_status,
        round(e.salary / nullif(dv.budget_amount, 0) * 100, 2) as pct_of_dept_budget,
        e.created_at,
        e.updated_at
    from employee_data e
    left join employee_insights ei on e.employee_id = ei.employee_id
    left join department_variance dv on e.department_id = dv.department_id
)

select * from unified
