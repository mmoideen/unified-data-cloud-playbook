{{
  config(
    materialized='table'
  )
}}

with employee_metrics as (
    select
        e.employee_id,
        e.full_name,
        e.department_id,
        e.department_name,
        e.job_title,
        e.tenure_days,
        e.salary,
        count(s.skill_id) as skill_count,
        avg(s.proficiency_level) as avg_skill_proficiency
    from {{ ref('employees') }} e
    left join {{ source('raw', 'skills') }} s on e.employee_id = s.employee_id
    where e.employment_status = 'ACTIVE'
    group by
        e.employee_id,
        e.full_name,
        e.department_id,
        e.department_name,
        e.job_title,
        e.tenure_days,
        e.salary
),

department_benchmarks as (
    select
        department_id,
        avg(salary) as dept_avg_salary,
        avg(tenure_days) as dept_avg_tenure,
        avg(skill_count) as dept_avg_skills
    from employee_metrics
    group by department_id
),

insights as (
    select
        em.employee_id,
        em.full_name,
        em.department_id,
        em.department_name,
        em.job_title,
        em.tenure_days,
        em.salary,
        em.skill_count,
        round(em.avg_skill_proficiency, 2) as avg_skill_proficiency,
        round((em.salary - db.dept_avg_salary) / db.dept_avg_salary * 100, 2) as salary_vs_dept_avg_pct,
        case
            when em.salary > db.dept_avg_salary * 1.2 then 'HIGH_EARNER'
            when em.salary < db.dept_avg_salary * 0.8 then 'LOW_EARNER'
            else 'AVERAGE'
        end as compensation_band,
        case
            when em.tenure_days < 90 then 'NEW_HIRE'
            when em.tenure_days < 365 then 'RAMPING'
            when em.tenure_days > 1825 then 'VETERAN'
            else 'ESTABLISHED'
        end as tenure_category,
        case
            when em.skill_count < db.dept_avg_skills * 0.7 then 'SKILL_GAP'
            when em.skill_count > db.dept_avg_skills * 1.3 then 'HIGHLY_SKILLED'
            else 'ADEQUATE'
        end as skill_assessment,
        current_timestamp as generated_at
    from employee_metrics em
    left join department_benchmarks db on em.department_id = db.department_id
)

select * from insights
