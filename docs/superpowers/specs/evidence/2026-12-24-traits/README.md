# Which traits should simulated people have? The tests

Evidence for the [people, segments and positioning design](../../2026-12-24-people-segments-positioning-design.md).
Nothing here is part of the product. Full output: [results.txt](results.txt).

## Answer

All six traits the owner asked about meet the rule below for at least one kind of
spending or marketing response. They do not matter equally, or for every product.

| Trait | Kinds of spending where it passes, of 8 | Highest group against lowest, total spending, others held equal | Real marketing response |
|---|---|---|---|
| Family | 8 | 1.72 times | Passes: bank campaign |
| Income | 7 | 2.41 | Money in the account passes: bank campaign. Income passes: yearly grocery sales |
| Education | 5 | 1.54 | Passes: bank campaign |
| Job | 5 | 1.48 | Passes: bank campaign, but not once month and contact type are held equal |
| Age (people have it already) | 5 | 1.26 | Passes: bank campaign, ad clicks |
| Area | 2: housing, tobacco | 1.13 | Passes: website visits after an e-mail (1.35 times). Not purchases |
| Gender | 0 for whole households | 1.02 | Passes: ad clicks, women 1.43 times men; enquiries, men 1.28 times women |

"Passes" for spending means in all four versions of the data (below). Gender also
passes among 6,261 people living alone: women were 1.33 times as likely to buy
footwear in the months covered (95% interval 1.22 to 1.46), with age, income, job,
education and area held equal.

Region of the country was tested too. It passes only for tobacco, and not in every
version, so it is left out.

## The rule

Written down before any joint result was seen. A trait passes for one outcome if all
four hold:

1. **With the other traits held equal** it still differs: joint F test, corrected over
   all 64 tests of traits and kinds of spending (Holm), below 5%.
2. **It repeats:** below 5% in each of two random halves of the households.
3. **It is big enough:** highest group at least 1.2 times the lowest.
4. **It helps decide:** without it, predictions for households the model has not seen
   get worse (95% interval above zero).

One condition was added afterwards, and it only makes the rule stricter: if the whole
model predicts unseen rows no better than the average, nothing passes. This removed
one pass, age for purchases in the ad data.

**Does the rule let luck through?** In 320 runs with households shuffled, 676 of 12,800
tests fell below 5% without correction. The full rule passed none.

## What else came out

- **Separate gaps must not be multiplied.** Couples in the top income fifth with an
  advanced degree and a manager's job spend 2.22 times the average. The joint model says
  2.28. Multiplying the four separate gaps says 5.47.
- **Clicks and sales can point at different groups.** In the ad data women click more
  often, and men enquire more often.
- **Who buys is not who the ad moves.** In the randomized e-mail test rural customers
  visited most, with or without the e-mail. The e-mail added about as much in every area
  (difference between areas: p = 0.43 for visits, 0.95 for purchases).
- **Most of the aim comes from income.** The fifth of households ranked best by income
  alone holds 35% of footwear spending. With all eight traits it holds 36%.
- **Groups that combine two traits can hold up.** Top income fifth with an advanced
  degree: 2.32 times average footwear spending in the half where it was found, 2.02 in
  the other half. That is 5% of households.
