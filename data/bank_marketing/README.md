# UCI Bank Marketing Data

Training data for the subscription prediction in Part 2: 41,188 phone-campaign contacts of a
Portuguese bank (May 2008 to November 2010), with 20 inputs and `y`, whether the customer
subscribed to a term deposit (11.3% did).

- Source: [UCI Machine Learning Repository, dataset 222](https://archive.ics.uci.edu/dataset/222/bank+marketing).
  Moro, Cortez and Rita (2014), "A Data-Driven Approach to Predict the Success of Bank Telemarketing".
  Licensed CC BY 4.0.
- Files used: `bank-additional-full.csv` (semicolon separated) and `bank-additional-names.txt`,
  from `bank-additional.zip` inside the download at
  `https://archive.ics.uci.edu/static/public/222/bank+marketing.zip`.
- The CSV is ignored by Git. To get it again, download and unzip the archive, then copy
  `bank-additional-full.csv` into this folder.
- `sample_customers.csv` holds 20 rows the model did not train on, without the answer column, for the
  upload demo. `scripts/train_model.py` rewrites it.

The data comes from a Portuguese bank, not BCA. It teaches the technique and does not describe BCA customers.
