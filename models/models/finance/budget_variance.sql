{{
  config(
    materialized='table'
  )
}}

with department_budgets as (
    select
        department_id,
        fiscal_year,
        budget_amount
    from {{ ref('stg_departments') }}
    where not is_deleted
),

actual_spend as (
    select
        t.department_id,
        t.fiscal_year,
        sum(t.debit_amount - t.credit_amount) as actual_amount
    from {{ ref('stg_transactions') }} t
    where not t.is_deleted
      and t.posted_date is not null
    group by t.department_id, t.fiscal_year
),

variance_calc as (
    select
        b.department_id,
        d.department_name,
        d.department_code,
        b.fiscal_year,
        b.budget_amount,
        coalesce(a.actual_amount, 0.0) as actual_amount,
        b.budget_amount - coalesce(a.actual_amount, 0.0) as variance_amount,
        case
            when b.budget_amount > 0 then
                round(((b.budget_amount - coalesce(a.actual_amount, 0.0)) / b.budget_amount) * 100, 2)
            else 0.0
        end as variance_percent,
        case
            when coalesce(a.actual_amount, 0.0) > b.budget_amount then 'OVER_BUDGET'
            when coalesce(a.actual_amount, 0.0) > b.budget_amount * 0.9 then 'AT_RISK'
            else 'ON_TRACK'
        end as budget_status
    from department_budgets b
    left join actual_spend a on b.department_id = a.department_id and b.fiscal_year = a.fiscal_year
    left join {{ ref('stg_departments') }} d on b.department_id = d.department_id
)

select * from variance_calc
