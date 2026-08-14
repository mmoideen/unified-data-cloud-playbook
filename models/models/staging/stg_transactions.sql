{{
  config(
    materialized='view'
  )
}}

with source_data as (
    select
        transaction_id,
        transaction_date,
        transaction_type,
        account_id,
        debit_amount,
        credit_amount,
        currency_code,
        department_id,
        cost_center_id,
        project_id,
        vendor_id,
        description,
        reference_number,
        posted_date,
        fiscal_period,
        fiscal_year,
        created_at,
        updated_at,
        is_deleted
    from {{ source('raw', 'transactions') }}
),

cleaned as (
    select
        transaction_id,
        transaction_date,
        transaction_type,
        account_id,
        coalesce(debit_amount, 0.0) as debit_amount,
        coalesce(credit_amount, 0.0) as credit_amount,
        upper(currency_code) as currency_code,
        department_id,
        cost_center_id,
        project_id,
        vendor_id,
        trim(description) as description,
        reference_number,
        posted_date,
        fiscal_period,
        fiscal_year,
        created_at,
        updated_at,
        coalesce(is_deleted, false) as is_deleted
    from source_data
)

select * from cleaned
