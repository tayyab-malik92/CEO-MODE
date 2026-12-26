"""Configurable, fictional simulation assumptions.

Every number the simulation uses lives here so the model is transparent and tunable.
None of these values are predictions about real companies.
"""

# --- Starting state (spec table) -------------------------------------------------
STARTING_CASH = 50_000.0
STARTING_EMPLOYEES = 5
STARTING_EXPENSES = 8_000.0
STARTING_CUSTOMERS = 120
STARTING_MORALE = 75.0
STARTING_HEALTH = 75.0
STARTING_QUALITY = 80.0
STARTING_MONTH = 1

# Month 1 is a free pilot: revenue is $0. Paid billing starts when month 2 begins.
LIST_PRICE = 25.0              # average revenue per customer per month (ARPC)
BASE_CHURN = 0.04              # monthly churn rate
BASE_ORGANIC_GROWTH = 0.03     # monthly word-of-mouth growth when there is no market pressure

# --- Customer acquisition --------------------------------------------------------
BASE_CAC = 150.0               # cost to acquire one customer through paid marketing
MARKETING_EFFICIENT_SPEND = 10_000.0   # spend above this hits diminishing returns
MARKETING_DIMINISHING_FACTOR = 0.6     # each $ above the threshold is worth 60 cents
PRICE_ELASTICITY = 1.0         # a 25% price cut attracts 25% of the base as new customers (once)

# --- Team -------------------------------------------------------------------------
CUSTOMERS_PER_EMPLOYEE = 35    # support/ops capacity; overload raises churn and lowers morale
OVERLOAD_CHURN_PER_10PCT = 0.005
OVERLOAD_MORALE_PER_10PCT = 2.0
COST_PER_EMPLOYEE = 1_600.0    # fully loaded monthly cost of one additional hire
HIRING_FEE = 1_500.0           # one-off recruiting cost per hire

# --- Product ----------------------------------------------------------------------
PRODUCT_INVESTMENT_DEFAULT = 12_000.0
PRODUCT_CHURN_REDUCTION = 0.012       # applied one month later (delayed benefit)
PRODUCT_QUALITY_GAIN = 10.0

# --- Cost reduction ---------------------------------------------------------------
COST_CUT_DEFAULT = 2_000.0
COST_CUT_MAX_SHARE = 0.4              # can't cut more than 40% of monthly expenses
COST_CUT_MORALE_PER_1000 = 5.0
COST_CUT_QUALITY_PER_1000 = 1.5

# --- Health / risk ---------------------------------------------------------------
RUNWAY_TARGET_MONTHS = 8.0            # runway that scores 100 in the health model
HEALTH_WEIGHTS = {"runway": 0.30, "morale": 0.25, "quality": 0.20, "growth": 0.25}

# --- Bounds -----------------------------------------------------------------------
MIN_CHURN = 0.01
MAX_CHURN = 0.30
