"""
ISM2411 Capstone — Accounting Payable Ledger Analysis
Author: [Grace Odton]
Date:   [12/6/2026]

Business Questions:
  1. Which vendors and terms get paid late most often?
  2. Which departments spend the most, and on what?
  3. Does spending jump at the start or end of the year?

AI Disclosure: I used AI to help me understand the code, generate code snippets, and figure out why my code wasn't working.
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# ── 1. LOAD ───────────────────────────────────────────────────
DATA_FILE = "data/capstone_accounting.csv"
df = pd.read_csv(DATA_FILE, parse_dates=['Invoice Date'])
print("Raw shape:", df.shape)
print(df.head())
df.info()
print(df.isnull().sum())

# ── 2. CLEAN ──────────────────────────────────────────────────
# Document every decision with a comment explaining WHY.

# Standardize column names
df.columns = df.columns.str.lower().str.replace(" ", "_")

# Drop rows missing essential identifiers
# Reason: cannot attribute revenue without an invoice date, department, or days to pay
df = df.dropna(subset=["invoice_date"])
df = df.dropna(subset=["department"])
df = df.dropna(subset=["days_to_pay"])

# Parse invoice_date — coerce bad dates to NaT
df["invoice_date"] = pd.to_datetime(df["invoice_date"], errors="coerce")

# Fix amount: strip "$" and ",", convert to float
df["amount"] = df["amount"].str.replace("$", "", regex=False)
df["amount"] = df["amount"].str.replace(",", "", regex=False).astype(float)

# removed part to exclude negative values because the negatives in thsi csv are for vendors that owe the company

# Remove impossible values that describe() reveals
# Reason: a quantity of 9999 is a placeholder someone typed, not a real order
df = df[df["days_to_pay"] != 9999]

# # Fill missing amount with median (low %, aggregate impact minimal)
df["amount"] = df["amount"].fillna(df["amount"].median())

# # Fix category typos: case and spaces first, then the misspellings
# # that value_counts() shows
df["expense_category"] = df["expense_category"].str.strip().str.title()
# df["expense_category"] = df["expense_category"].replace(
#     {""}
# ) # doesn't seem to show any misspellings in this dataset after case and space fixes?

# Remove duplicates
df = df.drop_duplicates()
print("Clean shape:", df.shape)

# ── 3. DERIVED COLUMNS ────────────────────────────────────────
# df["revenue"] = df["amount"] * df["vendor"] # revenue doesn't apply? (no amt sold)
df["month"] = df["invoice_date"].dt.month
df["quarter"] = df["invoice_date"].dt.quarter

# ── 4. DESCRIPTIVE SUMMARY ───────────────────────────────────
print("\nDescriptive stats (clean):")
print(df.describe())
# revenue doesn't apply? (no amt sold) thus removed this part

# ── 5. BUSINESS QUESTION 1 ────────────────────────────────────
# Which vendors and terms get paid late most often?
df['is_late'] = df['days_to_pay'] > df['payment_terms'].apply(
    lambda x: 15 if x == 'Net 15' else 30 if x == 'Net 30' else 60
) # define late payments

late_df = df[df['is_late'] == True]
late_df['days_overdue'] = late_df['days_to_pay'] - late_df['payment_terms'].apply(
    lambda x: 15 if x == 'Net 15' else 30 if x == 'Net 30' else 60
) # filters only late payments, then calculates days_overdue by subtracting standard payment term 
# (based on payment_terms) from actual days_to_pay for each row 

summary = late_df.groupby(['vendor', 'payment_terms'])['days_overdue'].agg(['mean', 'max', 'count'])
worst = summary.sort_values('mean', ascending=False).head(10) # print for top 10 latest payers stats

ax = sns.scatterplot(data=late_df, x='vendor', y='days_to_pay', hue='payment_terms', s=10)
ax.set_xticklabels(ax.get_xticklabels(), rotation=45, ha="right")
plt.xlabel('Vendor')
plt.ylabel('Days to Pay')
plt.title('Late Payments by Vendor and Payment Term')
plt.tight_layout()
plt.savefig("charts/business_question_1.png", dpi=150)
plt.close()
# the vendors that pay late the most often would appear to be suncoast travel group, pelicam utilities, keystone print shop, and mangrove catering.
# the term that gets paid late the most often would appear to be net 15.

# ── 6. BUSINESS QUESTION 2 ────────────────────────────────────
# Which departments spend the most, and on what?
top_spending = (
    df.groupby(['department', 'expense_category'])['amount']
    .sum()
    .sort_values(ascending=False)
) # print to show top spender departments + expense categories
df_plot = df.groupby(['department', 'expense_category'])['amount'].sum().reset_index()
df_plot = df_plot.sort_values('amount', ascending=False)
ax2 = sns.barplot(
    data=df_plot,
    x='department',
    y='amount',
    hue='expense_category',
    palette='viridis'
) # aggregate total amounts by department and expense category
# sort by total amount descending
# then plots
ax2.set_xticklabels(ax2.get_xticklabels(), rotation=45, ha="right")
ax2.legend(fontsize=8)
plt.title('Top Spending by Department and Expense Category')
plt.xlabel('Department')
ticks2 = range(0, 4000000, 200000)  # 0, 200k, 400k, ... up to 5mil
ax2.set_yticks(ticks2)
plt.ylabel('Total Amount Spent (200k Increments)')
plt.tight_layout()
plt.savefig("charts/business_question_2.png", dpi=150)
plt.close()
# the department that spend the most appear to be information technology and marketing (top 2, at least).
# these two departments spend a lot on software and equipment (information technology) and marketing and consulting (marketing).

# ── 7. BUSINESS QUESTION 3 ────────────────────────────────────
# Does spending jump at the start or end of the year?
df['invoice_date'] = pd.to_datetime(df['invoice_date'])
df['year'] = df['invoice_date'].dt.year
df['month'] = df['invoice_date'].dt.month
monthly_spending = df.groupby(['year', 'month'])['amount'].sum().reset_index()
monthly_spending['year'] = monthly_spending['year'].astype(str)
# converts invoice dates to datetime, extracts year and month, aggregates amounts by year/month, and ensures the year is stored as a string.

plt.figure(figsize=(6,6))
ax3 = sns.lineplot(x='month', y='amount', hue='year', data=monthly_spending)
plt.title('Monthly Spending for 2025')
plt.xlabel('Month')
plt.ylabel('Total Amount (200k Increments)')
ticks3 = range(0, 4000000, 200000)  # 0, 200k, 400k, ... up to 4mil
ax3.set_yticks(ticks3)
plt.tight_layout()
plt.savefig("charts/business_question_3.png", dpi=150)
plt.close()
# spending seems to jump at the end of the year and decline sharply afterwards.

# ── 8. SAVE CLEAN DATA ────────────────────────────────────────
df.to_csv("data/clean_data.csv", index=False)
print("\nCapstone complete. Clean data saved to data/clean_data.csv")