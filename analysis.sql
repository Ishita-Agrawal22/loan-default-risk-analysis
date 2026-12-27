-- SQLite. Each query is saved to results/<name>.csv by analyse.py.
-- Default rate = loans charged off / loans issued.
-- Net return per $100 = (all cash received - collection fees - amount lent) / amount lent, over the whole loan.
-- Yearly return = the same dollars / dollar-years lent, so 36 and 60 month loans can be compared.

-- setup
CREATE VIEW flagged AS
SELECT *,
       (purpose = 'small_business')
     + (inquiries_6m >= 3)
     + (monthly_payment * 12 > 0.12 * annual_income)
     + (annual_income <= 30000)
     + (public_records > 0)
     + (COALESCE(card_utilisation, 0) > 80) AS flags,
       CASE WHEN issue_year <= 2010 THEN '2007-2010 (rule built)' ELSE '2011 (rule checked)' END AS period
FROM loans
WHERE in_policy = 1;

-- name: portfolio
SELECT COUNT(*) AS loans, SUM(amount) AS lent, SUM(defaulted) AS defaults,
       ROUND(100.0 * AVG(defaulted), 2) AS default_rate,
       ROUND(SUM(interest), 0) AS interest, ROUND(SUM(late_fees), 0) AS late_fees,
       ROUND(SUM(recoveries - collection_fees), 0) AS net_recoveries,
       ROUND(SUM(amount - principal_repaid), 0) AS principal_lost,
       ROUND(SUM(net_return), 0) AS net_return,
       ROUND(100.0 * SUM(net_return) / SUM(amount), 2) AS return_per_100,
       ROUND(100.0 * SUM(net_return) / SUM(dollar_years), 2) AS yearly_return
FROM flagged;

-- name: policy_check
-- Loans LendingClub later marked as outside its credit policy, against the rest, issued in the same years.
SELECT CASE in_policy WHEN 1 THEN 'Inside policy' ELSE 'Outside policy' END AS credit_policy,
       COUNT(*) AS loans, ROUND(100.0 * AVG(defaulted), 2) AS default_rate,
       ROUND(100.0 * SUM(net_return) / SUM(amount), 2) AS return_per_100,
       ROUND(SUM(net_return), 0) AS net_return
FROM loans
WHERE issue_year <= 2010
GROUP BY in_policy ORDER BY in_policy DESC;

-- name: grade_term
SELECT grade, term_months, COUNT(*) AS loans,
       ROUND(100.0 * AVG(defaulted), 2) AS default_rate,
       ROUND(100.0 * SUM(net_return) / SUM(amount), 2) AS return_per_100,
       ROUND(100.0 * SUM(net_return) / SUM(dollar_years), 2) AS yearly_return
FROM flagged GROUP BY grade, term_months ORDER BY grade, term_months;

-- name: purpose
SELECT purpose, COUNT(*) AS loans,
       ROUND(100.0 * AVG(defaulted), 2) AS default_rate,
       ROUND(100.0 * SUM(net_return) / SUM(amount), 2) AS return_per_100,
       RANK() OVER (ORDER BY AVG(defaulted) DESC) AS risk_rank
FROM flagged GROUP BY purpose ORDER BY risk_rank;

-- name: flag_count
SELECT period, MIN(flags, 3) AS flags_3_means_3_or_more, COUNT(*) AS loans,
       ROUND(100.0 * AVG(defaulted), 2) AS default_rate,
       ROUND(100.0 * SUM(net_return) / SUM(amount), 2) AS return_per_100,
       ROUND(100.0 * SUM(net_return) / SUM(dollar_years), 2) AS yearly_return,
       ROUND(SUM(net_return), 0) AS net_return
FROM flagged GROUP BY 1, 2 ORDER BY 1, 2;

-- name: rules
-- What each approval rule would have changed.
WITH rule(rule_no, rule) AS (
    VALUES (0, 'Approve all'), (1, 'Decline 3+ flags'), (2, 'Decline 2+ flags'),
           (3, 'Decline 1+ flags'), (4, 'Decline grades E-G'), (5, 'Decline grades D-G')
), kept AS (
    SELECT rule_no, rule, f.* FROM rule JOIN flagged f
    ON CASE rule_no WHEN 0 THEN 1 WHEN 1 THEN flags < 3 WHEN 2 THEN flags < 2
                    WHEN 3 THEN flags < 1 WHEN 4 THEN grade < 'E' ELSE grade < 'D' END
), totals AS (
    SELECT period, rule_no, rule, COUNT(*) AS approved, 100.0 * AVG(defaulted) AS default_rate,
           SUM(defaulted) AS defaults, SUM(net_return) AS net_return,
           100.0 * SUM(net_return) / SUM(dollar_years) AS yearly_return
    FROM kept GROUP BY period, rule_no, rule
)
SELECT period, rule, approved,
       ROUND(100.0 * approved / FIRST_VALUE(approved) OVER w, 1) AS approval_rate,
       ROUND(default_rate, 2) AS default_rate,
       FIRST_VALUE(defaults) OVER w - defaults AS defaults_avoided,
       ROUND(net_return, 0) AS net_return,
       ROUND(net_return - FIRST_VALUE(net_return) OVER w, 0) AS change_in_net_return,
       ROUND(yearly_return, 2) AS yearly_return
FROM totals WINDOW w AS (PARTITION BY period ORDER BY rule_no)
ORDER BY period, rule_no;

-- name: default_timing
-- When borrowers who defaulted made their last payment.
SELECT term_months, months_paid / 6 * 6 AS last_paid_from_month, COUNT(*) AS defaults,
       ROUND(100.0 * SUM(COUNT(*)) OVER (PARTITION BY term_months ORDER BY months_paid / 6)
             / SUM(COUNT(*)) OVER (PARTITION BY term_months), 1) AS cumulative_pct
FROM flagged WHERE defaulted = 1
GROUP BY term_months, months_paid / 6 ORDER BY 1, 2;
