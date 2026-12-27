# Loan default risk analysis

Which borrowers default, what it costs the lender, and what a simple approval rule would change. Built on 42,535 real LendingClub loans issued between June 2007 and December 2011. Every one has finished, so each loan either paid in full or was charged off.

This is a personal project, done with Python, SQL and an interactive HTML dashboard.

![Summary tab](docs/summary.png)

**[Open the live dashboard](https://ishita-agrawal22.github.io/loan-default-risk-analysis/dashboard.html)**. The file, [dashboard.html](dashboard.html), also works offline.

## What I found

The main analysis uses the 39,786 loans that met LendingClub's credit policy.

1. **One loan in seven defaulted, and the book still made money.** 14.3% were charged off. The lender lost $43.9M of principal, earned $90.6M of interest, and ended $50.1M ahead on $436.0M lent. It takes about 2.1 good loans to pay for one bad one.
2. **Declining the riskiest grades would have been a mistake.** On 2011 loans, turning away grades E to G cuts the default rate from 15.2% to 13.3% but costs $8.5M of net return. Those borrowers paid high enough interest to cover their defaults.
3. **Small business loans were risky and underpriced.** 26.2% defaulted, against 13.7% for everyone else, and they returned 1.7% a year against 7.4%.
4. **Warning flags add up.** I counted six facts known on application day. Defaults climb with each one, in both periods:

| Flags | Default rate, 2007 to 2010 | Default rate, 2011 | Yearly return, 2011 |
|---|---|---|---|
| 0 | 9.4% | 11.5% | 8.0% |
| 1 | 15.1% | 18.0% | 7.3% |
| 2 | 22.9% | 23.5% | 4.8% |
| 3 or more | 32.0% | 33.1% | -1.9% |

The flags are: small business purpose, 3 or more credit checks in six months, payment over 12% of income, income of $30,000 or less, any public record, and over 80% of card limits used.

## What I would recommend

- **Decline applications with three or more flags.** On 2011 loans this turns away 1.4% of borrowers, avoids 104 defaults and adds about $119K. The gain is small. The main point is that this group earned nothing for the risk.
- **Treat two flags as a pricing question.** That group returned 4.8% a year in 2011, so it is only worth lending to if money costs less than that.
- **Do not decline by grade alone.** Raise the price of small business loans instead.

![Approval rule lab](docs/lab.png)

## Can a model rank borrowers better?

I trained two scikit-learn models on loans issued 2007 to 2010 and tested them on 21,721 loans from 2011. They use only what the borrower brings: income, debt, loan size and term, purpose, home, credit checks, public records and card use. Interest rate and grade are left out, because LendingClub sets those from its own risk score.

| Ranked by | ROC AUC (0.5 = guessing, 1 = perfect) | Default rate in the riskiest 10% |
|---|---|---|
| Logistic regression | 0.689 | 33.1% |
| Random forest | 0.688 | 33.5% |
| LendingClub grade | 0.661 | 28.1% |

- **The models rank risk a little better than LendingClub's own grade.** The riskiest tenth holds 22% of all defaults, against 19% when ranked by grade.
- **I would use the logistic regression.** The random forest is no better, and the regression shows its reasons. Small business loans have about twice the odds of default, other things equal ([all odds ratios](results/model_odds.csv)).
- **Accuracy is the wrong measure here.** Both models score 84.8%, and so does approving everyone, because 84.8% of the 2011 loans were repaid.
- **The model should set prices, not declines.** Its riskiest tenth still earned the lender $3.0M, because those borrowers paid higher interest.

## The dashboard

| Tab | What you can do |
|---|---|
| Summary | See the result, and default rates by quarter |
| Who defaults | Compare groups by eight traits, with 95% ranges |
| What it costs | See when defaulters stop paying and how much comes back |
| Approval rule lab | Switch flags on and off, set the limit and the cost of money, and see the effect |
| Check a borrower | Enter an application and see how similar past loans turned out |
| Method and checks | Compare the page's totals with the SQL results |

## Limits

- The three-flag group has 652 loans. Its net return per $100 lent is -$3.12, with a 95% bootstrap range of -$7.22 to $0.92. It did clearly worse than the rest, but an actual loss is likely rather than certain.
- All years were looked at once before the flags were chosen, so 2011 is a useful check but not a blind test.
- The file only has approved loans. It cannot show how rejected applicants would have done.
- Net return leaves out LendingClub's running costs and investor fees.
- The loans are from the US around the 2008 recession. The method should carry over better than the numbers.

## How to run it

```
pip install -r requirements.txt
python clean.py             # downloads the raw file, writes data/loans_clean.csv
python analyse.py           # runs analysis.sql, writes results/*.csv
python model.py             # trains and tests the default models, writes results/model_*.csv
python build_dashboard.py   # writes dashboard.html
python -m unittest          # tests the cleaning, return and model calculations
```

The cleaned file is included, so you can skip `clean.py`. SQLite comes with Python, so there is no database to set up.

**Yearly return** is net return divided by the dollars lent times the years they were out. Interest divided by the interest rate gives that figure for each loan. For defaulted loans I added five months on the unpaid balance, because LendingClub charges off at [about 150 days late](https://lendingclub.com/help/investing-faq/what-do-the-different-note-statuses-mean). This lets 36 and 60 month loans be compared.

## Data

LendingClub's public loan file for 2007 to 2011 (`LoanStats3a.csv`), from a [copy on GitHub](https://github.com/MakaravaPy/LoanStats3a.csv). `clean.py` checks the file's fingerprint before using it. Names of employers, zip codes and borrowers' written notes are dropped.

Another 2,749 loans were marked by LendingClub as outside its credit policy. They are kept in the cleaned file but left out of the main analysis. They defaulted 27.7% of the time, against 13.1% for policy loans issued in the same years.
