# Campus Dining Hall Discrete-Event Simulation 🍔

This project is a Python-based Discrete-Event Simulation (DES) designed to model the operations of a busy campus dining hall. It provides a highly visual, interactive web dashboard to experiment with queueing theory and resource allocation.

## Overview

The simulation models a multi-stage queueing network. Students arrive, choose a food station (Grill, Pizza, or Salad Bar), wait in line, get their food, and finally proceed to the checkout registers.

This project was built to demonstrate core **Industrial Engineering (IE)** and **Operations Research (OR)** concepts:
- **Queueing Theory:** Models M/M/c queue structures (Markovian arrivals and service times, with `c` servers).
- **Bottleneck Analysis:** Identifies which station is constraining system throughput based on utilization > 85%.
- **Cost Optimization:** Balances the cost of labor (adding more servers) against the penalty cost of student wait times to find the optimal system configuration.
- **Little's Law:** ($L = \lambda W$) The long-term average number of customers in a stationary system ($L$) is equal to the long-term average effective arrival rate ($\lambda$) multiplied by the average time a customer spends in the system ($W$).

## Tech Stack
- **SimPy:** The core discrete-event simulation engine.
- **Streamlit:** For the interactive web dashboard UI.
- **Pandas:** For event logging and data manipulation.
- **Plotly:** For rendering premium, interactive charts.

## How to Run the Dashboard

1. Ensure you have Python installed.
2. Install the required dependencies:
   ```bash
   pip install simpy streamlit pandas plotly
   ```
3. Run the Streamlit app:
   ```bash
   streamlit run app.py
   ```
4. A browser window will automatically open with the interactive dashboard. Use the sidebar to tune parameters (arrival rates, server counts, service times) and click **Run Simulation** to see the results.

## Scenario Analysis Example

Try running the following scenario to see bottleneck shifting in action:
1. **Baseline:** Run with 5 arrivals/min, 2 Grill Cooks, 1 Pizza Server, 1 Salad Server, and 2 Registers. Note the Wait Time and the Bottleneck.
2. **Optimization:** If the Grill is the bottleneck, increase Grill Cooks to 3. Run again.
3. **Observation:** You will likely see the bottleneck shift to the Registers, and you can observe how the Total Operational Cost changes based on the reduced wait time penalty vs. increased labor cost.
