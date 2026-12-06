"""
i18n.py - English / Bangla (বাংলা) interface.

L(text)   -> translated text when the interface language is Bangla, otherwise unchanged.
install() -> makes the existing Streamlit labels, headings, buttons and messages translate automatically
             (data values, column names, numbers and HTML tags are never touched).
"""
import re

import streamlit as st

LANGS = {"en": "English", "bn": "বাংলা"}

# --- whole-sentence / phrase dictionary (longest match wins) -------------------------------------------------
PHRASES = {
    # navigation
    "🏠 Home": "🏠 হোম", "📂 Data Center": "📂 ডেটা সেন্টার", "📊 AI Intelligence": "📊 এআই ইন্টেলিজেন্স",
    "📈 Visual Analytics": "📈 ভিজ্যুয়াল অ্যানালিটিক্স", "🤖 AI Assistant": "🤖 এআই সহকারী", "📑 Reports": "📑 রিপোর্ট",
    "📁 Upload Dataset": "📁 ডেটাসেট আপলোড", "🧹 Data Preprocessing": "🧹 ডেটা পরিষ্কার করা", "🔍 Dataset Explorer": "🔍 ডেটাসেট এক্সপ্লোরার",
    "📊 Executive Dashboard": "📊 এক্সিকিউটিভ ড্যাশবোর্ড", "👥 Customer Segmentation": "👥 গ্রাহক সেগমেন্টেশন",
    "⚠️ Churn Prediction": "⚠️ চার্ন পূর্বাভাস", "💎 Customer Value": "💎 গ্রাহকের মূল্য", "📈 Sales Analytics": "📈 বিক্রয় বিশ্লেষণ",
    "🔮 Demand Forecast": "🔮 চাহিদার পূর্বাভাস", "🛒 Recommendations": "🛒 পণ্য সুপারিশ",
    "WORKSPACE NAVIGATION": "ওয়ার্কস্পেস মেনু", "APPEARANCE": "চেহারা", "QUICK ACTIONS": "দ্রুত কাজ", "Navigation": "মেনু",
    "Data Center": "ডেটা সেন্টার", "Intelligence Modules": "এআই মডিউল", "Active Dataset": "চালু ডেটাসেট", "Theme": "থিম",
    "✓ Cleaned version active": "✓ পরিষ্কার করা সংস্করণ চালু", "CUSTOMER & BUSINESS ANALYTICS": "গ্রাহক ও ব্যবসা বিশ্লেষণ",
    "Light": "লাইট", "Dark": "ডার্ক",
    # page headers
    "📊 Executive AI Intelligence Dashboard": "📊 এক্সিকিউটিভ এআই ড্যাশবোর্ড",
    "A business-friendly overview of the active dataset and available AI insights.": "চালু ডেটাসেট ও এআই বিশ্লেষণের সহজ ব্যবসায়িক সারসংক্ষেপ।",
    "👥 AI Customer Segmentation": "👥 এআই গ্রাহক সেগমেন্টেশন", "Group customers using available numeric behavior features.": "গ্রাহকদের আচরণ অনুযায়ী দলে ভাগ করুন।",
    "⚠️ AI Churn Prediction & Retention": "⚠️ এআই চার্ন পূর্বাভাস ও গ্রাহক ধরে রাখা",
    "Estimate churn risk and translate model output into understandable retention actions.": "কোন গ্রাহক চলে যেতে পারেন তা অনুমান করুন এবং করণীয় জানুন।",
    "💎 Customer Value Analysis": "💎 গ্রাহক মূল্য বিশ্লেষণ", "Understand customer contribution and identify valuable groups.": "কোন গ্রাহকরা সবচেয়ে মূল্যবান তা বুঝুন।",
    "Track revenue, transaction value and time-based sales patterns.": "আয়, লেনদেনের মূল্য ও সময়ভিত্তিক বিক্রয়ের ধরন দেখুন।",
    "🔮 Demand Forecasting": "🔮 চাহিদার পূর্বাভাস", "Estimate future demand when both a usable date and sales field are available.": "তারিখ ও বিক্রয় তথ্য থাকলে ভবিষ্যৎ চাহিদা অনুমান করুন।",
    "🛒 Product Recommendations": "🛒 পণ্য সুপারিশ", "Generate product suggestions from customer-product interaction data.": "গ্রাহকের কেনাকাটা থেকে পণ্যের সুপারিশ তৈরি করুন।",
    "🎨 Insight Dashboards": "🎨 ইনসাইট ড্যাশবোর্ড", "📈 Visual Analytics Studio": "📈 ভিজ্যুয়াল অ্যানালিটিক্স স্টুডিও",
    "Build charts, arrange a dashboard, and export your visual analysis.": "চার্ট বানান, ড্যাশবোর্ড সাজান এবং রপ্তানি করুন।",
    "🤖 AI Business Assistant": "🤖 এআই ব্যবসায়িক সহকারী", "Ask questions about the active dataset and analyses available in the current session.": "আপনার ডেটা নিয়ে যেকোনো প্রশ্ন করুন।",
    "📑 Business Reports": "📑 ব্যবসায়িক রিপোর্ট", "Generate a shareable summary of the current dataset and completed analyses.": "ডেটা ও বিশ্লেষণের শেয়ারযোগ্য রিপোর্ট তৈরি করুন।",
    "📁 Data Center — Universal Dataset Workspace": "📁 ডেটা সেন্টার — ডেটাসেট ওয়ার্কস্পেস",
    "Upload one or multiple datasets. Keep them separately, activate any dataset, combine compatible datasets when needed, preprocess them, and download the results.": "এক বা একাধিক ডেটাসেট আপলোড করুন, চালু করুন, পরিষ্কার করুন এবং ডাউনলোড করুন।",
    "🗂️ Dataset Workspace": "🗂️ ডেটাসেট ওয়ার্কস্পেস", "📋 Upload Log": "📋 আপলোডের তালিকা", "🧠 AI Module Readiness": "🧠 এআই মডিউল প্রস্তুতি",
    "👀 Active Dataset Preview": "👀 চালু ডেটাসেটের প্রিভিউ", "🧹 Professional Data Preprocessing Engine": "🧹 পেশাদার ডেটা পরিষ্কার করার ইঞ্জিন",
    "1️⃣ Input Data Health": "1️⃣ ডেটার বর্তমান অবস্থা", "2️⃣ Preprocessing Configuration": "2️⃣ পরিষ্কার করার সেটিংস", "3️⃣ Preprocessing Results": "3️⃣ পরিষ্কার করার ফলাফল",
    "📈 Data Quality Score": "📈 ডেটার মান", "🩺 Automated Data Health Check": "🩺 স্বয়ংক্রিয় ডেটা স্বাস্থ্য পরীক্ষা", "🧠 ML Readiness Checks": "🧠 মডেল প্রস্তুতি পরীক্ষা",
    "🧾 Transformation Audit Trail": "🧾 পরিবর্তনের তালিকা", "🔄 Column Mapping": "🔄 কলাম মিলানো", "👀 Clean Dataset Preview": "👀 পরিষ্কার ডেটার প্রিভিউ",
    "🧠 Available AI Modules": "🧠 ব্যবহারযোগ্য এআই মডিউল", "🔔 Important Findings": "🔔 গুরুত্বপূর্ণ তথ্য", "🎯 High-Value Customers at Risk": "🎯 ঝুঁকিতে থাকা মূল্যবান গ্রাহক",
    "Business overview": "ব্যবসার সারসংক্ষেপ", "Customer churn analysis": "গ্রাহক চার্ন বিশ্লেষণ", "Customer insights": "গ্রাহক তথ্য",
    "Sales and product performance": "বিক্রয় ও পণ্যের কর্মক্ষমতা", "Demand and forecast insights": "চাহিদা ও পূর্বাভাস",
    "🔍 Dataset & Feature Detection": "🔍 ডেটাসেট ও ফিচার শনাক্তকরণ", "🏆 Churn Model Performance": "🏆 চার্ন মডেলের পারফরম্যান্স",
    "Segment Distribution": "সেগমেন্ট বণ্টন", "Segmented Customer Data": "সেগমেন্ট অনুযায়ী গ্রাহক", "🏆 Model Comparison": "🏆 মডেল তুলনা",
    "🚦 Risk Overview": "🚦 ঝুঁকির সারসংক্ষেপ", "🎯 Customer Risk Explorer": "🎯 গ্রাহকের ঝুঁকি দেখুন", "Customer Risk Results": "গ্রাহকের ঝুঁকির ফলাফল",
    "Value Segment Distribution": "মূল্য অনুযায়ী সেগমেন্ট", "📈 Monthly Sales Trend": "📈 মাসিক বিক্রয়ের ধারা", "🏆 Top Products / Categories": "🏆 সেরা পণ্য / ক্যাটাগরি",
    "📌 Forecast Summary": "📌 পূর্বাভাসের সারসংক্ষেপ", "🛠️ 1. Chart Builder": "🛠️ ১. চার্ট বিল্ডার", "🧩 2. My Dashboard": "🧩 ২. আমার ড্যাশবোর্ড",
    "📤 3. Export full active dataset": "📤 ৩. সম্পূর্ণ ডেটাসেট রপ্তানি", "🏆 Current Churn Model": "🏆 বর্তমান চার্ন মডেল",
    "🚦 Churn Risk Snapshot": "🚦 চার্ন ঝুঁকির চিত্র", "👥 Segmentation Snapshot": "👥 সেগমেন্টেশনের চিত্র", "📋 Report Preview": "📋 রিপোর্ট প্রিভিউ",
    "From raw files to confident decisions": "কাঁচা ফাইল থেকে আত্মবিশ্বাসী সিদ্ধান্ত", "Everything you need, in one workspace": "আপনার সব দরকারি কিছু এক জায়গায়",
    "YOUR WORKSPACE AT A GLANCE": "আপনার ওয়ার্কস্পেস এক নজরে", "A SIMPLE ANALYTICS JOURNEY": "সহজ বিশ্লেষণের যাত্রা",
    "Make smarter decisions": "আরও বুদ্ধিমান সিদ্ধান্ত নিন", "with your business data.": "আপনার ব্যবসার ডেটা দিয়ে।",
    # buttons
    "＋  Upload your data": "＋  ডেটা আপলোড করুন", "▦  Open analytics": "▦  বিশ্লেষণ খুলুন", "✧  Ask AI assistant": "✧  এআই-কে জিজ্ঞাসা করুন",
    "▶ Activate Dataset": "▶ ডেটাসেট চালু করুন", "🗑️ Remove Selected Dataset": "🗑️ নির্বাচিত ডেটাসেট মুছুন", "🔗 Create Combined Dataset": "🔗 একত্র করে নতুন ডেটাসেট",
    "🚀 Run Professional Preprocessing": "🚀 ডেটা পরিষ্কার শুরু করুন", "Reset filters": "ফিল্টার রিসেট", "🚀 Run Customer Segmentation": "🚀 সেগমেন্টেশন চালান",
    "🧠 Train & Compare Churn Models": "🧠 মডেল ট্রেন ও তুলনা করুন", "🔮 Generate Churn Probabilities": "🔮 চার্নের সম্ভাবনা বের করুন",
    "🔮 Generate Forecast": "🔮 পূর্বাভাস তৈরি করুন", "✨ Generate Recommendations": "✨ সুপারিশ তৈরি করুন", "➕ Add chart to My Dashboard": "➕ আমার ড্যাশবোর্ডে চার্ট যোগ করুন",
    "Import dashboard layout": "ড্যাশবোর্ড লেআউট ইমপোর্ট", "Remove chart": "চার্ট মুছুন", "Create report": "রিপোর্ট বানান",
    "⬇️ Download Combined CSV": "⬇️ একত্রিত CSV ডাউনলোড", "⬇️ Download Combined Excel": "⬇️ একত্রিত Excel ডাউনলোড",
    "⬇️ Download Selected Dataset (CSV)": "⬇️ ডেটাসেট ডাউনলোড (CSV)", "⬇️ Download Cleaned Dataset": "⬇️ পরিষ্কার ডেটাসেট ডাউনলোড",
    "⬇️ Download Preprocessing Report (CSV)": "⬇️ পরিষ্কারের রিপোর্ট ডাউনলোড", "⬇️ Download Segmentation Results": "⬇️ সেগমেন্টেশন ফলাফল ডাউনলোড",
    "⬇️ Download Churn Results": "⬇️ চার্ন ফলাফল ডাউনলোড", "⬇️ Download Customer Value": "⬇️ গ্রাহক মূল্য ডাউনলোড", "⬇️ Download Sales Summary": "⬇️ বিক্রয় সারসংক্ষেপ ডাউনলোড",
    "⬇️ Download Forecast": "⬇️ পূর্বাভাস ডাউনলোড", "⬇️ Download Recommendations": "⬇️ সুপারিশ ডাউনলোড",
    # messages
    "Your workspace is ready. Upload a dataset to see its records, quality score and available analytics here.": "আপনার ওয়ার্কস্পেস প্রস্তুত। ডেটাসেট আপলোড করলে এখানে রেকর্ড, মান ও বিশ্লেষণ দেখা যাবে।",
    "No dataset uploaded yet. Choose one or multiple files above to start the workspace.": "এখনও কোনো ডেটাসেট আপলোড হয়নি। শুরু করতে উপরে থেকে ফাইল বেছে নিন।",
    "Select at least 2 datasets.": "কমপক্ষে ২টি ডেটাসেট বেছে নিন।", "No common columns are currently detected. Merge will not be possible.": "কোনো সাধারণ কলাম পাওয়া যায়নি, তাই একত্র করা যাবে না।",
    "Preprocessing completed. The cleaned dataset is now active.": "পরিষ্কার করা শেষ। পরিষ্কার ডেটাসেট এখন চালু।", "Your original uploaded dataset has not been overwritten.": "আপনার মূল ফাইল অপরিবর্তিত আছে।",
    "No major data-quality issues were detected.": "ডেটার মানে বড় কোনো সমস্যা পাওয়া যায়নি।",
    "Please upload a supported dataset from": "অনুগ্রহ করে একটি ডেটাসেট আপলোড করুন:", "📂 Please upload and activate a dataset from Data Center first.": "📂 আগে ডেটা সেন্টার থেকে একটি ডেটাসেট আপলোড ও চালু করুন।",
    "📂 Upload and activate a dataset from Data Center to start the AI Assistant.": "📂 এআই সহকারী ব্যবহার করতে আগে ডেটা সেন্টারে ডেটাসেট চালু করুন।",
    "📂 Upload and activate a dataset from Data Center before generating reports.": "📂 রিপোর্ট বানাতে আগে ডেটা সেন্টারে ডেটাসেট চালু করুন।",
    "Upload and activate a dataset in Data Center to start building visualizations.": "চার্ট বানাতে আগে ডেটা সেন্টারে ডেটাসেট চালু করুন।",
    "A usable churn field was not found.": "চার্ন সংক্রান্ত কোনো কলাম পাওয়া যায়নি।", "Add a date and sales field to see revenue trends.": "আয়ের ধারা দেখতে তারিখ ও বিক্রয়ের কলাম দরকার।",
    "No date field was detected for a time trend.": "সময়ের ধারা দেখানোর জন্য কোনো তারিখের কলাম পাওয়া যায়নি।", "No product or category field was detected.": "পণ্য বা ক্যাটাগরির কলাম পাওয়া যায়নি।",
    "No customer category field was detected.": "গ্রাহকের ক্যাটাগরি কলাম পাওয়া যায়নি।", "No sales / revenue / amount field was detected. Sales visualizations are disabled for this dataset.": "বিক্রয়/আয়ের কলাম পাওয়া যায়নি, তাই বিক্রয়ের চার্ট বন্ধ আছে।",
    "⚠️ No churn target was detected.": "⚠️ চার্নের কলাম পাওয়া যায়নি।", "✅ Model training completed successfully.": "✅ মডেল ট্রেনিং সফল হয়েছে।",
    "✅ Churn probabilities and retention actions generated.": "✅ চার্নের সম্ভাবনা ও করণীয় তৈরি হয়েছে।", "Chart added to My Dashboard.": "চার্ট আপনার ড্যাশবোর্ডে যোগ হয়েছে।",
    "Your dashboard is empty. Build a chart above and choose 'Add chart to My Dashboard'.": "আপনার ড্যাশবোর্ড খালি। উপরে চার্ট বানিয়ে যোগ করুন।",
    "⚠️ Segmentation needs at least two suitable numeric features. Try preprocessing the dataset or upload a compatible dataset.": "⚠️ সেগমেন্টেশনের জন্য কমপক্ষে দুটি সংখ্যার কলাম লাগবে। আগে ডেটা পরিষ্কার করে দেখুন।",
    "⚠️ Customer Value requires a customer identifier and a sales/revenue/amount field.": "⚠️ গ্রাহকের মূল্য দেখতে গ্রাহক আইডি ও বিক্রয়ের কলাম লাগবে।",
    "⚠️ Demand Forecast requires both a date/time field and a sales/revenue/amount field.": "⚠️ পূর্বাভাসের জন্য তারিখ ও বিক্রয়ের কলাম দুটিই লাগবে।",
    "⚠️ Recommendations requires customer ID and product/item/SKU fields.": "⚠️ সুপারিশের জন্য গ্রাহক আইডি ও পণ্যের কলাম লাগবে।",
    "⚠️ Your current filters returned no records. Clear or change the filters in the sidebar.": "⚠️ এই ফিল্টারে কোনো রেকর্ড নেই। সাইডবারে ফিল্টার বদলান।",
    "Showing all available records": "সব রেকর্ড দেখানো হচ্ছে", "Ready": "প্রস্তুত",
    # labels
    "Rows": "সারি", "Columns": "কলাম", "Missing Values": "ফাঁকা ঘর", "Duplicates": "পুনরাবৃত্ত সারি", "Numeric Features": "সংখ্যার কলাম",
    "Categorical Features": "বিভাগের কলাম", "Date Features": "তারিখের কলাম", "Unique customers": "আলাদা গ্রাহক", "Forecasted future total": "ভবিষ্যতের মোট পূর্বাভাস",
    "Drag & drop one or more files": "এক বা একাধিক ফাইল টেনে আনুন", "What do you want to do?": "আপনি কী করতে চান?", "Select active dataset": "চালু করার ডেটাসেট বেছে নিন",
    "Number of customer segments": "গ্রাহক গ্রুপের সংখ্যা", "Forecast horizon (months)": "কত মাসের পূর্বাভাস", "Number of recommendations": "সুপারিশের সংখ্যা",
    "Choose a chart": "চার্ট বেছে নিন", "Inspect a segment": "একটি সেগমেন্ট দেখুন", "Date field": "তারিখের কলাম", "🎯 Churn target": "🎯 চার্নের কলাম",
    "Combine method": "একত্র করার পদ্ধতি", "Normalize column names": "কলামের নাম সাজান", "Clean text formatting": "লেখা পরিষ্কার করুন",
    "Apply robust IQR outlier treatment": "অস্বাভাবিক মান সামলান (IQR)",
    # modules (bi_dashboard / assistant / reports / welcome / account / feedback)
    "Getting started": "শুরু করুন", "of 4 done": "/৪ সম্পন্ন", "Step ": "ধাপ ", "Connect data": "ডেটা যোগ করুন", "Prepare": "পরিষ্কার করুন", "Analyse": "বিশ্লেষণ করুন", "Share": "শেয়ার করুন",
    "Upload a file, a picture or the demo dataset": "ফাইল, ছবি বা ডেমো ডেটা যোগ করুন", "Clean missing values and duplicates": "ফাঁকা ঘর ও পুনরাবৃত্তি ঠিক করুন",
    "Run segmentation, churn, value or forecast": "সেগমেন্টেশন, চার্ন বা পূর্বাভাস চালান", "Download the report from Reports": "রিপোর্ট থেকে ফাইল ডাউনলোড করুন",
    "No data yet": "এখনও কোনো ডেটা নেই", "Load demo data": "ডেমো ডেটা লোড করুন", "Try with demo data": "ডেমো ডেটা দিয়ে চালিয়ে দেখুন",
    "Dashboard": "ড্যাশবোর্ড", "Ask AI": "এআই-কে জিজ্ঞাসা", "Help & guide": "সাহায্য ও গাইড", "DEVELOPED BY": "তৈরি করেছেন", "GitHub profile": "GitHub প্রোফাইল",
    "Developed by": "তৈরি করেছেন", "Performance": "কর্মক্ষমতা", "Sales overview": "বিক্রয়ের সারসংক্ষেপ", "Trend & growth": "ধারা ও প্রবৃদ্ধি",
    "Customer value overview": "গ্রাহক মূল্যের সারসংক্ষেপ", "Churn overview": "চার্নের সারসংক্ষেপ", "Product overview": "পণ্যের সারসংক্ষেপ", "Data at a glance": "ডেটা এক নজরে",
    "Dataset health": "ডেটার স্বাস্থ্য", "Live snapshot": "বর্তমান চিত্র", "Key metrics": "মূল সূচক", "Total ": "মোট ", "Orders / Records": "অর্ডার / রেকর্ড", "Customers": "গ্রাহক",
    "Avg. value per record": "প্রতি রেকর্ডে গড় মূল্য", "Churn rate": "চার্ন হার", "Transactions": "লেনদেন", "Avg. transaction": "গড় লেনদেন", "Best month": "সেরা মাস",
    "Latest month": "সর্বশেষ মাস", "Average month": "গড় মাস", "Avg. monthly growth": "গড় মাসিক প্রবৃদ্ধি", "Months of history": "মাসের তথ্য", "Avg. per customer": "প্রতি গ্রাহকে গড়",
    "Top 10% share": "শীর্ষ ১০% এর অংশ", "Churned": "চলে গেছেন", "Retained": "থেকে গেছেন", "Records": "রেকর্ড", "Products": "পণ্য", "Top product": "সেরা পণ্য",
    "Products / customer": "পণ্য / গ্রাহক", "Usable features": "ব্যবহারযোগ্য কলাম", "Missing cells": "ফাঁকা ঘর", "Text columns": "লেখার কলাম", "Duplicate rows": "পুনরাবৃত্ত সারি",
    "Quality score": "মানের স্কোর", "higher is better": "যত বেশি তত ভালো", "Avg. rating": "গড় রেটিং", "Return rate": "ফেরতের হার", "vs previous month": "আগের মাসের তুলনায়",
    "Revenue concentration (Pareto)": "আয়ের কেন্দ্রীকরণ (প্যারেটো)", "Month-over-month growth": "মাসে মাসে প্রবৃদ্ধি", "Churned vs retained": "চলে যাওয়া বনাম থাকা",
    "Column types": "কলামের ধরন", "Missing values by column": "কলাম অনুযায়ী ফাঁকা ঘর", "Top customers": "সেরা গ্রাহক", "Try asking": "জিজ্ঞাসা করে দেখুন",
    "Ask anything about your data - totals, rankings, trends, churn, correlations...": "আপনার ডেটা নিয়ে যেকোনো প্রশ্ন করুন - মোট, র‍্যাঙ্কিং, ধারা, চার্ন...",
    "Hi! I can calculate, rank, chart and explain your data. Pick a suggestion above or type your own question.": "নমস্কার! আমি হিসাব, র‍্যাঙ্কিং, চার্ট ও ব্যাখ্যা দিতে পারি। উপরের প্রস্তাব বেছে নিন বা নিজের প্রশ্ন লিখুন।",
    "Clear conversation": "কথোপকথন মুছুন", "Download conversation": "কথোপকথন ডাউনলোড", "Show table": "টেবিল দেখুন", "Calculated from your data": "আপনার ডেটা থেকে হিসাব করা",
    "From your analyses in this session": "এই সেশনের বিশ্লেষণ থেকে", "Questions asked": "করা প্রশ্ন", "Mode": "মোড", "Dataset": "ডেটাসেট", "connected": "যুক্ত",
    "Executive summary": "নির্বাহী সারসংক্ষেপ", "Visual report": "ভিজ্যুয়াল রিপোর্ট", "Export & share": "রপ্তানি ও শেয়ার", "Key findings": "মূল তথ্য", "Recommended actions": "করণীয়",
    "Report title": "রিপোর্টের শিরোনাম", "Organisation": "প্রতিষ্ঠান", "Prepared by": "প্রস্তুতকারক", "Sections to include": "যে অংশগুলো থাকবে", "Download": "ডাউনলোড",
    "Interactive HTML report": "ইন্টারঅ্যাকটিভ HTML রিপোর্ট", "Excel workbook": "Excel ওয়ার্কবুক", "PDF summary": "PDF সারসংক্ষেপ", "Findings": "তথ্য",
    "Welcome! What would you like to do first?": "স্বাগতম! প্রথমে কী করতে চান?", "Upload my data file": "আমার ডেটা ফাইল আপলোড", "Create a dataset from a picture": "ছবি থেকে ডেটাসেট বানান",
    "Explore with demo data": "ডেমো ডেটা দিয়ে ঘুরে দেখুন", "Choose a sample business": "একটি নমুনা ব্যবসা বেছে নিন", "Skip for now": "এখন নয়", "Welcome guide": "স্বাগত গাইড",
    "Send feedback": "মতামত পাঠান", "Your rating": "আপনার রেটিং", "Your message": "আপনার বার্তা", "Email (optional)": "ইমেইল (ঐচ্ছিক)", "Send": "পাঠান",
    "Thank you! Your feedback was saved.": "ধন্যবাদ! আপনার মতামত সংরক্ষিত হয়েছে।", "Sign in": "সাইন ইন", "Create account": "অ্যাকাউন্ট খুলুন", "Sign out": "সাইন আউট",
    "Username": "ইউজারনেম", "Password": "পাসওয়ার্ড", "Your name": "আপনার নাম", "My saved datasets": "আমার সংরক্ষিত ডেটাসেট", "Load": "লোড", "Delete": "মুছুন",
    "Guest mode": "গেস্ট মোড", "your data is lost when you refresh": "রিফ্রেশ করলে ডেটা হারিয়ে যাবে", "Sign in / Create account": "সাইন ইন / অ্যাকাউন্ট খুলুন",
    "Restore original data": "মূল ডেটা ফিরিয়ে আনুন", "Re-apply cleaned data": "পরিষ্কার ডেটা আবার চালু করুন", "Something went wrong": "কিছু একটা সমস্যা হয়েছে",
    "Technical details": "প্রযুক্তিগত বিবরণ", "Language": "ভাষা", "Overview unavailable for this dataset": "এই ডেটাসেটের জন্য সারসংক্ষেপ দেখানো যায়নি",
    "Summarize my data": "আমার ডেটার সারসংক্ষেপ দাও", "How many records are there?": "মোট কতগুলো রেকর্ড আছে?", "Show the monthly": "মাসভিত্তিক দেখাও",
    "Top 5": "শীর্ষ ৫", "outliers": "অস্বাভাবিক মান", "records": "রেকর্ড", "of all": "মোটের", "Here is what stands out in your data": "আপনার ডেটায় যা চোখে পড়ে",
    "There are": "মোট আছে", "The overall churn rate is": "সামগ্রিক চার্ন হার", "Churn rate by": "চার্ন হার - অনুযায়ী:", "Overall": "সামগ্রিক",
}

