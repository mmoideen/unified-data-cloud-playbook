{{
  config(
    materialized='table',
    unique_key='transaction_id'
  )
}}

with transactions as (
    select * from {{ ref('stg_transactions') }}
    where not is_deleted
),

departments as (
    select * from {{ ref('stg_departments') }}
),

enriched as (
    select
        t.transaction_id,
        t.transaction_date,
        t.transaction_type,
        t.account_id,
        t.debit_amount,
        t.credit_amount,
        t.debit_amount - t.credit_amount as net_amount,
        t.currency_code,
        t.department_id,
        d.department_name,
        d.department_code,
        t.cost_center_id,
        t.project_id,
        t.vendor_id,
        t.description,
        t.reference_number,
        t.posted_date,
        t.fiscal_period,
        t.fiscal_year,
        case
            when t.posted_date is null then 'UNPOSTED'
            when t.posted_date <= current_date then 'POSTED'
            else 'FUTURE'
        end as posting_status,
        t.created_at,
        t.updated_at
    from transactions t
    left join departments d on t.department_id = d.department_id
)

select * from enriched
