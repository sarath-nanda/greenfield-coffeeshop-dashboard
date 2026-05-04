# Greenfield Assignment - Coffeshop dashboard

A coffee-themed Streamlit dashboard that loads `coffee_shop_reviews.csv`, scores each shop, and lets you compare them side by side.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open http://localhost:8501.

## What's inside

- **Overview** - top-3 cards plus a sortable table of all shops with score, ratings, price, wait time, and an auto-generated recommendation.
- **Details** - pick a shop, see its metrics, recommendation, and recent review snippets.
- **Compare** - pick 2+ shops; the better value in each metric row is highlighted, with a win-count card per shop. Lower-is-better is applied for price and wait time.
- **Add Review** - submit a review for an existing shop or a brand-new one (session-only; the CSV is not modified).

## Score formula

`score = 0.40 x overall + 0.30 x coffee + 0.15 x service + 0.15 x atmosphere`

## Files

- `app.py` - Streamlit app
- `requirements.txt` - dependencies (`streamlit`, `pandas`)
- `.streamlit/config.toml` - coffee theme
- `coffee_shop_reviews.csv` - source data
- `README.pdf` - assignment brief
- `example_implementation.png` - reference image (NOT the target)