PHRASES.update({
    "Alerts": "সতর্কবার্তা", "No unusual changes detected. Everything looks normal.": "অস্বাভাবিক কোনো পরিবর্তন পাওয়া যায়নি। সবকিছু স্বাভাবিক।",
    "What-if simulator: change the price": "যদি-তাহলে সিমুলেটর: দাম বদলে দেখুন",
    "Estimate what happens to revenue and profit if prices change. It is a simple estimate, not a guarantee.": "দাম বদলালে আয় ও মুনাফা কেমন হতে পারে তার সহজ অনুমান। এটা নিশ্চিত ফলাফল নয়।",
    "Price change (%)": "দামের পরিবর্তন (%)", "Customer reaction (elasticity)": "গ্রাহকের প্রতিক্রিয়া", "Profit margin (%)": "মুনাফার হার (%)",
    "Current revenue": "বর্তমান আয়", "Projected revenue": "সম্ভাব্য আয়", "Sales volume": "বিক্রির পরিমাণ", "Projected profit": "সম্ভাব্য মুনাফা",
    "Projected profit by price change": "দাম পরিবর্তনে সম্ভাব্য মুনাফা", "Why do customers churn?": "গ্রাহকরা কেন চলে যাচ্ছেন?",
    "Finding the reasons behind churn...": "কারণ খুঁজে বের করা হচ্ছে...", "Top churn drivers": "চার্নের প্রধান কারণ",
    "Not enough churned and retained customers (or usable columns) to explain churn reliably.": "নির্ভরযোগ্যভাবে কারণ বোঝানোর মতো যথেষ্ট গ্রাহক বা কলাম নেই।",
    "Connect to a link or database": "লিংক বা ডেটাবেস থেকে ডেটা আনুন", "Link / Google Sheets": "লিংক / গুগল শিট", "SQL database": "SQL ডেটাবেস",
    "Use as dataset": "ডেটাসেট হিসেবে ব্যবহার করুন", "Preparing your dashboard...": "ড্যাশবোর্ড তৈরি হচ্ছে...", "by location (map)": "- মানচিত্রে অবস্থান অনুযায়ী",
})

