# Exploratory Data Analysis (EDA) Report

# Project Title

AI-Driven Customer Intelligence and Predictive Retail Analytics Platform

---

# Dataset Information

**Dataset Name:** IBM Telco Customer Churn

**Total Records:** 7043

**Total Features:** 21

**Target Variable:** Churn

---

# Objective

The objective of this Exploratory Data Analysis (EDA) is to understand customer behavior, identify data quality issues, discover hidden patterns, and determine the factors influencing customer churn.

---

# Data Quality Assessment

## Missing Values

- No significant missing values were found.
- Any invalid or blank values were handled during preprocessing.

## Duplicate Records

- No duplicate records were found.

## Data Types

The dataset contains both numerical and categorical features.

Examples:

### Numerical Features

- tenure
- MonthlyCharges
- TotalCharges

### Categorical Features

- gender
- Partner
- Dependents
- InternetService
- Contract
- PaymentMethod
- Churn

---

# Exploratory Analysis

## Customer Distribution

The dataset contains both churned and non-churned customers.

Observation:

- Most customers are retained.
- A smaller portion of customers have churned.

Business Insight:

Customer retention is generally good, but identifying high-risk customers remains important.

---

## Gender Analysis

Observation:

Male and female customers are almost equally distributed.

Business Insight:

Gender alone does not appear to significantly influence customer churn.

---

## Senior Citizen Analysis

Observation:

Senior citizens represent a smaller portion of the customer base.

Business Insight:

This group may require targeted marketing and personalized services.

---

## Contract Type Analysis

Observation:

Customers with Month-to-Month contracts exhibit the highest churn rate.

Customers with One-Year and Two-Year contracts have significantly lower churn rates.

Business Insight:

Long-term contracts contribute positively to customer retention.

---

## Payment Method Analysis

Observation:

Customers using Electronic Check show comparatively higher churn.

Business Insight:

Payment method may influence customer satisfaction and retention.

---

## Monthly Charges Analysis

Observation:

Customers with higher monthly charges tend to churn more frequently.

Business Insight:

Pricing strategy should be reviewed for high-paying customers.

---

## Tenure Analysis

Observation:

Customers with shorter tenure are more likely to leave.

Customers staying for several years show strong loyalty.

Business Insight:

The first few months are critical for customer retention.

---

## Correlation Analysis

Observation:

Numerical features show moderate relationships.

No severe multicollinearity was observed.

Business Insight:

Multiple features should be combined for accurate machine learning predictions.

---

# Key Findings

- Month-to-Month contract customers are at the highest risk of churn.
- Electronic Check users show higher churn.
- Customers with high Monthly Charges have increased churn probability.
- Customers with low tenure are more likely to leave.
- Long-term customers are generally loyal.
- Gender has minimal influence on churn.

---

# Business Recommendations

Based on the analysis, the following recommendations are proposed:

1. Offer discounts for Month-to-Month customers to encourage long-term contracts.

2. Introduce loyalty programs for new customers during their first six months.

3. Review pricing strategies for customers with high monthly charges.

4. Improve customer support for high-risk customer groups.

5. Develop AI-based early churn detection using machine learning.

---

# Conclusion

The exploratory data analysis successfully identified several factors associated with customer churn. Contract type, customer tenure, payment method, and monthly charges are among the most influential variables. These findings provide a strong foundation for building machine learning models in the next phase of the project.

---

# Next Phase

Feature Engineering

Customer Segmentation

Customer Churn Prediction

Customer Lifetime Value Analysis

Demand Forecasting

Product Recommendation System