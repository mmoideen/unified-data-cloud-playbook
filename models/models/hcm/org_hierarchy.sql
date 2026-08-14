{{
  config(
    materialized='table'
  )
}}

with recursive org_tree as (
    -- Base case: top-level departments (no parent)
    select
        department_id,
        department_name,
        department_code,
        parent_department_id,
        cost_center_id,
        head_count,
        budget_amount,
        fiscal_year,
        1 as level,
        department_name as path,
        department_id::text as id_path
    from {{ ref('stg_departments') }}
    where parent_department_id is null
      and not is_deleted

    union all

    -- Recursive case: child departments
    select
        d.department_id,
        d.department_name,
        d.department_code,
        d.parent_department_id,
        d.cost_center_id,
        d.head_count,
        d.budget_amount,
        d.fiscal_year,
        ot.level + 1 as level,
        ot.path || ' > ' || d.department_name as path,
        ot.id_path || '.' || d.department_id::text as id_path
    from {{ ref('stg_departments') }} d
    inner join org_tree ot on d.parent_department_id = ot.department_id
    where not d.is_deleted
),

with_metrics as (
    select
        o.*,
        count(e.employee_id) as actual_head_count,
        sum(e.salary) as total_compensation
    from org_tree o
    left join {{ ref('employees') }} e on o.department_id = e.department_id
    group by
        o.department_id,
        o.department_name,
        o.department_code,
        o.parent_department_id,
        o.cost_center_id,
        o.head_count,
        o.budget_amount,
        o.fiscal_year,
        o.level,
        o.path,
        o.id_path
)

select * from with_metrics
order by id_path