PHRASES.update({
    "Forgot password": "পাসওয়ার্ড ভুলে গেছেন", "Your account is ready!": "আপনার অ্যাকাউন্ট তৈরি হয়েছে!",
    "**Save this recovery code now.** It is the only way to reset your password without e-mail, and it is shown only once.": "**এই রিকভারি কোডটি এখনই সেভ করুন।** ইমেইল ছাড়া পাসওয়ার্ড রিসেট করার এটাই একমাত্র উপায়, আর এটি শুধু একবারই দেখানো হয়।",
    "I saved it - continue": "সেভ করেছি - এগিয়ে যান", "Method": "পদ্ধতি", "Recovery code": "রিকভারি কোড", "E-mail code": "ইমেইল কোড", "Send me a code": "আমাকে কোড পাঠান",
    "Code": "কোড", "New password": "নতুন পাসওয়ার্ড", "Reset password": "পাসওয়ার্ড রিসেট", "Password changed.": "পাসওয়ার্ড বদলানো হয়েছে।",
    "Password changed. Your NEW recovery code is:": "পাসওয়ার্ড বদলানো হয়েছে। আপনার নতুন রিকভারি কোড:", "Password changed. You can sign in now.": "পাসওয়ার্ড বদলানো হয়েছে। এখন সাইন ইন করুন।",
    "Use the recovery code you received at sign-up, or an e-mail code if e-mail is set up.": "সাইন-আপের সময় পাওয়া রিকভারি কোড ব্যবহার করুন, অথবা ইমেইল চালু থাকলে ইমেইলের কোড।",
    "If this account has an e-mail address and e-mail is set up, a code was sent.": "এই অ্যাকাউন্টে ইমেইল থাকলে এবং ইমেইল চালু থাকলে একটি কোড পাঠানো হয়েছে।",
    "Share with team": "দলের সঙ্গে শেয়ার", "Shared with team": "দলের সঙ্গে শেয়ার করা", "Nobody has shared a dataset yet.": "এখনও কেউ কোনো ডেটাসেট শেয়ার করেননি।",
    "Open (read-only copy)": "খুলুন (শুধু দেখার কপি)", "Profile & security": "প্রোফাইল ও নিরাপত্তা", "Save profile": "প্রোফাইল সেভ", "Saved": "সংরক্ষিত",
    "Current password": "বর্তমান পাসওয়ার্ড", "Change password": "পাসওয়ার্ড বদলান", "Users and roles": "ব্যবহারকারী ও ভূমিকা", "Role": "ভূমিকা",
    "Audit log (latest 200)": "অডিট লগ (সর্বশেষ ২০০)", "E-mail is set up": "ইমেইল চালু আছে", "E-mail is not set up (see README)": "ইমেইল চালু নেই (README দেখুন)",
    "Your role is Viewer: you can look at shared datasets, dashboards and reports, but not upload or change data. Ask an admin to change your role.": "আপনার ভূমিকা 'ভিউয়ার': শেয়ার করা ডেটা, ড্যাশবোর্ড ও রিপোর্ট দেখতে পারবেন, কিন্তু ডেটা আপলোড বা পরিবর্তন করতে পারবেন না। ভূমিকা বদলাতে অ্যাডমিনকে বলুন।",
    "Email this report / schedule it": "রিপোর্ট ইমেইল করুন / সময় ঠিক করে রাখুন", "Send now": "এখনই পাঠান", "Recipients (comma separated)": "প্রাপক (কমা দিয়ে আলাদা)",
    "Send report now": "রিপোর্ট এখনই পাঠান", "Sending...": "পাঠানো হচ্ছে...", "Report sent.": "রিপোর্ট পাঠানো হয়েছে।", "Could not send: ": "পাঠানো যায়নি: ",
    "Schedule it": "নিয়মিত পাঠানোর সময় ঠিক করুন", "How often": "কত ঘন ঘন", "Hour of day": "দিনের কোন ঘণ্টায়", "Day of week": "সপ্তাহের দিন", "Day of month": "মাসের দিন",
    "Create schedule": "সময়সূচি তৈরি", "Schedule created.": "সময়সূচি তৈরি হয়েছে।", "Sign in to schedule reports. Schedules use your saved datasets.": "রিপোর্ট নিয়মিত পাঠাতে সাইন ইন করুন। সময়সূচি আপনার সংরক্ষিত ডেটাসেট ব্যবহার করে।",
    "Viewers cannot create schedules.": "ভিউয়াররা সময়সূচি তৈরি করতে পারেন না।", "Your datasets are saved automatically. Add a dataset first, then come back.": "আপনার ডেটাসেট নিজে থেকে সেভ হয়। আগে একটি ডেটাসেট যোগ করে ফিরে আসুন।",
})