- **Spending clusters exist but overlap.** Six groups come back when the data is halved
  (agreement 0.92 of 1), but they are weakly separated (0.22, against 0.12 in data
  without clusters). All six traits differ between them with the others held equal
  (Cramér's V 0.11 to 0.23). So clusters support the traits, but are not a basis for
  naming customer types.

## Do ten-year-old records still describe spending?

Group averages from the 2015 records, against the Bureau's 2025 tables, for total
spending, food, housing, health care and footwear:

| Trait | Closer to 2025 than "everyone spends the same" |
|---|---|
| Age, income, education, family | 20 of 20 |
| Job | 4 of 5 (not footwear) |
| Area, city against rural | 1 of 5 |

Across all 165 groups the average miss is 0.12 times the average, against 0.26 for
"everyone the same". Footwear is the least steady kind.

**Area can't be settled this way.** The Bureau
[changed what counts as rural](https://www.bls.gov/opub/reports/consumer-expenditures/2021/home.htm)
in 2019 and 2021. Rural was 8% of households in these records and is 20% in the 2025
table.

## The 2025 tables, pair by pair

Tukey's test on the published averages and standard errors, nine kinds of spending, one
trait at a time. Pairs of groups that differ:

| Income | Education | Age | Family | Area | Job |
|---|---|---|---|---|---|
| 75 of 90 | 81 of 116 | 54 of 120 | 60 of 166 | 10 of 27 | 72 of 214 |

## Data

| Data | What it is | Terms | SHA-256 starts |
|---|---|---|---|
| `CE` in the R package [rpms 0.5.1](https://cran.r-project.org/package=rpms) | US Consumer Expenditure Survey interviews, labeled 2015 by its author: 65,694 interviews, 19,560 usable households | CC0 | `896fbaa7` |
| [Bank Marketing](https://doi.org/10.24432/C5K306) (Moro, Rita and Cortez 2014) | 45,211 customers phoned by a Portuguese bank | CC BY 4.0 | `d1513ec6` |
| [MineThatData e-mail challenge](http://www.minethatdata.com/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv) (2008) | 64,000 shoppers, e-mail sent at random | None stated | `0e589332` |
| [completejourney 1.1.1](https://cran.r-project.org/package=completejourney) | 801 households of a US grocery chain, one year | CC0 | `e13716fe`, sales `1fa07000` |
| `KAG_conversion_data.csv` ([copy used](https://github.com/mGalarnyk/Python_Tutorials/tree/master/Kaggle/Facebook)) | 1,143 Facebook ads of one company | None stated; original page not found | `2ee88488` |
| `spending_2025.csv` | Copied from the Bureau's [2025 tables](https://www.bls.gov/cex/tables/calendar-year/mean-item-share-average-standard-error.htm); figures it marks unreliable left out | US government | here |

None of the downloaded files is stored in this repository.

## Method in short

- One row per household. Spending per month over the months covered. Repeated interviews
  dropped. Traits are those of the main earner.
- Every model holds age, the six traits, region and the number of months. Amounts are
  compared as ratios. Standard errors allow for the survey's 115 sampling clusters.
- Four versions: as is; without households that appear twice in the file; without
  households that report no income; with the survey's weights.
- Tukey pairs are counted on group averages with the other traits held equal.
- R's own `aov`, `drop1` and `TukeyHSD` give the same F values as the Python code.
  Welch's and the Kruskal-Wallis test agree on every trait for the four outcomes checked.

## Limits

- Households, not people, except for those living alone.
- They show who buys a kind of product. They do not show who prefers a brand, or whom an
  ad would move. Only the e-mail test was randomized, and it has area but no other trait.
- The bank is Portuguese, and the ad data comes from one company whose platform chose who
  saw what. The grocery data is small.
- Only six kinds of spending are in the household records. Clothing, eating out, personal
  care and home goods need the Bureau's full file.

## Run it again

Python 3.11 with pandas 3.1, statsmodels 0.15, scikit-learn 1.9 and SciPy 1.17; R 4.5.
Put `bank-full.csv`, the e-mail CSV and `KAG_conversion_data.csv` in a new folder `DATA`.

```
Rscript prep.R CE.rda completejourney/data transactions.rds DATA
python joint.py DATA "total,food" 1        # then the other kinds, numbers 2 to 8
python joint.py DATA "total,food" 1 nodup  # or noinc0, weight
python show.py DATA
python response.py DATA bank               # or hill, fb, cj
python clusters.py DATA; python gender.py DATA; python ten_years.py DATA
python placebo.py DATA 1 40
python data.py DATA; Rscript check.R DATA/h.csv
```