PHRASES.update({
    "Customer segments (RFM) - who to target and how": "গ্রাহক সেগমেন্ট (RFM) - কাকে, কীভাবে লক্ষ্য করবেন",
    "What to do with each segment": "প্রতিটি সেগমেন্টের জন্য করণীয়", "Champions + Loyal": "সেরা + অনুগত", "Revenue at risk": "ঝুঁকিতে থাকা আয়",
    "Lost customers": "হারিয়ে যাওয়া গ্রাহক", "of customers": "গ্রাহকের", "Revenue": "আয়", "See the customers in a segment": "সেগমেন্টের গ্রাহকদের দেখুন",
    "Segment": "সেগমেন্ট", "Download this segment (CSV)": "এই সেগমেন্ট ডাউনলোড (CSV)", "Download all customers with segments (CSV)": "সব গ্রাহক সেগমেন্ট সহ ডাউনলোড (CSV)",
    "RFM segments need a customer ID column, a date column and at least 5 customers.": "RFM সেগমেন্টের জন্য গ্রাহক আইডি, তারিখের কলাম ও কমপক্ষে ৫ জন গ্রাহক লাগবে।",
    "Customers by segment": "সেগমেন্ট অনুযায়ী গ্রাহক", "Revenue share by segment": "সেগমেন্ট অনুযায়ী আয়ের অংশ",
    "Customer retention by first-purchase month (cohorts)": "প্রথম কেনার মাস অনুযায়ী গ্রাহক ধরে রাখা (কোহর্ট)", "Months since first purchase": "প্রথম কেনার পর কত মাস",
    "Retention needs a customer ID, a date column and at least 3 months of history.": "গ্রাহক ধরে রাখা দেখতে গ্রাহক আইডি, তারিখ ও কমপক্ষে ৩ মাসের তথ্য লাগবে।",
    "Cohort retention": "কোহর্ট ধরে রাখা", "Customer 360 - everything about one customer": "গ্রাহক ৩৬০ - একজন গ্রাহকের সব তথ্য",
    "Or type a customer ID": "অথবা গ্রাহক আইডি লিখুন", "Choose a customer (top 300 by value)": "গ্রাহক বেছে নিন (মূল্য অনুযায়ী শীর্ষ ৩০০)", "Customer not found.": "গ্রাহক পাওয়া যায়নি।",
    "Next best action": "পরবর্তী সেরা পদক্ষেপ", "Orders": "অর্ডার", "Last purchase": "সর্বশেষ কেনা", "Churn status": "চার্ন অবস্থা", "Active": "সক্রিয়",
    "Predicted churn risk": "চার্নের সম্ভাব্য ঝুঁকি", "No date column, so no timeline.": "তারিখের কলাম নেই, তাই সময়রেখা নেই।", "What this customer buys": "এই গ্রাহক কী কেনেন",
    "Monthly target": "মাসিক লক্ষ্য", "Target per month": "প্রতি মাসের লক্ষ্য", "Saved dashboards (in my account)": "সংরক্ষিত ড্যাশবোর্ড (আমার অ্যাকাউন্টে)",
    "Sign in (sidebar) to keep your dashboards after you close the browser.": "ব্রাউজার বন্ধ করার পরও ড্যাশবোর্ড রাখতে সাইডবার থেকে সাইন ইন করুন।",
    "Dashboard name": "ড্যাশবোর্ডের নাম", "Save": "সংরক্ষণ", "Saved.": "সংরক্ষিত হয়েছে।", "Reference": "রেফারেন্স", "Database connections are switched off on this public server. Use a Google Sheet, a link or a file instead.": "এই পাবলিক সার্ভারে ডেটাবেস সংযোগ বন্ধ। গুগল শিট, লিংক বা ফাইল ব্যবহার করুন।",
})

PATTERNS = [
    (r"^Top (\d+) (.+) by (.+)$", r"শীর্ষ \1 \2 (\3 অনুযায়ী)"),
    (r"^Bottom (\d+) (.+) by (.+)$", r"নিম্ন \1 \2 (\3 অনুযায়ী)"),
    (r"^Top (.+) by (.+)$", r"শীর্ষ \1 (\2 অনুযায়ী)"),
    (r"^(.+) trend by month$", r"মাসভিত্তিক \1 এর ধারা"),
    (r"^Churn rate by (.+)$", r"\1 অনুযায়ী চার্ন হার"),
    (r"^Distribution of (.+)$", r"\1 এর বণ্টন"),
    (r"^Outliers in (.+)$", r"\1 এর অস্বাভাবিক মান"),
    (r"^(.+) vs (.+)$", r"\2 বনাম \1"),
    (r"^(.+) by (.+)$", r"\2 অনুযায়ী \1"),
]
_SORTED = sorted(PHRASES.items(), key=lambda kv: -len(kv[0]))
_PROTECT = re.compile(r"(<style.*?</style>|<script.*?</script>|<[^>]+>)", re.S | re.I)


def lang():
    try:
        return st.session_state.get("lang", "en")
    except Exception:
        return "en"


def _tx(s):
    if s in PHRASES:
        return PHRASES[s]
    if len(s) < 90 and "\n" not in s:
        for pat, rep in PATTERNS:
            if re.match(pat, s):
                s = re.sub(pat, rep, s)
                break
    for en, bn in _SORTED:
        if en in s:
            s = s.replace(en, bn)
    return s


def L(text):
    """Translate text (HTML-tag safe) when Bangla is selected."""
    if lang() != "bn" or not isinstance(text, str) or not text.strip():
        return text
    if "<" in text:
        return "".join(p if p.startswith("<") and _PROTECT.fullmatch(p) else _tx(p) for p in _PROTECT.split(text) if p)
    return _tx(text)


def digits(text):
    """Use Bangla digits in Bangla mode (for display text only)."""
    if lang() != "bn":
        return text
    return str(text).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))


# ------------------------------------------------------------------ automatic translation of existing st.* calls
_TEXT_FUNCS = ["markdown", "caption", "header", "subheader", "title", "info", "success", "warning", "error", "write", "button", "download_button",
               "checkbox", "toggle", "selectbox", "radio", "slider", "select_slider", "multiselect", "text_input", "number_input", "text_area",
               "file_uploader", "expander", "metric", "date_input", "form_submit_button", "chat_input"]


def _wrap(orig, skip_self):
    def inner(*args, **kwargs):
        if lang() == "bn":
            args = list(args)
            idx = 1 if skip_self else 0
            if len(args) > idx and isinstance(args[idx], str):
                args[idx] = L(args[idx])
            for k in ("label", "body", "placeholder"):
                if isinstance(kwargs.get(k), str):
                    kwargs[k] = L(kwargs[k])
        return orig(*args, **kwargs)
    inner.__name__ = getattr(orig, "__name__", "wrapped")
    inner.__doc__ = getattr(orig, "__doc__", None)
    return inner


def _wrap_tabs(orig, skip_self):
    def inner(*args, **kwargs):
        if lang() == "bn":
            args = list(args)
            idx = 1 if skip_self else 0
            if len(args) > idx and isinstance(args[idx], (list, tuple)):
                args[idx] = [L(x) if isinstance(x, str) else x for x in args[idx]]
        return orig(*args, **kwargs)
    return inner


def install():
    """Patch Streamlit once per process so existing English labels translate automatically in Bangla mode."""
    if getattr(st, "_ri_i18n_installed", False):
        return
    try:
        from streamlit.delta_generator import DeltaGenerator
        for name in _TEXT_FUNCS:
            if hasattr(st, name):
                setattr(st, name, _wrap(getattr(st, name), False))
            if hasattr(DeltaGenerator, name):
                setattr(DeltaGenerator, name, _wrap(getattr(DeltaGenerator, name), True))
        if hasattr(st, "tabs"):
            st.tabs = _wrap_tabs(st.tabs, False)
        if hasattr(DeltaGenerator, "tabs"):
            DeltaGenerator.tabs = _wrap_tabs(DeltaGenerator.tabs, True)
        st._ri_i18n_installed = True
    except Exception:
        pass


def language_switch(key="lang_switch"):
    """Sidebar English / বাংলা switch."""
    cur = lang()
    choice = st.radio("Language", list(LANGS), index=list(LANGS).index(cur), format_func=lambda k: LANGS[k], horizontal=True,
                      key=key, label_visibility="collapsed")
    if choice != cur:
        st.session_state["lang"] = choice
        st.rerun()
